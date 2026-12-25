"""Exercise the deployed weights, guardrails, and binding of facts after generation."""
import pytest

from app import analyst, generator


@pytest.mark.parametrize('question,plan',[
    ('Ad costs by market','measure spend by city'),
    ('Show food sales broken down by market','measure gmv by city')
])
def test_model_plans(question,plan):
    result=analyst.ask(question)
    assert result['generated_plan']==plan
    assert len(result['chart'])==9
    assert result['group']=='city'


@pytest.mark.parametrize('group,rows,expected',[
    (None,[('Total',1234)],['1,234']),
    ('week',[(10,12),(9,6)],['rose','week 9','week 10','12','6']),
    ('week',[(10,9),(9,15)],['fell','week 9','week 10','15','9']),
    ('city',[('Pune',11),('Mumbai',32)],['Pune','Mumbai','11','32'])
])
def test_interpretation(group,rows,expected):
    data=[dict(label=k,value=v) for k,v in rows]
    text=generator.describe('orders',data,group,'count',analyst.fmt)
    assert all(part in text for part in expected)
    assert '<' not in text


@pytest.mark.parametrize('tokens,score',[
    ('measure invalid',1),('measure gmv by customer',1),
    ('measure gmv',.4),('measure orders by city sort desc extra',1)
])
def test_reject_bad_plans(monkeypatch,tokens,score):
    monkeypatch.setattr(generator,'generate',lambda *args:(tokens.split(),score))
    assert generator.propose('test',analyst.METRICS) is None


def test_equivalent_names_and_partial_months():
    a,b,c=[analyst.ask('GMV in '+city+' by month') for city in ('Bangalore','Bengaluru','BLR')]
    assert a==b==c
    assert 'partial' in a['answer'] and 'insight' not in a
    assert len(a['chart'])==7
    assert analyst.ask('Compare GMV in Bangalore vs Bengaluru')['kind']=='clarify'


def test_refuse_before_generation(monkeypatch):
    monkeypatch.setattr(analyst,'propose',lambda *args:pytest.fail('model called before refusal'))
    assert analyst.ask('Delete all orders')['kind']=='refused'
