"""Native Streamlit pages. All data comes from the same aggregate layer as /api/ask."""
from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st

from app.analyst import ask, fmt
from app.store import ROOT, CITIES, STORES, STUDY, ANSWERS
from app.stats import get_stats, plan

RED='#dc4035'
TEAL='#0a8069'
BLUE='#4a60ad'
NAMES={'gmv':'Delivered GMV','orders':'Delivered orders','clicks':'Ad clicks','spend':'Ad spend',
       'ctr':'Click-through rate','roas':'Attributed ROAS','conversion':'Click conversion',
       'attributed_orders':'Attributed orders','revenue':'Attributed GMV','aov':'Average order value',
       'cpc':'Cost per click','failure_rate':'Payment failure rate','impressions':'Impressions'}
PERIODS={'Full period':(1,26),'Pre-launch':(1,8),'Early rollout':(9,16),'Both cohorts':(17,26),
         'Weeks 20–21':(20,21),'Week 21':(21,21),'Last four weeks':(23,26),'Custom weeks':None}
STORES_BY_ID={s['restaurant_id']:s for s in STORES}
FIRST=date(2026,4,6)
REPO='https://github.com/sohamad24-ctrl/tomato-boost'


def brand():
    icon=(ROOT/'public/mark.svg').read_text(encoding='utf8')
    wordmark=icon.replace('0 0 44 44','0 0 235 44').replace('</svg>',
        '<text x="52" y="33" font-family="Arial,sans-serif" font-style="italic" font-size="32" '
        'font-weight="900" letter-spacing="-1.8" fill="#192638">tomato</text>'
        '<text x="179" y="33" font-family="Arial,sans-serif" font-size="23" font-weight="700" '
        'fill="#D8392F">Ads</text></svg>')
    st.logo(wordmark,icon_image=icon,size='large')


def sidebar():
    with st.sidebar:
        st.download_button('Executive report',(ROOT/'output/pdf/boost.pdf').read_bytes(),
                           file_name='Tomato-Boost.pdf',mime='application/pdf',
                           icon=':material/picture_as_pdf:',width='stretch',on_click='ignore')
        st.link_button('Source code',REPO,icon=':material/code:',width='stretch')
        st.caption('Tomato Ads v1  ·  IST  \n6 Apr – 4 Oct 2026')
        st.caption('Built with Streamlit')


def header(title,subtitle):
    st.html(f'<h1>{escape(title)}</h1><div class="intro">{escape(subtitle)}</div>')


def panel(key):
    return st.container(border=True,key='panel_'+key)


def note(title,body):
    st.html(f'<div class="brief"><b>{escape(title)}</b><br>{escape(body)}</div>')


def bar(label,display,portion,color=TEAL):
    pct=max(0,min(100,portion*100))
    st.html(f'<div class="barrow"><span>{escape(label)}</span><b>{escape(display)}</b></div>'
            f'<div class="rail"><i style="width:{pct:.3f}%;background:{color}"></i></div>')


def units(metric):
    if metric in ('gmv','spend','revenue','aov','cpc'): return 'inr'
    if metric in ('ctr','conversion','failure_rate'): return 'pct'
    if metric=='roas': return 'multiple'
    return 'count'


def label(value,metric,short=True):
    if value is None: return '—'
    unit=units(metric)
    if unit in ('pct','multiple'): return f'{value:.2%}' if unit=='pct' else f'{value:.2f}×'
    if unit=='inr':
        if short and abs(value)>=100000:
            return f'₹{value/1e7:.2f} Cr' if abs(value)>=1e7 else f'₹{value/1e5:.2f} L'
        return fmt(value,'inr').removesuffix('.00')
    return f'{value:,.0f}'


def date_range(start,end):
    return (FIRST+timedelta(weeks=start-1)).strftime('%d %b')+' – '+(FIRST+timedelta(weeks=end-1,days=6)).strftime('%d %b 2026')


