"""Check only the files being updated, without requiring a game shutdown."""
import os
from contextlib import contextmanager


def check_replaceable(path):
    if os.name != "nt":
        return
    import _winapi

    # Ask for DELETE access with all sharing enabled. This opens an existing
    # file without changing it and detects handles that deny replacement.
    try:
        handle = _winapi.CreateFile(str(path), 0x10000, 7, 0, _winapi.OPEN_EXISTING, 0, 0)
    except OSError as exc:
        if exc.winerror in (32, 33, 1224):
            raise locked(path) from exc
        # Let the real operation diagnose unrelated access failures.
    else:
        _winapi.CloseHandle(handle)


def locked(path):
    return RuntimeError(
        f"File locked: {path}. Release the lock and retry. "
        "Close Arma only if it is holding this file."
    )


@contextmanager
def destination(path):
    try:
        yield
    except OSError as exc:
        code = getattr(exc, "winerror", None)
        if code in (32, 33, 1224):
            raise locked(path) from exc
        if code == 5:
            # Replace can report access denied if a reader opened the file
            # after preflight. Distinguish that from an ordinary ACL error.
            check_replaceable(path)
        raise
