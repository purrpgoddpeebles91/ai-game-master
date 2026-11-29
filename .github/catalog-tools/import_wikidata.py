"""Build a static title-prefix search index from the pinned CC0 Wikidata export."""
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata as ud
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

from platform_index import build_platform_index

SHA = '5f4a04d37a0ab5fdefef942db8631c82ad5021b37e092fd9f5d3d45b6c0f2648'
URL = 'https://www.kaggle.com/datasets/kaitoland/wikidata-video-games-catalog'

def normalize(value):
    return ''.join(c for c in ud.normalize('NFKD', value).lower() if not ud.category(c).startswith('M')).strip()

def key(value):
    return '-'.join(f'{ord(c):x}' for c in value[:2])

def build(archive, out):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError('Snapshot does not match the pinned checksum')
    games, connections, shards = {}, defaultdict(set), defaultdict(list)
    with ZipFile(archive) as z:
        def rows(name):
            with z.open(name + '.csv') as fp:
                yield from csv.DictReader(io.TextIOWrapper(fp, encoding='utf-8-sig'))
        platforms = {r['platform_qid']:r['label_en'] for r in rows('platforms')}
        for row in rows('game_platforms'):
            if row['platform_qid'] in platforms:
                connections[row['game_qid']].add(row['platform_qid'])
        for r in rows('games'):
            q, title, date = (r[k].strip() for k in ('game_qid','label_en','first_release_date'))
            if not re.fullmatch(r'Q[1-9][0-9]*', q) or q in games:
                raise ValueError(f'Invalid or duplicate row: {q}')
            if not normalize(title):
                continue
            games[q] = [q, title, date, sorted(connections[q])]
    for record in sorted(games.values(), key=lambda row:(normalize(row[1]), row[0])):
        shards[key(normalize(record[1]))].append(record)
    used = {p for record in games.values() for p in record[3]}
    def write(path, value):
        path.write_text(json.dumps(value, ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    out.mkdir(parents=True, exist_ok=True)
    (out/'titles').mkdir(exist_ok=True)
    for old in (out/'titles').glob('*.json'):
        if old.stem not in shards:
            old.unlink()
    for k,v in shards.items():
        write(out/'titles'/f'{k}.json', v)
    platform_counts = build_platform_index(out, games.values())
    write(out/'index.json',{'count':len(games),'platforms':{k:platforms[k] for k in sorted(used)},'platformCounts':platform_counts,'keys':sorted(shards),'date':'2026-10-30','dateZone':'JST','source':URL,'license':'CC0-1.0','typedAs':'Q7889','archiveSHA256':SHA})
    print(f'{len(games)} records / {len(used)} linked platform IDs / {len(shards)} title shards / max shard {max(p.stat().st_size for p in (out/"titles").glob("*.json")):,} bytes')

if __name__=='__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