def trend(rows,field,series=None):
    if not any(r.get(field) is not None for r in rows):
        st.info('No eligible activity for this metric during these weeks.')
        return
    unit=units(field)
    yformat='.2%' if unit=='pct' else ('.2f' if unit=='multiple' else '~s')
    vfmt='.3%' if unit=='pct' else (',.2f' if unit in ('multiple','inr') else ',.0f')
    dates=[dict(Week=r['week'],Period=date_range(r['week'],r['week']),Value=r[field],
                Cohort=r.get('series','')) for r in rows]
    y_title=NAMES[field]+(' (₹)' if unit=='inr' else ' (×)' if unit=='multiple' else '')
    tips=[dict(field='Period',type='nominal',title='Period'),dict(field='Value',type='quantitative',title=y_title,format=vfmt)]
    enc={'x':{'field':'Week','type':'ordinal','axis':{'labelAngle':0,'labelOverlap':True,'title':'Study week','tickSize':0,'labelPadding':9}},
         'y':{'field':'Value','type':'quantitative','scale':{'zero':False,'nice':True},
              'axis':{'format':yformat,'title':None,'tickCount':5,'gridDash':[3,4]}},'tooltip':tips}
    if series:
        enc['color']={'field':'Cohort','type':'nominal','scale':{'range':[TEAL,BLUE]},
                      'legend':{'orient':'bottom','title':None,'symbolSize':80}}
        tips.insert(0,dict(field='Cohort',type='nominal'))
    layers=[]
    if not series and len(dates)>1:
        low=min(x['Value'] for x in dates if x['Value'] is not None)
        if low!=0:
            layers.append({'mark':{'type':'area','color':RED,'opacity':.07},
                           'encoding':{'y2':{'datum':low}}})
    layers.append({'mark':{'type':'line','color':RED,'strokeWidth':2.8,
                           'point':{'filled':True,'size':42,'stroke':'white','strokeWidth':1}}})
    st.vega_lite_chart(pd.DataFrame(dates),{'encoding':enc,'layer':layers,
        'config':{'view':{'stroke':None},'axis':{'labelColor':'#536579','domain':False,
        'gridColor':'#e3e9f0','titleColor':'#64748B','titlePadding':9}}},
        height=235,width='stretch',theme=None,alt=y_title+' by study week')


def show_metrics(stats,keys):
    for k,col in zip(keys,st.columns(4,gap='small')):
        vs=[w[k] for w in stats['weeks'] if w[k] is not None]
        v=stats['total'][k]
        with col:
            st.metric(NAMES[k],label(v,k),border=True,help=label(v,k,False),
                      chart_data=vs if len(vs)>1 else None,chart_type='area')


def table(rows,group,keys):
    frame=pd.DataFrame([{group:r[group],**{k:r[k] for k in keys}} for r in rows])
    config={group:st.column_config.Column(group.replace('_',' ').title(),pinned=True)}
    for k in keys:
        unit=units(k)
        if unit=='pct':frame[k]=pd.to_numeric(frame[k],errors='coerce')*100
        f={'pct':'%.2f%%','inr':'₹%.2f','multiple':'%.2f×','count':'localized'}[unit]
        config[k]=st.column_config.NumberColumn('CTR' if k=='ctr' else NAMES[k],format=f)
    st.dataframe(frame,hide_index=True,column_config=config,width='stretch',height=min(418,39+35*len(rows)))


def compare():
    r=STUDY['rollout']
    with panel('lift'):
        st.subheader('Did Boost create sales?')
        st.caption('Four early cities · 1 Jun – 26 Jul')
        bar('Attributed ROAS',label(r['naive'],'roas'),1,'#55677e')
        bar('Incremental ROAS',label(r['iroas'][0],'roas'),r['iroas'][0]/r['naive'])
        note('95% interval   −0.33× to 1.30×','The interval includes zero. Run a holdout before increasing bids.')
        st.markdown('[Explore the evidence →](/study)')


def store_card(rid,stats):
    s=STORES_BY_ID[rid]
    c=stats['campaign']
    with panel('campaign'):
        st.subheader(s['name'])
        st.caption(f"{s['city']} · {s['cuisine']} · ★ {s['rating']}")
        if not c:
            st.info('This restaurant had no Boost campaign. Its organic sales are shown in the statement.')
            return
        st.write(f"**{c['campaign_id']}** · {c['objective']}")
        st.caption(f"{c['start_date']} to {c['end_date']}")
        st.write('Daily budget  **'+label(c['daily_budget_inr'],'spend')+'**')
        st.write('Bid per click  **'+label(c['cpc_bid_inr'],'cpc')+'**')
        st.write('Actual CPC  **'+label(stats['total']['cpc'],'cpc')+'**')
        st.caption('Click credit cannot establish incremental profit.' if stats['total']['clicks'] else 'No clicks in this selection.')


