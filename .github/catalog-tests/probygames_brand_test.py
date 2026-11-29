"""Checks the ProbyGames identity across the complete shared site shell."""
from html.parser import HTMLParser
from pathlib import Path
import json, struct
root=Path(__file__).resolve().parents[2]
html=(root/'index.html').read_text(); manifest=json.loads((root/'manifest.webmanifest').read_text()); css=(root/'magazine.css').read_text(); sw=(root/'sw.js').read_text(); pwa=(root/'pwa.js').read_text(); app=(root/'app.js').read_text(); readme=(root/'README.md').read_text()
assert '<title>ProbyGames — Game Database &amp; Tracker</title>' in html
assert 'ProbyGames<small>GAME DATABASE · TRACKER</small>' in html
assert 'Database' in html and 'Discover' in html and 'My games' in html
assert 'AI GAME MASTER' not in html and 'Cartridge Club' not in html
assert 'Launch ProbyGames from the new Home Screen icon.' in html
assert manifest['name']=='ProbyGames — Game Database & Tracker' and manifest['short_name']=='ProbyGames'
assert 'v=105' in html and 'sw.js?v=105' in pwa and "agm-shell-v105" in sw
assert 'ProbyGames identity' in css
assert 'PROBYGAMES / THE PLAY INDEX' in (root/'magazine.js').read_text()
assert 'PROBYGAMES / WORLD CATALOG' in (root/'world-catalog.js').read_text()
assert 'CARTRIDGE CLUB' not in html and 'CARTRIDGE CLUB' not in (root/'magazine.js').read_text() and 'CARTRIDGE CLUB' not in (root/'world-catalog.js').read_text()
assert 'ProbyGames' in app and 'AI Game Master' not in app
assert readme.startswith('# ProbyGames — Game Database & Tracker')
assert 'direct-competition restriction' in readme and 'does not call MobyGames' in readme
for filename,edge in [('icon-192.png',192),('icon-512.png',512)]:
 data=(root/filename).read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',data[16:24])==(edge,edge)
svg=(root/'icon.svg').read_text(); assert 'aria-label="ProbyGames index mark"' in svg
print('PASS: ProbyGames title/navigation/install metadata, original icons, cache bump and API restriction note')
