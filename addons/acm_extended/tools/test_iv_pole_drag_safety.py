"""v1.4.1.2 (mavis 2026-12-14): a dragged IV pole sometimes clipped into the floor, spun out of control and killed
people. Cause: ACE let the pole go with its base inside the floor or a stair, and ACME then turned it upright about its
middle (0.94 m up), driving the base into the floor; the physics engine threw it. Now its physics run only while it is
dragged (attached), the server stops them the moment it is let go, and the owner stands it on the floor under it."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INIT = ROOT / "addons/acm_extended/functions/fn_ivStandInit.sqf"


def code(path):
    text = Path(path).read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def test_physics_on_only_while_dragged_and_switched_on_the_server():
    src = code(INIT)
    start = src[src.index('["ace_dragging_startedDrag", {'):]
    assert '["ACME_ivStandPhysics", [_target, true]] call CBA_fnc_serverEvent;' in start[:400]
    stop = src[src.index('["ace_dragging_stoppedDrag", {'):]
    assert '["ACME_ivStandPhysics", [_target, false, (getPosASL _unit) select 2]] call CBA_fnc_serverEvent;' in stop[:500]
    server = src[src.index('["ACME_ivStandPhysics", {'):]
    server = server[:server.index("}] call CBA_fnc_addEventHandler;")]
    assert "_stand enableSimulationGlobal _on;" in server
    assert '["ACME_ivStandUpright", [_stand, _feetZ], _stand] call CBA_fnc_targetEvent;' in server
    before = src[:src.index('["ACME_ivStandPhysics", {')]
    assert before.rstrip().endswith("if (isServer) then {")


def test_pole_is_set_upright_with_its_base_on_the_floor_not_turned_about_its_middle():
    src = code(INIT)
    settle = src[src.index("ACME_ivStand_settle = {"):]
    settle = settle[:settle.index('["ACME_ivStandUpright", {')]
    assert "_stand setVelocity [0, 0, 0];" in settle
    assert "lineIntersectsSurfaces" in settle and '"GEOM", "ROADWAY", false' in settle
    assert '_x isKindOf "CAManBase"' in settle
    assert "_stand setPosWorld [_mid select 0, _mid select 1, _floor - _bottom + 0.005];" in settle
    upright = src[src.index('["ACME_ivStandUpright", {'):]
    upright = upright[:upright.index("}] call CBA_fnc_addEventHandler;")]
    assert "!local _stand" in upright and "!isNull attachedTo _stand" in upright
    assert "call ACME_ivStand_settle;" in upright
    # the old bare turn about the middle is gone
    assert "_stand setVectorUp [0, 0, 1];  " not in src


def test_no_per_frame_work_and_no_client_created_objects():
    src = code(INIT)
    block = src[src.index('["ace_dragging_startedDrag", {'):src.index("if (hasInterface) then {")]
    assert "createVehicle" not in block and "addPerFrameHandler" not in block
