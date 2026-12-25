"""Shared aggregate calculations for Streamlit and the API."""
from functools import lru_cache
from app.analyst import METRICS
from app.store import query

FIELDS=['gmv','orders','spend','clicks','ctr','aov','conversion','roas','impressions','revenue',
        'attributed_orders','failure_rate','advertisers','cpc','attempts','cancelled']
TOTAL=', '.join(f"{METRICS[k]['sql']} as {k}" for k in FIELDS)


@lru_cache(maxsize=96)
def get_stats(city,store,first,last):
    where=' WHERE week BETWEEN ? AND ?'
    params=[first,last]
    for field,value in [('city',city),('restaurant_id',store)]:
        if value:
            where+=' AND '+field+'=?'
            params.append(value)
    def stats(group=''):
        cols=(group+', ') if group else ''
        suffix=' GROUP BY 1 ORDER BY 1' if group else ''
        return query(f'SELECT {cols}{TOTAL} FROM market'+where+suffix,params)
    campaigns=query('SELECT * FROM campaigns WHERE restaurant_id=?',[store]) if store else []
    return dict(total=stats()[0],weeks=stats('week'),breakdown=stats('cuisine' if city or store else 'city'),
                campaign=campaigns[0] if campaigns else None)


def plan(cap:int=5):
    # Common exposure window after both waves. Equal rupees removed and added.
    # Maximise linear historical attribution subject to per-city box constraints.
    rows=query("""SELECT city, sum(spend) AS spend, sum(revenue)/sum(spend) AS roas
        FROM market WHERE week BETWEEN 17 AND 26 GROUP BY city ORDER BY roas,city""")
    for row in rows: row['delta']=0
    lo,hi=0,len(rows)-1
    while lo<hi:
        a,b=rows[lo],rows[hi]
        if a['roas']>=b['roas']: break
        moved=min(a['spend']*cap/100+a['delta'],b['spend']*cap/100-b['delta'])
        a['delta']-=moved
        b['delta']+=moved
        if abs(a['spend']*cap/100+a['delta'])<.00001: lo+=1
        if abs(b['spend']*cap/100-b['delta'])<.00001: hi-=1
    return dict(rows=rows[::-1],shift=sum(max(0,x['delta']) for x in rows),
                difference=sum(x['delta']*x['roas'] for x in rows))
