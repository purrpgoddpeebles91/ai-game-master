"""Publish title metadata only from explicitly CC0 MAME software lists."""
import argparse
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from import_wikidata import key, normalize
from refresh_world import write


def git_blob_sha(content):
    return __import__('hashlib').sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()

def build(source, out, revision):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Invalid MAME revision')
    if out.exists():
        raise ValueError('Use a fresh output directory')
    platforms, shards, seen, skipped, source_files = {}, defaultdict(list), set(), [], {}
    for path in sorted(source.glob('*.xml')):
        text = path.read_text(encoding='utf-8-sig')
        header = text.split('<softwarelist', 1)[0]
        comments = re.findall(r'<!--(.*?)-->', header, re.S)
        if not any(re.search(r'^\s*license:\s*CC0-1\.0\s*$', comment, re.M) for comment in comments):
            skipped.append(path.name)
            continue
        source_files[path.name] = git_blob_sha(path.read_bytes())
        doc = ET.fromstring(text)
        if doc.tag != 'softwarelist':
            raise ValueError(f'Unexpected root: {path.name}')
        code = path.stem
        if not re.fullmatch(r'[a-z0-9_]+', code):
            raise ValueError(f'Unexpected filename: {path.name}')
        label = ' '.join(doc.get('description','').split()) or code
        for row in doc.findall('software'):
            ident = f'{code}:{row.get("name", "")}'
            title = ' '.join(row.findtext('description','').split())
            norm = normalize(title)
            if not re.fullmatch(r'[a-z0-9_]{1,64}:[a-z0-9_]{1,64}', ident) or not norm or ident in seen:
                raise ValueError(f'Invalid MAME entry: {ident}')
            seen.add(ident)
            platforms[code] = label
            year = row.findtext('year','').strip()
            publisher = ' '.join(row.findtext('publisher','').split())
            shards[key(norm)].append([ident, title, year, [code], publisher])
    if not shards:
        raise ValueError('No CC0 lists parsed')
    (out/'titles').mkdir(parents=True)
    for prefix, rows in shards.items():
        write(out/'titles'/f'{prefix}.json', sorted(rows, key=lambda row: (normalize(row[1]), row[0])))
    write(out/'index.json', {'count':len(seen), 'keys':sorted(shards), 'platforms':platforms,
                            'sourceRevision':revision, 'sourceFiles':source_files, 'skippedXml':skipped})
    return len(seen), len(platforms), skipped


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('revision')
    a = p.parse_args()
    n, lists, skipped = build(a.source, a.out, a.revision)
    print(f'{n} records, {lists} lists; skipped {len(skipped)} XML files without a CC0 header')
