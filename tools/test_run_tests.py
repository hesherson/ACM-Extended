"""The test runner leaves nothing out and cannot turn a broken run green."""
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


def test_github_runs_the_same_suite():
    source = (ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
    assert "python tools/run_tests.py -j 4 --part ${{ matrix.part }}/4" in source and "part: [1, 2, 3, 4]" in source
    assert "check --error-on-all" in source and "audit_acme_native_owner_writes.py --strict" in source
