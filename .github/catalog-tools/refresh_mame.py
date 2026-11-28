"""Incrementally refresh the MAME CC0 Software Lists metadata."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from import_mame import git_blob_sha
from import_wikidata import key, normalize
from refresh_world import write

MAME_REPOSITORY = 'https://github.com/mamedev/mame.git'
MAX_CHANGED_BYTES = 24_000_000

@contextmanager
def source_snapshot():
    """Fetch Git commit/tree objects only, and lazily read changed XML blobs."""
    with tempfile.TemporaryDirectory() as tmp:
        repo=Path(tmp)/'mame';repo.mkdir()
        subprocess.run(['git','init','-q',str(repo)],check=True,timeout=15)
        subprocess.run(['git','-C',str(repo),'-c','protocol.version=2','fetch','-q','--no-tags','--depth=1','--filter=blob:none',MAME_REPOSITORY,'master'],check=True,timeout=90)
        revision=subprocess.check_output(['git','-C',str(repo),'rev-parse','FETCH_HEAD'],text=True,timeout=10).strip()
        if not re.fullmatch(r'[0-9a-f]{40}',revision):raise ValueError('Invalid MAME commit')
        raw=subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','-z',revision,'--','hash/'],timeout=25)
        files={}
        for record in raw.split(b'\0'):
            if not record:continue
            metadata,path=record.split(b'\t',1)
            _,kind,sha=metadata.decode('ascii').split(' ')
            name=path.decode('utf-8')
            if kind=='blob' and name.startswith('hash/') and re.fullmatch(r'[a-z0-9_]+\.xml',name[5:]):
                files[name[5:]]=sha
        if not files:raise ValueError('MAME software-list tree is empty')
        def read_blob(filename):
            return subprocess.check_output(['git','-C',str(repo),'show',f'{revision}:hash/{filename}'],timeout=35)
        yield revision,files,read_blob

def blob_sha(data):
    return git_blob_sha(data)

def cc0(text):
    header=text.split('<softwarelist',1)[0]
    comments=re.findall(r'<!--(.*?)-->',header,re.S)
    return any(re.search(r'^\s*license:\s*CC0-1\.0\s*$',comment,re.M) for comment in comments)

def parse_xml(filename, data):
    text=data.decode('utf-8-sig')
    if not cc0(text):return None,{}
    doc=ET.fromstring(text)
    if doc.tag!='softwarelist':raise ValueError(f'Unexpected XML root: {filename}')
    code=Path(filename).stem
    if not re.fullmatch(r'[a-z0-9_]+',code):raise ValueError(f'Invalid list name: {filename}')
    platform=' '.join(doc.get('description','').split()) or code
    records={}
    for item in doc.findall('software'):
        ident=f'{code}:{item.get("name", "")}'
        title=' '.join(item.findtext('description','').split())
        if not re.fullmatch(r'[a-z0-9_]{1,64}:[a-z0-9_]{1,64}',ident) or not normalize(title) or ident in records:
            raise ValueError(f'Invalid MAME entry: {ident}')
        records[ident]=[ident,title,item.findtext('year','').strip(),[code],' '.join(item.findtext('publisher','').split())]
    return (code,platform),records

def refresh(catalog):
    manifest=json.loads((catalog/'index.json').read_text())
    old_files=manifest.get('sourceFiles')
    if not isinstance(old_files,dict) or not re.fullmatch(r'[0-9a-f]{40}',manifest.get('sourceRevision','')):
        raise ValueError('MAME snapshot lacks incremental source hashes; rebuild it once before refresh.')
    with source_snapshot() as (new_revision,new_files,read_blob):
        changed={name for name,sha in new_files.items() if old_files.get(name)!=sha}
        deleted=set(old_files)-set(new_files)
        if not changed and not deleted:
            print(f'MAME software lists unchanged at {new_revision}; {manifest["count"]} records retained')
            return False
        if len(changed)>200:raise ValueError(f'MAME has {len(changed)} changed lists; review before importing')
        with tempfile.TemporaryDirectory() as tmp:
            stage=Path(tmp)/'stage';rows=defaultdict(dict);platforms=dict(manifest['platforms'])
            for path in sorted((catalog/'titles').glob('*.json')):
                for row in json.loads(path.read_text()):
                    if len(row)!=5 or row[3][0] not in platforms:raise ValueError('Malformed existing MAME row')
                    rows[row[3][0]][row[0]]=row
            for filename in changed|deleted:
                code=Path(filename).stem
                rows.pop(code,None);platforms.pop(code,None)
                if filename in deleted:continue
                data=read_blob(filename)
                if blob_sha(data)!=new_files[filename]:raise ValueError(f'Upstream hash mismatch: {filename}')
                result,entries=parse_xml(filename,data)
                if result:
                    code,label=result;platforms[code]=label;rows[code]=entries
            titles=defaultdict(list)
            for entries in rows.values():
                for row in entries.values():titles[key(normalize(row[1]))].append(row)
            if not titles:raise ValueError('MAME refresh yielded no records')
            (stage/'titles').mkdir(parents=True)
            for prefix,items in titles.items():write(stage/'titles'/f'{prefix}.json',sorted(items,key=lambda x:(normalize(x[1]),x[0])))
            write(stage/'index.json',{'count':sum(map(len,rows.values())),'keys':sorted(titles),'platforms':platforms,'sourceRevision':new_revision,'sourceFiles':new_files,'skippedXml':[]})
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
            shutil.rmtree(backup)
        print(f'MAME software snapshot refreshed: {loaded} records; {len(platforms)} lists; {len(changed)} changed, {len(deleted)} removed')
        return True

if __name__=='__main__':
    changed=refresh(Path(sys.argv[1] if len(sys.argv)>1 else 'catalog/mame-software'))
    Path('/tmp/agm-mame-status.txt').write_text('changed' if changed else 'checked')
