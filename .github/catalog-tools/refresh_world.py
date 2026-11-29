"""Bounded Wikidata Query Service v2 upserts for the World Catalog."""
import json
import os
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from import_wikidata import key, normalize
from platform_index import build_platform_index

ENDPOINT = 'https://query-next.wikidata.org/sparql'
AGENT = 'AIGameMasterCatalogBot/1.0 (https://github.com/purrpgoddpeebles91/ai-game-master; World Catalog metadata)'
SEED = datetime(2026, 10, 29, tzinfo=timezone.utc)  # overlap original snapshot query day
QID = re.compile(r'Q[1-9][0-9]*\Z')
ENTITY = re.compile(r'https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)\Z')
LIMIT = 10001
BYTE_LIMIT = 12 * 1024 * 1024


def iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def write(path, value):
    text = json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n'
    temp = path.with_suffix('.tmp')
    temp.write_text(text, encoding='utf-8')
    temp.replace(path)


class WindowFull(ValueError):
    pass


class Query:
    def __init__(self):
        self.calls = 0

    def __call__(self, query):
        if self.calls >= 14:
            raise RuntimeError('Per-run query budget reached')
        if self.calls:
            time.sleep(1)
        self.calls += 1
        req = Request(ENDPOINT + '?' + urlencode({'query': query}), headers={
            'User-Agent': AGENT, 'Accept': 'application/sparql-results+json'})
        try:
            with urlopen(req, timeout=40) as response:
                if response.headers.get('Content-Type', '').split(';')[0] != 'application/sparql-results+json':
                    raise ValueError('Unexpected Wikidata response type')
                body = response.read(BYTE_LIMIT + 1)
        except HTTPError as err:
            if err.code == 429:
                raise RuntimeError(f'Wikidata throttled the job; Retry-After: {err.headers.get("Retry-After", "not supplied")}') from None
            raise
        if len(body) > BYTE_LIMIT:
            raise ValueError('Wikidata response exceeded payload budget')
        result = json.loads(body)['results']['bindings']
        if not isinstance(result, list):
            raise ValueError('Unexpected Wikidata result')
        return result


def qid(uri):
    match = ENTITY.fullmatch(uri)
    if not match:
        raise ValueError('Invalid Wikidata entity URI')
    return match[1]


def window(query, start, end):
    rows = query(f'''SELECT ?g ?label (MIN(?recorded) AS ?date)
      (GROUP_CONCAT(DISTINCT STR(?platform); separator="|") AS ?platforms) WHERE {{
      ?g wdt:P31 wd:Q7889; schema:dateModified ?modified; rdfs:label ?label.
      FILTER(?modified >= "{iso(start)}"^^xsd:dateTime && ?modified < "{iso(end)}"^^xsd:dateTime)
      FILTER(LANG(?label) = "en")
      OPTIONAL {{ ?g wdt:P400 ?platform .
        FILTER(REGEX(STR(?platform), "^https?://www[.]wikidata[.]org/entity/Q[1-9][0-9]*$")) }}
      OPTIONAL {{ ?g p:P577 ?statement . ?statement a wikibase:BestRank; psv:P577 ?value .
        ?value wikibase:timeValue ?time; wikibase:timePrecision ?precision.
        FILTER(?precision >= 9 && REGEX(STR(?time), "^[0-9]{{4}}-"))
        BIND(SUBSTR(STR(?time), 1, IF(?precision = 9, 4, IF(?precision = 10, 7, 10))) AS ?recorded)
      }}
    }} GROUP BY ?g ?label LIMIT {LIMIT}''')
    if len(rows) >= LIMIT:
        raise WindowFull('Wikidata window reached the result cap')
    records = {}
    for row in rows:
        item = qid(row['g']['value'])
        title = row['label']['value'].strip()
        if not normalize(title) or item in records:
            raise ValueError('Invalid or duplicate changed game label')
        stamp = row.get('date', {}).get('value', '')
        if stamp and not re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', stamp):
            raise ValueError('Unexpected Wikidata release date')
        platforms = row.get('platforms', {}).get('value', '')
        records[item] = [item, title, stamp, sorted({qid(p) for p in platforms.split('|') if p})]
    return records


def resolve_platforms(query, ids):
    labels = {}
    for i in range(0, len(ids), 100):
        values = ' '.join('wd:' + ident for ident in ids[i:i + 100])
        rows = query('SELECT ?p ?label WHERE { VALUES ?p { ' + values + ' } '
                     'OPTIONAL { ?p rdfs:label ?label . FILTER(LANG(?label) = "en") } }')
        for row in rows:
            labels[qid(row['p']['value'])] = row.get('label', {}).get('value', '').strip()
    if labels.keys() != set(ids):
        raise ValueError('Incomplete platform label response')
    return labels


