"""B433 (2026-12-09), mavis:

"on some terrains like the barn in Mehland, the SKED can float above terrain pretty significantly, like 2-3 feet in
some cases"

Measured in Mehland (hidden run, _review/sked-surface-qa): the barns stand on slopes, their floor up to 0.67 m over
the ground outside. A SKED pulled along the outside of a wall or round a corner took that floor for ground wherever
one of its nine places came under the wall (fn_dragGround.sqf took the first walk surface from the top within 0.75 m
of the place before it) and jumped 0.6 to 1.2 m into the air. And a SKED that lay tilted against steps when the drag
began was carried that much too high all the way (fn_dragLocal.sqf, the height it starts at).

The ground functions are mirrored here over a small world of walk surfaces.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
F = ROOT / "addons/acme_sked_ace/functions"

STEP = 0.3          # fn_dragLie.sqf: how far over where it lies a walk surface may be
FEET = 0.1          # and over where the rescuer stands


def read(name):
    return (F / name).read_text(encoding="utf-8")


def code(source):
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))


def flat(source):
    return " ".join(code(source).split())


# ---- the mirror ------------------------------------------------------------------------------------------------
class World:
    """Terrain at height 0 everywhere, and boxes of walk surface: (x0, x1, y0, y1, height)."""

    def __init__(self, boxes=(), terrain=lambda x, y: 0.0):
        self.boxes = list(boxes)
        self.terrain = terrain

    def hits(self, x, y, top, bottom):
        """As lineIntersectsSurfaces ROADWAY from the top down: the walk surfaces, then the terrain."""
        found = [b[4] for b in self.boxes if b[0] <= x <= b[1] and b[2] <= y <= b[3]]
        found.append(self.terrain(x, y))
        return sorted((z for z in found if bottom <= z <= top), reverse=True)


def drag_ground(world, x, y, known, reach=0.8, top=1e9):
    up = 0.5 + reach
    down = 0.5 + 1.5 * reach
    terrain = max(world.terrain(x, y), -0.6)
    height = known if terrain < known - down else terrain
    for z in world.hits(x, y, known + up, known - down):
        if z <= top:
            if z > terrain:
                height = z
            break
    return height


def drag_lie(world, front, rear, hand_z, lies=None, hand_xy=None):
    length = max(((front[0] - rear[0]) ** 2 + (front[1] - rear[1]) ** 2) ** 0.5, 0.1)
    hand_xy = hand_xy or front
    reach = min(max(((front[0] - hand_xy[0]) ** 2 + (front[1] - hand_xy[1]) ** 2) ** 0.5, 0.3), 0.8)
    z = [0.0] * 9
    known = hand_z
    for i in range(8, -1, -1):
        s = i / 8
        x = rear[0] + (front[0] - rear[0]) * s
        y = rear[1] + (front[1] - rear[1]) * s
        top = 1e9 if lies is None else max(lies[1] + (lies[0] - lies[1]) * s + STEP, hand_z + FEET)
        known = drag_ground(world, x, y, known, reach, top)
        z[i] = known
        reach = length / 8
    hull = []
    for i in range(9):
        while len(hull) >= 2:
            a, b = hull[-2], hull[-1]
            if (z[b] - z[a]) * (i - a) <= (z[i] - z[a]) * (b - a) + 1e-6:
                hull.pop()
            else:
                break
        hull.append(i)
    best, least = (z[8], z[0]), 1e9
    for a, b in zip(hull, hull[1:]):
        if a <= 4 <= b:
            slope = (z[b] - z[a]) / (b - a)
            if abs(slope) < least:
                least = abs(slope)
                base = z[a] - slope * a
                best = (base + slope * 8, base)
    return best


def pull(world, path, feet, length=2.0, rope=0.9, start=None):
    """Walk the rescuer along a path of points; the pulled end trails him by the strap, the trailing end trails the
    pulled end by the thing's length. Returns per step [(front height, rear height) limited, the same unlimited]."""
    front = list(start[0]) if start else [path[0][0] - rope, path[0][1]]
    rear = list(start[1]) if start else [front[0] - length, front[1]]
    lies = None
    out = []
    for p in path:
        d = ((p[0] - front[0]) ** 2 + (p[1] - front[1]) ** 2) ** 0.5
        if d > rope:
            front = [p[0] + (front[0] - p[0]) * rope / d, p[1] + (front[1] - p[1]) * rope / d]
        d = ((front[0] - rear[0]) ** 2 + (front[1] - rear[1]) ** 2) ** 0.5
        rear = [front[0] + (rear[0] - front[0]) * length / d, front[1] + (rear[1] - front[1]) * length / d]
        hz = feet(p)
        if lies is None:
            lies = drag_lie(world, front, rear, hz, None, p)
        free = drag_lie(world, front, rear, hz, None, p)
        lies = drag_lie(world, front, rear, hz, lies, p)
        out.append((lies, free, tuple(front), tuple(rear)))
    return out


