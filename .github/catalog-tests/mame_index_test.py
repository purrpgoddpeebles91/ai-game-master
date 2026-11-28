import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'.github/catalog-tools'))
from import_mame import build, key, normalize

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src = root/'input'; src.mkdir()
    template = '''<?xml version="1.0"?>
<!--\nlicense:%s\nSample list with a multiline comment.\n-->
<softwarelist name="example" description="Example">
 <software name="sample"><description>Sample Game</description><year>1993</year><publisher>Sample Publisher</publisher><part name="disk"><dataarea name="rom" size="100"><rom name="sample.bin" size="100" sha1="discard-me"/></dataarea></part></software>
</softwarelist>'''
    (src/'example.xml').write_text(template % 'CC0-1.0')
    (src/'not_cc0.xml').write_text(template % 'OTHER')
    out = root/'out'
    assert build(src, out, 'a'*40) == (1,1,['not_cc0.xml'])
    shard = out/'titles'/f'{key(normalize("Sample Game"))}.json'
    assert json.loads(shard.read_text()) == [['example:sample','Sample Game','1993',['example'],'Sample Publisher']]

root = ROOT/'catalog/mame-software'
manifest = json.loads((root/'index.json').read_text())
assert re.fullmatch(r'[a-f0-9]{40}',manifest['sourceRevision'])
assert set(manifest['keys']) == {p.stem for p in (root/'titles').glob('*.json')}
seen = set()
for prefix in manifest['keys']:
    for ident,title,year,platforms,publisher in json.loads((root/'titles'/f'{prefix}.json').read_text()):
        assert ident not in seen and key(normalize(title)) == prefix
        assert len(platforms) == 1 and platforms[0] in manifest['platforms']
        seen.add(ident)
assert manifest['count'] == len(seen)
print(f'PASS: validated all {len(seen):,} MAME records and verified importer licensing and field limits')
