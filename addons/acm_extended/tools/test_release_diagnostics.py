"""Run the real HEMTT parser/linter so successful packaging cannot hide code warnings."""
import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[3]

# Models may point at textures and materials inside ACE, a required mod that supplies them at run time.
# HEMTT cannot see another mod's files, so it reports them as missing. Only a report whose every listed
# path is under \z\ace\ is dropped; any other diagnostic still fails.
EXTERNAL_ACE_FILES = re.compile(
    r"^\s*warning\[BBE[45]\]: \S+ is missing \d+ (?:textures?|materials?):\n(?:[ \t]+\\z\\ace\\\S+\n)+",
    re.M,
)


def test_external_filter_only_drops_ace_dependency_reports():
    ace = ("warning[BBE4]: /addons/a/models/bag.p3d is missing 1 texture:\n"
           "  \\z\\ace\\addons\\medical_treatment\\data\\ivbag_blood_500ml_ca.paa\n\n")
    own = ("warning[BBE4]: /addons/a/models/bag.p3d is missing 1 texture:\n"
           "  \\x\\ACM\\addons\\a\\data\\gone_co.paa\n\n")
    mixed = ("warning[BBE4]: /addons/a/models/bag.p3d is missing 2 textures:\n"
             "  \\z\\ace\\addons\\medical_treatment\\data\\ivbag_blood_500ml_ca.paa\n"
             "  \\x\\ACM\\addons\\a\\data\\gone_co.paa\n\n")
    assert "warning" not in EXTERNAL_ACE_FILES.sub("", ace)
    assert "warning" in EXTERNAL_ACE_FILES.sub("", own)
    assert "gone_co.paa" in EXTERNAL_ACE_FILES.sub("", mixed)


def test_hemtt_check_has_no_code_diagnostics():
    hemtt = os.environ.get("HEMTT") or shutil.which("hemtt")
    if not hemtt:
        pytest.skip("HEMTT is required for release diagnostics")

    result = subprocess.run(
        [hemtt, "check", "--error-on-all", "--no-color"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    diagnostics = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout + result.stderr).replace("\r\n", "\n")
    remaining, dropped = EXTERNAL_ACE_FILES.subn("", diagnostics)
    assert result.returncode == 0 or dropped, diagnostics
    # Some HEMTT commands can emit diagnostics while returning zero. Check the text as well.
    assert not re.search(r"^\s*(?:error|warning)(?:\[[^\]]+\])?:", remaining, re.M | re.I), diagnostics
