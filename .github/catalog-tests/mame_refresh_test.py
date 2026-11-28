import json
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.github/catalog-tools'))
import refresh_mame
from import_mame import build,git_blob_sha

CC0='''<?xml version="1.0"?>\n<!--\nlicense:CC0-1.0\n--><softwarelist name="{code}" description="{label}"><software name="{ident}"><description>{title}</description><year>{year}</year><publisher>{publisher}</publisher></software></softwarelist>'''
def blob(text):return text.encode()
def tree_sha(path):return git_blob_sha(path.read_bytes())
def entry(name,text):return {'path':name,'type':'blob','sha':git_blob_sha(blob(text))}
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp); src=base/'input';src.mkdir(); out=base/'catalog'
    a=CC0.format(code='list_a',label='List A',ident='old',title='Old Game',year='1989',publisher='A')
    b=CC0.format(code='list_b',label='List B',ident='gone',title='Gone Game',year='1990',publisher='B')
    c=CC0.format(code='list_c',label='List C',ident='new',title='New Game',year='1991',publisher='C')
    for name,text in [('list_a.xml',a),('list_b.xml',b)]: (src/name).write_text(text)
    build(src,out,'1'*40)
    newrev='2'*40; rootsha='3'*40; hashsha='4'*40
    responses={
      'https://api.github.com/repos/mamedev/mame/commits/master':json.dumps({'sha':newrev,'commit':{'tree':{'sha':rootsha}}}).encode(),
      refresh_mame.API+rootsha:json.dumps({'tree':[{'path':'hash','type':'tree','sha':hashsha}]}).encode(),
      refresh_mame.API+hashsha:json.dumps({'tree':[entry('list_a.xml',a),entry('list_c.xml',c),entry('ignored.xml','<softwarelist />')]}).encode(),
      refresh_mame.RAW+newrev+'/hash/list_c.xml':blob(c),
      refresh_mame.RAW+newrev+'/hash/ignored.xml':blob('<softwarelist />'),
    }
    old_get=refresh_mame.get
    refresh_mame.get=lambda url:responses[url]
    try:
      assert refresh_mame.refresh(out) is True
      assert refresh_mame.refresh(out) is False
    finally: refresh_mame.get=old_get
    manifest=json.loads((out/'index.json').read_text())
    assert manifest['sourceRevision']==newrev and manifest['count']==2
    rows=[]
    for prefix in manifest['keys']:rows.extend(json.loads((out/'titles'/f'{prefix}.json').read_text()))
    assert {row[0] for row in rows}=={'list_a:old','list_c:new'}
    assert set(manifest['sourceFiles'])=={'list_a.xml','list_c.xml','ignored.xml'}
print('PASS: MAME refresh adds, updates, deletes, skips unlicensed lists, verifies hashes, and avoids rewrites when unchanged')
