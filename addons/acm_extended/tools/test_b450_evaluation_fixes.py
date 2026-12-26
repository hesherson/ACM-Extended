"""v1.4.1.2: small faults found by reading the whole source before release (2026-12-24).

Where a rule can be run, it runs in SQF-VM (skipped without it); the rest checks what the files say.
"""
import re
from pathlib import Path

import pytest

from test_menu_death_lifecycle import adapt, execute, read

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / "addons/acm_extended/functions"
SKED = ROOT / "addons/acme_sked_ace"


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


# --- blood loss arrest settings ------------------------------------------------------------------------------

def macro(name):
    lines = [l for l in text("addons/main/script_macros.hpp").splitlines() if l.startswith(f"#define {name} ")]
    assert len(lines) == 1, name
    return lines[0].split(name + " ", 1)[1]


@pytest.mark.parametrize("chance,threshold,custom", [
    (1, 0.4, "false"), (1, 0.397, "false"), (0.996, 0.4, "false"), (0.9, 0.4, "true"), (1, 0.38, "true"), (1, 0.42, "true")])
def test_a_slider_dragged_back_to_its_default_is_the_default(chance, threshold, custom):
    code = macro("ACM_CUSTOM_BLOOD_LOSS_ARREST")
    for name in ("ACM_BLOOD_LOSS_CHANCE", "ACM_BLOOD_LOSS_THRESHOLD"):
        code = code.replace(name, macro(name))
    code = re.sub(r"QEGVAR\(circulation,(\w+)\)", r'"ACM_circulation_\1"', code)
    execute(f'''
        missionNamespace setVariable ["ACM_circulation_bloodLossArrestChance",{chance}];
        missionNamespace setVariable ["ACM_circulation_bloodLossArrestThreshold",{threshold}];
        [{code} isEqualTo {custom},"custom rules used for the wrong settings"] call _check;
    ''')


# --- dismantling a prepared set ------------------------------------------------------------------------------

@pytest.mark.parametrize("expired,warmer,expected", [
    ("false", "", '["ACME_IVLine","ACME_BloodBag_O_500"]'),
    ("true", "", '["ACME_IVLine","ACME_SpoiledBlood_500"]'),
    ("false", "quantum:1", '["ACME_IVLine","ACME_BloodBag_O_500","ACME_BloodWarmer"]')])
def test_a_set_comes_apart_into_what_it_holds(expired, warmer, expected):
    execute('''
        ACME_fnc_bloodUseRow={''' + expired + '''};
        ACME_fnc_bloodSpoiledClass={"ACME_SpoiledBlood_500"};
        private _parts={''' + adapt(read("preparedDismantleParts")) + '''};
        private _set=["set:1","ACME_BloodBag_O_500","BloodBag","","","","",false,"blood",0,0,"","","","''' + warmer + '''"];
        private _got=[_set,[]] call _parts;
        [_got isEqualTo ''' + expected + ''',"the wrong parts came back"] call _check;
    ''')


def test_a_lost_dismantle_request_does_not_lock_the_button():
    start = (EXT / "fn_preparedDismantle.sqf").read_text(encoding="utf-8")
    assert '{diag_tickTime < (_medic getVariable ["ACME_preparedDismantleUntil",1e10])}) exitWith {};' in start
    assert '_medic setVariable ["ACME_preparedDismantleUntil",diag_tickTime + 15];' in start
    update = (EXT / "fn_updateTransfusionControls.sqf").read_text(encoding="utf-8")
    assert '|| {diag_tickTime >= (ACE_player getVariable ["ACME_preparedDismantleUntil",1e10])}' in update


# --- IV line -------------------------------------------------------------------------------------------------

def test_loading_into_a_vehicle_never_pulls_the_iv():
    snap = (EXT / "fn_ivLineSnap.sqf").read_text(encoding="utf-8")
    guard = snap.index("if (!isNull ([_patient] call ACME_fnc_patientVehicle)) exitWith {0};")
    for act in ("ACME_fnc_ivAccessoryUnplug", "ACM_circulation_fnc_setIVLocal", "ACME_fnc_ivFieldTransition"):
        assert guard < snap.index(act), act


# --- gloves --------------------------------------------------------------------------------------------------

