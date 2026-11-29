"""Build compact per-platform CC0 Wikidata title pages for platform browsing."""
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

QID = re.compile(r'Q[1-9][0-9]*\Z')
PAGE_SIZE = 400


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n'
    temp = path.with_suffix('.tmp')
    temp.write_text(text, encoding='utf-8')
    temp.replace(path)


def build_platform_index(root, records):
    grouped = defaultdict(list)
    for row in records:
        if not isinstance(row, list) or len(row) < 4 or not QID.fullmatch(str(row[0])) or not isinstance(row[3], list):
            raise ValueError('Invalid World Catalog record for platform index')
        for platform in set(row[3]):
            if not isinstance(platform, str) or not QID.fullmatch(platform):
                raise ValueError('Invalid platform ID for platform index')
            grouped[platform].append(row)
    staged = root / '.platforms-staging'
    if staged.exists():
        shutil.rmtree(staged)
    staged.mkdir(parents=True)
    counts = {}
    for platform, rows in grouped.items():
        rows.sort(key=lambda r: (str(r[2] or ''), str(r[1]).casefold(), r[0]), reverse=True)
        for page, start in enumerate(range(0, len(rows), PAGE_SIZE)):
            write(staged / platform / f'{page:04d}.json', rows[start:start + PAGE_SIZE])
        counts[platform] = len(rows)
    target = root / 'platforms'
    backup = root / '.platforms-old'
    if backup.exists():
        if target.exists():
            shutil.rmtree(backup)
        else:
            backup.replace(target)  # recover a prior interrupted directory swap
    if target.exists():
        target.replace(backup)
    try:
        staged.replace(target)
    except Exception:
        if backup.exists() and not target.exists():
            backup.replace(target)
        raise
    if backup.exists():
        shutil.rmtree(backup)
    return dict(sorted(counts.items()))