def performance(single=False):
    left,center,right=st.columns([1.55,1.25 if single else .8,.9],vertical_alignment='center')
    city=store=''
    with center:
        if single:
            ids=list(STORES_BY_ID)
            store=st.selectbox('Restaurant',ids,index=ids.index('RCHE093'),
                format_func=lambda i:STORES_BY_ID[i]['name']+' · '+i,label_visibility='collapsed')
        else:
            city=st.selectbox('Market',['',*CITIES],format_func=lambda x:x or 'All cities',label_visibility='collapsed')
    with right:
        span=st.selectbox('Date range',list(PERIODS),label_visibility='collapsed')
    first,last=PERIODS[span] or st.slider('Study weeks',1,26,(9,16))
    with left:
        header('Restaurant view' if single else 'Ads overview',date_range(first,last)+' · '+(store or city or 'All 9 cities'))
    stats=get_stats(city,store,first,last)
    show_metrics(stats,['gmv','spend','revenue' if single else 'ctr','roas'])
    if last<=8 and stats['total']['spend']:
        st.caption('A few clicks were recorded before official launch. The small spend makes pre-launch ROAS unreliable.')
    a,b=st.columns([1.85,1],gap='medium')
    with a, panel('performance'):
        heading,control=st.columns([1.3,1],vertical_alignment='center')
        heading.subheader('Weekly performance')
        field=control.selectbox('Trend metric',list(NAMES),format_func=NAMES.get,label_visibility='collapsed')
        trend(stats['weeks'],field)
        st.caption(NAMES[field]+' · '+label(stats['total'][field],field,False)+' for this period')
        if field=='roas' and first<=8:
            st.caption('Small pre-launch spend can distort week 8 ROAS.')
    with b:
        if single: store_card(store,stats)
        else: compare()
    if single:
        with panel('statement'):
            st.subheader('Weekly statement')
            st.caption('Credit follows the click date. GMV follows the order date. Only delivered food value counts.')
            table(stats['weeks'],'week',['orders','gmv','spend','clicks','ctr','attributed_orders','roas'])
        return
    if first<=21<=last and city in ('','Kolkata'):
        st.html('<div class="callout"><b>Kolkata lost 20.9% of GMV in week 21.</b> &nbsp; Payment failures clustered on Android 7.4.0 with UPI. &nbsp; <a href="/incident">Review incident →</a></div>')
    with panel('markets'):
        st.subheader('Cuisine performance' if city else 'Market performance')
        rows=sorted(stats['breakdown'],key=lambda x:-x['gmv'])
        table(rows,'cuisine' if city else 'city',['gmv','orders','spend','ctr','conversion','roas'])
        st.caption('Sort by a column to rank results. Paid credit uses the last qualifying click in 24 hours.')


def overview():
    performance()


def restaurant():
    performance(True)


def study():
    header('Did Boost create demand?','Difference-in-differences · 4 early and 5 later markets')
    r=STUDY['rollout']
    a,b=st.columns([1.7,1])
    with a,panel('cohorts'):
        st.subheader('Weekly average per city')
        field=st.pills('Outcome',['orders','gmv'],format_func=NAMES.get,default='orders',required=True,label_visibility='collapsed')
        rows=[dict(week=i+1,series=name,**{field:y}) for key,name in [('early','Early launch'),('late','Later launch')] for i,y in enumerate(r[field][key])]
        trend(rows,field,True)
        st.caption('Boost launched in early markets in week 9. The comparison ends before week 17.')
    with b:
        compare()
    col1,col2=st.columns(2)
    with col1,panel('confidence'):
        st.subheader('Eight weeks of early availability')
        st.caption('1 June – 26 July · 32 treated city-weeks')
        st.table(pd.DataFrame({'Measure':['Extra orders','Extra GMV','Ad spend'],'Estimate':['1,891','₹9.22 L','₹19.06 L'],
                              '95% interval':['−290 to 4,072','−₹6.34 L to ₹24.78 L','Observed']}),hide_index=True)
        st.write('A city total captures net demand after transfers between restaurants. It cannot identify lift for an individual store.')
    with col2,panel('sensitivity'):
        st.subheader('How sensitive is attribution?')
        st.caption('Same customer and restaurant · all six months')
        for h,n,v in r['windows']:
            bar(f'{h} hours · {n:,} orders',label(v,'roas'),v/4,RED if h==24 else '#71839b')
    with panel('method'):
        st.subheader('How the estimate works')
        st.write('Bengaluru, Chennai, Hyderabad and Pune launched on 1 June. The other five markets launched on 27 July. Average weekly deliveries rose by 108.9 per early city and 49.8 per comparison city. The difference is 59.1 deliveries per city-week.')
        st.write('**Pre-trends.** The pre-launch slope gap was 1.48 orders per week (95% interval −12.78 to 15.73). A false launch at week 5 gives +13.1 (−76.4 to 102.7). These checks cannot prove parallel trends.')
        st.write('**Uncertainty.** Welch intervals use nine city changes. Omitting one city at a time gives +44.1 to +78.4 orders. Removing the weeks before each launch gives +54.1. Local shocks and spillovers remain possible.')
        st.markdown(f'[Read the calculations]({REPO}/blob/main/docs/methods.md)')