def line(x0, x1, y, step=0.03):
    n = int(round(abs(x1 - x0) / step))
    return [(x0 + (x1 - x0) * k / n, y) for k in range(n + 1)]


# ---- a building's floor beside the way ---------------------------------------------------------------------------
BARN = World([(-20, 20, 0.0, 12, 0.63)])        # its floor, 0.63 m over the ground, from the wall line y = 0 inward


def test_the_old_rule_took_the_floor_inside_the_wall():
    # lying along the wall line with its places just inside it: every place takes the floor
    assert drag_lie(BARN, (1.0, 0.05), (-1.0, 0.05), 0.0) == pytest.approx((0.63, 0.63))


def test_a_floor_it_lies_under_is_not_its_ground():
    assert drag_lie(BARN, (1.0, 0.05), (-1.0, 0.05), 0.0, lies=(0.0, 0.0)) == pytest.approx((0.0, 0.0))


def test_pulled_round_the_corner_of_the_barn_it_stays_on_the_ground():
    corner = World([(0, 20, 0.0, 12, 0.63)])
    # he walks west along the wall, 0.4 m off it, and turns north round the corner at x = 0, 0.4 m off it too
    path = line(4.0, -0.4, -0.4) + [(-0.4, -0.4 + 0.03 * k) for k in range(1, 120)]
    steps = pull(corner, path, lambda p: 0.0, start=((4.9, -0.4), (6.9, -0.4)))
    assert max(max(lies) for lies, _, _, _ in steps) == pytest.approx(0.0)
    # (and the same walk did lift it before: the trailing end cuts the corner)
    assert max(max(free) for _, free, _, _ in steps) > 0.5


def test_the_rescuer_on_the_floor_takes_it_up_with_him():
    # he stands on the floor inside, the thing still lies on the ground under the wall line: where he stands is ground
    assert drag_lie(BARN, (1.0, 0.3), (-1.0, 0.3), 0.63, lies=(0.0, 0.0)) == pytest.approx((0.63, 0.63))


def test_on_the_floor_it_stays_on_it_when_he_steps_off():
    # he has stepped off the edge of the floor to the ground; the thing lies on the floor behind him
    edge = World([(-20, 0, -5, 5, 0.63)])
    zf, zr = drag_lie(edge, (-0.4, 0), (-2.4, 0), 0.0, lies=(0.63, 0.63), hand_xy=(0.5, 0))
    assert (zf, zr) == pytest.approx((0.63, 0.63))


# ---- what it must still follow ------------------------------------------------------------------------------------
def stairs(risers, rise=0.2, tread=0.3, x0=0.0):
    boxes = [(x0 + k * tread, x0 + (k + 1) * tread, -2, 2, (k + 1) * rise) for k in range(risers)]
    boxes.append((x0 + risers * tread, x0 + risers * tread + 12, -2, 2, risers * rise))
    return World(boxes)


def stand(world):
    return lambda p: world.hits(p[0], p[1], 1e9, -1e9)[0]


