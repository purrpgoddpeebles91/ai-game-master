import io, json, sys, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'catalog-tools'))
from refresh_ifdb import EXPORT, LISTING, check, latest


def page(*dates):
    return ''.join(f'<a href="/if-archive/info/ifdb/ifdb-archive-{d}.zip">export</a>' for d in dates).encode()


def dump(*rows):
    out=io.BytesIO()
    with ZipFile(out,'w') as z:
        values=['('+','.join([repr(id),repr(title)]+['NULL']*24)+')' for id,title in rows]
        z.writestr('ifdb-archive.sql','INSERT INTO `games` VALUES '+','.join(values)+';\n')
    return out.getvalue()


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/'titles').mkdir(); (self.root/'titles'/'old.json').write_text('[]')
        self.index=self.root/'index.json'; self.index.write_text(json.dumps({'date':'2026-09-01','count':2}))

    def test_no_download_when_current(self):
        def fetch(url, limit):
            self.assertEqual(url,LISTING)
            return page('20260901','20260601')
        self.assertFalse(check(self.root,fetch))
        self.assertTrue((self.root/'titles'/'old.json').exists())

    def test_update(self):
        data={LISTING:page('20260901','20261001'),EXPORT+'ifdb-archive-20261001.zip':dump(('abc','Zork'),('def','Dune'))}
        self.assertTrue(check(self.root,lambda u,n:data[u]))
        self.assertEqual(json.loads(self.index.read_text())['date'],'2026-10-01')
        self.assertFalse((self.root/'titles'/'old.json').exists())
        self.assertEqual(json.loads((self.root/'titles'/'7a-6f.json').read_text())[0][1],'Zork')

    def test_invalid_and_shrunken_exports_do_not_replace(self):
        for bad in (b'not a zip', dump(('abc','Zork'))):
            with self.assertRaises(Exception):
                check(self.root,lambda u,n:page('20261001') if u==LISTING else bad)
            self.assertEqual(json.loads(self.index.read_text())['date'],'2026-09-01')
            self.assertTrue((self.root/'titles'/'old.json').exists())

    def test_ignores_unrecognized_links(self):
        with self.assertRaises(ValueError): latest(b'<a href="https://example.org/ifdb-archive-20261001.zip">not official</a>')

if __name__=='__main__': unittest.main()
