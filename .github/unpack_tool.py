"""Unpack downloaded tool archives into one folder, without their inner folders, and print that folder.

    python .github/unpack_tool.py <folder> <zip> [<zip> ...]

For the checks on GitHub: its Windows machines have no unzip, and Python is set up in every job before this runs.
"""
import sys
import zipfile
from pathlib import Path, PurePosixPath


def main(arguments: list[str]) -> int:
    if len(arguments) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(arguments[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for archive in arguments[1:]:
        with zipfile.ZipFile(archive) as packed:
            for item in packed.infolist():
                if not item.is_dir():
                    (out / PurePosixPath(item.filename).name).write_bytes(packed.read(item))
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
