"""Exercise the source-scoped Wikidata publication metadata importer without network access."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'catalog-tools'))
import refresh_publications as publications


class PublicationIndex(unittest.TestCase):
    def setUp(self):
        self.qids = {
            'Q1': ('Sample Game Magazine', 'Gaming magazine'),
            'Q2': ('Sample Game Comic', 'Gaming comics & manga'),
        }
        self.entities = {
            'Q1': {'descriptions': {'en': {'value': 'video game magazine'}}},
            'Q2': {'descriptions': {'en': {'value': 'comic book series based on a video game'}}},
        }

    def test_builds_metadata_only_wikidata_rows_with_type_tags(self):
        rows = publications.build_rows(self.entities, self.qids)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ['wikidata:Q1', 'Sample Game Magazine', 'Gaming magazine',
                                   publications.PROVIDER, 'https://www.wikidata.org/wiki/Q1', '', 'video game magazine'])
        self.assertEqual(rows[1][2], 'Gaming comics & manga')
        self.assertTrue(all('archive.org' not in row[4] for row in rows))

    def test_refuses_missing_or_reclassified_source_metadata(self):
        with self.assertRaisesRegex(ValueError, 'missing an English description'):
            publications.build_rows({'Q1': self.entities['Q1']}, self.qids)
        wrong = {'Q1': {'descriptions': {'en': {'value': 'video game magazine'}}},
                 'Q2': {'descriptions': {'en': {'value': 'action adventure video game'}}}}
        with self.assertRaisesRegex(ValueError, 'no longer describes'):
            publications.build_rows(wrong, self.qids)

    def test_merges_and_logs_first_seen_rows_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp)
            old = ['legacy:entry', 'Old title', 'Browser / itch.io', 'itch.io',
                   'https://game.itch.io/old', '', '']
            shard = publications.bucket(old)
            (archive / f'{shard}.json').write_text(json.dumps([old]))
            (archive / 'index.json').write_text(json.dumps({'count': 1, 'shards': [shard]}))
            (archive / 'discovery-log.json').write_text(json.dumps({'schemaVersion': 1, 'policy': 'metadata only', 'entries': []}))
            rows = publications.build_rows(self.entities, self.qids)
            total, additions = publications.merge_rows(rows, archive, now='2026-11-28T20:00:00Z')
            self.assertEqual((total, additions), (3, 2))
            log_path = archive / 'discovery-log.json'
            log = json.loads(log_path.read_text())
            self.assertEqual({e['id'] for e in log['entries']}, {'wikidata:Q1', 'wikidata:Q2'})
            self.assertTrue(all(e['firstSeen'] == '2026-11-28T20:00:00Z' for e in log['entries']))
            total, additions = publications.merge_rows(rows, archive, now='2026-11-28T22:00:00Z')
            self.assertEqual((total, additions), (3, 0))
            self.assertEqual(len(json.loads(log_path.read_text())['entries']), 2)

    def test_schedule_keeps_two_hour_interval_and_publication_status(self):
        workflow = Path(__file__).resolve().parents[1].joinpath('workflows/catalog-pages.yml').read_text()
        self.assertIn("cron: '17 */2 * * *'", workflow)
        self.assertIn('refresh_publications.py', workflow)
        self.assertIn('publications=checked', workflow)


if __name__ == '__main__':
    unittest.main()
