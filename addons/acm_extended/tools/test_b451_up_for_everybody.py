"""v1.4.1.2: a medic who woke up and got up went on lying there on every other machine.

Measured on a dedicated server (2026-12-24, tools/qa/missions/mp/misuse.VR, "unc"): he was prone and well on his own
machine, and 15 s later the server and both other players still had him in ACM_LyingState or in one of ACE's unconscious
poses, which have no way out. His machine now tells the others, and each that still shows him lying takes the same way out.
"""
import re
from pathlib import Path

import pytest

from test_menu_death_lifecycle import execute, read

ROOT = Path(__file__).resolve().parents[3]
SAFE = {"_local": "false", "_alive": "true", "_seat": "objNull", "_on": "objNull"}


def handler():
    text = read("registerPoseFreeRuntime")
    code = text.split('ACME_poseUpEH = ["ACME_poseUp", {', 1)[1].split("}] call CBA_fnc_addEventHandler;", 1)[0]
    # what the engine says of him, as plain variables
    code = code.replace('params [["_unit", objNull, [objNull]], ["_move", "", [""]]];', 'params ["_unit", "_move"];')
    for old, new in (("isNull _unit", "(_unit isEqualTo objNull)"), ("local _unit", "_local"), ("alive _unit", "_alive"),
                     ("isNull objectParent _unit", "(_seat isEqualTo objNull)"), ("isNull attachedTo _unit", "(_on isEqualTo objNull)"),
                     ('isNull (_unit getVariable ["acme_sked_litter", objNull])', '((_unit getVariable ["acme_sked_litter", objNull]) isEqualTo objNull)'),
                     ("animationState _unit", "_shows"), ("_unit switchMove _way", "_did pushBack _way; _shows = toLower _way")):
        assert old in code, old
        code = code.replace(old, new)
    return code


def run(shows, wanted, state="", between="", **engine):
    values = {**SAFE, **engine}
    execute(f"""
        private _unit = missionNamespace; private _did = []; private _later = []; private _shows = toLower "{shows}";
        {"".join(f"private {k} = {v}; " for k, v in values.items())}
        CBA_fnc_waitAndExecute = {{_later pushBack _this;}};
        {{_unit setVariable [_x, false];}} forEach ["ACE_isUnconscious", "ACM_core_Lying_State", "ACME_headElevated", "ACM_airway_RecoveryPosition_State"];
        _unit setVariable ["acme_sked_litter", objNull]; _unit setVariable ["ACME_hpmk_state", ""];
        {state}
        [_unit, "UnconsciousOutProne"] call {{ {handler()} }};
        [_did isEqualTo [], "nothing at once"] call _check;
        [(_later apply {{_x select 2}}) isEqualTo [0.2, 3], "looks twice"] call _check;
        {{(_x select 1) call (_x select 0); {between}}} forEach _later;
        [_did isEqualTo {wanted}, "did " + str _did] call _check;
    """)


@pytest.mark.parametrize("shows", ["ACM_LyingState", "ace_medical_engine_uncon_anim_facedown", "ace_medical_engine_uncon_anim_2",
                                   "unconscious", "deadstate", "ACME_ObtundedBack", "ACME_Wake_1"])
def test_another_machine_that_shows_him_lying_lets_him_up(shows):
    run(shows, '["UnconsciousOutProne"]')


@pytest.mark.parametrize("shows", ["AmovPpneMstpSnonWnonDnon", "UnconsciousOutProne", "AmovPercMwlkSlowWrflDf", "AinvPknlMstpSnonWnonDnon_medic4"])
def test_a_machine_that_followed_by_itself_does_nothing(shows):
    run(shows, "[]")


def test_a_second_look_when_something_put_him_back():
    run("ACM_LyingState", '["UnconsciousOutProne", "AmovPpneMstpSnonWnonDnon"]', between='_shows = "acm_lyingstate";')


@pytest.mark.parametrize("state,engine", [
    ('_unit setVariable ["ACE_isUnconscious", true];', {}),                       # knocked out again meanwhile
    ('_unit setVariable ["ACM_core_Lying_State", true];', {}),
    ('_unit setVariable ["ACME_headElevated", true];', {}),
    ('_unit setVariable ["ACME_hpmk_state", "wrapped"];', {}),
    ('_unit setVariable ["ACM_airway_RecoveryPosition_State", true];', {}),
    ('_unit setVariable ["acme_sked_litter", parsingNamespace];', {}),
    ("", {"_local": "true"}),                                                     # his own machine played it already
    ("", {"_alive": "false"}),
    ("", {"_seat": "parsingNamespace"}),
    ("", {"_on": "parsingNamespace"}),
])
def test_who_has_a_reason_to_lie_stays_as_he_is(state, engine):
    run("ACM_LyingState", "[]", state, **engine)


def test_every_way_up_tells_the_others():
    up = (ROOT / "addons/core/functions/fnc_getUp.sqf").read_text(encoding="utf-8")
    told = up.index('["ACME_poseUp", [_patient, _roll]] call CBA_fnc_globalEvent;')
    # after either move, and after the lying mark is off: the others look at it
    assert up.index("_patient switchMove [_roll,0,0.25,false];") < up.index("[_patient, _roll, 2] call ace_common_fnc_doAnimation;") < told
    assert up.index('_patient setVariable ["ACM_core_Lying_State", false, true];') < told
    woke = (ROOT / "addons/core/overrides/fnc_setUnconsciousAnim.sqf").read_text(encoding="utf-8")
    foot = woke[woke.index('TRACE_1("onfoot'):]
    untreated = foot[foot.index("["  + '"ACME_poseUp"'):]
    assert foot.index("Lying_State),false])}") < foot.index('"ACME_poseUp"')
    assert re.match(r'\["ACME_poseUp", \[_unit, "UnconsciousOutProne"\]\] call CBA_fnc_globalEvent;\s*if \(animationState _unit in LYING_ANIMATION\)', untreated)
    assert '["ACME_poseUp", [_patient, "UnconsciousOutProne"]] call CBA_fnc_globalEvent;' in read("clearAllAilments")
