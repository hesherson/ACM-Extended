"""v1.4.1.2: an awake player strapped on a SKED or a Talon can get up by himself.

Core's own Get Up asks the server to take him out of the litter (selfGetUp, B411). The copy of that menu entry in
acm_extended, which is the one the game uses, had a condition and a statement of its own and left that out: he hangs on
the litter, so Get Up only told him to be put down first.
"""
import re
from pathlib import Path

from test_menu_death_lifecycle import execute

ROOT = Path(__file__).resolve().parents[3]


def entry(path):
    text = (ROOT / path).read_text(encoding="utf-8").replace("\r\n", "\n")
    body = text.split("class ACM_Action_GetUp {", 1)[1].split("};", 1)[0]
    return {key: re.search(rf'{key} = "((?:[^"]|"")*)";', body).group(1).replace('""', '"') for key in ("condition", "statement")}


def adapt(code):
    """The litter is a namespace here, which SQF-VM's isNull does not take."""
    code = re.sub(r"isNull \((_player getVariable \[[^\]]*\])\)", r"((\1) isEqualTo objNull)", code)
    return code.replace("isNull _litter", "(_litter isEqualTo objNull)").replace("alive _player", "_alive")


def run(state, expected_offer, expected_route):
    code = {key: adapt(value) for key, value in entry("addons/acm_extended/config.cpp").items()}
    condition = code["condition"]
    execute(rf"""
        private _player = missionNamespace; private _litterObject = parsingNamespace; private _alive = true; private _did = "nothing";
        {{_player setVariable [_x, false];}} forEach ["ACE_isUnconscious", "acme_sked_stowed", "ACM_core_Lying_State", "ACME_headElevated"];
        {{_player setVariable [_x, objNull];}} forEach ["acme_sked_placing", "acme_sked_litter"];
        private _free = true;
        acme_sked_fnc_canUnstrap = {{_free}};
        ACM_core_fnc_getUp = {{_did = "stands up";}};
        acme_sked_fnc_request = {{_did = _this select 1;}};
        {state}
        private _offered = call {{{condition}}};
        [_offered isEqualTo {expected_offer}, "offered " + str _offered] call _check;
        if (_offered) then {{call {{{code["statement"]}}};}};
        [_did isEqualTo "{expected_route}", "did " + _did] call _check;
    """)


def test_strapped_and_awake_he_asks_the_server_to_unstrap_him():
    run('_player setVariable ["acme_sked_litter", _litterObject]; _player setVariable ["ACM_core_Lying_State", true];', "true", "selfGetUp")


def test_strapped_without_the_lying_mark_he_can_too():
    run('_player setVariable ["acme_sked_litter", _litterObject];', "true", "selfGetUp")


def test_not_while_the_litter_is_carried_or_dragged():
    run('_player setVariable ["acme_sked_litter", _litterObject]; _free = false; _player setVariable ["ACM_core_Lying_State", true];', "false", "nothing")


def test_on_the_ground_or_with_the_head_raised_he_stands_up_as_before():
    run('_player setVariable ["ACM_core_Lying_State", true];', "true", "stands up")
    run('_player setVariable ["ACME_headElevated", true];', "true", "stands up")


def test_not_offered_to_one_who_stands_or_is_unconscious_or_dead_or_stowed():
    run("", "false", "nothing")
    lying = '_player setVariable ["ACM_core_Lying_State", true]; '
    run(lying + '_player setVariable ["ACE_isUnconscious", true];', "false", "nothing")
    run(lying + "_alive = false;", "false", "nothing")
    run(lying + '_player setVariable ["acme_sked_stowed", true];', "false", "nothing")
    run(lying + '_player setVariable ["acme_sked_placing", _litterObject];', "false", "nothing")


def test_both_copies_of_the_entry_go_the_same_way():
    ours, core = entry("addons/acm_extended/config.cpp"), entry("addons/core/CfgVehicles.hpp")
    for code in (ours, core):
        assert "acme_sked_fnc_canUnstrap" in code["condition"] and "'selfGetUp'" in code["statement"]