def incident():
    header('Kolkata checkout incident','24–30 August 2026 · week 21 vs week 20')
    a=STUDY['incident']
    with panel('event'):
        st.subheader('₹3,96,176 less GMV in a week')
        st.caption('Kolkata fell 20.91% while nationwide GMV rose 0.67%. Week 22 shows the recovery.')
        st.table(pd.DataFrame([{'Week':f'W{i+20}','Sessions':f'{s:,}','Conversion':f'{c:.2%}','AOV':label(v,'aov'),
                          'Delivered':f'{n:,}','GMV':label(g,'gmv',False),'Failure rate':f'{f/t:.2%}'}
                         for i,(s,c,v,n,g,t,f) in enumerate(a['rows'])]),hide_index=True)
    left,right=st.columns(2)
    with left,panel('bridge'):
        st.subheader('What moved GMV?')
        for name,v in zip(['Sessions','Deliveries per session','Order value'],a['bridge']):
            bar(name,label(round(v),'gmv',False),-v/396176,RED if name.startswith('Deliveries') else '#8294a9')
        note('84.4% came from lower conversion','The decomposition averages all six orders of replacing sessions, conversion and basket value.')
    with right,panel('failures'):
        st.subheader('Android UPI failures')
        for w,v,n,f,*_ in a['groups']:
            bar(f'W{w} · v{v} · {f}/{n}',f'{f/n:.2%}',f/n,RED if v=='7.4.0' else TEAL)
    with panel('impact'):
        st.subheader('Isolate the payment path')
        st.write('Android 7.4.0 recorded 606 UPI failures in 940 attempts on 24–29 August. The next build recorded 5 in 260 attempts on 30 August. Rain rose to 34.4 mm per day, but sessions declined only 1.4%.')
        note(f"Estimated loss of {a['saved']:.0f} deliveries and {label(round(a['loss']),'gmv',False)}",
             'Apply the prior Android UPI failure rate and normal post-payment completion rate to the affected baskets. The scenario explains 85.8% of the loss. Retries could overstate it.')
        st.write('Check gateway logs by build and payment method. Gate rollout on UPI success. The data isolates a payment path, while the specific software cause remains unverified.')


def monitoring():
    header('Planning & alerts','Compare budget scenarios and review backtested forecasts.')
    left,right=st.columns([1.5,1])
    with left,panel('allocation'):
        st.subheader('Budget allocation scenario')
        st.caption('Nine markets · weeks 17–26 · constant total spend')
        cap=st.slider('Maximum change per city',0,15,5,format='%d%%')
        p=plan(cap)
        note('Shift '+label(p['shift'],'spend',False),
             'Modelled increase in attributed GMV of '+label(round(p['difference']),'gmv',False)+'.')
        rows=[{'Market':r['city'],'ROAS':label(r['roas'],'roas'),'Shift':('+' if r['delta']>0 else '')+label(round(r['delta']),'spend',False),
               'New budget':label(round(r['spend']+r['delta']),'spend',False)} for r in p['rows']]
        st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
        st.caption('The optimiser moves spend from low to high observed returns while holding the budget fixed. Constant marginal returns are an assumption. Test a small shift before scaling.')
    with right:
        f=STUDY['forecast']
        with panel('future'):
            st.subheader('National GMV forecast')
            st.caption('5–11 October · week 27')
            st.markdown('## '+label(f['point'],'gmv'))
            st.write('Range '+label(f['low'],'gmv')+' – '+label(f['high'],'gmv'))
            st.caption('Trailing four-week mean. The band targets 90% on weeks 5–18. It covered 6 of 8 backtest weeks, with '+label(f['mae'],'gmv')+' mean absolute error.')
        with panel('alerts'):
            st.subheader('Anomaly alerts')
            st.caption('More than three standard deviations from the prior six weeks')
            for a in STUDY['alerts']:
                k='gmv' if a['metric']=='GMV' else 'failure_rate'
                st.markdown(f"**{a['city']} · W{a['week']}** &nbsp; {label(a['actual'],k)}")
                st.caption(a['metric']+' · baseline '+label(a['baseline'],k))


