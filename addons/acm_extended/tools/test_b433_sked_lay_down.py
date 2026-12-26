"""B433: a SKED that is set down on a floor is laid as the floor lies, clear of what is solid there.

Measured 2026-12-10 in Mehland, hidden runs of the SKED surface rig (_review/sked-surface-qa), in the stalls of a barn
with bedding on its floor (heaps 0.2 to 0.3 m high, the floor 0.3 to 0.45 m over a hillside):
- set down level on the highest walk surface under it and handed to ACE fixPosition, it leaned 25 degrees 0.7 s later
  with one side through the floor (fixPosition turns a thing to the one surface under its middle), and was thrown from
  there: 1 of 5 set downs ended on its back;
- let go from a drag at a clear place beside a heap it was thrown 1.6 m up and onto its back: the solid shape of a
  heap reaches 0.2 m past its walk surface.
So: on a floor it is laid on the plane that fits the floor under it best, lifted until nothing under it stands
through it (fn_srvSetDown.sqf), and over what is solid there (fn_liftClear.sqf, also where a dragged SKED is let go
at a clear place, fn_dragStop.sqf). On open ground nothing changes.
"""
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
ADDON = ROOT / "addons/acme_sked_ace"


def read(name):
    return (ADDON / "functions" / name).read_text(encoding="utf-8")


def flat(source):
    return " ".join(source.split())


def lay_plane(under, cx, cy):
    """fn_srvSetDown.sqf: [slope east, slope north, height at its middle] of the plane it is laid on."""
    n = len(under)
    mx = sum(p[0] for p in under) / n
    my = sum(p[1] for p in under) / n
    mz = sum(p[2] for p in under) / n
    sxx = sum((p[0] - mx) ** 2 for p in under)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in under)
    syy = sum((p[1] - my) ** 2 for p in under)
    sxz = sum((p[0] - mx) * (p[2] - mz) for p in under)
    syz = sum((p[1] - my) * (p[2] - mz) for p in under)
    gx = gy = 0.0
    det = sxx * syy - sxy * sxy
    if det > 0.01:
        gx = (sxz * syy - syz * sxy) / det
        gy = (syz * sxx - sxz * sxy) / det
    if gx * gx + gy * gy > 0.333:
        gx = gy = 0.0
    z0 = max(p[2] - gx * (p[0] - cx) - gy * (p[1] - cy) for p in under)
    return gx, gy, z0


def outline(cx, cy, heading, height):
    """15 places under a SKED, as fn_srvSetDown.sqf takes them (its sides at 0.7 of its box)."""
    sin, cos = math.sin(math.radians(heading)), math.cos(math.radians(heading))
    points = []
    for px in (0.0, -0.287, 0.287):
        for k in range(5):
            py = -1.05 + (1.05 + 1.048) * k / 4
            x, y = cx + px * cos + py * sin, cy - px * sin + py * cos
            points.append((x, y, height(x, y)))
    return points


def stands_through(under, cx, cy, plane):
    gx, gy, z0 = plane
    return max(p[2] - (z0 + gx * (p[0] - cx) + gy * (p[1] - cy)) for p in under)


def test_on_a_level_floor_it_lies_level_on_it():
    under = outline(10, 20, 35, lambda x, y: 16.2)
    assert lay_plane(under, 10, 20) == pytest.approx((0, 0, 16.2), abs=1e-9)


def test_on_a_ramp_it_lies_as_the_ramp_does():
    ramp = lambda x, y: 3.4 + 0.4 * (y - 20) - 0.1 * (x - 10)       # noqa: E731
    for heading in (0, 35, 90, 200):
        under = outline(10.3, 20.2, heading, ramp)
        gx, gy, z0 = lay_plane(under, 10.3, 20.2)
        assert (gx, gy) == pytest.approx((-0.1, 0.4), abs=1e-6)
        assert z0 == pytest.approx(ramp(10.3, 20.2), abs=1e-6)


def test_on_lumps_nothing_stands_through_it_and_it_is_not_lifted_more_than_that():
    # the stall: a floor at 16.1 with heaps of 0.2 to 0.3 m
    def stall(x, y):
        return 16.1 + 0.3 * math.exp(-((x - 10.5) ** 2 + (y - 20.6) ** 2) / 0.1) + 0.2 * math.exp(-((x - 9.7) ** 2 + (y - 19.5) ** 2) / 0.15)
    for heading in (0, 35, 90, 200):
        under = outline(10, 20, heading, stall)
        plane = lay_plane(under, 10, 20)
        assert stands_through(under, 10, 20, plane) == pytest.approx(0, abs=1e-9)       # it touches, at one place at least
        assert math.hypot(plane[0], plane[1]) < 0.2                                     # and leans less than the heaps do
    # across a step it lies as a board would: on its edge, over the lower floor
    step = lambda x, y: 3.43 + (0.39 if x < 9.6 else 0)                                 # noqa: E731
    under = outline(10, 20, 90, step)
    plane = lay_plane(under, 10, 20)
    assert stands_through(under, 10, 20, plane) == pytest.approx(0, abs=1e-9)
    assert plane[0] < 0


