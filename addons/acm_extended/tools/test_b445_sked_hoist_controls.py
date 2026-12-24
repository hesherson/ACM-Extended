"""B445 (2026-12-13): SKED hoisting and controls (mavis: "when preparing the SKED to be hoisted, it needs to be easier to
set down when carrying them ... the SKED when hoisted up needs to be able to go inside of the helicopter. currently when
fully hoisted up, it glitches the helicopter out and flings it ... the SKED also needs the handle to be easier to find
and grab").
- Lift in Front is set down with the right mouse button, shown as an ACE mouse hint, like letting go of a drag.
- A SKED taken up on the rescue hoist goes inside the aircraft (cabin floor, else a seat, else held at the door) while it
  still hangs clear of the fuselage, all on the server, nothing made on a player's machine.
- The tow handle's ACE point floats over the handle and the action is in the SKED's own menu too."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKED = ROOT / "addons/acme_sked_ace"
FN = SKED / "functions"


def src(name):
    return (FN / name).read_text(encoding="utf-8")


def code(text):
    """SQF without its comments."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def test_right_click_sets_down_lift_in_front():
    post = code((SKED / "XEH_postInit.sqf").read_text(encoding="utf-8"))
    handler = post[post.index('acme_sked_cancelClick = {'):]
    handler = handler[:handler.index("CBA_fnc_addDisplayHandler")]
    assert '["MouseButtonDown", {_this call acme_sked_cancelClick}]' in handler
    assert 'getVariable ["acme_frontObject",objNull]' in handler
    assert '[_unit,"frontPlace",_front] call acme_sked_fnc_request;' in handler
    # (no self action for it any more: a right click, as every other carry)
    assert '"acme_frontPlace","Set down here"' not in post


def test_lift_in_front_shows_a_mouse_hint_not_a_scroll_action():
    apply = code(src("fn_applyLocal.sqf"))
    front = apply[apply.index('case "frontControls"'):apply.index('case "frontSeat"')]
    assert "addAction" not in front
    assert "removeAction" not in front
    assert '["", "Set down"] call ace_interaction_fnc_showMouseHint;' in front
    assert "call ace_interaction_fnc_hideMouseHint;" in front


def test_hoisted_sked_goes_into_the_cabin_on_the_server():
    cfg = (SKED / "config.cpp").read_text(encoding="utf-8")
    assert "class hoistCabin {};" in cfg
    link = code(src("fn_hoistLink.sqf"))
    assert "[_litter,_hook,_heli] call acme_sked_fnc_hoistCabin" in link
    assert '"acme_sked_hoistCabinReach",2.3' in link
    cabin = code(src("fn_hoistCabin.sqf"))
    assert "if (!isServer" in cabin
    assert "[_heli, _litter, true] call acme_sked_fnc_vehicleLitterSpot;" in cabin
    assert "[objNull, _litter, _heli, true, true] call acme_sked_fnc_srvVehicleLitter;" in cabin
    assert '"loadLocal"' in cabin
    assert "_litter attachTo [_heli, _offset];" in cabin
    # BattlEye: nothing is made here, on any machine
    for made in ("createVehicle", "createSimpleObject", "createUnit", "createGroup"):
        assert made not in cabin


def test_cabin_place_takes_any_litter_only_when_asked():
    spot = code(src("fn_vehicleLitterSpot.sqf"))
    assert 'params ["_vehicle", "_litter", ["_any", false]];' in spot
    assert 'if (!_any && {getNumber (configOf _litter >> "acmeLitterExtraCrew") <= 0}) exitWith {[]};' in spot
    srv = code(src("fn_srvVehicleLitter.sqf"))
    assert "[_vehicle, _litter, _any] call acme_sked_fnc_vehicleLitterSpot;" in srv


def test_tow_handle_is_easier_to_find():
    cfg = (SKED / "config.cpp").read_text(encoding="utf-8")
    assert cfg.count('position = "([_target] call acme_sked_fnc_towRest) vectorAdd [0, 0, 0.25]";') == 2
    assert cfg.count("class acme_sked_towHandle {") == 2


def test_hoist_hook_clips_from_farther_and_without_exact_contact():
    near = code(src("fn_hoistNear.sqf"))
    assert 'missionNamespace getVariable ["acme_sked_hoistHookRadius",3]' in near
    handle = code(src("fn_hoistHandle.sqf"))
    assert "_actor distance2D _pin > 2.5 || {_actor distance _hook > 3.5}" in handle
    assert "{_actor distance _hook < 3.5}" in handle
    reach = code(src("fn_hoistReach.sqf"))
    assert "_rightGap < .075 || {_reachTime > .9}" in reach
    assert "{_braceAt >= 0 && {_now - _braceAt > 1}}" in reach
    assert "|| {_age > 1.8}) then {" in reach
    assert "if (_age > 2.1) then {" not in reach


def test_model_tow_strap_hidden_from_creation():
    """mavis 2026-12-14: a SKED laid out from the inventory showed two strap sets and two handles. It is made on the
    player's machine and handed to the server (adoptPlacedLitter), which lost the InitPost animateSource hide of the
    model's own strap. The model strap now starts hidden on every machine; the drawn webbing is the only one."""
    cfg = (ROOT / "addons/acme_sked/config.cpp").read_text(encoding="utf-8")
    assert cfg.count('class tow_in_hand {source = "user"; animPeriod = 0.01; initPhase = 1;};') == 2
    assert "initPhase = 0;};" not in cfg.split("class ACME_SKED_Open")[1].split("tow_in_hand")[1][:60]
