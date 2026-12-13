"""B440 (2026-12-12), the three leftovers after B439 ("fix it", mavis 2026-12-12), measured on a dedicated server:
a player who joined late drew a Talon docked on the wheeled carrier the wrong way round for his first 4.4 s (the turn of
the carrier's seat point was never told to him); a Talon mounted from the ground was in the clamps in one frame, 1.9 m
on, a second late; and a medic who bagged standing at the carrier knelt, crouch-walked to the head and stood up there."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKED = ROOT / "addons/acme_sked_ace"


def code(path):
    text = Path(path).read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def test_a_seat_keeps_its_turn_for_players_who_join_later():
    seat = code(SKED / "functions/fn_seatMake.sqf")
    assert '_seat setVariable ["acme_attach_heading", [_parent, _dir, _up], true];' in seat
    post = code(SKED / "XEH_postInit.sqf")
    i = post.index("if (hasInterface && {didJIP}) then {")
    jip = post[i:i + 1200]
    assert '(allMissionObjects "ACME_SeatPoint")' in jip
    assert '["_up", [0, 0, 1]]]' in jip and "_x setVectorDirAndUp [_dir, _up];" in jip


def test_a_talon_mounted_from_the_ground_glides_into_the_clamps():
    cmd = code(SKED / "functions/fn_carrierCommand.sqf")
    i = cmd.index('if (_action == "cartMount") exitWith {')
    body = cmd[i:cmd.index('["ground mounted"', i)]
    assert "[_cart] call acme_sked_fnc_cartSeat;" in body
    assert body.index("acme_sked_fnc_cartSeat") < body.index("acme_sked_fnc_glide")
    assert '["attach", _cart, _seat, [0,-1,0], [0,0,1]], missionNamespace getVariable ["acme_mountTime", 0.7]' in body
    assert "[_cart,_litter] call acme_sked_fnc_carrierMount;" in body and "if (!_ok) then" in body


def test_standing_bvm_at_the_carrier_is_walked_to_upright_and_not_knelt_first():
    pose = code(ROOT / "addons/acm_extended/functions/fn_bvmPose.sqf")
    assert 'if ("_ST" in _base) then {_gait = 0;};' in pose
    assert pose.index('if ("_ST" in _base) then {_gait = 0;};') < pose.index("_moveT = _d / ([WALK_PACE, CROUCH_PACE, CRAWL_PACE] select _gait);")
    bvm = code(ROOT / "addons/breathing/functions/fnc_useBVM.sqf")
    j = bvm.index('_medic setVariable ["ACME_standEntryUntil", CBA_missionTime + 1];')
    assert j < bvm.index("call EFUNC(core,beginContinuousAction);")
    assert '"ACME_WheeledLitterCarrier"' in bvm[j - 300:j]
    core = code(ROOT / "addons/core/functions/fnc_beginContinuousAction.sqf")
    assert 'private _standEntry = CBA_missionTime < (_medic getVariable ["ACME_standEntryUntil", -1]);' in core
    assert 'if (_standEntry && {_medicStance != "PRONE"}) then {_medicStance = "";};\nif (_notInVehicle && {!_suppressProviderAnim}) then {\n    switch (_medicStance) do {' in core