def test_too_steep_or_all_in_one_line_it_lies_level_on_the_highest():
    under = outline(10, 20, 0, lambda x, y: 3.4 + 0.9 * (x - 10))
    assert lay_plane(under, 10, 20)[:2] == (0, 0)
    assert lay_plane(under, 10, 20)[2] == pytest.approx(max(p[2] for p in under))
    line = [(10, 20 + 0.5 * k, 3.4 + 0.1 * k) for k in range(5)]
    assert lay_plane(line, 10, 21) == pytest.approx((0, 0, 3.8))


def test_fn_srv_set_down_lays_it_so():
    src = flat(read("fn_srvSetDown.sqf"))
    assert "_high = _high max _here; _under pushBack [_from select 0, _from select 1, _here]; } forEach _points;" in src
    floor = src.index("if (_onObject) then { private _cx = (_pos select 0) + _east; private _cy = (_pos select 1) + _north; if (!_glide) then {_litter setPosASL [_cx, _cy, _high];};")
    assert src.index('if (!_glide) then {detach _litter; _litter setVariable ["acme_glideStop", diag_tickTime];};') < floor
    assert 'if (_glide) then {[_at, _ahead, _up] call _goTo;} else {' in src
    assert '[_lead, _litter, ["world", _at, _ahead, _up], _time, _patient] call acme_sked_fnc_glideServer' in src
    for line in (
            "private _det = _sxx * _syy - _sxy * _sxy;",
            "if (_det > 0.01) then { _gx = (_sxz * _syy - _syz * _sxy) / _det; _gy = (_syz * _sxx - _sxz * _sxy) / _det; };",
            "if (_gx * _gx + _gy * _gy > 0.333) then {_gx = 0; _gy = 0;};",
            "{_z0 = _z0 max ((_x select 2) - _gx * ((_x select 0) - _cx) - _gy * ((_x select 1) - _cy));} forEach _under;",
            "private _up = vectorNormalized [-_gx, -_gy, 1];",
            "private _flat = [sin (_dir + _turn), cos (_dir + _turn), 0];",
            "private _ahead = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));",
            "private _at = [_cx, _cy, _z0] vectorAdd (_up vectorMultiply (vectorMagnitude _base));",
            # over what is solid there, and a little more
            "_at = _at vectorAdd [0, 0, 0.02 + ([_litter, _at, _ahead, _up, vectorMagnitude _base] call acme_sked_fnc_liftClear)];",
            '["acme_drag_setDown", [_litter, _at, _ahead, _up], _litter] call CBA_fnc_targetEvent;'):
        assert line in src, line
    # on open ground as before: on the terrain, turned to it by ACE, and still
    ground = src.index("} else { _litter setPosATL [(_pos select 0) + _east, (_pos select 1) + _north, 0]; "
                       '["ace_common_setDir", [_litter, _dir + _turn], _litter] call CBA_fnc_targetEvent; '
                       '["ace_common_fixPosition", _litter, _litter] call CBA_fnc_targetEvent; '
                       '["acme_sked_still", [_litter], _litter] call CBA_fnc_targetEvent; };')
    assert floor < ground
    assert src.count("ace_common_fixPosition") == 1
    # the event: placed and turned where it is local, and still
    events = flat((ADDON / "XEH_postInit.sqf").read_text(encoding="utf-8"))
    assert ('["acme_drag_setDown", { params ["_body", "_at", "_dir", "_up"]; if (isNull _body || {!isNull attachedTo _body} || '
            "{!isNull objectParent _body}) exitWith {}; _body setPosWorld _at; _body setVectorDirAndUp [_dir, _up]; "
            "_body setVelocity [0, 0, 0]; }] call CBA_fnc_addEventHandler;") in events


