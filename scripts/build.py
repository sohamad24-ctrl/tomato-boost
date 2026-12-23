"""Rebuild every public aggregate, analytical result and query answer from scratch."""
import csv
import gzip
import json
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path
from shutil import copyfileobj
from scripts.model import model
from analysis.study import rollout, incident, monitoring

OUT=Path('analysis')


def encode(x):
    if isinstance(x,date):
        return str(x)
    if isinstance(x,Decimal):
        return float(x)
    raise TypeError(str(x))


def snapshot(db, answers, study):
    # Serve only aggregates. A compressed SQLite file keeps the API independent of DuckDB.
    file=Path('data/metrics.sqlite')
    if file.exists():
        file.unlink()
    dest=sqlite3.connect(file)
    for name,query in {
        "daily":"select * from daily",
        "dim_restaurant":"select * from dim_restaurant order by restaurant_id",
        "checkout":"select * from checkout",
        "traffic":"select date as day,week,city,platform,app_version,sessions from f_sessions order by city,day,platform,app_version",
        "campaigns":"select * from campaigns order by campaign_id",
        "weather":"select date as day,week,city,rain_mm,cast(is_festival as int) as festival from dim_calendar order by city,day"
    }.items():
        result=db.execute(query)
        def sqltype(t):
            if 'INT' in str(t): return 'integer'
            if str(t).startswith(('DOUBLE','DECIMAL','FLOAT')): return 'real'
            return 'text'
        cols=', '.join(f'{c[0]} {sqltype(c[1])}' for c in result.description)
        dest.execute(f'create table {name} ({cols})')
        insert=f"insert into {name} values ({','.join('?' for c in result.description)})"
        while batch:=result.fetchmany(10000):
            dest.executemany(insert,([encode(x) if isinstance(x,(Decimal,date)) else x for x in r] for r in batch))
    dest.executescript("""
        create unique index store_key on dim_restaurant(restaurant_id);
        create index store_day on daily(restaurant_id,day);
        create view market as select * from daily join dim_restaurant using(restaurant_id);
        create table results(metric text primary key, value real);
    """)
    dest.executemany("insert into results values (?,?)",[
        ('incremental_roas',study['rollout']['iroas'][0]),
        ('incremental_orders',study['rollout']['orders']['total'][0]),
        ('incremental_gmv',study['rollout']['gmv']['total'][0]),
        ('customers',answers[-1]['result']['ever_after']),
        ('attributed_customers',answers[-1]['result']['within_24h'])])
    dest.commit()
    dest.close()
    with file.open('rb') as src,gzip.GzipFile(str(OUT/'metrics.gz'),'wb',mtime=0) as out:
        copyfileobj(src,out)


def build():
    db=model()
    checks=db.execute(Path('sql/checks.sql').read_text()).fetchall()
    for test,value in checks:
        if value: raise ValueError(f"{test}: {value} violations")
    print(len(checks),'checks passed')
    answers=[]
    questions=[x.split('. ',1)[1] for x in Path('data/raw/questions.md').read_text(encoding='utf8').splitlines() if x[:1].isdigit()]
    for i,sql in enumerate(Path('sql/answers.sql').read_text().strip().split(';')):
        if not sql.strip(): continue
        result=db.execute(sql)
        row=dict(zip([x[0] for x in result.description],result.fetchone()))
        answers.append(dict(id=i+1,question=questions[i],result=row,sql=sql.strip()+';'))
    assert len(answers)==len(questions)==15
    study=dict(rollout=rollout(db),incident=incident(db),**monitoring(db))
    for name,data in [('answers',answers),('study',study),('checks',checks)]:
        (OUT/f'{name}.json').write_text(json.dumps(data,default=encode,indent=2,allow_nan=False)+'\n',encoding='utf8')
    with (OUT/'answers.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f)
        w.writerow(['ID','Question','Answer','SQL'])
        for a in answers:
            w.writerow([a['id'],a['question'],json.dumps(a['result'],default=encode),a['sql']])
    snapshot(db,answers,study)
    db.close()


if __name__=='__main__':
    build()
