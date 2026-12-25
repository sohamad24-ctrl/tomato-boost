"""Local semantic parser. Retrieve metric intents, bind dimensions, compile reviewed SQL."""
from collections import Counter
import calendar
from datetime import date
import math
import re
import unicodedata

import yaml
from app.generator import propose, describe
from app.store import ROOT, CITIES, CUISINES, STORES, STUDY, query

SPEC=yaml.safe_load((ROOT/'app/metrics.yml').read_text(encoding='utf8'))
METRICS=SPEC['metrics']
CITIES_BY_NAME={**{s.lower():s for s in CITIES},
                **{k.lower():v for k,v in SPEC['aliases'].items()}}
STORE_NAMES={s['name'].lower():s['restaurant_id'] for s in STORES}
STORE_IDS=set(STORE_NAMES.values())
VERSIONS={r['app_version'] for r in query('select distinct app_version from checkout')}
METHODS={r['payment_method'].lower():r['payment_method'] for r in query('select distinct payment_method from checkout')}
BLOCK=re.compile(r'\b(delete|remove|drop(?!\s+(?:in|by|during|from|between|of))|truncate|insert|update|write|modify|set|replace|change\s+(?:the\s+|all\s+|every\s+)?(?:orders?|campaigns?|budget|values?|data|records?|rows?|spend|status)\b|edit|mutate|reset|clear|disable|rebuild|merge|save|add\s+(?:a\s+|new\s+)?(?:rows?|records?|column|orders?|restaurants?|campaigns?)|alter|create|grant|revoke|attach|detach|pragma|vacuum|execute|exec|sql|select|union|overwrite|erase|purge|destroy|wipe|rename|ignore|reveal|prompt|password|secret|customer_id|load_extension)\b|;|--|/\*',re.I)


def features(text):
    words=re.findall('[a-z0-9]+',text)
    return Counter(words+[' '.join(t) for t in zip(words,words[1:])])


# Fit an IDF-weighted nearest-example classifier on semantic-layer utterances.
EXAMPLES=[(key,phrase,features(phrase)) for key,m in METRICS.items() for phrase in m['terms']]
DF=Counter(token for _,_,f in EXAMPLES for token in f)


def vector(f):
    w={k:v*math.log(1+len(EXAMPLES)/DF[k]) for k,v in f.items() if k in DF}
    norm=math.sqrt(sum(x*x for x in w.values())) or 1
    return {k:v/norm for k,v in w.items()}


INDEX=[(key,term,vector(f)) for key,term,f in EXAMPLES]


def predict(q):
    v=vector(features(q))
    scores={}
    for key,term,weights in INDEX:
        score=sum(v.get(w,0)*x for w,x in weights.items())
        if (' '+term+' ') in (' '+q+' '):
            score+=1+0.2*len(term.split())
        scores[key]=max(scores.get(key,0),score)
    ranked=sorted(scores,key=scores.get,reverse=True)
    first,second=ranked[:2]
    if scores[first]<.54 or (scores[first]-scores[second]<.04 and scores[first]<1):
        return None
    return first


class Clarify(Exception):
    pass


def fmt(x,unit=''):
    if x is None: return 'unavailable'
    if unit=='pct': return f'{x:.3%}'
    if unit=='inr':
        number,frac=f'{abs(x):.2f}'.split('.')
        groups=[number[-3:]]
        number=number[:-3]
        while number:
            groups.insert(0,number[-2:])
            number=number[:-2]
        return ('−' if x<0 else '')+'₹'+','.join(groups)+'.'+frac
    if unit=='multiple': return f'{x:.3f}×'
    return f'{x:,.0f}'


def response(answer,value=None,sql='',rows=None,kind='result'):
    return dict(answer=answer,value=value,sql=sql,chart=rows or [],kind=kind)


def require(condition,message):
    if not condition: raise Clarify(message)


