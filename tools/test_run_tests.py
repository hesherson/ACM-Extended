"""The test runner leaves nothing out and cannot turn a broken run green."""
import re
from pathlib import Path

import pytest

import run_tests

ROOT = Path(__file__).resolve().parents[1]


def test_every_test_file_is_in_exactly_one_part():
    files = run_tests.current_selection()
    assert "tools/test_run_tests.py" in files and "addons/acm_extended/tools/test_b443c_bvm_carry.py" in files
    assert len(files) == len(set(files)) and all((ROOT / f).is_file() for f in files)
    parts = [run_tests.share(files, n, 4) for n in (1, 2, 3, 4)]
    assert sorted(sum(parts, [])) == files
    assert sorted(sum(run_tests.groups(files, 12), [])) == files
    for wrong in ((0, 4), (5, 4), (1, 0)):
        with pytest.raises(ValueError):
            run_tests.share(files, *wrong)


@pytest.mark.parametrize("source,code,counted", [
    ("def test_ok(): pass\n", 0, 0),
    ("def test_ok(): pass\ndef test_bad(): assert False\n", 1, 1),
    ("import no_such_module_at_all\n", 1, 1),
    ("value = 1\n", 5, 1),                                    # nothing to run
    ("import os\ndef test_dies(): os._exit(0)\n", None, None),  # no summary, whatever the exit code says
])
def test_a_group_that_fails_breaks_or_runs_nothing_is_reported(tmp_path, source, code, counted):
    test = tmp_path / "test_sample.py"
    test.write_text(source, encoding="utf-8")
    _, got, summary, failed = run_tests.run_group(0, [test.name], tmp_path, 60, tmp_path)
    if code is None:
        assert failed and summary == "no summary"
    else:
        assert got == code and len(failed) == counted, (got, failed)


def test_a_group_that_hangs_is_stopped_and_reported(tmp_path):
    test = tmp_path / "test_sample.py"
    test.write_text("import time\ndef test_hangs(): time.sleep(60)\n", encoding="utf-8")
    _, code, _, failed = run_tests.run_group(0, [test.name], tmp_path, 3, tmp_path)
    assert code == 124 and failed


def test_a_run_leaves_no_bytecode_folders(tmp_path, monkeypatch):
    # The shell that starts the suite may or may not tell Python to keep its bytecode to itself. A check of the suite
    # fails on a __pycache__ folder under addons/, so the runner tells every pytest it starts.
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    (tmp_path / "helper_sample.py").write_text("VALUE = 1\n", encoding="utf-8")
    test = tmp_path / "test_sample.py"
    test.write_text("import helper_sample\ndef test_ok(): assert helper_sample.VALUE == 1\n", encoding="utf-8")
    _, code, _, failed = run_tests.run_group(0, [test.name], tmp_path, 60, tmp_path)
    assert code == 0 and not failed
    assert not list(tmp_path.rglob("__pycache__")) and not list(tmp_path.rglob("*.pyc"))


def test_github_runs_the_same_suite():
    source = (ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
    assert "python tools/run_tests.py -j 4 --part ${{ matrix.part }}/4" in source and "part: [1, 2, 3, 4]" in source
    assert "audit_acme_native_owner_writes.py --strict" in source
    # HEMTT with warnings as errors runs inside the suite: that test allows the reports about ACE's own files, which
    # a plain checkout cannot have. The workflow's own HEMTT step therefore stops on errors only.
    strict = (ROOT / "addons/acm_extended/tools/test_release_diagnostics.py").read_text(encoding="utf-8")
    assert '[hemtt, "check", "--error-on-all", "--no-color"]' in strict
    assert 'hemtt.exe" check\n' in source and "--error-on-all" not in source
    # What GitHub's machine needs and the author's PC has anyway: the history in both jobs (tests read older
    # versions of files with git show), every package a test imports, and no program that is not there.
    assert source.count("fetch-depth: 0") == 2 and "soundfile==" in source
    assert not re.search(r"^\s*(unzip|cygpath)\b", source, re.M)