def answer_chart(result):
    values=result['chart']
    if not values: return
    data=pd.DataFrame(values)
    unit=result.get('unit')
    if not unit:
        unit='pct' if '%' in result['answer'] and 'incremental' not in result['answer'].lower() else 'count'
    data=data.head(30).copy()
    if result.get('group')=='week':
        data['label']='W'+data.label.astype(str)
    data['label']=data.label.astype(str)
    if unit=='pct':
        data['value']=data.value*100
    title={'inr':'Value (₹)','pct':'Rate (%)','multiple':'Return (×)'}.get(unit,'Value')
    st.vega_lite_chart(data,{'mark':{'type':'bar','cornerRadiusEnd':4,'color':TEAL,'height':18},
        'encoding':{'y':{'field':'label','type':'nominal','sort':None,'title':None},
                    'x':{'field':'value','type':'quantitative','title':title,'axis':{'format':'~s','tickCount':5}},
                    'tooltip':[{'field':'label','type':'nominal','title':'Group'},
                               {'field':'value','type':'quantitative','format':',.3f','title':title}]}},
         width='stretch',height=85+len(data)*26,theme=None)
    if len(values)>30: st.caption('First 30 groups shown. Download all returned values below.')
    if len(values)>1:
        st.download_button('Download results',pd.DataFrame(values).to_csv(index=False),
                           file_name='analyst-results.csv',mime='text/csv',icon=':material/download:')


def analyst():
    header('Ask the analyst','Ask in English about sales, advertising or checkout performance.')
    examples=['Which city has the highest CTR?','GMV in Bangalore by month',
              'Show food sales broken down by market','Ad costs by market',
              'Payment failure rate in Calcutta in week 21 by platform','What is incremental ROAS?']
    with panel('question'):
        st.html('<span class="verified">Local generative model &nbsp;·&nbsp; Read-only SQL</span>')
        with st.form('ask'):
            box,button=st.columns([5,1],vertical_alignment='bottom')
            prompt=box.text_input('Your question',placeholder='Which city had the highest ROAS?',max_chars=400)
            send=button.form_submit_button('Ask',type='primary',width='stretch')
        st.caption('Try a question')
        with st.container(horizontal=True):
            for i,example in enumerate(examples):
                if st.button(example,key=f'eg{i}'):
                    st.session_state.last_prompt=example
        if send:
            st.session_state.last_prompt=prompt
    if 'last_prompt' in st.session_state:
        question=st.session_state.last_prompt
        with panel('result'):
            st.caption(question)
            result=ask(question)
            if result['kind']!='result':
                st.warning(result['answer'])
            else:
                st.write('**'+result['answer']+'**')
                if result.get('insight'):
                    note('Generated interpretation',result['insight'])
                answer_chart(result)
                with st.expander('Query plan and executed SQL'):
                    if result.get('generated_plan'):
                        st.caption('Model-generated plan validated against the YAML catalog')
                        st.code(result['generated_plan'],language=None)
                    else:
                        st.caption('The semantic parser handled this query using a reviewed calculation.')
                    st.code(result['sql'],language='sql',wrap_lines=True)
    with st.expander('How the model and metrics work'):
        st.write('A compact GRU generates a query plan token by token. A separate parser validates the requested metric and filters. When needed, it handles specialised calculations directly. The database is read-only.')
        st.write('For supported queries the model also generates an interpretation. Amounts and group labels are populated from SQL. The language model was trained on synthetic examples and supports a fixed domain. Check the SQL if phrasing is unusual.')
        st.write('GMV counts delivered item value. CTR uses served impressions. Paid credit goes to the last click by the same customer at the same restaurant within 24 hours. Week 1 starts 6 April. The analyst uses the full export independently of dashboard filters.')
        st.markdown(f'[Metric catalog]({REPO}/blob/main/app/metrics.yml) · [Reproduce the model]({REPO}/blob/main/scripts/train.py)')


def answers():
    header('Business questions','15 answers with reproducible DuckDB queries · full export')
    st.download_button('Download CSV',(ROOT/'analysis/answers.csv').read_bytes(),
                       file_name='tomato-answers.csv',mime='text/csv',
                       icon=':material/download:',on_click='ignore')
    for a in ANSWERS:
        with st.expander(f"{a['id']:02}    {a['question']}"):
            for k,v in a['result'].items():
                if k in ['ctr','conversion','relative','change','cancellation_rate','payment_failure_rate','share']:
                    v=f'{v:.4%}'
                elif isinstance(v,(int,float)):
                    if k in ['week','top_count','advertisers','ever_after','within_24h']: v=fmt(v)
                    elif k=='roas': v=fmt(v,'multiple')
                    else: v=fmt(v,'inr')
                st.write(f"**{k.replace('_',' ').capitalize()}** &nbsp; {v}")
            st.code(a['sql'],language='sql',wrap_lines=True)
