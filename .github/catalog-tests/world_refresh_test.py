import json
import sys
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest import TestCase, main

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'catalog-tools'))
from refresh_world import SEED, iso, refresh, write


def entity(q):
    return {'value': 'http://www.wikidata.org/entity/' + q}


def row(q, label, platforms=''):
    return {'g': entity(q), 'label': {'value': label}, 'platforms': {'value': platforms}}


class WorldRefresh(TestCase):
    def test_merge_and_failed_window(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'world'
            (root / 'titles').mkdir(parents=True)
            state = Path(folder) / 'state.json'
            index = root / 'index.json'
            write(index, {'count': 2, 'keys': ['61-6c', '75-6e'], 'platforms': {'Q4': 'Old Platform'}})
            write(root / 'titles/61-6c.json', [['Q1','Alpha','',['Q4']]])
            write(root / 'titles/75-6e.json', [['Q2','Untouched','',[]]])

            def good(query):
                if 'SELECT ?p' in query:
                    return [{'p': entity('Q5'), 'label': {'value': 'New Platform'}}]
                return [row('Q1','Beta'), row('Q3','Gamma', entity('Q5')['value'])]

            refresh(root, state, SEED + timedelta(hours=3), good)
            self.assertEqual(json.loads(state.read_text()), {'cursor':iso(SEED + timedelta(hours=1))})
            self.assertFalse((root / 'titles/61-6c.json').exists())
            self.assertEqual(json.loads((root / 'titles/62-65.json').read_text())[0][0], 'Q1')
            self.assertEqual(json.loads((root / 'titles/67-61.json').read_text())[0][0], 'Q3')
            self.assertEqual(json.loads(index.read_text())['count'], 3)
            self.assertEqual(json.loads(index.read_text())['platforms']['Q5'], 'New Platform')
            self.assertIn('Untouched', (root / 'titles/75-6e.json').read_text())
            unchanged = {p:p.read_bytes() for p in root.rglob('*.json')}
            refresh(root, state, SEED + timedelta(hours=4), good)
            self.assertEqual(unchanged, {p:p.read_bytes() for p in root.rglob('*.json')})
            before = state.read_bytes()

            def missing_label(query):
                return [] if 'SELECT ?p' in query else [row('Q7','New', entity('Q8')['value'])]

            with self.assertRaises(ValueError):
                refresh(root, state, SEED + timedelta(hours=5), missing_label)
            self.assertEqual(before, state.read_bytes())
            self.assertEqual(unchanged, {p:p.read_bytes() for p in root.rglob('*.json')})


if __name__ == '__main__':
    main()
