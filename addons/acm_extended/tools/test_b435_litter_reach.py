"""B435 (2026-12-11), mavis: "i want the range of all ace options for the sked or talon to be the same so it's easier
to see them. i also want you to allow lifting a sked on each side of the sked. this action requires 2 people."

Before: the SKED, Talon and wheeled carrier points had reaches of 2.5 m and 3 m, and some of their conditions asked
for 2.5 m to the litter's middle on top of that (a man at the foot of a 2.4 m SKED is 1.2 m from its middle before he
is anywhere near it), so a point could be in reach and still not be offered.

Now every point of a SKED, a Talon and the wheeled carrier is offered from ACME_LITTER_REACH (3 m), and the conditions
that measure the man's distance measure it to the nearest edge of the thing (fn_reach.sqf), with the same 3 m.
A SKED with a casualty on it has a "Lift side" point over each long side; one person holds a side and waits, the
second one on the other side lifts it with him, and either letting go sets it down.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ACE = ROOT / "addons/acme_sked_ace"
F = ACE / "functions"


def read(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


def test_one_reach_for_every_litter_point():
    cfg = read(ACE / "config.cpp")
    assert re.search(r"#define\s+ACME_LITTER_REACH\s+3\b", cfg)
    for name in ("config.cpp", "Talon.hpp", "WheelCarrier.hpp"):
        text = read(ACE / name)
        numeric = re.findall(r"^\s*distance\s*=\s*([0-9.]+)\s*;", text, re.M)
        # (the one left is "Load at hips", a point on the man carrying a casualty, not on a litter)
        assert numeric == (["3.5"] if name == "config.cpp" else []), (name, numeric)
        assert len(re.findall(r"distance\s*=\s*ACME_LITTER_REACH\s*;", text)) >= 3, name


def test_conditions_measure_to_the_edge_with_the_same_reach():
    reach = read(F / "fn_reach.sqf")
    assert "boundingBoxReal" in reach and "worldToModel" in reach
    for name, pattern in (
        ("fn_dragCan.sqf", r"acme_sked_fnc_reach\)\s*<=\s*3\b"),
        ("fn_frontCan.sqf", r"acme_sked_fnc_reach\)\s*>\s*3\b"),
        ("fn_carrierCan.sqf", r"acme_sked_fnc_reach\)\s*>\s*3\b"),
        ("fn_carrierCan.sqf", r"acme_sked_fnc_reach\)\s*<=\s*3\b"),
        ("fn_canSideLift.sqf", r"acme_sked_fnc_reach\)\s*<=\s*3\b"),
    ):
        assert re.search(pattern, read(F / name)), (name, pattern)
    for name in ("fn_dragCan.sqf", "fn_frontCan.sqf", "fn_carrierCan.sqf"):
        assert not re.search(r"\b2\.5\b", read(F / name)), name
    assert re.search(r"private _reach = 3;", read(F / "fn_dragCan.sqf"))


def box_gap(p, lo, hi):
    """fn_reach.sqf in Python: distance from a man's feet to a box, with 1.8 m of his height above them free."""
    gap = [max(lo[i] - p[i], 0, p[i] - hi[i]) for i in range(3)]
    inside_z = lo[2] <= p[2] <= hi[2]
    gap[2] = max(gap[2] - (0 if inside_z else 1.8), 0)
    return sum(g * g for g in gap) ** 0.5


def test_reach_is_to_the_nearest_edge():
    lo, hi = (-0.41, -1.2, -0.1), (0.41, 1.2, 0.25)
    # at the foot end, 2.9 m past it: in reach (to its middle he is 4.1 m)
    assert box_gap((0, -4.1, -0.1), lo, hi) < 3
    # beside its side, 2.5 m out: in reach
    assert box_gap((2.91, 0.5, -0.1), lo, hi) < 3
    # 3.2 m past its head: not
    assert box_gap((0, 4.4, -0.1), lo, hi) > 3
    # on a floor 1.5 m under it (a man under a litter on a shelf) his height reaches it
    assert box_gap((0, 0, -1.6), lo, hi) == 0


