import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'catalog-tools'))
from refresh_opengamedb import validate


def fixture(root, ids, platforms):
    (root / 'titles').mkdir(parents=True, exist_ok=True)
    (root / 'index.json').write_text(json.dumps({'count': len(ids), 'platforms': platforms}))
    (root / 'titles' / '61.json').write_text(json.dumps([[ident, 'a', '', []] for ident in ids]))


with TemporaryDirectory() as path:
    old, new = Path(path)/'a', Path(path)/'b'
    fixture(old, ['1','2'], {'nes':'NES'})
    fixture(new, ['1','2','3'], {'nes':'NES','gb':'Game Boy'})
    validate(old, new)
    for ids, platforms in [(['1','3'], {'nes':'NES'}), (['1','2'], {}), (['1','1','2'], {'nes':'NES'})]:
        fixture(new, ids, platforms)
        try:
            validate(old, new)
        except ValueError:
            pass
        else:
            raise AssertionError((ids,platforms))
print('PASS: OpenGameDB candidate must preserve existing IDs and platforms and have consistent counts')
