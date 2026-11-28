"""Index factual Steam listing fields from the pinned OpenGameDB export."""
import csv
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from import_wikidata import key, normalize
from refresh_world import write

REV = 'd4b634845ad83c7f093e3a3278d5d9c45ad4957b'
REV = sys.argv[3] if len(sys.argv) == 4 else REV
assert re.fullmatch(r'[a-f0-9]{40}', REV)
with Path(sys.argv[1]).open(encoding='utf-8-sig', newline='') as f:
    rows = csv.reader(f, strict=True)
    assert next(rows) == ['title','released','gf_score','metascore','genre','description','cover_art_url','steam_id']
    records = {}
    for row in rows:
        if not row:
            continue
        title, stamp, *_, ident = row
        assert len(row) == 8 and re.fullmatch(r'[1-9][0-9]{0,9}', ident)
        title = ' '.join(title.split())
        if not title or not normalize(title):
            continue
        try:
            stamp = date.fromisoformat(stamp).isoformat()
        except ValueError:
            stamp = ''
        item = [ident, title, stamp, []]
        # Prefer the first titled source row for each app ID, filling a missing date
        # only when a later row agrees on the normalized title.
        if ident not in records:
            records[ident] = item
        elif not records[ident][2] and stamp and normalize(records[ident][1]) == normalize(title):
            records[ident][2] = stamp
shards = defaultdict(list)
for row in sorted(records.values(), key=lambda r: (normalize(r[1]), int(r[0]))):
    shards[key(normalize(row[1]))].append(row)
assert shards
root = Path(sys.argv[2]); (root/'titles').mkdir(parents=True, exist_ok=True)
for shard, items in shards.items():
    write(root/'titles'/f'{shard}.json', items)
write(root/'index.json', {'count': len(records), 'keys': sorted(shards), 'platforms': {}, 'sourceRevision': REV})
print(f'{len(records)} app IDs across {len(shards)} search shards')
