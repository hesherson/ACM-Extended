"""B452: a prepared syringe whose record is gone (a plain saved kit after a mission restart) is taken out, and the medic is told.

fn_syringeDeadTick.sqf runs in SQF-VM; the kit is a list, and the events go straight to where they are sent.
"""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute


def setup():
    body = code(F / "fn_syringeDeadTick.sqf")
    for old, new in (("diag_tickTime", "_clock"), ("!isServer", "false"), ("!local _owner", "false"), ("!alive _owner", "_dead"),
                     ("_owner isEqualTo player", "true"), ("if (isServer) then {diag_log text format", "if (true) then {_logged pushBack format"),
                     ("(magazinesAmmoCargo _x)", "(_kits get _x)"), ("!isNull _x", "true"), ("name _owner", '"Kane"'),
                     ('getText (configFile >> "CfgMagazines" >> (_x select 0) >> "ACME_inventoryKind") == "syringe"', '((_x select 0) find "Syringe") >= 0'),
                     ("[uniformContainer _owner,vestContainer _owner,backpackContainer _owner]", '["u","v","b"]')):
        assert old in body, old
        body = body.replace(old, new)
    return """
        private _clock = 100; private _dead = false; private _asked = 0; private _told = []; private _logged = [];
        private _kits = createHashMapFromArray [["u", []], ["v", [["ACME_PreparedSyringe_10", 41], ["ACME_PreparedSyringe_5", 42], ["ACME_PreparedIVSet", 43], ["30Rnd", 30]]],
            ["b", [["ACME_PreparedSyringe", 65535]]]];
        missionNamespace setVariable ["ACME_inventoryToken_42", ["syringe", "s", [], _medic, "", "held", 0, 0, ""]];
        ace_common_fnc_removeSpecificMagazine = {
            params ["", "_class", "_number"]; private _took = false;
            { private _rows = _kits get _x; private _at = _rows findIf {_x isEqualTo [_class, _number]}; if (_at >= 0 && {!_took}) then {_rows deleteAt _at; _took = true;}; } forEach ["u", "v", "b"];
            _took
        };
        CBA_fnc_serverEvent = {if (((_this select 1) select 1) == "ask") then {_asked = _asked + 1;}; (_this select 1) call ACME_fnc_syringeDeadTick;};
        CBA_fnc_targetEvent = {if ((_this select 0) == "ACME_syringeDead") then {(_this select 1) call ACME_fnc_syringeDeadTick;} else {_told pushBack ((_this select 1) select 0);};};
        ACME_fnc_syringeDeadTick = {""" + adapt(body) + """};
        private _wait = {for "_i" from 1 to _this do {_clock = _clock + 1; [_medic] call ACME_fnc_syringeDeadTick;};};
        private _full = {count (_kits get "v") == 4 && {count (_kits get "b") == 1}};
    """


def test_only_syringes_without_a_record_go_after_a_minute():
    execute(setup() + """
        55 call _wait; [call _full && {_asked == 0}, "too early"] call _check;
        20 call _wait;
        [(_kits get "v") isEqualTo [["ACME_PreparedSyringe_5", 42], ["ACME_PreparedIVSet", 43], ["30Rnd", 30]] && {(_kits get "b") isEqualTo []}, str _kits] call _check;
        [count _told == 1 && {((_told select 0) select [0, 28]) == "2 old prepared syringes were"}, str _told] call _check;
        // (the admin's line is written by the server, not into the player's own log)
        [_logged isEqualTo ["[ACME] 2 prepared syringe(s) without a record taken out of the kit of Kane."], str _logged] call _check;
        200 call _wait; [count _told == 1 && {_asked == 1}, "goes on asking"] call _check;
    """)


@pytest.mark.parametrize("state", [
    "_dead = true;", '_medic setVariable ["ACME_persistenceFrozen", true];', '_medic setVariable ["ACME_persistenceRestorePending", [1]];',
    '_medic setVariable ["ACME_inventoryRestoreJournal", ["k", 1, [], false, 0, 0]];', '_medic setVariable ["ACME_inventoryEscrow", createHashMapFromArray [["r", 1]]];',
    "missionNamespace setVariable [\"ACME_syringeDeadRemove\", false];",
    # (ACME Persistence has not brought his item state back yet: it may wait five minutes for the rest of his kit)
    "missionNamespace setVariable [\"ACME_persistItemsReady\", false];",
])
def test_nothing_goes_while_a_record_may_still_come(state):
    execute(setup() + state + '200 call _wait; [call _full && {_asked == 0}, "taken"] call _check;')


def test_the_minute_begins_again_when_it_was_interrupted():
    execute(setup() + """
        50 call _wait; _medic setVariable ["ACME_persistenceRestorePending", [1]]; 15 call _wait; _medic setVariable ["ACME_persistenceRestorePending", []];
        50 call _wait; [call _full, "counted through the restore"] call _check; 30 call _wait; [!(call _full), "never"] call _check;
    """)


def test_the_server_has_the_last_word():
    # (a player who has just joined has not received every record yet; the server wrote them all)
    text = code(F / "fn_syringeDeadTick.sqf")
    ask = text.split('if (_mode == "ask") exitWith {', 1)[1].split("\n};", 1)[0]
    assert "if (!isServer) exitWith {};" in ask and "call _recorded" in ask and "removeSpecificMagazine" not in ask
    assert "removeSpecificMagazine" not in text.split('if (_mode == "gone") exitWith {', 1)[0]
    assert '["ACME_syringeDead",[_owner,"log",[_count]]] call CBA_fnc_serverEvent;' in text and text.count("diag_log") == 1
    assert '{_owner isEqualTo player && {!(missionNamespace getVariable ["ACME_persistItemsReady",true])}}' in text