@pytest.mark.parametrize("rise,tread", [(0.2, 0.3), (0.17, 0.28), (0.25, 0.25), (0.3, 0.3)])
def test_stairs_are_followed_up_as_before(rise, tread):
    world = stairs(8, rise, tread)
    steps = pull(world, line(-4.0, 8.0, 0.0), stand(world))
    for lies, free, _, _ in steps:
        assert lies == pytest.approx(free, abs=1e-9)
    assert steps[-1][0] == pytest.approx((8 * rise, 8 * rise))


@pytest.mark.parametrize("rise,tread", [(0.2, 0.3), (0.17, 0.28), (0.25, 0.25), (0.3, 0.3)])
def test_stairs_are_followed_down_as_before(rise, tread):
    world = stairs(8, rise, tread)
    top = 8 * tread + 6
    steps = pull(world, line(top, -5.0, 0.0), stand(world), start=((top + 0.9, 0.0), (top + 2.9, 0.0)))
    for lies, free, _, _ in steps:
        assert lies == pytest.approx(free, abs=1e-9)
    assert steps[-1][0] == pytest.approx((0.0, 0.0))


@pytest.mark.parametrize("height", [0.12, 0.2, 0.3, 0.45])
def test_a_kerb_or_doorstep_he_steps_onto_is_followed(height):
    world = World([(0, 30, -5, 5, height)])
    steps = pull(world, line(-4.0, 6.0, 0.0), stand(world))
    for lies, free, _, _ in steps:
        assert lies == pytest.approx(free, abs=1e-9)
    assert steps[-1][0] == pytest.approx((height, height))


def test_a_kerb_beside_the_way_is_still_climbed():
    # he walks along a pavement's edge on the road; the thing's trailing end swings over the pavement
    kerb = World([(-30, 30, 0.0, 5, 0.2)])
    zf, zr = drag_lie(kerb, (1.0, -0.2), (-0.9, 0.4), 0.0, lies=(0.0, 0.0))
    assert zr > 0.15


def test_a_slope_is_followed_as_before():
    world = World(terrain=lambda x, y: max(x, 0.0) * 0.7)
    steps = pull(world, line(-4.0, 6.0, 0.0), lambda p: world.terrain(*p))
    for lies, free, _, _ in steps:
        assert lies == pytest.approx(free, abs=1e-9)


# ---- the functions themselves ------------------------------------------------------------------------------------
def test_fn_drag_ground_skips_what_is_over_the_limit():
    src = flat(read("fn_dragGround.sqf"))
    assert 'params ["_x", "_y", "_from", "_ignore1", "_ignore2", ["_reach", 0.8], ["_top", 1e9]];' in src
    assert "((_x select 0) select 2) <= _top && {isNull _object" in src
    # the terrain is ground whatever the limit
    assert "private _height = if (_terrain < _from - _down) then {_from} else {_terrain};" in src


def test_fn_drag_lie_sets_the_limit_from_where_it_lies_and_where_he_stands():
    src = flat(read("fn_dragLie.sqf"))
    assert '["_ceilings",[]], ["_lies",[]], ["_bend", -1]];' in src
    assert ("private _limit = { if (_lies isEqualTo []) then {1e9} else { (((_lies select 1) + ((_lies select 0) - "
            "(_lies select 1)) * _this * (_length + _beyond) / _length) + %s) max ((_hand select 2) + %s) } };" % (STEP, FEET)) in src
    assert "_known = [_xy select 0,_xy select 1,_known,_ignore1,_ignore2,_reach,_s call _limit] call acme_sked_fnc_dragGround;" in src
    # (the edges a thing dragged flat is rolled over are looked for under the same limit, test_b433_sked_steps.py)
    assert src.count("call _limit") == 3 and "private _top = 1 call _limit;" in src


