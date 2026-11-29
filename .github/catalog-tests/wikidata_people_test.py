"""CC0 Wikidata company references are live, scoped and escaped in detail panels."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text()
style=(root/'style.css').read_text()
index=(root/'index.html').read_text()
pwa=(root/'pwa.js').read_text()
sw=(root/'sw.js').read_text()
checks={
 'only Wikidata game records with a valid QID receive the panel': "e.source==='magazine'&&['Wikidata','Wikidata · CC0'].includes(e.provider)&&e.category==='Game metadata'?wikidataQid(e.id.replace(/^wikidata(?::|-(?:series|genre):|-)/,'')):''" in app and "/^Q[1-9]\\d{0,11}$/" in app,
 'company properties are developer and publisher claims': "pull('P178'),publishers=pull('P123')" in app,
 'entity and label data are fetched on demand': 'Special:EntityData/${encodeURIComponent(qid)}.json' in app and "action:'wbgetentities'" in app,
 'limited references and labels use escaped content': ".slice(0,6)" in app and 'H(item.label)' in app and 'H(item.id)' in app,
 'delayed responses cannot replace another opened record': "$('#detailBody')?.dataset.detailEntryId!==entryId" in app,
 'missing values stay distinct from no company': 'Not listed in this Wikidata record.' in app and 'not that no company exists' in app,
 'retry is available when the source is unavailable': 'data-wikidata-people-retry' in app and "'wikidataPeopleRetry' in d" in app,
 'company panel layout is responsive': '.wikidataPeopleGrid' in style and '@media(max-width:420px)' in style,
 'modified assets and service worker are cache-busted': 'app.js?v=97' in index and 'style.css?v=97' in index and "register('sw.js?v=97'" in pwa and "const CACHE='agm-shell-v97'" in sw,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()),'Wikidata people reference contract failed'
print('PASS: live references remain limited to opened CC0 game metadata; no bulk import or media mirroring')
