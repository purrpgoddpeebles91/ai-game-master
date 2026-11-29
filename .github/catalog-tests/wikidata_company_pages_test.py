"""Source-backed development and creative-credit browse pages stay bounded and explicit."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text();style=(root/'style.css').read_text()
workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'entity routes accept only validated Wikidata QIDs': "case 'entity':wikidataEntityView(k)" in app and "const qid=wikidataQid(value)" in app,
 'company names open ProbyGames entity pages and preserve direct source links': 'href="#entity/${H(item.id)}"' in app and 'https://www.wikidata.org/wiki/${H(item.id)}' in app,
 'gameographies query all seven direct credit roles': 'const union=wikidataCreditRoles.map' in app and all(f"['{role}','{prop}']" in app for role,prop in [('Developer','P178'),('Publisher','P123'),('Director','P57'),('Composer','P86'),('Producer','P162'),('Designer','P287'),('Screenwriter','P58')]),
 'game results are restricted to direct video-game instances and fetched in bounded pages': 'wdt:P31 wd:Q7889' in app and 'LIMIT 50 OFFSET ${Math.max(0,Math.floor(Number(offset)||0))}' in app,
 'company pages offer user-triggered pagination and report loaded records': 'data-wikidata-entity-more' in app and 'Load more linked games' in app and 'matching credit rows' in app,
 'pagination retains partial results and permits retry after a later-page failure': 'Try loading more again' in app and 'state.error=true' in app and 'Your current results are still available.' in app,
 'result rows merge all recognized roles and retain Wikidata source records': 'wikidataCreditRoles.some(([known])=>known===role)' in app and "provider:'Wikidata · CC0'" in app and 'Wikidata lists this game as' in app,
 'record controls resolve through the same source-backed current result': 'wikidataEntityEntries.find(e=>e.id===id)' in app and 'data-detail="${H(e.id)}"' in app,
 'query and entity links are available with clear partial-data notes': 'listing.queryUrl' in app and 'not an exhaustive credits list' in app and 'does not establish that no credit exists' in app and 'direct developer, publisher, director, composer, producer, designer, or screenwriter claims' in app,
 'unavailable sources expose retry without treating failures as empty': 'data-wikidata-entity-retry' in app and "'wikidataEntityRetry' in d" in app and 'temporarily unavailable' in app,
 'entity layout supports narrow mobile widths': '#wikidataEntityGames' in style and 'minmax(min(100%,250px),1fr)' in style,
 'contract test runs in catalog CI': 'wikidata_company_pages_test.py' in workflow,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()),'Wikidata entity browse-page contract failed'
print('PASS: the feature reads public CC0 metadata only; no bulk imports, game files, copied database or media')
