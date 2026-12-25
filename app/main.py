"""FastAPI owns the fixed REST and download paths. Streamlit serves the remaining URLs."""
import os
from pathlib import Path
import sys

# The Streamlit CLI imports this module as "main" with app/ on sys.path.
# The package imports below need the repository root on Community Cloud.
if not __package__:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

os.environ.setdefault('STREAMLIT_BROWSER_GATHER_USAGE_STATS','false')
os.environ['OPENBLAS_NUM_THREADS']='1'

import streamlit as st
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from app.store import ROOT, CITIES, CUISINES, STORES, STUDY, ANSWERS, ANALYSIS, query
from app.analyst import ask, CITIES_BY_NAME
from app.stats import get_stats, plan

dashboard_app = st.App(ROOT/'streamlit_app.py')
app=FastAPI(title="Tomato Boost",version="2.0",lifespan=dashboard_app.lifespan())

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
    answer=result['answer']
    if result.get('insight'):
        answer+=' '+result['insight']
    return dict(answer=answer,value=result['value'],sql=result['sql'])


@app.post('/api/explore')
def explore(body:Question):
    return ask(body.question)


@app.get('/api/catalog')
def catalog():
    return dict(cities=CITIES,cuisines=CUISINES,stores=STORES,study=STUDY,answers=ANSWERS)


@app.get('/api/dashboard')
def dashboard(city:str='',store:str='',first:int=Query(1,ge=1,le=26),last:int=Query(26,ge=1,le=26)):
    city=CITIES_BY_NAME.get(city.lower(),city)
    if first>last or (city and city not in CITIES) or (store and not any(
         s['restaurant_id']==store and (not city or s['city']==city) for s in STORES)):
        raise HTTPException(400,'Invalid selection')
    return get_stats(city,store,first,last)


@app.get('/api/plan')
def budget_plan(cap:int=Query(5,ge=0,le=15)):
    return plan(cap)


@app.get('/data/{path:path}',include_in_schema=False)
def no_raw_files(path:str):
    return PlainTextResponse('Not found',status_code=404)


app.mount('/',dashboard_app)
