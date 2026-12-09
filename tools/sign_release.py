r"""Sign a built release with the one permanent ACME key. Never creates a key.

`hemtt release` no longer signs (see [hemtt.release] in .hemtt/project.toml), so every
release carries the same public key and servers keep one bikey. Run after the build:

    hemtt release --no-archive
    python tools/sign_release.py

The private key stays outside the repository. Its folder is %ACME_SIGNING_DIR%, or
%LOCALAPPDATA%\ACME\signing by default, and holds <name>.biprivatekey and <name>.bikey.
The public key must match the hash pinned in tools/signing_key.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SignError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pinned() -> dict:
    pin = json.loads((ROOT / 'tools/signing_key.json').read_text())
    if set(pin) != {'name', 'bikey_sha256'}:
        raise SignError('tools/signing_key.json must hold exactly name and bikey_sha256.')
    return pin


def key_dir() -> Path:
    custom = os.environ.get('ACME_SIGNING_DIR')
    if custom:
        return Path(custom)
    local = os.environ.get('LOCALAPPDATA')
    if not local:
        raise SignError('Set ACME_SIGNING_DIR to the folder that holds the permanent key.')
    return Path(local) / 'ACME' / 'signing'


def find_tool(name: str) -> Path:
    custom = os.environ.get('ARMA3TOOLS')
    roots = [Path(custom)] if custom else []
    roots += [Path(r'F:\Program Files (x86)\Steam\steamapps\common\Arma 3 Tools'),
              Path(r'C:\Program Files (x86)\Steam\steamapps\common\Arma 3 Tools')]
    for root in roots:
        tool = root / 'DSSignFile' / name
        if tool.is_file():
            return tool
    raise SignError(f'{name} not found. Set ARMA3TOOLS to the Arma 3 Tools folder.')


def sign(release: Path) -> dict:
    pin = pinned()
    name = pin['name']
    keys = key_dir()
    private, public = keys / f'{name}.biprivatekey', keys / f'{name}.bikey'
    if not private.is_file() or not public.is_file():
        raise SignError(f'Permanent key {name} not found in {keys}. Releases are never signed with a new key.')
    if sha256(public) != pin['bikey_sha256']:
        raise SignError(f'{public} is not the pinned {name} key.')
    addons = release / 'addons'
    pbos = sorted(p for p in addons.iterdir() if p.is_file() and p.suffix.casefold() == '.pbo')
    if not pbos:
        raise SignError(f'No PBOs in {addons}. Build first with: hemtt release --no-archive')
    signer, checker = find_tool('DSSignFile.exe'), find_tool('DSCheckSignatures.exe')
    # Only this key's signatures and public key may ship.
    for old in addons.glob('*.bisign'):
        old.unlink()
    out_keys = release / 'keys'
    out_keys.mkdir(exist_ok=True)
    for old in out_keys.iterdir():
        if old.is_file():
            old.unlink()
    for pbo in pbos:
        result = subprocess.run([str(signer), str(private), str(pbo)], text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
        signature = pbo.with_name(f'{pbo.name}.{name}.bisign')
        if result.returncode or not signature.is_file() or signature.stat().st_size == 0:
            raise SignError(f'Signing failed: {pbo.name}\n{result.stdout}')
    shutil.copyfile(public, out_keys / public.name)
    if sha256(out_keys / public.name) != pin['bikey_sha256']:
        raise SignError('Copied public key does not match the pin.')
    result = subprocess.run([str(checker), '-deep', str(addons), str(out_keys)], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1800)
    if result.returncode or any(bad in result.stdout for bad in ('is wrong', 'does not match', 'No signature')):
        raise SignError('Signature check failed:\n' + result.stdout[-2000:])
    hemtt = os.environ.get('HEMTT') or shutil.which('hemtt')
    if hemtt:  # Second, independent check of every signature.
        for pbo in pbos:
            result = subprocess.run([hemtt, 'utils', 'verify', str(pbo), str(out_keys / public.name), '--no-color'],
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
            if result.returncode or 'Verification Failed' in result.stdout:
                raise SignError(f'Signature verification failed: {pbo.name}\n' + result.stdout[-1000:])
    for path in release.rglob('*'):
        if path.suffix.casefold() == '.biprivatekey':
            raise SignError(f'Private key inside the release: {path}')
    return {'key': name, 'pbos': len(pbos), 'release': str(release)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('release', nargs='?', type=Path, default=ROOT / '.hemttout' / 'release')
    args = parser.parse_args(argv)
    try:
        print(json.dumps(sign(args.release.absolute()), indent=2))
    except SignError as error:
        print(f'sign_release: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
