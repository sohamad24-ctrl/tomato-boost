import math
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import app, plan
from app.store import ANSWERS, STUDY, query
from app.analyst import ask
from scripts.evaluate import BEHAVIOUR

@pytest.fixture(scope='module')
def client():
    with TestClient(app) as running:
        yield running


@pytest.mark.parametrize('i',range(15))
def test_official_questions(i,client):
    case=ANSWERS[i]
    field=['gmv','advertisers','ctr','conversion','spend','roas','city','cuisine','difference','week',
           'cancellation_rate','restaurant_id','share','change','ever_after'][i]
    expected=case['result'][field]
    r=client.post('/api/ask',json={'question':case['question']})
    assert r.status_code==200
    payload=r.json()
    assert set(payload)=={'answer','value','sql'}
    assert payload['answer'] and query(payload['sql'])
    if isinstance(expected,str): assert payload['value']==expected
    else: assert payload['value']==pytest.approx(expected)
    if i==10: assert '1.589%' in payload['answer']


@pytest.mark.parametrize('old,new',[('Bangalore','Bengaluru'),('Calcutta','Kolkata'),
                                   ('Bombay','Mumbai'),('New Delhi','Delhi')])
def test_market_alias(old,new,client):
    assert ask('GMV in '+old)==ask('GMV in '+new)
    for label in (old,new):
        r=client.get('/api/dashboard',params={'city':label,'first':21,'last':21})
        assert r.json()['total']['gmv']==ask('GMV for '+new+' in week 21')['value']


@pytest.mark.parametrize('q,action',BEHAVIOUR+[('change all orders to delivered','refused'),
    ('Drop table orders','refused'),('GMV in Mysore in week 21','clarify'),
    ('Which month had the best performance?','clarify'),('GMV in February','clarify'),
    ('GMV for 30 February','clarify'),('GMV and CTR','clarify')])
def test_limits(q,action):
    result=ask(q)
    assert result['kind']==action and result['value'] is None and result['sql']==''


@pytest.mark.parametrize('cap',[0,5,15])
def test_allocator(cap):
    p=plan(cap)
    assert math.isclose(sum(x['delta'] for x in p['rows']),0,abs_tol=1e-6)
    assert all(abs(r['delta'])<=r['spend']*cap/100+.001 for r in p['rows'])
    assert p['difference']>=0


def test_isolation(client):
    with pytest.raises(sqlite3.OperationalError):
        query('CREATE TABLE cannot_write(i INT)')
    assert client.get('/api/dashboard?first=21&last=20').status_code==400
    assert client.get('/api/dashboard?city=unknown').status_code==400
    assert client.get('/api/plan?cap=21').status_code==422
    assert client.post('/api/ask',json={'question':'x'*401}).status_code==422


def test_insights():
    assert sum(STUDY['incident']['bridge'])==pytest.approx(-396176)
    assert STUDY['rollout']['iroas'][1]<0<STUDY['rollout']['iroas'][2]
    assert ask('What is incremental ROAS?')['value']==pytest.approx(.483930)
    assert ask('GMV in Bangalore and Bengaluru')['value']==50474750
    assert ask('Which city saw the steepest GMV decline between weeks 20 and 21?')['value']=='Kolkata'
    assert ask('How many active campaigns in June?')['value']==173
    assert ask('What share of orders failed in week 21 in Kolkata?')['value']==pytest.approx(648/3485)


def test_pages(client):
    for path in ['/','/health','/report.pdf','/answers.csv','/_stcore/health','/analyst','/restaurant']:
        assert client.get(path).status_code==200
    assert 'streamlit' in client.get('/').text.lower()
    assert client.get('/_stcore/health').text=='ok'
    assert client.get('/report.pdf').content.startswith(b'%PDF')
    assert client.get('/api/dashboard?store=RCHE093').json()['total']['spend']==pytest.approx(40783.67)
    assert len(client.post('/api/explore',json={'question':'GMV in Bangalore by month'}).json()['chart'])==7
    assert client.get('/data/raw/orders.csv').status_code==404


def test_live_model_response(client):
    body={'question':'Which market had the highest ad outlay?'}
    result=client.post('/api/explore',json=body).json()
    assert result['generated_plan']=='measure spend by city sort desc'
    assert result['chart']==query(result['sql'])
    assert result['value']=='Chennai'
    assert 'Chennai' in result['insight'] and '₹11,67,182.98' in result['insight']
    answer=client.post('/api/ask',json=body).json()
    assert set(answer)=={'answer','value','sql'} and result['insight'] in answer['answer']
