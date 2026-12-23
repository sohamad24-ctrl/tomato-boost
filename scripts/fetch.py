"""Fetch and verify the published export. Do not redistribute customer-level files."""
import hashlib
from pathlib import Path
import urllib.request
import zipfile

URL = 'https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip'
SHA = '64647657e72c85864ff12d0c97c4c4aed2d914c246ba5d445dc35df0cbef520e'


def fetch():
    target = Path('data/tomato.zip')
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        urllib.request.urlretrieve(URL, target)
    if hashlib.sha256(target.read_bytes()).hexdigest() != SHA:
        raise ValueError("Archive differs from Tomato v1. Inspect before replacing.")
    with zipfile.ZipFile(target) as z:
        for name in z.namelist():
            if Path(name).name == name and name.endswith(('.csv', '.md')):
                z.extract(name, 'data/raw')


if __name__ == '__main__':
    fetch()
