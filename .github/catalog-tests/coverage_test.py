"""Validate that the live coverage console stays tied to published manifests and honest limits."""
import json
from pathlib import Path
from xml.etree import ElementTree

root=Path(__file__).resolve().parents[2]
source=(root/'coverage.js').read_text()
html=(root/'index.html').read_text()
sw=(root/'sw.js').read_text()
manifest=json.loads((root/'manifest.webmanifest').read_text())
expected={
 'world-2026-10-30':177658,
 'ifdb-2026-09-01':15747,
 'opengamedb-steam':35222,
 'opengamedb-platforms':12286,
 'fcdb':13502,
 'libretro-j2me':24757,
 'mame-software':142475,
}
for folder,count in expected.items():
 meta=json.loads((root/'catalog'/folder/'index.json').read_text())
 assert meta['count']==count,(folder,meta['count'])
assert all(s in source for s in ['index.json','refresh-status.json','discovery-log.json','not a full-web crawl','no automatic run recorded','Gaming magazine','Gaming comics & manga'])
index=json.loads((root/'catalog/index.json').read_text())
rows=[]
for shard in index['shards']: rows.extend(json.loads((root/'catalog'/f'{shard}.json').read_text()))
assert sum(1 for row in rows if row[3]=='Wikidata · CC0' and row[2] in {'Gaming magazine','Gaming comics & manga'})==22
assert "id==='coverage'" in (root/'app.js').read_text()
assert 'coverage.js?v=66' in html and 'Coverage map' in html
assert "'coverage.js'" in sw and 'discovery-log' in sw and 'agm-shell-v66' in sw
assert 'v=66' in manifest['icons'][0]['src'] and 'v=66' in manifest['icons'][1]['src']
ElementTree.parse(root/'icon.svg')
for size in (192,512):
 data=(root/f'icon-{size}.png').read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n'
 assert int.from_bytes(data[16:20],'big')==size and int.from_bytes(data[20:24],'big')==size
status=json.loads((root/'catalog/refresh-status.json').read_text())
assert status.get('trigger')=='workflow_dispatch' and status.get('lastAutomaticRun') is None
print('PASS: live coverage counts match source manifests; refresh caveat, cache assets, route and icon dimensions validated')
