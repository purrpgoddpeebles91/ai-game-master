"""Ensure recurring source scans de-duplicate new metadata and preserve a bounded log."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'catalog-tools'))
import refresh


class DiscoveryLog(unittest.TestCase):
    def test_first_seen_rows_are_logged_once(self):
        original = (refresh.ARCHIVE, refresh.FEEDS, refresh.EMUS, refresh.rss, refresh.carts)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                refresh.ARCHIVE = Path(tmp) / 'catalog'
                refresh.FEEDS = [('feed one', 'itch.io', 'https://itch.io/games/newest.xml'),
                                 ('feed two', 'itch.io', 'https://itch.io/games/tag-pico-8.xml')]
                refresh.EMUS = {}
                records = [refresh.row('New Cart', 'PICO-8', 'itch.io', 'https://game.itch.io/new-cart', '2026-11-28'),
                           refresh.row('New Emulator', 'Emulators', 'GitHub Releases', 'https://github.com/test/emu/releases/tag/v1', '2026-11-28')]
                refresh.rss = lambda _spec: records
                refresh.carts = lambda *_args: []  # Other bounded galleries can be unavailable; successful feeds still commit.
                def run():
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        refresh.main()
                run()
                path = refresh.ARCHIVE / 'discovery-log.json'
                log = json.loads(path.read_text())
                self.assertEqual(log['schemaVersion'], 1)
                self.assertEqual({e['id'] for e in log['entries']}, {records[0][0], records[1][0]})
                self.assertTrue(all(e['firstSeen'].endswith('Z') for e in log['entries']))
                run()
                self.assertEqual(len(json.loads(path.read_text())['entries']), 2)
                records.append(refresh.row('New Second Cart', 'TIC-80', 'itch.io', 'https://other.itch.io/cart', '2026-11-28'))
                run()
                log = json.loads(path.read_text())
                self.assertEqual(len(log['entries']), 3)
                self.assertEqual(log['entries'][-1]['title'], 'New Second Cart')
                self.assertEqual(json.loads((refresh.ARCHIVE / 'index.json').read_text())['count'], 3)
                log['entries'] = [{'id': f'old-{i}', 'title': 'Old', 'platform': '', 'provider': '', 'url': 'https://example.org', 'sourceDate': '', 'firstSeen': '2026-01-01T00:00:00Z'} for i in range(2000)]
                path.write_text(json.dumps(log))
                records.append(refresh.row('Newest Cart', 'PICO-8', 'itch.io', 'https://new.itch.io/cart', '2026-11-28'))
                run()
                capped = json.loads(path.read_text())['entries']
                self.assertEqual(len(capped), 2000)
                self.assertEqual(capped[-1]['id'], records[-1][0])
        finally:
            refresh.ARCHIVE, refresh.FEEDS, refresh.EMUS, refresh.rss, refresh.carts = original

    def test_schedule_is_two_hourly_utc(self):
        text = Path(__file__).resolve().parents[1].joinpath('workflows/catalog-pages.yml').read_text()
        self.assertIn("cron: '17 */2 * * *'", text)


class GitHubReleaseFeeds(unittest.TestCase):
    DOLPHIN = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>2609b</title><updated>2026-11-08T01:16:33Z</updated><link rel="alternate" href="https://github.com/dolphin-emu/dolphin/releases/tag/2609b" /></entry></feed>"""
    PPSSPP = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>v1.20.4</title><updated>2026-05-16T12:44:47Z</updated><link rel="alternate" href="https://github.com/hrydgard/ppsspp/releases/tag/v1.20.4" /></entry></feed>"""

    def test_canonical_repositories_and_atom_feed_records(self):
        original_get = refresh.get
        feeds = {
            'https://github.com/dolphin-emu/dolphin/releases.atom': self.DOLPHIN,
            'https://github.com/hrydgard/ppsspp/releases.atom': self.PPSSPP,
        }
        try:
            self.assertEqual(refresh.EMUS['dolphin-emu/dolphin'], 'Dolphin')
            self.assertEqual(refresh.EMUS['hrydgard/ppsspp'], 'PPSSPP')
            self.assertNotIn('PPSSPP/ppsspp', refresh.EMUS)
            refresh.get = lambda url: feeds[url]
            dolphin = refresh.emulator('dolphin-emu/dolphin', 'Dolphin')[0]
            ppsspp = refresh.emulator('hrydgard/ppsspp', 'PPSSPP')[0]
            self.assertEqual(dolphin[1], 'Dolphin 2609b')
            self.assertEqual(dolphin[4], 'https://github.com/dolphin-emu/dolphin/releases/tag/2609b')
            self.assertEqual(dolphin[5], '2026-11-08')
            self.assertEqual(ppsspp[1], 'PPSSPP v1.20.4')
            self.assertEqual(ppsspp[4], 'https://github.com/hrydgard/ppsspp/releases/tag/v1.20.4')
            self.assertEqual(ppsspp[5], '2026-05-16')
        finally:
            refresh.get = original_get

    def test_rejects_release_links_for_another_repository(self):
        original_get = refresh.get
        refresh.get = lambda _url: self.DOLPHIN.replace('dolphin-emu/dolphin/releases/tag/', 'attacker/other/releases/tag/')
        try:
            with self.assertRaisesRegex(ValueError, 'did not match'):
                refresh.emulator('dolphin-emu/dolphin', 'Dolphin')
        finally:
            refresh.get = original_get


if __name__ == '__main__':
    unittest.main()
