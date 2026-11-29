import json
import sys
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest import TestCase, main

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'catalog-tools'))
from refresh_world import LIMIT, SEED, iso, refresh, write
from platform_index import PAGE_SIZE, build_platform_index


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
            self.assertEqual(json.loads(index.read_text())['platformCounts'], {'Q5': 1})
            self.assertEqual(json.loads((root / 'platforms/Q5/0000.json').read_text())[0][0], 'Q3')
            self.assertEqual(json.loads((root / 'index.json').read_text())['platformCounts'], {'Q5': 1})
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


    def test_platform_pages_are_bounded_and_ordered(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'world'
            records = [[f'Q{i + 1}', f'Title {i:04d}', f'{2000 + i:04d}', ['Q5']] for i in range(PAGE_SIZE * 2 + 1)]
            counts = build_platform_index(root, records)
            self.assertEqual(counts, {'Q5': PAGE_SIZE * 2 + 1})
            for page, expected in enumerate((PAGE_SIZE, PAGE_SIZE, 1)):
                rows = json.loads((root / f'platforms/Q5/{page:04d}.json').read_text())
                self.assertEqual(len(rows), expected)
            first = json.loads((root / 'platforms/Q5/0000.json').read_text())
            second = json.loads((root / 'platforms/Q5/0001.json').read_text())
            self.assertGreaterEqual(first[-1][2], second[0][2])

    def test_historical_windows_are_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'world'
            (root / 'titles').mkdir(parents=True)
            state = Path(folder) / 'state.json'
            write(root / 'index.json', {'count': 0, 'keys': [], 'platforms': {}})
            queries = []

            def empty(query):
                queries.append(query)
                return []

            refresh(root, state, SEED + timedelta(days=30), empty)
            self.assertEqual(len(queries), 4)
            self.assertIn(iso(SEED + timedelta(days=2)), queries[0])
            self.assertNotIn('wikibase:SomeValue', queries[0])
            self.assertIn('wikidata[.]org/entity/Q[1-9][0-9]*', queries[0])
            self.assertEqual(json.loads(state.read_text()), {'cursor':iso(SEED + timedelta(days=8))})


    def test_dense_windows_split_and_timeout_retains_prefix(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'world'
            (root / 'titles').mkdir(parents=True)
            state = Path(folder) / 'state.json'
            write(root / 'index.json', {'count': 0, 'keys': [], 'platforms': {}})
            queries = []

            def busy(query):
                queries.append(query)
                if len(queries) == 1:
                    return [{}] * LIMIT
                if len(queries) == 3:
                    raise TimeoutError('upstream stalled')
                return [row('Q7', 'Saved before timeout')]

            refresh(root, state, SEED + timedelta(days=30), busy)
            self.assertIn(iso(SEED + timedelta(days=1)), queries[1])
            self.assertEqual(json.loads(state.read_text()), {'cursor':iso(SEED + timedelta(days=1))})
            self.assertEqual(json.loads((root / 'index.json').read_text())['count'], 1)


if __name__ == '__main__':
    main()
