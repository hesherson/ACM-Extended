"""Build the mod outside this folder, so that a build never replaces the mod the Arma launcher loads.

    python tools/qa/build.py             a signed release (hemtt release, then tools/sign_release.py)
    python tools/qa/build.py --test      a quick unsigned build (hemtt build)
    python tools/qa/build.py --check     hemtt check only

The launcher loads .hemttout/release and .hemttout/build of this repository, and HEMTT always writes to those two.
So the source, uncommitted changes included, is mirrored to a build folder (M:/ACME-build, or %ACME_BUILD%) and built
there. The next step is printed at the end: tools/qa/install.py puts the release into the launcher's folders.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = Path(os.environ.get('ACME_BUILD', 'M:/ACME-build'))
ACE = Path(os.environ.get('ACE_MEDICAL_TREATMENT_PBO',
    'F:/Program Files (x86)/Steam/steamapps/common/Arma 3/!Workshop/@ace/addons/ace_medical_treatment.pbo'))
MARK = '.acme-build-folder'
KEEP = {'.hemttout', 'z', MARK}


def mirror() -> tuple[int, int]:
    """Copy what changed and remove what is gone. Only ever touches a folder this script made (its mark file)."""
    if BUILD.resolve() == ROOT or ROOT in BUILD.resolve().parents:
        raise SystemExit(f'the build folder must be outside {ROOT}')
    if BUILD.exists() and any(BUILD.iterdir()) and not (BUILD / MARK).is_file():
        raise SystemExit(f'{BUILD} is not a build folder of this script; choose another with ACME_BUILD')
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / MARK).write_text(f'Mirror of {ROOT}, made by tools/qa/build.py. Never edit files here.\n')
    listed = subprocess.run(['git', 'ls-files', '-z', '-co', '--exclude-standard'], cwd=ROOT, capture_output=True, check=True)
    files = {n for n in listed.stdout.decode('utf-8').split('\0') if n and (ROOT / n).is_file()}
    copied = 0
    for name in files:
        a, b = ROOT / name, BUILD / name
        s = a.stat()
        if b.is_file() and b.stat().st_size == s.st_size and b.stat().st_mtime_ns == s.st_mtime_ns:
            continue
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(a, b)
        copied += 1
    removed = 0
    for top in BUILD.iterdir():
        if top.name in KEEP:
            continue
        for p in ([top] if top.is_file() else [q for q in top.rglob('*') if q.is_file()]):
            if p.relative_to(BUILD).as_posix() not in files:
                p.unlink()
                removed += 1
    for d in sorted((p for p in BUILD.rglob('*') if p.is_dir() and p.relative_to(BUILD).parts[0] not in KEEP), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    return copied, removed


def hemtt_running() -> bool:
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq hemtt.exe', '/NH'], capture_output=True, text=True).stdout
    return 'hemtt.exe' in out.lower()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    kind = ap.add_mutually_exclusive_group()
    kind.add_argument('--test', action='store_true')
    kind.add_argument('--check', action='store_true')
    ap.add_argument('--threads', default='4')
    a = ap.parse_args()
    if hemtt_running():
        raise SystemExit('hemtt is already running: two at once pack raw models without an error')
    print('mirrored to %s: %d copied, %d removed' % (BUILD, *mirror()), flush=True)
    if not (BUILD / 'z/ace/addons/medical_treatment/data/ivbag.rvmat').is_file():
        subprocess.run([sys.executable, 'tools/prepare_ace_iv.py', str(ACE)], cwd=BUILD, check=True)
    step = ['check'] if a.check else ['build'] if a.test else ['release', '--no-archive']
    result = subprocess.run(['hemtt', *step, '-t', a.threads], cwd=BUILD)
    if result.returncode:
        return result.returncode
    if a.check:
        return 0
    if a.test:
        print('\nTest build:', BUILD / '.hemttout/build')
        return 0
    subprocess.run([sys.executable, 'tools/sign_release.py'], cwd=BUILD, check=True)
    print('\nSigned release:', BUILD / '.hemttout/release')
    print('Install it with: python tools/qa/install.py --rel', (BUILD / '.hemttout/release').as_posix(), '--install')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
