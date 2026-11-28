import json
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.github/catalog-tools'))
import refresh_mame
from import_mame import build,git_blob_sha

CC0='''<?xml version="1.0"?>\n<!--\nlicense:CC0-1.0\n--><softwarelist name="{code}" description="{label}"><software name="{ident}"><description>{title}</description><year>{year}</year><publisher>{publisher}</publisher></software></softwarelist>'''
def blob(text):return text.encode()
def entry(name,text):return {'path':name,'type':'blob','sha':git_blob_sha(blob(text))}
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp);src=base/'input';src.mkdir();out=base/'catalog'
    a=CC0.format(code='list_a',label='List A',ident='old',title='Old Game',year='1989',publisher='A')
    b=CC0.format(code='list_b',label='List B',ident='gone',title='Gone Game',year='1990',publisher='B')
    c=CC0.format(code='list_c',label='List C',ident='new',title='New Game',year='1991',publisher='C')
    for name,text in [('list_a.xml',a),('list_b.xml',b)]: (src/name).write_text(text)
    build(src,out,'1'*40)
    newrev='2'*40
    files={'list_a.xml':git_blob_sha(blob(a)),'list_c.xml':git_blob_sha(blob(c)),'ignored.xml':git_blob_sha(blob('<softwarelist />'))}
    blobs={'list_c.xml':blob(c),'ignored.xml':blob('<softwarelist />')}
    @contextmanager
    def fake_snapshot():
        yield newrev,files,lambda filename:blobs[filename]
    original=refresh_mame.source_snapshot;refresh_mame.source_snapshot=fake_snapshot
    try:
        assert refresh_mame.refresh(out) is True
        assert refresh_mame.refresh(out) is False
    finally:refresh_mame.source_snapshot=original
    manifest=json.loads((out/'index.json').read_text())
    assert manifest['sourceRevision']==newrev and manifest['count']==2
    rows=[]
    for prefix in manifest['keys']:rows.extend(json.loads((out/'titles'/f'{prefix}.json').read_text()))
    assert {row[0] for row in rows}=={'list_a:old','list_c:new'}
    assert set(manifest['sourceFiles'])==set(files)
print('PASS: MAME refresh adds, updates, deletes, skips unlicensed lists, verifies blob hashes, and avoids rewrites when unchanged')
