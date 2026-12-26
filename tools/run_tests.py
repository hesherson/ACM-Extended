#!/usr/bin/env python3
"""Run every test in the repository.

    python tools/run_tests.py              the whole suite, six test files' worth at a time (a few minutes)
    python tools/run_tests.py -j 3         the same with three at a time (while Arma or hemtt runs beside it)
    python tools/run_tests.py --part 2/6   only that sixth of it (GitHub gives each part a machine of its own)
    python tools/run_tests.py --list       the test files, in the order they are started

The files are handed out in small groups to whichever worker is free, the biggest first, so no worker waits long at the
end. The logs go to a temporary folder, or to --out. It ends with every failure, and with exit code 1 if there is one.
A worker that dies, runs into the time limit or finds nothing to run counts as a failure: nothing is left out quietly.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def current_selection(root: Path = ROOT) -> list[str]:
    """Every test file there is, as paths from the repository's folder."""
    found = [p for p in (root / "tools").rglob("test_*.py")]
    for addon in sorted((root / "addons").iterdir()):
        for name in ("tools", "tests"):
            if (addon / name).is_dir():
                found += (addon / name).rglob("test_*.py")
    return sorted({p.relative_to(root).as_posix() for p in found})


def share(files: list[str], part: int, parts: int, root: Path = ROOT) -> list[str]:
    """Part 1..parts of the files: every file is in exactly one part, the big ones spread out."""
    if parts < 1 or not 1 <= part <= parts:
        raise ValueError(f"no part {part} of {parts}")
    by_size = sorted(files, key=lambda f: (-(root / f).stat().st_size, f))
    return by_size[part - 1::parts]


def groups(files: list[str], size: int) -> list[list[str]]:
    """The files in groups of `size`, each with some big and some small ones."""
    count = max(1, -(-len(files) // size))
    return [g for g in (files[i::count] for i in range(count)) if g]


def run_group(number: int, files: list[str], out: Path, limit: int, root: Path = ROOT) -> tuple[int, int, str, list[str]]:
    log = out / f"group{number:03d}.txt"
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", f"--rootdir={root}",
               f"--confcutdir={root}",
               "--continue-on-collection-errors", "--durations=5", *files]
    # No bytecode folders, whatever the shell that started this has set: one check of the suite
    # (test_fork_phase97_source_hygiene_gate.py) fails on a __pycache__ folder under addons/.
    quiet = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=limit, env=quiet)
        text, code = done.stdout + done.stderr, done.returncode
    except subprocess.TimeoutExpired as late:
        text, code = f"{late.stdout or ''}\nERROR group {number}: stopped after {limit} s\n", 124
    log.write_text(text, encoding="utf-8")
    failed = sorted({re.sub(r" - .*", "", line) for line in re.findall(r"^(?:FAILED|ERROR) .*", text, re.M)})
    summary = re.findall(r"^\d+ (?:passed|failed|skipped|error).* in .*$", text, re.M)
    if not failed and (code or not summary):
        failed = [f"ERROR group {number}: pytest ended with {code} and {'a' if summary else 'no'} summary, see {log}"]
    return number, code, summary[-1] if summary else "no summary", failed


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-j", "--jobs", type=int, default=6)
    parser.add_argument("--part", default="1/1", help="for example 2/6")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--limit", type=int, default=900, help="seconds for one group")
    parser.add_argument("--list", action="store_true")
    options = parser.parse_args(arguments)
    part, parts = (int(n) for n in options.part.split("/"))
    files = share(current_selection(), part, parts)
    if options.list:
        print("\n".join(files))
        return 0
    if not files:
        print("no test files found")
        return 1
    out = options.out or Path(tempfile.mkdtemp(prefix="acme-tests-"))
    out.mkdir(parents=True, exist_ok=True)
    began, failed, counts = time.time(), [], {}
    work = groups(files, 12)
    with ThreadPoolExecutor(max(1, options.jobs)) as pool:
        for job in as_completed([pool.submit(run_group, n, g, out, options.limit) for n, g in enumerate(work)]):
            number, code, summary, bad = job.result()
            failed += bad
            for amount, word in re.findall(r"(\d+) (passed|failed|skipped|errors?|xfailed|xpassed)", summary):
                counts[word] = counts.get(word, 0) + int(amount)
            if bad:
                print(f"group {number}: {summary}", *(f"  {line}" for line in bad), sep="\n", flush=True)
    print(f"{len(files)} files in {len(work)} groups, {time.time() - began:.0f} s: "
          + ", ".join(f"{n} {word}" for word, n in sorted(counts.items())) + f". Logs: {out}")
    print(f"{len(failed)} failures" if failed else "all passed")
    return 1 if failed or not counts.get("passed") else 0


if __name__ == "__main__":
    raise SystemExit(main())