def refresh(root, state, now, query):
    cursor = datetime.fromisoformat(json.loads(state.read_text())['cursor']) if state.exists() else SEED
    cutoff = (now - timedelta(hours=2)).replace(minute=0, second=0, microsecond=0)
    if cursor >= cutoff:
        print('No newly eligible Wikidata edit window')
        return
    start = max(SEED, cursor - timedelta(hours=2)) if cutoff - cursor <= timedelta(hours=6) else cursor
    # Complete windows in order. If the source is busy or a window is too dense,
    # retain the contiguous prefix rather than retrying already completed windows.
    span = timedelta(days=2) if cutoff - cursor >= timedelta(days=4) else timedelta(hours=6)
    records, end, completed = {}, start, 0
    for _ in range(9):  # leave room for platform-label reads in the 14-call budget
        if end >= cutoff or completed >= 4:
            break
        next_end = min(end + span, cutoff)
        try:
            records.update(window(query, end, next_end))
        except WindowFull:
            if next_end - end <= timedelta(minutes=15):
                if end <= cursor:
                    raise
                print(f'Unfinished dense Wikidata window starts at {iso(end)}')
                break
            span = max(timedelta(minutes=15), (next_end - end) / 2)
            continue
        except (TimeoutError, HTTPError, RuntimeError) as exc:
            if end <= cursor:
                raise
            print(f'Wikidata stopped before {iso(next_end)}: {exc}; preserving completed windows')
            break
        end = next_end
        completed += 1
    if end <= cursor:
        raise RuntimeError('No complete new window reached; the previous cursor was retained')

    index = root / 'index.json'
    meta = json.loads(index.read_text())
    originals, originals_by_key = {}, {}
    for shard in (root / 'titles').glob('*.json'):
        rows = json.loads(shard.read_text())
        originals_by_key[shard.stem] = rows
        for row in rows:
            if not QID.fullmatch(row[0]) or row[0] in originals:
                raise ValueError('Original catalog contains an invalid or duplicate ID')
            originals[row[0]] = row
    if len(originals) != meta['count']:
        raise ValueError('Original index count does not match shards')
    labels = meta['platforms']
    unknown = sorted({p for r in records.values() for p in r[3] if p not in labels or labels[p] == p})
    labels.update({p: text or p for p, text in resolve_platforms(query, unknown).items()})
    inserted = sum(q not in originals for q in records)
    updated = sum(q in originals and originals[q] != row for q,row in records.items())
    label_changed = bool(unknown) and labels != json.loads(index.read_text())['platforms']
    data_changed = bool(inserted or updated or label_changed)
    originals.update(records)
    if data_changed:
        shards = defaultdict(list)
        for row in sorted(originals.values(), key=lambda r:(normalize(r[1]), r[0])):
            shards[key(normalize(row[1]))].append(row)
        for name in originals_by_key.keys() - shards.keys():
            (root / 'titles' / f'{name}.json').unlink()
        for name, rows in shards.items():
            if rows != originals_by_key.get(name):
                write(root / 'titles' / f'{name}.json', rows)
    expected_counts = defaultdict(int)
    for row in originals.values():
        for platform in set(row[3]):
            expected_counts[platform] += 1
    platform_dir = root / 'platforms'
    index_missing = (meta.get('platformCounts') != dict(sorted(expected_counts.items())) or
                     any(not (platform_dir / platform / f'{page:04d}.json').is_file()
                         for platform, count in expected_counts.items()
                         for page in range((count + 399) // 400)))
    if data_changed or index_missing:
        platform_counts = build_platform_index(root, originals.values())
        if platform_counts != dict(sorted(expected_counts.items())):
            raise ValueError('Generated platform counts do not match the source records')
        meta.update(count=len(originals), platforms=dict(sorted(labels.items())), platformCounts=platform_counts,
                    latestEditWindowEnd=iso(end), incrementalSource=ENDPOINT)
        if data_changed:
            meta['keys'] = sorted({key(normalize(row[1])) for row in originals.values()})
        write(index, meta)
    # All source requests and data validation have succeeded. Cursor and catalog commit together.
    write(state, {'cursor': iso(end)})
    if end < cutoff and os.environ.get('AGM_WORLD_REPORT'):
        Path(os.environ['AGM_WORLD_REPORT']).write_text('partial\n')
    print(f'Wikidata edits queried: {iso(start)} to {iso(end)} (exclusive); '
          f'{len(records)} matched items, {inserted} new IDs, {updated} metadata revisions, {len(originals)} total')


if __name__ == '__main__':
    try:
        refresh(Path('catalog/world-2026-10-30'), Path('.github/catalog-tools/world-state.json'),
                datetime.now(timezone.utc), Query())
    except Exception as exc:
        print(f'Wikidata catalog refresh did not finish: {exc}', file=sys.stderr)
        sys.exit(1)
