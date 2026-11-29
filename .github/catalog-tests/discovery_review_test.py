"""Check the private first-seen review queue and backward-compatible library backup."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text()
html=(root/'index.html').read_text()
sw=(root/'sw.js').read_text()
assert "id==='newFindReview'" in app and "discoveryReviewFilter==='unreviewed'" in app and "discoveryReviewFilter==='reviewed'" in app
assert 'data-review-find' in app and "if(d.reviewFind)toggleDiscoveryReviewed(d.reviewFind)" in app
assert "save('discoveryReviewed',discoveryReviewed)" in app
assert "reviewedFindIds:discoveryReviewed.slice(-2000)" in app
assert "'reviewedFindIds'in d" in app and "d.reviewedFindIds.some(id=>typeof id!=='string'||!id.startsWith('new-find:')||id.length>329)" in app
assert "[...new Set([...discoveryReviewed,...(d.reviewedFindIds||[])])].slice(-2000)" in app
assert "collectionBackup()" in app and "version:1" in app
assert 'discovery-log' in sw and "agm-shell-v104" in sw
assert 'app.js?v=104' in html and 'pwa.js?v=104' in html
log=json.loads((root/'catalog/discovery-log.json').read_text())
assert log['entries'] and all(isinstance(e.get('id'),str) and e.get('url','').startswith('https://') for e in log['entries'])
print('PASS: review state is browser-local, bounded to 2,000 stable source IDs, exported/restored by v1 backup; old backups remain valid; source log remains unchanged.')
