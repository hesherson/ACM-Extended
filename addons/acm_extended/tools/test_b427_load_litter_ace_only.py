"""B427: "Load into nearby litter" is offered only in the ACE interaction menu, not in the ACE medical menu.

mavis, 2026-12-09: "get rid of the Load into nearby litter option in the medical menu and keep that only in the ace menu".
The medical-menu treatment ACME_SKED_StrapIn is gone; the casualty's ACE interaction "Load onto nearby litter or SKED"
(ACE_MainActions >> acme_sked_loadAtHips) keeps its condition, statement and timer (fn_strapNearest.sqf, 10 s, its own
progress bar and kneeling animation) unchanged.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKED = ROOT / "addons" / "acme_sked_ace"
CFG = (SKED / "config.cpp").read_text(encoding="utf-8")
FN = SKED / "functions"


def test_no_medical_menu_entry():
    assert "ace_medical_treatment_actions" not in CFG
    assert "ACME_SKED_StrapIn" not in CFG
    assert "Load into nearby litter" not in CFG
    # nothing else in the mod reads the removed class
    for p in (ROOT / "addons").rglob("*"):
        if p.suffix.lower() in {".sqf", ".hpp", ".cpp", ".xml"} and p.is_file():
            assert "ACME_SKED_StrapIn" not in p.read_text(encoding="utf-8", errors="replace"), p


def test_ace_interaction_entry_unchanged():
    m = re.search(r"class acme_sked_loadAtHips \{(.*?)\n\s*\};", CFG, re.S)
    assert m, "the casualty's ACE interaction entry is missing"
    body = m.group(1)
    assert 'displayName = "Load onto nearby litter or SKED";' in body
    assert 'condition = "[_player, _target] call acme_sked_fnc_canStrapIn";' in body
    assert 'statement = "[_player, [_target] call acme_sked_fnc_findLitter, _target] call acme_sked_fnc_strapNearest";' in body
    assert 'insertChildren = "[_target,_player] call acme_sked_fnc_loadPatientActions";' in body
    # it sits under the casualty's ACE_MainActions, not in a medical menu
    assert CFG.rfind("class ACE_MainActions", 0, m.start()) > CFG.rfind("class ACE_SelfActions", 0, m.start())


def test_strap_in_runs_on_its_own_timer():
    near = (FN / "fn_strapNearest.sqf").read_text(encoding="utf-8")
    assert "call ace_common_fnc_progressBar" in near and "[10, [_player, _patient, _litter, _move, _finishMove]" in near
    stage = (FN / "fn_strapStage.sqf").read_text(encoding="utf-8")
    assert "private _seconds = 10;" in stage
    assert "treatmentTime" not in stage
