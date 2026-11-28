"""Build a title/recorded-date index from the pinned non-Steam OpenGameDB CSVs."""
import csv
import hashlib
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from import_wikidata import key, normalize
from refresh_world import write

REV = 'd4b634845ad83c7f093e3a3278d5d9c45ad4957b'
root, out = map(Path, sys.argv[1:3])
if len(sys.argv) == 4:
    REV = sys.argv[3]
assert re.fullmatch(r'[a-f0-9]{40}', REV)
assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'], text=True).strip() == REV
assert not subprocess.check_output(['git','-C',str(root),'status','--porcelain','--untracked-files=normal']).strip()
with (root/'names.csv').open(encoding='utf-8-sig', newline='') as f:
    labels = {r['key']: r['name'] for r in csv.DictReader(f)}
records, platforms = {}, {}
def earliest(a, b):
    return min(filter(None, (a, b)), default='')
for path in sorted(root.glob('*.csv')):
    platform = path.stem
    if platform in {'names', 'steam'}:
        continue
    assert re.fullmatch(r'[a-z0-9_-]+', platform) and platform in labels
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f, strict=True)
        assert next(rows) == ['title','released','gf_score','metascore','genre','description','cover_art_url'] + (['title_id'] if platform == 'playstation_vita' else [])
        for row in rows:
            if not row:
                continue
            assert len(row) == (8 if platform == 'playstation_vita' else 7)
            title = ' '.join(row[0].split())
            norm = normalize(title)
            if not norm:
                continue
            try:
                stamp = date.fromisoformat(row[1]).isoformat()
            except ValueError:
                stamp = ''
            ident = hashlib.sha256(f'{platform}\0{norm}'.encode()).hexdigest()[:24]
            if ident not in records:
                records[ident] = [ident,title,stamp,[platform]]
            else:
                assert normalize(records[ident][1]) == norm and records[ident][3] == [platform]
                records[ident][2] = earliest(records[ident][2], stamp)
            platforms[platform] = labels[platform]
shards = defaultdict(list)
for row in sorted(records.values(), key=lambda r: (normalize(r[1]), r[3][0])):
    shards[key(normalize(row[1]))].append(row)
assert shards and len(platforms) >= 32
(out/'titles').mkdir(parents=True, exist_ok=True)
for shard, items in shards.items():
    write(out/'titles'/f'{shard}.json', items)
write(out/'index.json', {'count': len(records), 'keys': sorted(shards), 'platforms': platforms, 'sourceRevision': REV})
print(f'{len(records)} title/platform groups across {len(platforms)} platform files')