def test_side_lift_points_and_rules():
    cfg = read(ACE / "config.cpp")
    for side, req in ((0, "takeSideL"), (1, "takeSideR")):
        assert f"'side{side}'] call acme_sked_fnc_menuPos" in cfg
        assert f"[_player, _target, {side}] call acme_sked_fnc_canSideLift" in cfg
        assert f"'{req}'" in cfg
    assert "class canSideLift {};" in cfg and "class srvTakeSide {};" in cfg
    talon = read(ACE / "Talon.hpp")
    assert 'class acme_sked_side0: acme_sked_side0 {condition = "false";};' in talon
    can = read(F / "fn_canSideLift.sqf")
    assert '"ACME_Talon_Occupied"' in can and '"acme_sked_lifted"' in can and '"acme_sked_side"' in can
    take = read(F / "fn_srvTakeSide.sqf")
    assert "acme_sked_fnc_srvLift" in take and "1 - _side" in take
    req = read(F / "fn_request.sqf")
    assert 'case "takeSideL"' in req and 'case "takeSideR"' in req
    # by the sides it takes both: one letting go sets it down
    assert re.search(r'_litter getVariable \["acme_sked_side", false\]\}\) then \{\s*\[_litter\] call acme_sked_fnc_srvSetDown',
                     read(F / "fn_srvLetGo.sqf"))
    # nobody takes its ends while its sides are held
    assert '"acme_sked_side", false' in read(F / "fn_canTakeHandle.sqf")
    assert '"acme_sked_side", false' in read(F / "fn_srvTakeHandle.sqf")
    # bearers let go to climb or to get into a vehicle
    bearer = read(F / "fn_bearerLocal.sqf")
    assert "acme_sked_fnc_dragClimbing" in bearer and "objectParent _unit" in bearer


def test_carrier_let_go_settles_on_its_drag_helper():
    stop = read(F / "fn_dragStop.sqf")
    assert '"ACME_WheeledLitterCarrier"' in stop and "_park" in stop
    assert "_carrier setVectorDirAndUp [_dir, _up];" in stop
    end = read(F / "fn_dragSrvEnd.sqf")
    assert re.search(r"acme_sked_fnc_dragFree\}, \[_target, _unit, _from\], 0\.5\] call CBA_fnc_waitAndExecute", end)
    local = read(F / "fn_dragLocal.sqf")
    assert "acme_drag_made" in local and "fixed on it again" in local


def test_transfer_poses_before_it_places():
    att = read(F / "fn_attachLocal.sqf")
    assert 'params ["_patient", "_litter", ["_posing", false]];' in att
    i = att.index("&& {!_posing}) exitWith {")
    assert att.index("CBA_fnc_waitUntilAndExecute", i) > i


def test_b436_strap_drag_steps_in_to_the_handle():
    # B436: on a dedicated server a released SKED handle 2.1 m away was offered (3 m reach) but the drag ended at once,
    # the tow pickup letting go beyond 1.5 m. The rescuer steps in to the handle first.
    start = read(F / "fn_dragStart.sqf")
    local = read(F / "fn_dragLocal.sqf")
    assert "_unit distance (_body modelToWorld ([_body] call acme_sked_fnc_towRest)) > 1.50" in local
    # one short approach to where the reach of the pickup starts, at once only for one who stands there already
    assert "private _range = _unit distance2D _rest;" in start
    near, far = map(float, re.search(r"\{_range >= (\.\d+) && \{_range <= (\.\d+)\}\}\) exitWith \{\s*"
                                     r'\[_unit, "dragBegin", _target\] call acme_sked_fnc_request;', start).groups())
    goal = float(re.search(r"private _goal = _rest getPos \[(\.\d+),_heading \+ 180\];", start)[1])
    assert near < goal < far <= 1.2                # he ends where he could have taken it at once, inside the 1.5 m
    assert start.count('"dragBegin"') == 2         # at once in reach, or after stepping in
    walk = start[start.index("private _goal"):]
    assert "_from vectorAdd ((_goal vectorDiff _from) vectorMultiply _ease)" in walk
    # arrived, it is asked again whether he may take it; stopped on the way, nothing is asked for
    arrived = walk[walk.index("if (_k >= 1) then {"):]
    assert ('if ([_unit,_target] call acme_sked_fnc_dragCan) then '
            '{[_unit,"dragBegin",_target] call acme_sked_fnc_request;};') in arrived
    stopped = walk[walk.index("exitWith {"):walk.index("private _ease")]
    assert '"dragBegin"' not in stopped
    for part in (arrived, stopped):
        assert "[_handle] call CBA_fnc_removePerFrameHandler;" in part
        assert '_unit setVariable ["acme_sked_approaching",nil];' in part
