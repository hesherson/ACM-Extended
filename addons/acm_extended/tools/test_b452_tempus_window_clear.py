"""B452: nothing stands between the eye and a monitor in its close-up window.

With the monitor on a litter beside the casualty, his thigh stood between the window's camera and the monitor: the leg
filled the lower half of the window and the live screen was drawn over it (handbook pictures of B451, picture 11c).
A man in the way is now hidden on that player's machine while the window is open.
The function runs here in SQF-VM. Things are names here; what a ray hits, what hangs on what and who is a man are
tables. That the engine's rays find the leg, and the picture, are checked in the game.
"""
import re

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute

ADDONS = F.parents[1]
CLEAR = code(ADDONS / "acme_tempus/functions/fn_tempusViewClear.sqf")


def clear(steps):
    body = CLEAR
    body = body.replace('params [["_op", "", [""]], ["_cam", objNull, [objNull]], ["_points", [], [[]]], ["_device", objNull, [objNull]]];',
                        'params ["_op", ["_cam", ""], ["_points", []], ["_device", ""]];')
    body = body.replace('(lineIntersectsSurfaces [_from, _x, _device, _cam, true, 6, "FIRE", "VIEW"])', "(_rays select _x)")
    body = body.replace("private _from = getPosASL _cam;", "")
    body = re.sub(r"\bhasInterface\b", "true", body)
    body = re.sub(r"isNull (_\w+)", r'(\1 isEqualTo "")', body)
    body = re.sub(r"attachedTo (_\w+)", r"(\1 call _hangsOn)", body)
    body = re.sub(r'(_\w+) isKindOf "CAManBase"', r"(\1 in _men)", body)
    body = re.sub(r"(_\w+) hideObject (true|false);", r"[\1, \2] call _hide;", body)
    body = re.sub(r"isObjectHidden (_\w+)", r"(\1 in _notDrawn)", body)
    assert not re.search(r"\b(isNull|attachedTo|isKindOf|hideObject|isObjectHidden|lineIntersectsSurfaces|objNull|getPosASL)\b", body), body
    execute(f"""
        // the monitor on its mount on the litter; the casualty and his cuff; a medic; the litter's strap
        private _names = ["monitor", "mount", "litter", "casualty", "cuff", "medic", "blanket"];
        private _parents = ["mount", "litter", "", "litter", "casualty", "", "litter"];
        private _men = ["casualty", "medic"];
        private _hangsOn = {{private _i = _names find _this; if (_i < 0) then {{""}} else {{_parents select _i}}}};
        private _notDrawn = []; private _calls = [];
        private _hide = {{params ["_thing", "_on"]; _calls pushBack _this; if (_on) then {{_notDrawn pushBackUnique _thing;}} else {{_notDrawn = _notDrawn - [_thing];}};}};
        // a ray's hits: [place, normal, the thing hit, its parent]
        private _hit = {{[[0, 0, 0], [0, 0, 1], _this select 0, _this param [1, ""]]}};
        private _rays = [];
        ACME_tempusViewHidden = [];
        ACME_fnc_tempusViewClear = {{{body}}};
        {steps}
    """)


def test_the_leg_in_the_way_is_hidden_until_the_window_closes():
    clear("""
        _rays = [[["casualty"] call _hit], [], [["casualty"] call _hit], [], []];
        private _n = ["clear", "camera", [0, 1, 2, 3, 4], "monitor"] call ACME_fnc_tempusViewClear;
        [_n == 1 && {_notDrawn isEqualTo ["casualty"]} && {count _calls == 1}, str [_n, _notDrawn, _calls]] call _check;
        // a second look a second later: nothing new
        _n = ["clear", "camera", [0, 1, 2, 3, 4], "monitor"] call ACME_fnc_tempusViewClear;
        [_n == 0 && {count _calls == 1}, "hidden twice"] call _check;
        ["restore"] call ACME_fnc_tempusViewClear;
        [_notDrawn isEqualTo [] && {ACME_tempusViewHidden isEqualTo []}, str _notDrawn] call _check;
    """)


def test_what_hangs_on_a_man_goes_with_him_and_the_litter_stays():
    clear("""
        _rays = [[["cuff"] call _hit, ["blanket"] call _hit, ["litter"] call _hit, ["mount"] call _hit], [["medic"] call _hit]];
        private _n = ["clear", "camera", [0, 1], "monitor"] call ACME_fnc_tempusViewClear;
        [_n == 2 && {_notDrawn isEqualTo ["cuff", "medic"]}, str _notDrawn] call _check;
    """)


def test_a_thing_whose_parent_is_the_man_is_found_by_the_parent():
    clear("""
        // (the engine names a man's proxy part and the man as its parent)
        _rays = [[["", "casualty"] call _hit]];
        ["clear", "camera", [0], "monitor"] call ACME_fnc_tempusViewClear;
        [_notDrawn isEqualTo ["casualty"], str _notDrawn] call _check;
    """)


def test_what_was_hidden_before_stays_hidden_after():
    clear("""
        _notDrawn = ["casualty"];
        _rays = [[["casualty"] call _hit, ["medic"] call _hit]];
        ["clear", "camera", [0], "monitor"] call ACME_fnc_tempusViewClear;
        ["restore"] call ACME_fnc_tempusViewClear;
        [_notDrawn isEqualTo ["casualty"], "showed a man that something else had hidden"] call _check;
    """)


def test_a_monitor_held_by_a_man_does_not_hide_him():
    clear("""
        _parents set [1, "medic"]; _parents set [5, ""];   // the mount hangs on the medic
        _rays = [[["medic"] call _hit, ["casualty"] call _hit]];
        ["clear", "camera", [0], "monitor"] call ACME_fnc_tempusViewClear;
        [_notDrawn isEqualTo ["casualty"], str _notDrawn] call _check;
    """)


def test_both_monitors_look_once_a_second_and_show_everybody_at_the_end():
    for folder, name, front in (("acme_tempus", "tempus", "ACME_fnc_tempusFront"), ("acme_tempusls", "tempusLs", "ACME_fnc_tempusLsFront")):
        view = code(ADDONS / folder / "functions" / f"fn_{name}View.sqf")
        low = name.lower()
        assert view.count('["clear", _cam, ') == 1 and front + ") select 0}, _o] call ACME_fnc_tempusViewClear;" in view
        assert f'_d setVariable ["acme_{low}_clearAt", diag_tickTime + 1];' in view
        unload = code(ADDONS / folder / "functions" / f"fn_{name}UiOnUnload.sqf")
        assert unload.count('["restore"] call ACME_fnc_tempusViewClear;') == 1
    assert "class tempusViewClear {};" in (ADDONS / "acme_tempus/config.cpp").read_text(encoding="utf-8")
    # this machine only
    assert "hideObjectGlobal" not in CLEAR and "Event" not in CLEAR