def test_fn_lift_clear_looks_under_its_outline_for_what_is_solid():
    src = flat(read("fn_liftClear.sqf"))
    assert 'params ["_litter", "_at", "_dir", "_up", "_rise"];' in src
    assert ('if (count _root == 3 && {getNumber (configOf _litter >> "acmeDragStrap") > 0}) then '
            "{_y1 = _y1 min ((_root select 1) + 0.05);};") in src
    assert "private _side = _dir vectorCrossProduct _up; private _base = _at vectorDiff (_up vectorMultiply _rise);" in src
    assert "private _under = (_base vectorAdd (_side vectorMultiply _px)) vectorAdd (_dir vectorMultiply (_y0 + (_y1 - _y0) * _x));" in src
    # from 0.4 m over its underside down to it, in both solid shapes; not men, not what hangs, not what is upright
    assert ('forEach (lineIntersectsSurfaces [_under vectorAdd [0, 0, 0.4], _under vectorAdd [0, 0, 0.01], _litter, objNull, true, -1, _x, "NONE"]); '
            '} forEach ["GEOM", "PHYSX"];') in src
    assert ('if (!isNull _thing && {isNull attachedTo _thing} && {!(_thing isKindOf "CAManBase")} && {((_x select 1) select 2) > 0.5}) exitWith { '
            "_lift = _lift max (((_x select 0) select 2) - (_under select 2)); };") in src
    assert "} forEach [0, 0.25, 0.5, 0.75, 1]; } forEach [((_low select 0) + (_top select 0)) / 2, (_low select 0) * 0.7, (_top select 0) * 0.7]; _lift" in src
    assert "class liftClear {};" in (ADDON / "config.cpp").read_text(encoding="utf-8")


def test_a_sked_let_go_at_a_clear_place_is_lifted_clear_too_and_nothing_else_is():
    src = flat(read("fn_dragStop.sqf"))
    lift = src.index("if (_spot isNotEqualTo []) then { _at = _at vectorAdd [0, 0, 0.02 + ([_body, _at, _dir, _up, _rise] call acme_sked_fnc_liftClear)]; };")
    assert src.index("_at = [_at select 0, _at select 1, _zRear + (_zFront - _zRear) * _t + _rise];") < lift
    assert lift < src.index('["acme_drag_setDown", [_body, _at, _dir, _up], _body] call CBA_fnc_targetEvent;')
    assert src.count("acme_sked_fnc_liftClear") == 1
    # (a place is only given for what is dragged by a strap: test_b433_sked_set_down_clear.py)
    for name in ("fn_dragLocal.sqf", "fn_dragLie.sqf", "fn_clearSpot.sqf"):
        assert "liftClear" not in read(name)


def test_the_function_itself_fits_the_plane_the_mirror_fits():
    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required")
    src = read("fn_srvSetDown.sqf")
    start = src.index("private _n = count _under;")
    end = src.index("private _up = vectorNormalized [-_gx, -_gy, 1];")
    block = src[start:end]
    cases = []
    for heading in (0, 35, 90, 200):
        cases.append((outline(10.3, 20.2, heading, lambda x, y: 3.4 + 0.4 * (y - 20) - 0.1 * (x - 10)), 10.3, 20.2))
        cases.append((outline(10, 20, heading, lambda x, y: 16.1 + 0.3 * math.exp(-((x - 10.5) ** 2 + (y - 20.6) ** 2) / 0.1)), 10, 20))
        cases.append((outline(10, 20, heading, lambda x, y: 3.4 + 0.9 * (x - 10)), 10, 20))
    cases.append(([(10, 20 + 0.5 * k, 3.4 + 0.1 * k) for k in range(5)], 10, 21))
    code = "B433_plane = {params [\"_under\", \"_cx\", \"_cy\"];\n%s\n[_gx, _gy, _z0]};\n" % block
    code += "{diag_log format [\"B433|%%1\", (_x call B433_plane) apply {str _x}];} forEach [%s];" % ",".join(
        "[[%s],%r,%r]" % (",".join("[%r,%r,%r]" % p for p in under), cx, cy) for under, cx, cy in cases)
    with tempfile.TemporaryDirectory(prefix="acme-b433-lay-") as directory:
        path = Path(directory) / "case.sqf"
        path.write_text(code, encoding="utf-8")
        result = subprocess.run([vm, "--automated", "--suppress-welcome", "--no-execute-print", "--no-work-print", "--input-sqf", str(path)],
                                capture_output=True, text=True, timeout=120)
    lines = [line.split("B433|", 1)[1] for line in result.stdout.splitlines() if "B433|" in line]
    assert len(lines) == len(cases), result.stdout[-2000:] + result.stderr[-2000:]
    for (under, cx, cy), line in zip(cases, lines):
        got = [float(v.strip('"')) for v in line.strip("[]").split(",")]
        assert got == pytest.approx(lay_plane(under, cx, cy), abs=2e-3), (cx, cy, line)
