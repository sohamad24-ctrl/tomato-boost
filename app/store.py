"""Shared read-only SQLite snapshot. No raw customer or event data is deployed."""
from pathlib import Path
from contextlib import closing
from functools import lru_cache
import gzip
import json
import os
import sqlite3
import tempfile

ROOT=Path(__file__).resolve().parents[1]
ANALYSIS=ROOT/'analysis'
STUDY=json.loads((ANALYSIS/'study.json').read_text())
ANSWERS=json.loads((ANALYSIS/'answers.json').read_text())
# One process-local snapshot is reused by all read-only connections.
_cache=tempfile.TemporaryDirectory(prefix="boost-")
DB=Path(_cache.name)/"metrics.sqlite"
DB.write_bytes(gzip.decompress((ANALYSIS/'metrics.gz').read_bytes()))


def query(sql,args=()):
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro&immutable=1',uri=True)) as c:
        c.row_factory=sqlite3.Row
        c.execute("pragma query_only=ON")
        c.execute("pragma trusted_schema=OFF")
        return [dict(r) for r in c.execute(sql,args).fetchmany(1100)]


STORES=query("select restaurant_id,name,city,cuisine,rating from dim_restaurant order by name")
CITIES=sorted({s['city'] for s in STORES})
CUISINES=sorted({s['cuisine'] for s in STORES})