def test_fn_drag_local_tells_how_it_lies_now_both_riding_and_following():
    src = flat(read("fn_dragLocal.sqf"))
    assert ("[(_towNow select 2) - _rise - (_state select 20), (_rearNow select 2) - _rise - (_state select 21)], _bend] "
            "call acme_sked_fnc_dragLie") in src
    assert ("private _liesNow = [((_body modelToWorldVisualWorld _tow) select 2) - _rise - (_state select 20), "
            "((_body modelToWorldVisualWorld _rear) select 2) - _rise - (_state select 21)];") in src
    assert "_liesNow, _bend] call acme_sked_fnc_dragLie" in src
    assert src.count("call acme_sked_fnc_dragLie") == 3     # the third looks for a bed under a carried litter


def test_a_thing_is_not_carried_higher_than_its_own_shape_stands():
    src = flat(read("fn_dragLocal.sqf"))
    start = src.index("private _rise = if (_limp) then {-0.018} else {((_startASL select 2) - _ground) max 0 min 3};")
    cap = src.index("_rise = _rise min ((0.03 - (((0 boundingBoxReal _body) select 0) select 2)) max 0);")
    assert start < cap < src.index("private _state = [")
    assert 'if (!_limp && {_lift <= 0} && {!(_body isKindOf "CAManBase")}) then { _rise = _rise min' in src


def test_set_down_goes_onto_the_floor_under_it():
    # measured in the same barn: set down on the terrain it lay inside the floor, 0.2 to 0.3 m under its surface;
    # put on the step under its middle only (side door of the grey barn) its ends lay inside the higher steps
    src = flat(read("fn_srvSetDown.sqf"))
    probe = src.index('lineIntersectsSurfaces [_from vectorAdd [0, 0, 0.3], _from vectorAdd [0, 0, -3], _litter, objNull, true, -1, "ROADWAY", "NONE"]')
    assert src.index("private _pos = getPosATL _litter;") < probe < src.index("detach _litter;")
    assert "} forEach _points;" in src
    # along its real length (its handles, else its head end mirrored), and under its outline: its bounding box cut off
    # at the root of its drag strap (the SKED's box takes in the strap, 2.5 m past its middle)
    assert 'getArray (configOf _litter >> "acmeLitterHandles")' in src and 'getArray (configOf _litter >> "acmeTowRoot")' in src
    assert src.count("boundingBoxReal") == 1
    assert src.index("boundingBoxReal") < src.index("_y1 = _y1 min ((_root select 1) + 0.05);") < src.index("} forEach _points;")
    assert "private _here = getTerrainHeightASL _from;" in src
    assert "!isNull _object && {attachedTo _object isNotEqualTo _litter}" in src
    assert ("if (_floor isNotEqualTo [] && {(((_floor select 0) select 0) select 2) > _here}) then { "
            "_here = ((_floor select 0) select 0) select 2; _onObject = true; }; _high = _high max _here;") in src
    # (east, north: 0 unless it is moved out of a wall, test_b433_sked_set_down_clear.py)
    # (how it is laid on a floor: test_b433_sked_lay_down.py)
    assert "if (_onObject) then { private _cx = (_pos select 0) + _east; private _cy = (_pos select 1) + _north; if (!_glide) then {_litter setPosASL [_cx, _cy, _high];};" in src
    assert "} else { _litter setPosATL [(_pos select 0) + _east, (_pos select 1) + _north, 0];" in src


def set_down_height(samples):
    """fn_srvSetDown: samples are (terrain, object surface or None) under its length."""
    high, on_object = -1e9, False
    for terrain, surface in samples:
        top = terrain
        if surface is not None and surface > top:
            top, on_object = surface, True
        high = max(high, top)
    return high if on_object else None      # None: the terrain, as before


def test_set_down_heights():
    assert set_down_height([(3.4, None)] * 5) is None                                   # open ground: unchanged
    assert set_down_height([(3.4, 3.3)] * 5) is None                                    # a slab under the terrain
    assert set_down_height([(15.7, 16.0)] * 5) == 16.0                                  # the barn floor
    assert set_down_height([(3.43, None), (3.43, 3.6), (3.43, 3.8), (3.43, 4.0), (3.43, None)]) == 4.0   # steps
    assert set_down_height([(3.4, 3.7), (3.5, None), (3.9, None), (4.1, None), (4.3, None)]) == 4.3      # bank beside
