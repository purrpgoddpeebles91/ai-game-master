"""Bounded third-party directory: named sources, safe link-outs, and no unlicensed adapters."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]
app=(root/"app.js").read_text()
index=(root/"index.html").read_text()
pwa=(root/"pwa.js").read_text()
sw=(root/"sw.js").read_text()

# MobyGames remains a visible manual-search channel, not an API client or imported catalog.
assert "const mobySource={id:'moby',name:'MobyGames'" in app
assert "mobySource,gameyeSource,vgdbSource,romhackingSource,rhpSource,igdbSource,romsfunSource,communitySource,federatedSource" in app
assert "https://www.mobygames.com/search/?q=${encodeURIComponent(federatedState.query)}" in app
assert "'Search MobyGames (external)'" in app
assert 'Manual search only. No MobyGames API calls, scraped records, artwork or video are imported.' in app
assert 'written permission and an authorized server-side integration before any API use' in app
assert 'https://www.mobygames.com/info/terms/' in app

# Each of the user's named sources is presented with its correct scope/status.
for text in (
    "name:'GAMEYE'", "name:'VGDB'", "name:'Romhacking.net'", "name:'Romhack Plaza'", "name:'IGDB'",
    "https://www.gameye.app/", "https://www.vgdb.co/", "https://www.romhacking.net/",
    "https://romhackplaza.org/", "https://api-docs.igdb.com/",
    'no official public metadata API or catalogue-reuse permission was established',
    'No public VGDB API or reuse grant was established',
    'no official public API or blanket catalogue/media reuse grant was established',
    'request an API key from the site owner',
    'confidential OAuth client credentials',
):
    assert text in app, f"missing source scope/limitation: {text}"

# ROMSFUN is disclosed as excluded, with no listing URL/link or imported ROM/content.
assert "const romsfunSource={id:'romsfun',name:'ROMSFUN · excluded',url:null" in app
assert 'Excluded from search and outbound links' in app
assert 'Public availability is not a reuse licence' in app
assert 'https://romsfun.com' not in app

# Existing selected public metadata searches and attribution are retained, not expanded to all sources.
assert 'Title Screen facts are CC BY 4.0; attribution travels with saved listings.' in app
assert 'async function searchWikidataPortable' in app and 'async function searchTitleScreenPortable' in app
assert 'async function searchArchivePortable' in app
assert 'federatedState.standalone?' in app and 'Named external catalogs remain individual links, not merged results.' in app
assert 'MobyGames API calls' in app and 'external database' in app.lower()
# No API endpoints/credentials for restricted sources may run from this static client.
assert not any(x in app for x in ('api.mobygames.com','api.igdb.com','api.rawg.io','api.romhackplaza.org'))

# Ensure the released JavaScript and service worker are cache-busted together.
assert 'app.js?v=104' in index
assert 'pwa.js?v=104' in index
assert "register('sw.js?v=104'" in pwa
assert "const CACHE='agm-shell-v104'" in sw
print('PASS: bounded named source directory; manual/blocked sources are labeled, no unauthorized API or ROM import, v104 assets are cache-busted.')
