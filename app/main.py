from functools import lru_cache
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.store import ROOT, CITIES, CUISINES, STORES, STUDY, ANSWERS, ANALYSIS, query
from app.analyst import ask, METRICS, CITIES_BY_NAME

app=FastAPI(title="Tomato Boost",version="1.0")
app.mount('/static', StaticFiles(directory=ROOT/'public'),name='static')


@app.get('/')
def home():
    return FileResponse(ROOT/'public/index.html')


@app.get('/report.pdf')
def report():
    return FileResponse(ROOT/'output/pdf/boost.pdf',media_type='application/pdf')


@app.get('/answers.csv')
def download():
    return FileResponse(ANALYSIS/'answers.csv',filename='tomato-answers.csv')


@app.get('/health')
def health():
    return {'ok':query('select 1 as ok')[0]['ok']==1}


class Question(BaseModel):
    question: str=Field(max_length=400)


@app.post('/api/ask')
def test_hook(body:Question):
    result=ask(body.question)
    return {k:result[k] for k in ('answer','value','sql')}


@app.post('/api/explore')
def explore(body:Question):
    return ask(body.question)


@app.get('/api/catalog')
def catalog():
    return dict(cities=CITIES,cuisines=CUISINES,stores=STORES,study=STUDY,answers=ANSWERS)


FIELDS=['gmv','orders','spend','clicks','ctr','aov','conversion','roas','impressions','revenue',
        'attributed_orders','failure_rate','advertisers','cpc','attempts','cancelled']
TOTAL=', '.join(f"{METRICS[k]['sql']} as {k}" for k in FIELDS)


@app.get('/api/dashboard')
def dashboard(city:str='',store:str='',first:int=Query(1,ge=1,le=26),last:int=Query(26,ge=1,le=26)):
    city=CITIES_BY_NAME.get(city.lower(),city)
    if first>last or (city and city not in CITIES) or (store and not any(
         s['restaurant_id']==store and (not city or s['city']==city) for s in STORES)):
        raise HTTPException(400,'Invalid selection')
    return get_stats(city,store,first,last)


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


@app.get('/api/plan')
def plan(cap:int=Query(5,ge=0,le=15)):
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
