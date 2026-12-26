"""B452: a litter held at its two ends is lifted with a left click, with empty hands.

The click code of XEH_postInit.sqf and the hint of fn_bearerLocal.sqf run in SQF-VM.
"""
import pytest

from test_b451_hands_free import SKED, code
from test_menu_death_lifecycle import adapt, execute


def click():
    text = code(SKED / "XEH_postInit.sqf")
    body = text.split("acme_sked_liftClick = {", 1)[1].split("\n    };", 1)[0]
    assert '["MouseButtonDown", {_this call acme_sked_liftClick}] call CBA_fnc_addDisplayHandler;' in text
    for old, new in (("dialog", "_dialog"), ("visibleMap", "_map"), ("currentWeapon _unit", "_weapon"), ("isNull _held", "(_held isEqualTo objNull)"),
                     ("private _unit = call ace_common_fnc_player", "private _unit = _medic")):
        assert old in body
        body = body.replace(old, new)
    return """
        private _litter = missionNamespace; private _dialog = false; private _map = false; private _weapon = ""; private _can = true; private _sent = 0;
        CBA_missionTime = 500;
        _medic setVariable ["acme_sked_bearing", _litter]; _litter setVariable ["acme_sked_side", false];
        acme_sked_fnc_canLift = {_can}; acme_sked_fnc_lift = {_sent = _sent + 1;};
        private _click = {""" + adapt(body) + "};"


@pytest.mark.parametrize("state,button,lifts", [
    ("", 0, True), ("", 1, False), ("_dialog = true;", 0, False), ("_map = true;", 0, False), ('_weapon = "rifle";', 0, False), ("_can = false;", 0, False),
    ('_medic setVariable ["acme_sked_bearing", objNull];', 0, False), ('_litter setVariable ["acme_sked_side", true];', 0, False),
    ("ace_interact_menu_openedMenuType = 1;", 0, False), ('_patient setVariable ["acme_transferSelection", [1]];', 0, False),
    # the click belongs to the pole's length, to a grenade in the hand, or it was the click that threw the grenade
    ('_patient setVariable ["acme_poleAdjust", [27, "preview"]];', 0, False), ('_medic setVariable ["ace_advanced_throwing_inHand", true];', 0, False),
    ('_medic setVariable ["ace_advanced_throwing_lastThrownTime", CBA_missionTime - 0.1];', 0, False),
    ('_medic setVariable ["ace_advanced_throwing_lastThrownTime", CBA_missionTime - 2];', 0, True),
])
def test_click(state, button, lifts):
    # (the display is a namespace too: the casualty's)
    execute(click() + state + f"""
        private _taken = [_patient, {button}] call _click;
        [_taken isEqualTo {str(lifts).lower()}, "click taken"] call _check;
        [_sent == {int(lifts)}, "lifted"] call _check;
        if (_taken) then {{[[_patient, 0] call _click && {{_sent == 1}}, "a second click asks again"] call _check;}};
    """)


def test_the_weapon_goes_away_with_the_handle_and_the_hint_shows_the_click():
    text = code(SKED / "functions/fn_bearerLocal.sqf")
    first = text.split("SwitchWeapon", 1)[0]
    assert '_mode == "hold" && {hasInterface} && {_unit isEqualTo (call ace_common_fnc_player)}' in first
    # (only as he takes the handle: the "hold" that the server sends again after a set down leaves a drawn weapon alone)
    assert '&& {(_unit getVariable ["acme_sked_bearerWatch", -1]) < 0} && {!(_litter getVariable ["acme_sked_lifted", false])}' in first
    assert text.index("SwitchWeapon") < text.index('if ((_unit getVariable ["acme_sked_bearerWatch", -1]) >= 0) exitWith {};')
    click = code(SKED / "XEH_postInit.sqf").split("acme_sked_liftClick = {", 1)[1].split("\n    };", 1)[0]
    # (a click that belongs to the pole's length or to a grenade in the hand lifts nothing)
    assert '{!isNil {_display getVariable "acme_poleAdjust"}}' in click and '{_unit getVariable ["ace_advanced_throwing_inHand",false]}' in click
    # (the mark is the one the pole's own window sets, on the game's display)
    pole = code(SKED / "functions/fn_adjustPole.sqf")
    assert 'private _d = findDisplay 46;' in pole and '_d setVariable ["acme_poleAdjust",[_start,"preview"]];' in pole
    assert '["", "Lift"] select (!(_litter getVariable ["acme_sked_side", false]) && {currentWeapon _unit == ""}' in text
