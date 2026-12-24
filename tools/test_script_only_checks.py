"""Every check in tools/ that only runs as a script (no test function of its own) runs here, so none is skipped."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("tools", "addons/acm_extended/tools")


def script_only():
    for folder in FOLDERS:
        for path in sorted((ROOT / folder).glob("test_*.py")):
            text = path.read_text(encoding="utf-8", errors="replace")
            if not re.search(r"^\s*(?:async )?def test_|^class .*Test", text, re.M):
                yield path.relative_to(ROOT).as_posix()


SCRIPTS = list(script_only())


def test_the_scripts_are_found():
    assert len(SCRIPTS) > 90


def run_script(script):
    return subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True, text=True, timeout=120)


@pytest.fixture(scope="module")
def runs():
    with ThreadPoolExecutor(4) as pool:
        yield {script: pool.submit(run_script, script) for script in SCRIPTS}


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_check(script, runs):
    run = runs[script].result()
    assert run.returncode == 0, (run.stdout + run.stderr)[-3000:]
