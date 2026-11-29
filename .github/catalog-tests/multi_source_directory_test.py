"""The MobyGames channel is a policy-labeled link, never an API scraper."""
from pathlib import Path
app=Path(__file__).resolve().parents[2]/'app.js'
s=app.read_text()
assert "const mobySource={id:'moby',name:'MobyGames'" in s
assert 'mobySource,communitySource,federatedSource' in s
assert 'https://www.mobygames.com/info/api/' in s
assert "https://www.mobygames.com/search/?q=${encodeURIComponent(federatedState.query)}" in s
assert "'Search MobyGames (external)'" in s
assert 'Manual search only. No MobyGames API calls, scraped records, artwork or video are imported.' in s
assert 'https://www.mobygames.com/info/terms/' in s
assert 'written permission and an authorized server-side integration before any API use' in s
assert 'Title Screen facts are CC BY 4.0; attribution travels with saved listings.' in s
assert 'async function searchWikidataPortable' in s and 'async function searchTitleScreenPortable' in s
assert 'async function searchArchivePortable' in s
assert 'federatedState.standalone&&federatedState.query?' in s
# No new Moby, IGDB, or RAWG API access may be wired into the static client by this slice.
assert not any(x in s for x in ('api.mobygames.com','api.igdb.com','api.rawg.io'))
print('PASS: MobyGames is an explicit manual-search-only source; existing bounded public metadata search and attribution remain intact.')