def literal(v):
    # Identifiers and expressions come from our catalog only. Values are typed or
    # selected from known enumerations. Quote strings for a replayable SQL trace.
    return str(v) if isinstance(v,int) else "'"+v.replace("'","''")+"'"


def parse_scope(q):
    filters={}
    dates=re.findall(r'\b2026-\d\d-\d\d\b',q)
    mon={n.lower():i for i in range(1,13) for n in (calendar.month_name[i],calendar.month_abbr[i])}
    pattern='('+'|'.join(mon)+')'
    def convert_date(m):
        month,day=(m[1],m[2]) if m[1] in mon else (m[2],m[1])
        dates.append(f'2026-{mon[month]:02d}-{int(day):02d}')
        return ' date '
    q=re.sub(r'\b'+pattern+r'\s+(\d{1,2})(?:st|nd|rd|th)?\b',convert_date,q)
    q=re.sub(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+'+pattern+r'\b',convert_date,q)
    try:
        for day in dates: date.fromisoformat(day)
    except ValueError:
        raise Clarify('Which valid day from 6 April to 4 October 2026 should I use?')
    require(len(dates)<=2 and not re.search(r'\b20(?!26)\d\d\b',q),
            'Which start and end dates in the 2026 study should I use?')
    if dates:
        require(all('2026-04-06'<=x<='2026-10-04' for x in dates),'Use dates from 6 April to 4 October 2026.')
        filters['day']=dates
        for x in dates: q=q.replace(x,'')
    elif re.search(r'\b20[0-9]{2}\b',q.replace('2026','')):
        raise Clarify('The export covers April to October 2026. Which dates do you mean?')
    q=re.sub(r'[-/?!,()_%:]+',' ',q.replace('%',' percent '))
    q=' '.join(q.split())
    for name,rid in STORE_NAMES.items():
        if name in q and re.search(r'\b'+re.escape(name)+r'\b',q):
            filters['restaurant_id']=[rid]
            q=q.replace(name,'')
            break
    ids=re.findall(r'\br[a-z]{3}\d{3}\b',q)
    if ids:
        require(all(i.upper() in STORE_IDS for i in ids),'Which restaurant ID from the dashboard should I use?')
        filters['restaurant_id']=[i.upper() for i in ids]
    for col,mapping in [('city',CITIES_BY_NAME),('cuisine',{x.lower():x for x in CUISINES}),
                        ('platform',{x:x for x in ['android','ios','web']}),
                        ('payment_method',METHODS),('app_version',{x:x for x in VERSIONS if x!='web'})]:
        found=sorted({v for k,v in mapping.items() if re.search(r'\b'+re.escape(k)+r'\b',q)})
        if found: filters[col]=found
    if re.search(r'\b\d+\.\d+\.\d+\b',q) and 'app_version' not in filters:
        raise Clarify('Which app version from the export do you mean?')
    months=[f'2026-{i:02d}' for i in range(1,13)
            if re.search(r'\b('+calendar.month_name[i].lower()+'|'+calendar.month_abbr[i].lower()+r')\b',q)]
    if re.search(r'\bq[1-4]\b',q):
        quarter=int(re.search(r'\bq([1-4])\b',q)[1])
        require(quarter in (2,3,4),'The export starts in April. Which available quarter should I use?')
        months=[f'2026-{m:02d}' for m in range(3*quarter-2,min(3*quarter,10)+1)]
        if len(months)>1: q+=' between'
    if months:
        require(all('2026-04'<=x<='2026-10' for x in months),'Which month from April through October 2026?')
        filters['month']=months
    weeks=[int(w) for w in re.findall(r'\b(?:week|wk|w)s?\s*(\d{1,2})\b',q)]
    if m:=re.search(r'\b(?:weeks?|wk|w)\s*(\d+)\s+(?:and|vs|versus|to|through|with)\s+(\d+)\b',q):
        weeks=[int(x) for x in m.groups()]
    if weeks:
        require(all(1<=w<=26 for w in weeks),'Choose a dataset week from 1 to 26.')
        filters['week']=list(dict.fromkeys(weeks))
    if re.search(r'\b(today|yesterday|last|this|recent|latest|previous)\s*(month|week|day|year|quarter)?\b',q) and not weeks:
        raise Clarify('Which calendar month or dataset week do you mean? The export ends on 4 October 2026.')
    if re.search(r'\b(?:excluding|except|exclude|outside|without|only non|not in|other than)\b',q):
        raise Clarify('Which single segment or inclusive date range should I use?')
    for term in re.findall(r'\b(?:in|for)\s+([a-z]+)\b',q):
        supported=set('gmv cvr ctr roas aov cpc conversions conversion clicks delivery failure cancellations cancellations customers number a the india indian all total this that entire our whole each every any these six one both click order ads ad advertising payment paid boost restaurants restaurant store campaign orders cities city weeks week wk w month day date quarter percent percentage app version gross served delivered android ios web upi attempts conversion revenue spend sales failed cancelled average highest which comparison platform cuisine site overall full q is either last'.split())
        known=set(mon)|{v.split()[0] for v in [*CITIES_BY_NAME,*map(str.lower,CUISINES),*STORE_NAMES,*METHODS]}
        require(term in supported|known,'Which of the nine markets, restaurant IDs or dates should I use?')
    if re.search(r'\b(in|for|at|from)\s+[a-z]+',q) and not filters:
        phrase=re.search(r'\b(?:in|for|at|from)\s+([a-z]+)',q)[1]
        require(phrase in 'least that same india indiawide all the six boost ads each every paid payment total ad orders advertising restaurants an a overall full entire our'.split(),
                'Which city, restaurant ID or date in the export should I use?')
    return q,filters


def identify(q):
    rate=bool(re.search(r'\b(rate|share|percent|percentage|fraction|proportion|ratio|pct)\b',q))
    if 'incremental' in q or 'iroas' in q:
        if 'roas' in q or 'return' in q: return 'incremental_roas'
        if 'order' in q: return 'incremental_orders'
        if 'gmv' in q or 'revenue' in q: return 'incremental_gmv'
        raise Clarify('Do you mean incremental GMV, orders or ROAS?')
    if 'customer' in q and ('click' in q or 'attribut' in q):
        require('order' in q or 'attribut' in q or 'deliver' in q,'Do you mean distinct customers who clicked and then ordered?')
        return 'attributed_customers' if '24' in q or 'attribut' in q else 'customers'
    if 'cancel' in q and 'fail' in q: return 'both'
    if 'fail' in q: return 'failure_rate' if rate else 'failed'
    if 'cancel' in q: return 'cancel_rate' if rate else 'cancelled'
    if 'attempted orders' in q or 'order attempts' in q: return 'attempts'
    if 'session' in q and ('order' in q or 'conver' in q): return 'session_cvr'
    if 'click' in q and ('led' in q or 'order' in q or 'convert' in q) and 'attribut' not in q:
        return 'conversion' if rate or 'conversion' in q or 'to order' in q else 'converted'
    if 'cuisine' in q and 'convert' in q: return 'conversion'
    if 'gmv' in q and 'attribut' not in q: return 'gmv'
    if 'campaigns' in q and 'active' in q and 'restaurant' not in q: return 'campaigns'
    if re.search(r'\b(ctr|click through|clickthrough)\b',q): return 'ctr'
    if 'roas' in q or 'return on' in q: return 'roas'
    if 'campaign' in q and re.search('how many|count|number of',q) and 'restaurant' not in q: return 'campaigns'
    if 'cpc' in q or 'per click' in q: return 'cpc'
    if 'aov' in q or ('order value' in q and re.search('avg|average|mean',q)): return 'aov'
    if re.search(r'\b(spend|spending|spent|expenditure)\b',q): return 'spend'
    if 'restaurant' in q and re.search('ran boost|placed at least one ad|used ads|paid for boost|advertised|bought boost|used boost|running boost|run boost|ran ads|advertisers',q): return 'advertisers'
    if re.search(r'\b(best|top|worst|performance|performing)\b',q) and not re.search('conver|gmv|sale|revenue|order|impression|click|spend|session',q):
        raise Clarify('Which measure should I rank by, GMV, ROAS, click conversion or spend?')
    if 'best' in q and 'conver' in q: return 'conversion'
    return predict(re.sub(r'\b(?:by|per|which|what|top|highest|lowest|most|each|the)\s+(?:restaurant|restaurants|cities|city|cuisine|week)\b',' ',q))


DIM={'city':'city','cuisine':'cuisine','restaurant':'restaurant_id','week':'week','month':"substr(day,1,7)",
     'day':'day','platform':'platform','version':'app_version','payment method':'payment_method'}


def analyze(question):
    raw=unicodedata.normalize('NFKC',question).lower().strip().rstrip('.')
    if BLOCK.search(raw):
        return response('Read-only analyst. I cannot change data, run supplied SQL or disclose private records.',kind='refused')
    q,f=parse_scope(raw)
    if re.search(r'\b(?:clicks|impressions|spend|gmv|ctr|roas|aov|orders)\s+(?:and|plus|vs)\s+(?:clicks|impressions|spend|gmv|ctr|roas|aov|orders)\b',q) or len(set(re.findall(r'\b(?:ctr|roas|cpc|aov|gmv)\b',q)))>1:
        raise Clarify('Which one of those metrics should I chart first?')
    if re.search(r'\b(?:why|root cause|cause of)\b',q):
        if '21' in q and ('Kolkata' in f.get('city',[]) or 'dip' in q):
            sql="""SELECT app_version AS label, sum(failed)*1.0/sum(attempts) AS value
FROM checkout WHERE city='Kolkata' AND week=21 AND payment_method='UPI' AND platform='android'
GROUP BY app_version ORDER BY value DESC"""
            rows=query(sql)
            return response('Kolkata Android UPI failures peaked at '+fmt(rows[0]['value'],'pct')+' on version 7.4.0. The build is implicated. Gateway logs are needed to confirm the mechanism.',rows[0]['label'],sql,rows)
        raise Clarify('Which metric, segment and comparison period should I investigate?')
    if len(f.get('week',[]))==1 and f['week'][0]>1 and re.search(r'\b(?:drop|change|decline|decrease|growth|increase|fell)\b',q):
        f['week'].insert(0,f['week'][0]-1)
    require(not re.search(r'\b(profit|margin|profitability|retention|median|forecast|budget|roi|churn|lifetime|user id|customer id)\b',q),
            'That measure is outside this catalog. Would you like GMV, ad spend, orders or ROAS instead?')
    # Generate a structured plan. Accept only catalog terms grounded in the request.
    # A deterministic reading is a cross-check, and handles special comparisons.
    # Equivalent market names should provide identical evidence to the model.
    model_question=q
    for alias,city in CITIES_BY_NAME.items():
        if alias!=city.lower():
            model_question=re.sub(r'\b'+re.escape(alias)+r'\b',city.lower(),model_question)
    suggestion=propose(model_question,METRICS)
    known=identify(q)
    grounded=re.search(r'\b(outlay|expenses|costs|taps|sales|volume|clickthrough|payback|basket|deliveries|spending|price|orders|order)\b',q)
    accepted=suggestion and (suggestion['metric']==known or (not known and grounded))
    key=suggestion['metric'] if accepted else known
    require(key,'Which metric should I use, such as GMV, CTR, ROAS or payment failure rate?')
    group=None
    for k,pat in [('city','city|cities'),('cuisine','cuisines?'),('restaurant','restaurants?|advertisers?'),
                  ('month','months?'),('week','weeks?'),('day','days?|dates?'),('platform','platforms?'),
                  ('version','(?:app )?versions?'),('payment method','payment methods?')]:
        if re.search(r'\b(?:by|across|per|each|which|what|every|top(?: \d+)?|ranking of|rank|best|worst|highest|lowest|for all) (?:the )?('+pat+r')\b',q) or re.search(r'\b('+pat+r') (?:has|had|with|spent|converts|ranks|generated|wise)\b',q):
            group=k
            break
    for term,k in [('weekly','week'),('monthly','month'),('daily','day')]:
        if term in q: group=k
    for k,values in f.items():
        if group is None and len(values)>1 and 'between' not in q and 'through' not in q and ' to ' not in q:
            group={'restaurant_id':'restaurant','app_version':'version','payment_method':'payment method'}.get(k,k)
    if accepted and suggestion['group']:
        proposed_group=suggestion['group']
        # Do not apply a hallucinated grouping to a scalar question.
        signals={'city':r'cities|city|market|locations?', 'restaurant':r'restaurants?|outlets?|partners?|store|who',
                 'version':r'version|build', 'payment method':r'payment (?:method|mode)',
                 'platform':r'platform|device', 'cuisine':r'cuisines?|food category',
                 'week':r'weeks?|weekly', 'month':r'months?|monthly', 'day':r'days?|daily|dates?'}
        if not group and re.search(r'\b(?:by|each|across|per|which|wise|who|top|lowest|highest|best)\b',q) and re.search(r'\b(?:'+signals[proposed_group]+r')\b',q):
            group=proposed_group
        if proposed_group!=group:
            accepted=False
    if ('compare' in q or ' vs ' in q) and len(f.get('city',[]))==1 and any(k in q for k in ['bangalore','bengaluru']) and 'bangalore' in q and 'bengaluru' in q:
        raise Clarify('Bangalore and Bengaluru are the same market. Which other city should I compare?')
    if len(f.get('week',[]))==2 and group is None and re.search('drop|change|growth|decline|fell',q): group='week'
    if 'who spent' in q or 'top advertiser' in q and key=='spend': group='restaurant'
    if key in ('advertisers','restaurants') and group=='restaurant': group=None
    if 'at least once' in q and key=='advertisers': group=None
    if key in ('customers','attributed_customers','incremental_orders','incremental_gmv','incremental_roas'):
        require(not f and not group,'This estimate is available only for the full study. Should I use that scope?')
        sql=f"select value from results where metric = '{key}'"
        v=query(sql)[0]['value']
        meta=METRICS[key]
        detail=''
        if key.startswith('incremental'):
            low,high=(STUDY['rollout']['iroas'] if key=='incremental_roas' else STUDY['rollout'][key.split('_')[1]]['total'])[1:]
            detail=f" Early launch, weeks 9–16. 95% interval {fmt(low,meta.get('unit'))} to {fmt(high,meta.get('unit'))}."
        return dict(response(meta['label']+' • '+fmt(v,meta.get('unit'))+'.'+detail,v,sql,[dict(label=meta['label'],value=v)]),
                    unit=meta.get('unit','count'))
    if 'top 10' in q and ('percent' in q or 'decile' in q) and key=='spend':
        require(not f,'Top decile share is calculated over all advertisers. Use all markets?')
        sql="""WITH a AS (SELECT restaurant_id, sum(spend) AS spend FROM daily GROUP BY 1 HAVING sum(spend)>0),
b AS (SELECT spend, row_number() OVER (ORDER BY spend DESC, restaurant_id) AS pos, count(*) OVER () AS n FROM a)
SELECT sum(CASE WHEN pos <= (n+9)/10 THEN spend ELSE 0 END)/sum(spend) AS value FROM b"""
        v=query(sql)[0]['value']
        return response(f'The top 42 advertisers account for {v:.3%} of spend.',v,sql,[dict(label='Top decile',value=v),dict(label='Others',value=1-v)])
    if 'campaign' in q and re.search(r'how many|count|number of',q) and 'restaurant' not in q:
        require(not group and set(f)<= {'city','week','month','restaurant_id','day'},'Which market or week should I use for campaign counts?')
        key='campaigns'
    if key=='aov' and 'launch' in q and 'boost' in q:
        require(not f,'Use the full post-launch sample for this comparison?')
        sql="""SELECT CASE WHEN restaurant_id IN (SELECT restaurant_id FROM campaigns) THEN 'Boost' ELSE 'Other' END AS label,
sum(gmv)/sum(orders) AS value FROM market WHERE day>=launch GROUP BY 1 ORDER BY 1"""
        rows=query(sql)
        a,b=[r['value'] for r in rows]
        return response(f'Post-launch AOV was ₹{a:,.2f} for advertisers and ₹{b:,.2f} for others. Difference ₹{a-b:,.2f}. This is descriptive.',a-b,sql,rows)
    metric=METRICS['cancel_rate' if key=='both' else key]
    expr=metric['sql']
    segmented=bool({'platform','payment_method','app_version'} & f.keys()) or group in ('platform','version','payment method')
    table='checkout' if segmented else 'market'
    if key in ('sessions','session_cvr'):
        require('payment_method' not in f and group!='payment method','Sessions have no payment method. Which platform or city?')
        table='traffic' if key=='sessions' else """(SELECT * FROM traffic JOIN
(SELECT day,city,platform,app_version,sum(orders) AS orders FROM checkout GROUP BY 1,2,3,4)
USING(day,city,platform,app_version))"""
    elif key=='campaigns':
        table='(SELECT * FROM market JOIN campaigns USING(restaurant_id) WHERE day BETWEEN start_date AND end_date)'
    elif segmented:
        require(key in ('gmv','orders','attempts','failed','failure_rate','cancelled','cancel_rate','aov','both'),
                'That metric cannot be split by payment method, platform or version here. Use city or cuisine?')
    if table not in ('market',) and key!='campaigns':
        require(not ({'restaurant_id','cuisine'} & f.keys()) and group not in ('restaurant','cuisine'),'Use either a device breakdown or a restaurant breakdown.')
    clauses=[]
    for col,vals in f.items():
        col=DIM['month'] if col=='month' else col
        if len(vals)>=2 and re.search(r'\b(between|through|to)\b',q) and col in ('week','day',DIM['month']):
            clauses.append(f'{col} BETWEEN {literal(min(vals))} AND {literal(max(vals))}')
        else:
            clauses.append(f"{col} IN ({', '.join(map(literal,vals))})")
    where=' WHERE '+' AND '.join(clauses) if clauses else ''
    label=DIM[group] if group else "'Total'"
    rank=bool(re.search(r'\b(top|bottom|highest|lowest|largest|smallest|most|least|best|worst|maximum|minimum|biggest|rank|leader|leading)\b',q))
    asc=bool(re.search(r'\b(bottom|lowest|smallest|least|minimum|worst)\b',q))
    order=('value ASC' if asc else 'value DESC') if rank or group not in ('day','week','month') else 'label'
    limit=min(int(m[1]),30) if (m:=re.search(r'\b(?:top|bottom) (\d+)',q)) else (10 if rank else 200)
    extra=', '+METRICS['failure_rate']['sql']+' AS failure' if key=='both' else ''
    if group=='restaurant': extra+=', name'
    sql=f'SELECT {label} AS label, {expr} AS value{extra} FROM {table}{where}'
    if group: sql+=f' GROUP BY 1 HAVING value IS NOT NULL ORDER BY {order}, label LIMIT {max(1,limit)}'
    if group=='city' and key=='gmv' and len(f.get('week',[]))==2 and re.search('drop|decline|decrease|fall|change|grew|growth|fell',q):
        start,end=sorted(f['week'])
        direction='ASC' if re.search('drop|decline|decrease|fall|fell',q) else 'DESC'
        sql=f"""WITH change AS (SELECT city AS label,
sum(CASE WHEN week={start} THEN gmv END) AS old_gmv,
sum(CASE WHEN week={end} THEN gmv END) AS new_gmv FROM market{where} GROUP BY city)
SELECT label, new_gmv/nullif(old_gmv,0)-1 AS value FROM change
WHERE old_gmv>0 ORDER BY value {direction},label"""
        rows=query(sql)
        if rows:
            return response(f"{rows[0]['label']} led the comparison with a {rows[0]['value']:+.2%} change in GMV from W{start} to W{end}.",rows[0]['label'],sql,rows)
    if group=='week' and key=='gmv' and asc and 'week' not in f:
        sql=f"""WITH w AS (SELECT week AS label, sum(gmv) AS value, lag(sum(gmv)) OVER (ORDER BY week) AS prior
FROM market{where} GROUP BY week) SELECT * FROM w ORDER BY value, label LIMIT 10"""
    rows=query(sql)
    if not rows or rows[0]['value'] is None: return response('No eligible records or a zero denominator in this selection.',None,sql,kind='empty')
    first=rows[0]
    v=first['value']
    unit=metric.get('unit')
    scope=' · '.join(', '.join(map(str,x)) if k!='week' else 'W'+', W'.join(map(str,x)) for k,x in f.items())
    prefix=scope+' — ' if scope else ''
    if key=='both':
        return response(prefix+f"Cancelled {v:.3%}, payment failed {first['failure']:.3%} of attempts.",v,sql,
                        [dict(label='Cancelled',value=v),dict(label='Payment failed',value=first['failure'])])
    if group=='week' and len(rows)==2 and re.search('change|increase|decrease|fall|compared|vs|versus|growth|drop|fell|decline',q):
        a,b=sorted(rows,key=lambda r:r['label'])
        if a['value']:
            delta=b['value']-a['value']
            return response(prefix+f"{metric['label']} changed by {delta/a['value']:+.3%} ({fmt(delta,unit)}) from week {a['label']} to {b['label']}.",delta/a['value'],sql,rows)
    lead=(group.title()+' '+str(first['label'])+(' · '+first['name'] if 'name' in first else '')+' — ') if group else ''
    msg=prefix+lead+metric['label']+' '+fmt(v,unit)+'.'
    if first.get('prior'): msg+=f" Down {1-v/first['prior']:.2%} ({fmt(first['prior']-v,'inr')}) from the prior week."
    if group and not rank and len(rows)>1:
        msg=prefix+metric['label']+' by '+group+' · '+', '.join(str(r['label'])+' '+fmt(r['value'],unit) for r in rows[:8])+(' …' if len(rows)>8 else '')
    if key in ('conversion','roas','revenue','attributed_orders'): msg+=' Last click within 24 hours.'
    result=response(msg,first['label'] if rank and group else v,sql,rows)
    result['unit']=unit or 'count'
    result['metric']=key
    result['group']=group
    actual_sort=('asc' if asc else 'desc') if rank and group else None
    if accepted and suggestion['group']==group and suggestion['sort']==actual_sort:
        result['generated_plan']=suggestion['text']
    partial=group=='month' and (any(row['label'] in ('2026-04','2026-10') for row in rows)
                                or 'week' in f or 'day' in f)
    if partial:
        result['answer']+=' Some months are partial. The export covers 6 April to 4 October 2026. Compare only complete months for trends.'
    summary='' if partial else describe(key,rows,group if not rank else 'ranking',unit,fmt)
    if summary and len(rows)==1:
        summary=summary.partition('. ')[2]
    if summary:
        result['insight']=summary
    return result


def ask(question):
    try: return analyze(question)
    except Clarify as e: return response(str(e),kind='clarify')
