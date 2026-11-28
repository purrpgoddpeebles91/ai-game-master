"""Incrementally refresh the pinned MAME CC0 Software Lists metadata."""
import json
import re
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from import_mame import git_blob_sha
from import_wikidata import key, normalize
from refresh_world import write

API = 'https://api.github.com/repos/mamedev/mame/git/trees/'
RAW = 'https://raw.githubusercontent.com/mamedev/mame/'
MAX_CHANGED_BYTES = 24_000_000

def get(url):
    request = urllib.request.Request(url, headers={'User-Agent':'AI-Game-Master-catalog/1.0','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()

def blob_sha(data):
    return git_blob_sha(data)

def cc0(text):
    header=text.split('<softwarelist',1)[0]
    comments=re.findall(r'<!--(.*?)-->',header,re.S)
    return any(re.search(r'^\s*license:\s*CC0-1\.0\s*$',comment,re.M) for comment in comments)

def parse_xml(filename, data):
    text=data.decode('utf-8-sig')
    if not cc0(text):
        return None, {}
    doc=ET.fromstring(text)
    if doc.tag!='softwarelist': raise ValueError(f'Unexpected XML root: {filename}')
    code=Path(filename).stem
    if not re.fullmatch(r'[a-z0-9_]+',code): raise ValueError(f'Invalid list name: {filename}')
    platform=' '.join(doc.get('description','').split()) or code
    records={}
    for item in doc.findall('software'):
        ident=f'{code}:{item.get("name", "")}'
        title=' '.join(item.findtext('description','').split())
        if not re.fullmatch(r'[a-z0-9_]{1,64}:[a-z0-9_]{1,64}',ident) or not normalize(title) or ident in records:
            raise ValueError(f'Invalid MAME entry: {ident}')
        records[ident]=[ident,title,item.findtext('year','').strip(),[code], ' '.join(item.findtext('publisher','').split())]
    return (code,platform),records

def refresh(catalog):
    manifest=json.loads((catalog/'index.json').read_text())
    old_files=manifest.get('sourceFiles')
    if not isinstance(old_files,dict) or not re.fullmatch(r'[0-9a-f]{40}',manifest.get('sourceRevision','')):
        raise ValueError('MAME snapshot lacks incremental source hashes; rebuild it once before refresh.')
    commit=json.loads(get('https://api.github.com/repos/mamedev/mame/commits/master').decode())
    new_revision=commit.get('sha')
    tree_sha=commit.get('commit',{}).get('tree',{}).get('sha')
    if not re.fullmatch(r'[0-9a-f]{40}',new_revision or '') or not re.fullmatch(r'[0-9a-f]{40}',tree_sha or ''): raise ValueError('Invalid MAME revision')
    root=json.loads(get(API+tree_sha).decode())
    hash_entry=next((entry for entry in root['tree'] if entry['path']=='hash' and entry['type']=='tree'),None)
    if not hash_entry: raise ValueError('MAME hash directory unavailable')
    tree=json.loads(get(API+hash_entry['sha']).decode())
    if tree.get('truncated'): raise ValueError('MAME hash listing was truncated')
    new_files={x['path']:x['sha'] for x in tree['tree'] if x.get('type')=='blob' and x['path'].endswith('.xml') and re.fullmatch(r'[a-z0-9_]+\.xml',x['path'])}
    changed={name for name,sha in new_files.items() if old_files.get(name)!=sha}
    deleted=set(old_files)-set(new_files)
    if not changed and not deleted:
        print(f'MAME software lists unchanged at {new_revision}; {manifest["count"]} records retained')
        return False
    if len(changed)>200: raise ValueError(f'MAME has {len(changed)} changed lists; review before importing')
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp); rows=defaultdict(dict); platforms=dict(manifest['platforms'])
        for path in sorted((catalog/'titles').glob('*.json')):
            for row in json.loads(path.read_text()):
                if len(row)!=5 or row[3][0] not in platforms: raise ValueError('Malformed existing MAME row')
                rows[row[3][0]][row[0]]=row
        for filename in changed|deleted:
            code=Path(filename).stem
            rows.pop(code,None); platforms.pop(code,None)
            if filename in deleted: continue
            data=get(RAW+new_revision+'/hash/'+filename)
            if blob_sha(data)!=new_files[filename]: raise ValueError(f'Upstream hash mismatch: {filename}')
            result, entries=parse_xml(filename,data)
            if result:
                code,label=result
                platforms[code]=label;rows[code]=entries
        titles=defaultdict(list);source_files={}
        source_files=dict(new_files)
        for filename in changed:
            code=Path(filename).stem
            if code not in rows: continue
        for code,entries in rows.items():
            for row in entries.values(): titles[key(normalize(row[1]))].append(row)
        if not titles:raise ValueError('MAME refresh yielded no records')
        (stage/'titles').mkdir()
        for prefix,items in titles.items():write(stage/'titles'/f'{prefix}.json',sorted(items,key=lambda x:(normalize(x[1]),x[0])))
        write(stage/'index.json',{'count':sum(map(len,rows.values())),'keys':sorted(titles),'platforms':platforms,'sourceRevision':new_revision,'sourceFiles':source_files,'skippedXml':[]})
        # Validate exact record count and title-prefix shards before replacing live snapshot.
        loaded=0
        for prefix in titles:
            shard=json.loads((stage/'titles'/f'{prefix}.json').read_text())
            if any(key(normalize(row[1]))!=prefix or len(row)!=5 for row in shard):raise ValueError('MAME output validation failed')
            loaded+=len(shard)
        if loaded!=sum(map(len,rows.values())):raise ValueError('MAME record-count mismatch')
        backup=catalog.with_name(catalog.name+'.previous')
        if backup.exists():raise ValueError('Prior temporary backup exists; inspect before refresh')
        catalog.rename(backup)
        try:stage.rename(catalog)
        except Exception:
            backup.rename(catalog);raise
        import shutil;shutil.rmtree(backup)
    print(f'MAME software snapshot refreshed: {loaded} records; {len(platforms)} lists; {len(changed)} changed, {len(deleted)} removed')
    return True

if __name__=='__main__':
    changed=refresh(Path(sys.argv[1] if len(sys.argv)>1 else 'catalog/mame-software'))
    Path('/tmp/agm-mame-status.txt').write_text('changed' if changed else 'checked')
