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
 'world-2026-10-30':177686,
 'ifdb-2026-09-01':15747,
 'opengamedb-steam':35222,
 'opengamedb-platforms':12286,
 'fcdb':13502,
 'libretro-j2me':24757,
 'mame-software':142475,
}
for folder,count in expected.items():
 meta=json.loads((root/'catalog'/folder/'index.json').read_text())
 assert meta['count']>=count,(folder,meta['count'])
 actual=sum(len(json.loads((root/'catalog'/folder/'titles'/f'{key}.json').read_text())) for key in meta['keys'])
 assert meta['count']==actual,(folder,meta['count'],actual)
assert all(s in source for s in ['index.json','refresh-status.json','discovery-log.json','not a full-web crawl','no automatic run recorded','Gaming magazine','Gaming comics & manga'])
index=json.loads((root/'catalog/index.json').read_text())
rows=[]
for shard in index['shards']: rows.extend(json.loads((root/'catalog'/f'{shard}.json').read_text()))
assert sum(1 for row in rows if row[3]=='Wikidata · CC0' and row[2] in {'Gaming magazine','Gaming comics & manga'})==22
assert "id==='coverage'" in (root/'app.js').read_text()
assert 'coverage.js?v=69' in html and 'Coverage map' in html and 'New finds' in html and 'Play & reading log' in html
app=(root/'app.js').read_text()
assert "case 'new':void newFinds()" in app and 'normalizeDiscoveryLog' in app and 'newFindSource' in app
assert 'First seen in selected-source log' in app and "e.source==='discovery'?e.provider" in app
log=json.loads((root/'catalog/discovery-log.json').read_text())
assert log['entries'] and all(isinstance(e.get('id'),str) and isinstance(e.get('title'),str) and e.get('url','').startswith('https://') for e in log['entries'])
assert "'coverage.js'" in sw and 'discovery-log' in sw and 'agm-shell-v110' in sw
assert 'v=87' in manifest['icons'][0]['src'] and 'v=87' in manifest['icons'][1]['src']
assert 'sw.js?v=110' in (root/'pwa.js').read_text()
assert "case 'play-log':playLog()" in app and 'normalizeSession' in app and 'collectionBackup' in app
ElementTree.parse(root/'icon.svg')
for size in (192,512):
 data=(root/f'icon-{size}.png').read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n'
 assert int.from_bytes(data[16:20],'big')==size and int.from_bytes(data[20:24],'big')==size
status=json.loads((root/'catalog/refresh-status.json').read_text())
assert status.get('trigger')=='schedule' and status.get('lastAutomaticRun')==status.get('lastRun')
print('PASS: live coverage counts match source manifests; scheduled refresh record, cache assets, route and icon dimensions validated')
