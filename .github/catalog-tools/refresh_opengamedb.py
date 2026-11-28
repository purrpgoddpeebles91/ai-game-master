"""Check upstream for newer Steam and Console & PC CSV exports as one transaction."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

REPO = 'https://github.com/karlforshaw/opengamedb'
SHELVES = {'steam': Path('catalog/opengamedb-steam'), 'retro': Path('catalog/opengamedb-platforms')}
TOOLS = Path(__file__).resolve().parent


def manifest(root):
    return json.loads((root / 'index.json').read_text(encoding='utf-8'))


def listing_ids(root):
    return {row[0] for path in (root / 'titles').glob('*.json') for row in json.loads(path.read_text(encoding='utf-8'))}


def validate(previous, candidate):
    old, new = manifest(previous), manifest(candidate)
    if set(old['platforms']) - set(new['platforms']):
        raise ValueError('Upstream removed an indexed platform; manual review required')
    old_ids, new_ids = listing_ids(previous), listing_ids(candidate)
    if not new_ids or len(new_ids) != new['count'] or not old_ids <= new_ids:
        raise ValueError('Upstream removed or changed listing identities; manual review required')


def main():
    req = Request('https://api.github.com/repos/karlforshaw/opengamedb/git/ref/heads/master', headers={'User-Agent':'AI-Game-Master-Catalog/1.0'})
    if os.getenv('AGM_GITHUB_TOKEN'):
        req.add_unredirected_header('Authorization', 'Bearer ' + os.environ['AGM_GITHUB_TOKEN'])
    with urlopen(req, timeout=25) as res:
        revision = json.loads(res.read(65537))['object']['sha']
    if not re.fullmatch(r'[a-f0-9]{40}', revision):
        raise ValueError('Unexpected OpenGameDB revision')
    if all(manifest(root)['sourceRevision'] == revision for root in SHELVES.values()):
        print('OpenGameDB revision unchanged; Steam and Console & PC retained.'); return
    run = lambda *args: subprocess.run(args, check=True, timeout=85)
    with TemporaryDirectory(dir='catalog', prefix='.opengamedb-') as directory:
        temp = Path(directory); source = temp / 'upstream'
        run('git', 'clone', '-q', '--depth=1', '--single-branch', '--branch', 'master', REPO+'.git', str(source))
        if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip() != revision:
            raise ValueError('OpenGameDB revision changed during fetch; retry next run')
        expected = Path('OPENGAMEDB-LICENSE.md').read_text(encoding='utf-8').strip()
        license_files = [p for p in source.glob('LICENSE*') if p.is_file() and not p.is_symlink()]
        if not any(p.read_text(encoding='utf-8').strip() == expected for p in license_files):
            raise ValueError('OpenGameDB license changed; manual review required')
        if any(p.is_symlink() or p.stat().st_size > 64*1024**2 for p in source.glob('*.csv')):
            raise ValueError('Unexpected OpenGameDB source file')
        run(sys.executable, str(TOOLS/'import_opengamedb_steam.py'), str(source/'steam.csv'), str(temp/'steam'), revision)
        run(sys.executable, str(TOOLS/'import_opengamedb_platforms.py'), str(source), str(temp/'retro'), revision)
        for shelf, path in SHELVES.items():
            validate(path, temp/shelf)
        moved = []
        try:
            for shelf, path in SHELVES.items():
                backup = temp / f'prior-{shelf}'
                path.rename(backup)
                moved.append((shelf, path, backup))
                (temp / shelf).rename(path)
        except OSError:
            for shelf, path, backup in reversed(moved):
                if path.exists():
                    path.rename(temp / shelf)
                backup.rename(path)
            raise
    print('Validated and updated both OpenGameDB indexes.')


if __name__ == '__main__':
    main()