def test_every_torn_glove_is_loaded_and_every_blood_stage_is_listed():
    build = text("tools/build_exam_gloves.py")
    tears = int(re.search(r"^TEAR_STAGES = (\d+)", build, re.M).group(1))
    stages = int(re.search(r"^STAGES = (\d+)", build, re.M).group(1))
    warm = text("addons/acme_gloves/functions/fn_examGlovesPostInit.sqf")
    assert f'for "_tear" from 0 to {tears - 1} do' in warm
    base = text("addons/acme_gloves/config.cpp").split("class ACME_ExamGloves_Base: None {", 1)[1]
    row = re.search(r"hiddenSelectionsTextures\[\] = \{([^}]*)\}", base).group(1)
    assert len(re.findall(r"exam_glove_blue_\d_co\.paa", row)) == stages
    assert "ACME_examGloves_holds" in text("addons/acme_gloves/functions/fn_examGlovesOff.sqf")


# --- litters -------------------------------------------------------------------------------------------------

def test_every_sked_function_has_a_file_and_every_file_a_class():
    config = (SKED / "config.cpp").read_text(encoding="utf-8")
    block = config.split("class CfgFunctions", 1)[1].split("class CfgRemoteExec", 1)[0]
    names = {n.lower() for n in re.findall(r"class (\w+) \{\};", block)}
    files = {p.stem[3:].lower() for p in (SKED / "functions").glob("fn_*.sqf")}
    assert names == files, (names - files, files - names)


def test_a_lost_vehicle_and_a_broken_strap_in_are_settled_by_the_server():
    post = (SKED / "XEH_postInit.sqf").read_text(encoding="utf-8")
    assert "[_x, _vehicle] call acme_sked_fnc_srvVehicleLost;" in post
    for name in ("srvVehicleLost", "srvStrapAbort"):
        assert "if (!isServer" in (SKED / f"functions/fn_{name}.sqf").read_text(encoding="utf-8")


# --- airway --------------------------------------------------------------------------------------------------

def test_a_surgical_airway_is_marked_for_its_whole_length_and_freed_when_the_medic_leaves():
    body = text("addons/airway/functions/fnc_establishSurgicalAirway.sqf")
    taken = body.index("_patient setVariable [QGVAR(SurgicalAirway_InProgress), true, true];")
    marked = body.index('["mark", _medic, _patient, "surgical airway", 1800] call ACME_fnc_airwayConflict;')
    freed = body.index("_patient setVariable [QGVAR(SurgicalAirway_InProgress), false, true];")
    unmarked = body.index('["mark", _medic, _patient, "surgical airway", -1] call ACME_fnc_airwayConflict;')
    assert taken < marked < freed < unmarked
    # the airway addon owns its own mark; Extended only says that the provider is gone
    assert "[QGVAR(surgicalAirwayAbandoned), {" in text("addons/airway/XEH_postInit.sqf")
    runtime = (EXT / "fn_registerAirwayConflictRuntime.sqf").read_text(encoding="utf-8")
    assert '"ACM_airway_surgicalAirwayAbandoned"' in runtime and "SurgicalAirway_InProgress" not in runtime


# --- one trigger for every slider --------------------------------------------------------------------------------

def test_a_concussion_stays_below_the_lowest_trigger():
    handle = (EXT / "fn_tbiHandle.sqf").read_text(encoding="utf-8")
    line = handle[handle.index("private _firstTrigger = "):handle.index("private _firstTrigger = ") + 420]
    for name in ("ACME_tbi_cushingICP", "ACME_tbi_herniationICP", "ACME_tbi_vitalsCushICP"):
        assert name in line
    assert "_icp = _icp min ((_firstTrigger - " in line


def test_only_a_valid_claim_ends_the_running_session():
    commit = (EXT / "fn_resusCommit.sqf").read_text(encoding="utf-8")
    assert 'if (_reason == "" && {count _row == 11} && {(_row select 0) isEqualTo _medic}' in commit


def test_a_refused_change_to_the_bvm_keeps_the_compressions():
    cpr = text("addons/circulation/functions/fnc_beginCPR.sqf")
    line = next(l for l in cpr.splitlines() if "'ACM_circulation_SwapToBVM', true" in l)
    assert line.index("ACME_fnc_airwayConflict") < line.index("'ACM_circulation_SwapToBVM', true")
