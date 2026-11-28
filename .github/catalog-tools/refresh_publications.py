"""Index source-aware metadata for selected gaming publications from Wikidata (CC0)."""
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from pathlib import Path
import hashlib
import json
import tempfile

SITE = Path(__file__).resolve().parents[2]
ARCHIVE = SITE / 'catalog'
PROVIDER = 'Wikidata · CC0'

# Curated game-culture publications and comic/manga series; only entity metadata is indexed.
PUBLICATIONS = {
    'Q719801': ('Nintendo Power', 'Gaming magazine'),
    'Q793981': ('Electronic Gaming Monthly', 'Gaming magazine'),
    'Q315718': ('GamePro', 'Gaming magazine'),
    'Q707182': ('Computer Gaming World', 'Gaming magazine'),
    'Q2283786': ('PC Gamer', 'Gaming magazine'),
    'Q591573': ('Famitsu', 'Gaming magazine'),
    'Q27197': ('Game Informer', 'Gaming magazine'),
    'Q1349583': ('Official Xbox Magazine', 'Gaming magazine'),
    'Q3021204': ('Retro Gamer', 'Gaming magazine'),
    'Q668937': ('Official Nintendo Magazine', 'Gaming magazine'),
    'Q15853476': ('Mean Machines', 'Gaming magazine'),
    'Q141960918': ('Mean Machines Sega', 'Gaming magazine'),
    'Q7446157': ('Sega Power', 'Gaming magazine'),
    'Q972783': ('Sega Saturn Magazine', 'Gaming magazine'),
    'Q3094955': ('GameFan', 'Gaming magazine'),
    'Q277666': ('Computer and Video Games', 'Gaming magazine'),
    'Q2843320': ('Amiga Power', 'Gaming magazine'),
    'Q3359632': ('PC Zone', 'Gaming magazine'),
    'Q5666335': ('Nintendo Comics System', 'Gaming comics & manga'),
    'Q1864583': ('Sonic the Hedgehog comic books', 'Gaming comics & manga'),
    'Q964721': ('Pokémon Adventures', 'Gaming comics & manga'),
    'Q530189': ('Super Mario-kun', 'Gaming comics & manga'),
}


def fetch_entities(qids=PUBLICATIONS):
    url = 'https://www.wikidata.org/w/api.php?' + urlencode({
        'action': 'wbgetentities', 'ids': '|'.join(qids),
        'props': 'labels|descriptions', 'languages': 'en', 'format': 'json'
    })
    request = Request(url, headers={
        'User-Agent': 'AI-Game-Master/1.0 (public metadata index; https://github.com/purrpgoddpeebles91/ai-game-master)',
        'Accept': 'application/json'
    })
    with urlopen(request, timeout=25) as response:
        data = json.loads(response.read(1_000_001).decode('utf-8'))
    entities = data.get('entities')
    if not isinstance(entities, dict) or any(qid not in entities or 'missing' in entities[qid] for qid in qids):
        raise ValueError('Wikidata did not return every curated entity; existing catalog is retained')
    return entities


def build_rows(entities, qids=PUBLICATIONS):
    rows = []
    for qid, (title, category) in qids.items():
        entity = entities.get(qid)
        description = entity.get('descriptions', {}).get('en', {}).get('value') if isinstance(entity, dict) else None
        if not isinstance(description, str) or not description.strip():
            raise ValueError(f'{qid} is missing an English description; existing catalog is retained')
        desc = description.strip()[:400]
        lower = desc.lower()
        if category == 'Gaming magazine' and not any(term in lower for term in ('magazine', 'periodical')):
            raise ValueError(f'{qid} no longer describes a magazine; existing catalog is retained')
        if category == 'Gaming comics & manga' and not any(term in lower for term in ('comic', 'manga')):
            raise ValueError(f'{qid} no longer describes comics or manga; existing catalog is retained')
        entity_url = f'https://www.wikidata.org/wiki/{qid}'
        rows.append([f'wikidata:{qid}', title[:240], category, PROVIDER,
                     entity_url, '', desc])
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError('Duplicate Wikidata IDs in curated publication list')
    return rows


def bucket(row):
    return hashlib.sha256(row[0].encode()).hexdigest()[:1]


def _read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _write_json(path, value):
    text = json.dumps(value, ensure_ascii=True, separators=(',', ':')) + '\n'
    if path.exists() and path.read_text(encoding='utf-8') == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def merge_rows(rows, archive=ARCHIVE, now=None):
    manifest_path = archive / 'index.json'
    manifest = _read_json(manifest_path)
    if not isinstance(manifest.get('shards'), list) or not all(isinstance(s, str) and len(s) == 1 for s in manifest['shards']):
        raise ValueError('Catalog index schema is invalid; existing catalog is retained')
    merged = {}
    for shard in manifest['shards']:
        path = archive / f'{shard}.json'
        for row in _read_json(path):
            if not isinstance(row, list) or len(row) != 7 or not isinstance(row[0], str):
                raise ValueError('Catalog shard schema is invalid; existing catalog is retained')
            merged[row[0]] = row
    if len(merged) != manifest.get('count'):
        raise ValueError('Catalog count does not match its shards; existing catalog is retained')

    log_path = archive / 'discovery-log.json'
    log = _read_json(log_path)
    if log.get('schemaVersion') != 1 or not isinstance(log.get('entries'), list):
        raise ValueError('Discovery log schema is invalid; existing catalog is retained')
    logged = {item.get('id') for item in log['entries'] if isinstance(item, dict)}
    timestamp = now or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
    additions = []
    for row in rows:
        previous = merged.get(row[0])
        if previous and previous[3] != PROVIDER:
            raise ValueError(f'{row[0]} collides with another source; existing catalog is retained')
        if previous is None and row[0] not in logged:
            additions.append({'id': row[0], 'title': row[1], 'platform': row[2], 'provider': row[3],
                              'url': row[4], 'sourceDate': row[5], 'firstSeen': timestamp})
            logged.add(row[0])
        merged[row[0]] = row

    groups = {}
    for row in merged.values():
        groups.setdefault(bucket(row), []).append(row)
    changed = {}
    for key, group in groups.items():
        path = archive / f'{key}.json'
        value = sorted(group, key=lambda row: row[0])
        text = json.dumps(value, ensure_ascii=True, separators=(',', ':')) + '\n'
        if not path.exists() or path.read_text(encoding='utf-8') != text:
            changed[path] = text
    manifest_value = {'count': len(merged), 'shards': sorted(groups)}
    manifest_text = json.dumps(manifest_value, ensure_ascii=True, separators=(',', ':')) + '\n'
    if manifest_path.read_text(encoding='utf-8') != manifest_text:
        changed[manifest_path] = manifest_text
    if additions:
        log['entries'] = (log['entries'] + additions)[-2000:]
        changed[log_path] = json.dumps(log, ensure_ascii=True, separators=(',', ':')) + '\n'

    # Stage every changed file before replacing any catalog data.
    staged = []
    try:
        for path, text in changed.items():
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as handle:
                handle.write(text)
                staged.append((Path(handle.name), path))
        for temporary, destination in staged:
            temporary.replace(destination)
    except Exception:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)
        raise
    return len(merged), len(additions)


def main():
    rows = build_rows(fetch_entities())
    total, additions = merge_rows(rows)
    print(f'{len(rows)} curated Wikidata gaming publications checked; {additions} first-seen records logged; {total} total source records')


if __name__ == '__main__':
    main()
