"""Adapt Libretro's J2ME DAT title fields only; never publish filenames or checksums."""
import argparse
import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen
from import_wikidata import key, normalize
from refresh_world import write

REPO = 'https://github.com/libretro/libretro-database'
API = 'https://api.github.com/repos/libretro/libretro-database/commits?path=dat/Mobile%20-%20J2ME.dat&per_page=1'
RAW = 'https://raw.githubusercontent.com/libretro/libretro-database/{}/dat/Mobile%20-%20J2ME.dat'
ROOT = Path('catalog/libretro-j2me')
NAME = re.compile(r'^\tname "(.*)"$')
SUFFIX = re.compile(r'\s+\([^()]*(?:CLDC|MIDP|DoJa)[^()]*\)\s+\([A-Fa-f0-9]{8}\)\.jar$', re.I)
DETAILS = re.compile(r'\s+\([^()]*\)\s+\([^()]*\)$')


def fetch(url, cap, api=False):
    req = Request(url, headers={'User-Agent': 'AI-Game-Master-Catalog/1.0'})
    if api and os.getenv('AGM_GITHUB_TOKEN'):
        req.add_unredirected_header('Authorization', 'Bearer '+os.environ['AGM_GITHUB_TOKEN'])
    with urlopen(req, timeout=30) as response:
        blob = response.read(cap+1)
    if len(blob)>cap:
        raise ValueError('J2ME response exceeds size cap')
    return blob


def records(blob):
    data = blob.decode('utf-8-sig')
    if not data.startswith('clrmamepro (') or 'The New J2ME Software Archive' not in data[:1024]:
        raise ValueError('Unrecognized Libretro J2ME header')
    grouped = defaultdict(int)
    titles = {}
    raw = 0
    for line in data.splitlines():
        matched = NAME.fullmatch(line)
        if not matched or not matched[1].lower().endswith('.jar'):
            continue
        raw += 1
        title, n = SUFFIX.subn('', matched[1])
        if not n:
            continue
        title, n = DETAILS.subn('', title)
        if not n:
            continue
        title = ' '.join(title.split())
        canonical = normalize(title)
        if not canonical or len(title)>160:
            continue
        ident = hashlib.sha256(canonical.encode()).hexdigest()[:24]
        titles.setdefault(ident,title)
        grouped[ident] += 1
    if raw < 1000 or sum(grouped.values()) < raw*.8:
        raise ValueError(f'Unexpected J2ME parse coverage: {sum(grouped.values())}/{raw}')
    return raw, grouped, titles


def main():
    args=argparse.ArgumentParser(); args.add_argument('--local',type=Path);args.add_argument('--revision');args=args.parse_args()
    old=json.loads((ROOT/'index.json').read_text()) if (ROOT/'index.json').exists() else {}
    revision = args.revision if args.local else json.loads(fetch(API,256*1024,True))[0]['sha']
    if not revision or not re.fullmatch(r'[a-f0-9]{40}',revision):
        raise ValueError('Invalid upstream revision')
    if not args.local and revision==old.get('sourceRevision'):
        print('Libretro J2ME source unchanged; existing index retained.');return
    raw,groups,titles=records(args.local.read_bytes() if args.local else fetch(RAW.format(revision),96*1024**2))
    if len(titles) < old.get('count',0)*.8:
        raise ValueError('Large reduction in J2ME title groups; retaining prior index')
    shards=defaultdict(list)
    for ident,title in sorted(titles.items(), key=lambda x:(normalize(x[1]),x[0])):
        shards[key(normalize(title))].append([ident,title,'',['j2me'],groups[ident]])
    target=ROOT/'titles';target.mkdir(parents=True,exist_ok=True)
    for shard,batch in shards.items():
        path=target/f'{shard}.json'
        if not path.exists() or json.loads(path.read_text()) != batch:
            write(path,batch)
    for path in target.glob('*.json'):
        if path.stem not in shards: path.unlink()
    write(ROOT/'index.json',{'count':len(titles),'keys':sorted(shards),'platforms':{'j2me':'J2ME'},'sourceRevision':revision,'rawEntries':raw,'parsedEntries':sum(groups.values())})
    print(f'{len(titles)} J2ME title groups from {sum(groups.values())}/{raw} archive entries.')

if __name__=='__main__': main()
