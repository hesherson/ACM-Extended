"""Install a signed release into the two folders the Arma launcher loads: .hemttout/release and .hemttout/build.

    python tools/qa/install.py --rel <release folder>                          show what would change
    python tools/qa/install.py --rel <release folder> --install                install the whole release
    python tools/qa/install.py --rel <release folder> --addons core,gui --install   only these addons

Only files that differ are replaced. Each one is backed up first (default M:/ACME-archive/install-backups, or
--backups), staged beside its destination, swapped in, and checked by hash; any error puts every file back. Nothing
is ever deleted: a file that is installed but not in the release is reported and left alone.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from file_locks import check_replaceable, destination      # noqa: E402

INSTALL = Path(os.environ.get('ACME_INSTALL', 'F:/ArmA 3 Mod Workshop/ACM-Extended'))
TARGETS = (INSTALL / '.hemttout/release', INSTALL / '.hemttout/build')
KEY = 'ACME_mavis'


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def release_files(rel: Path, addons: list[str]) -> list[str]:
    if addons:
        return [f'addons/ACM_{a}.pbo{s}' for a in addons for s in ('', f'.{KEY}.bisign')]
    files = sorted(p.relative_to(rel).as_posix() for p in (rel / 'addons').glob('ACM_*.pbo*'))
    return files + [f'keys/{KEY}.bikey', 'mod.cpp', 'logo.paa', 'logo_small.paa']


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rel', type=Path, required=True)
    ap.add_argument('--addons', default='')
    ap.add_argument('--label', default='install')
    ap.add_argument('--note', default='')
    ap.add_argument('--backups', type=Path, default=Path('M:/ACME-archive/install-backups'))
    ap.add_argument('--install', action='store_true')
    a = ap.parse_args()
    files = release_files(a.rel, [x for x in a.addons.split(',') if x])
    new = {f: digest(a.rel / f) for f in files}
    pbos = [f for f in files if f.endswith('.pbo')]
    unsigned = [f for f in pbos if f + f'.{KEY}.bisign' not in new]
    if unsigned:
        raise SystemExit(f'not signed with {KEY}: {unsigned}')
    entries = []
    for t in TARGETS:
        for f in files:
            d = t / f
            old = digest(d) if d.is_file() else None
            if old != new[f]:
                if d.is_file():
                    check_replaceable(d)
                entries.append(dict(n=len(entries), file=f, dest=str(d), old=old, new=new[f]))
        extra = sorted(p.name for p in (t / 'addons').glob('*') if p.is_file() and f'addons/{p.name}' not in new) if not a.addons else []
        if extra:
            print('not in this release, left alone in', t, extra)
    print(f'{len(files)} files in the release, {len(entries)} to replace')
    for e in entries:
        print('  ', e['dest'], 'new file' if e['old'] is None else '')
    if not a.install or not entries:
        return 0
    ident = f"{time.strftime('%Y%m%d-%H%M%S')}-{a.label}-{uuid.uuid4().hex[:8]}"
    run = a.backups / ident
    (run / 'files').mkdir(parents=True)
    journal = dict(id=ident, note=a.note, source=str(a.rel), state='BACKING_UP', entries=entries)
    save = lambda: (run / 'journal.json').write_text(json.dumps(journal, indent=1), encoding='utf-8')     # noqa: E731
    save()
    done = []
    try:
        for e in entries:
            if e['old']:
                b = run / 'files' / str(e['n'])
                shutil.copy2(e['dest'], b)
                assert digest(b) == e['old'], b
                e['backup'] = str(b)
        journal['state'] = 'REPLACING'
        save()
        for e in entries:
            staged = Path(e['dest'] + '.staged')
            staged.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a.rel / e['file'], staged)
            assert digest(staged) == e['new'], staged
            with destination(e['dest']):
                os.replace(staged, e['dest'])
            done.append(e)
        bad = [e['dest'] for e in entries if digest(Path(e['dest'])) != e['new']]
        assert not bad, bad
        journal['state'] = 'VERIFIED'
        save()
    except BaseException as error:
        for e in done:
            if e.get('backup'):
                shutil.copy2(e['backup'], e['dest'])
            else:
                Path(e['dest']).unlink(missing_ok=True)
        journal['state'] = f'ROLLED_BACK: {error!r}'
        save()
        raise
    print('VERIFIED', len(entries), 'files; backup and journal in', run)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
