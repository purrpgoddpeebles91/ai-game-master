"""Check official IF Archive export dates; publish only validated title indexes."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from zipfile import ZipFile
import json, re, shutil
from import_ifdb import import_dump

HOST = 'www.ifarchive.org'
LISTING = f'https://{HOST}/indexes/if-archive/info/ifdb/'
EXPORT = f'https://{HOST}/if-archive/info/ifdb/'
ROOT = Path('catalog/ifdb-2026-09-01')  # Stable path for bundled and previously cached shelves.


def latest(page):
    matches = re.findall(rb'href="/if-archive/info/ifdb/ifdb-archive-(\d{8})\.zip"', page)
    dates = [date.fromisoformat(s.decode()) for s in matches]
    if not dates:
        raise ValueError('No dated IFDB exports found in the official directory')
    return max(dates)


def read(url, max_bytes):
    with urlopen(Request(url, headers={'User-Agent':'AI-Game-Master-Catalog/1.0'}), timeout=30) as response:
        final = urlsplit(response.url)
        if final.scheme != 'https' or final.hostname != HOST:
            raise ValueError('Unexpected IF Archive response host')
        blob = response.read(max_bytes + 1)
    if len(blob) > max_bytes:
        raise ValueError('IF Archive response exceeded its size budget')
    return blob


def check(root=ROOT, fetch=read):
    current=json.loads((root/'index.json').read_text())
    stamp=latest(fetch(LISTING, 2*1024**2))
    if stamp <= date.fromisoformat(current['date']):
        print(f'IFDB export unchanged ({current["date"]}); existing index retained.')
        return False
    with TemporaryDirectory() as tmp:
        archive=Path(tmp)/'snapshot.zip'
        archive.write_bytes(fetch(EXPORT+f'ifdb-archive-{stamp:%Y%m%d}.zip', 96*1024**2))
        with ZipFile(archive) as z:
            if z.getinfo('ifdb-archive.sql').file_size > 512*1024**2:
                raise ValueError('IFDB export is too large')
        out=Path(tmp)/'compiled'
        import_dump(archive,out,date_value=stamp.isoformat())
        candidate=json.loads((out/'index.json').read_text())
        if candidate['count'] < current['count'] * .85:
            raise ValueError('Large listing reduction; retaining previous export')
        old={p.name for p in (root/'titles').glob('*.json')}
        for path in (out/'titles').glob('*.json'):
            target=root/'titles'/path.name
            if not target.exists() or target.read_bytes()!=path.read_bytes():
                shutil.copyfile(path,target)
            old.discard(path.name)
        for name in old:
            (root/'titles'/name).unlink()
        shutil.copyfile(out/'index.json',root/'index.json')
        print(f'IFDB updated to {stamp}: {candidate["count"]} listings.')
    return True


if __name__=='__main__':
    check()
