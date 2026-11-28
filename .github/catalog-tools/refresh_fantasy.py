"""Index factual title, platform, date and link fields from FCDB releases. No assets are extracted."""
import argparse
import hashlib
import io
import json
import os
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile
from import_wikidata import key, normalize
from refresh_world import write

PLATFORMS = {'pico8': 'PICO-8', 'tic80': 'TIC-80', 'pyxel': 'Pyxel', 'pyxelpico': 'PyxelPico'}
UPSTREAM = 'https://github.com/hp7hao/fcdb'
API = 'https://api.github.com/repos/hp7hao/fcdb/releases/tags/'
ROOT = Path('catalog/fcdb')
HEX = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[1-9][0-9]{0,11}\Z')
REPO = re.compile(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?\Z')


def read(url, cap):
    req = Request(url, headers={'User-Agent': 'AI-Game-Master-Catalog/1.0'})
    token = os.environ.get('AGM_GITHUB_TOKEN')
    if token and url.startswith(API):
        req.add_unredirected_header('Authorization', 'Bearer ' + token)
    with urlopen(req, timeout=25) as r:
        data = r.read(cap + 1)
    if len(data) > cap:
        raise ValueError('Release response exceeds size limit')
    return data


def rows(p, blob):
    with ZipFile(io.BytesIO(blob)) as z:
        if z.getinfo('db.json').file_size > 24 * 1024 * 1024 or z.getinfo('version.json').file_size > 8192:
            raise ValueError('Oversized metadata')
        version, raw = (json.loads(z.read(k)) for k in ('version.json','db.json'))
    if version.get('platform') != p or version.get('schema_version') not in {'0.5.0','0.5.1'} or not isinstance(raw,list):
        raise ValueError('Unexpected release schema')
    stamp = date.fromisoformat(version['built_at'][:10]).isoformat()
    result = {}
    for record in raw:
        meta = record.get('source_metadata', {})
        if p == 'tic80' and meta.get('category_name') != 'Games':
            continue
        ident, title = str(record['id']), ' '.join(record['name'].split())
        if not title:
            continue
        if not (re.fullmatch(r'[a-z0-9]{1,48}', ident) if p == 'pyxelpico' else ID.fullmatch(ident)) or ident in result or not normalize(title):
            raise ValueError(f'Invalid or repeated {p} listing ID')
        link = (f'https://www.lexaloffle.com/bbs/?pid={ident}' if p == 'pico8' else
                f'https://tic80.com/play?cart={ident}' if p == 'tic80' else meta.get('github_url', ''))
        if p in ('pyxel','pyxelpico') and not REPO.fullmatch(link or ''):
            link = 'https://kitao.github.io/pyxel-user-examples/' if p == 'pyxel' else UPSTREAM
        try:
            published = date.fromisoformat(record.get('published_at','')[:10]).isoformat()
        except ValueError:
            published = ''
        result[ident] = [f'{p}-{ident}', title, published, [p], link]
    if not result:
        raise ValueError('No upstream listings parsed')
    return stamp, list(result.values())


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--local',type=Path); args=parser.parse_args()
    old = json.loads((ROOT/'index.json').read_text()) if (ROOT/'index.json').exists() else {}
    if not args.local:
        updates = {}
        for platform in PLATFORMS:
            asset = f'fcdb_{platform}.zip'
            url = f'{UPSTREAM}/releases/download/{platform}-latest/{asset}'
            release = json.loads(read(API + platform + '-latest', 1024**2))
            info, = [a for a in release['assets'] if a['name'] == asset]
            if info['browser_download_url'] != url or not info['digest'].startswith('sha256:') or not HEX.fullmatch(info['digest'][7:]):
                raise ValueError('Missing verified release digest or unexpected asset URL')
            updates[platform] = (url, info['digest'][7:])
        if old and all(old['sources'][p]['sha256'] == v[1] for p,v in updates.items()):
            print('Fantasy console releases unchanged; existing catalog retained.'); return
    else:
        updates = {p:(None,None) for p in PLATFORMS}
    existing = defaultdict(list)
    for shard in (ROOT/'titles').glob('*.json'):
        for row in json.loads(shard.read_text()):
            existing[row[3][0]].append(row)
    all_rows, sources = [], {}
    for p,(url,digest) in updates.items():
        old_source=old.get('sources',{}).get(p,{})
        if digest and old_source.get('sha256') == digest:
            current=existing[p]; stamp=old_source['built']
            if len(current)!=old_source['count']:
                raise ValueError('Stored platform count mismatch')
        else:
            blob = read(url, 32*1024**2) if url else (args.local/f'{p}.zip').read_bytes()
            actual = hashlib.sha256(blob).hexdigest()
            if digest and digest != actual:
                raise ValueError('Upstream asset digest mismatch')
            digest = actual
            stamp,current = rows(p,blob)
            if old_source and len(current) < old_source['count'] * 0.8:
                raise ValueError('Large drop in platform entries; retain prior catalog for review')
        sources[p] = {'built':stamp,'count':len(current),'sha256':digest}
        all_rows.extend(current)
    shards=defaultdict(list)
    for row in sorted(all_rows,key=lambda r:(normalize(r[1]),r[0])):
        shards[key(normalize(row[1]))].append(row)
    (ROOT/'titles').mkdir(parents=True,exist_ok=True)
    for path in (ROOT/'titles').glob('*.json'):
        if path.stem not in shards: path.unlink()
    for shard,batch in shards.items():
        path=ROOT/'titles'/f'{shard}.json'
        if not path.exists() or json.loads(path.read_text()) != batch:
            write(path,batch)
    write(ROOT/'index.json',{'count':len(all_rows),'keys':sorted(shards),'platforms':PLATFORMS,'sources':sources})
    print({p:s['count'] for p,s in sources.items()})

if __name__ == '__main__':
    main()
