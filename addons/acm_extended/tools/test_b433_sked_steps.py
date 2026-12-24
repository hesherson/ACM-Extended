"""B433 (2026-12-10), the SKED over door steps. mavis was shown: "on door steps it can tilt up like a stiff board",
and answered "fix both" (the other: set down beside a wall, test_b433_sked_set_down_clear.py).

Measured before (hidden run, _review/sked-surface-qa, the side door of the grey barn in Mehland, a stoop 0.75 m over
the ground): the dragged SKED lay flat on the stoop with its head end 0.76 m in the air for as long as its middle was
on the stoop, then tipped over the edge from one frame to the next. fn_dragLie.sqf laid it on the edge of the upper
hull under its middle, as a board lies.

Now a SKED dragged on its strap (fn_dragLocal.sqf: nothing else, not what is taken by its handles, not the wheeled
carrier, not a casualty) rolls over an edge: its slope is the mean slope of the hull, counted most in its middle and not at its
ends; it lies into an edge by up to what it can bend; edges are found to 2 cm; its pulled end is lifted to a step
ahead of it; and it comes down no faster than it would fall.

The functions are mirrored here over a small world of walk surfaces, and fn_dragLie.sqf itself is run in SQF-VM
against the mirror.
"""
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from test_b433_sked_floor_beside import FEET, STEP, World, drag_ground, drag_lie

ROOT = Path(__file__).resolve().parents[3]
F = ROOT / "addons/acme_sked_ace/functions"

EDGE = 0.10         # two neighbouring places this far apart in height: the edge between them is looked for
AHEAD = 0.25        # the pulled end is lifted to a step this near
AHEAD_STEP = 0.06   # ... that is at least this high
HALVINGS = 4
BEND = 0.08         # a wrapped SKED (fn_dragLocal.sqf: a quarter of its height, at most this)
FALL = 2.5          # m/s


def read(name):
    return (F / name).read_text(encoding="utf-8")


def flat(source):
    source = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))
    return " ".join(source.split())


# ---- the mirror ------------------------------------------------------------------------------------------------
def share(v):
    return 2 * v * v if v <= 0.5 else 1 - 2 * (1 - v) * (1 - v)


def edge(ground, z0, z1):
    a, b, za, zb = 0.0, 1.0, z0, z1
    for k in range(HALVINGS):
        m = (a + b) / 2
        zm = ground(m)
        if k == 0 and abs(zm - (z0 + z1) / 2) < 0.25 * abs(z1 - z0):
            return None
        if abs(zm - za) <= abs(zm - zb):
            a, za = m, zm
        else:
            b, zb = m, zm
    return a, za, b, zb


def soft_lie(world, front, rear, hand_z, lies=None, hand_xy=None, beyond=0.0, bend=BEND):
    length = max(math.dist(front, rear), 0.1)
    tip = (front[0] + (front[0] - rear[0]) * beyond / length, front[1] + (front[1] - rear[1]) * beyond / length)
    hand_xy = hand_xy or front
    reach = min(max(math.dist(tip, hand_xy), 0.3), 0.8)
    total = length + beyond
    part = total / 8

    def at(s):
        return rear[0] + (tip[0] - rear[0]) * s, rear[1] + (tip[1] - rear[1]) * s

    def limit(s):
        return 1e9 if lies is None else max(lies[1] + (lies[0] - lies[1]) * s * total / length + STEP, hand_z + FEET)

    z = [0.0] * 9
    known = hand_z
    for i in range(8, -1, -1):
        known = drag_ground(world, *at(i / 8), known, reach, limit(i / 8))
        z[i] = known
        reach = part
    places = [[i / 8, z[i], 0] for i in range(9)]
    ahead = math.dist(tip, hand_xy)
    if ahead > 0.1:
        far = min(AHEAD, ahead)
        to = (tip[0] + (hand_xy[0] - tip[0]) * far / ahead, tip[1] + (hand_xy[1] - tip[1]) * far / ahead)
        top = limit(1.0)
        z_to = drag_ground(world, *to, hand_z, min(max(ahead - far, 0.3), 0.8), top)
        if z_to > z[8] + AHEAD_STEP:
            step = edge(lambda f: drag_ground(world, tip[0] + (to[0] - tip[0]) * f, tip[1] + (to[1] - tip[1]) * f, z_to, part, top), z[8], z_to)
            if step is not None:
                places[8][1] = z[8] + (z_to - z[8]) * (1 - step[0])
    between = [[] for _ in range(8)]
    for i in range(8, 0, -1):
        za, zb = z[i], z[i - 1]
        if abs(za - zb) > EDGE:
            high = max(za, zb)
            step = edge(lambda f: drag_ground(world, *at((i - f) / 8), high, part, limit((i - f) / 8)), za, zb)
            if step is not None:
                fa, ha, fb, hb = step
                pa = places[i] if fa == 0 else [(i - fa) / 8, ha, 0]
                pb = places[i - 1] if fb == 1 else [(i - fb) / 8, hb, 0]
                if fb != 1:
                    between[i - 1].append(pb)
                if fa != 0:
                    between[i - 1].append(pa)
                (pa if ha > hb else pb)[2] = 1
    line = []
    for i, place in enumerate(places):
        line.append(place)
        if i < 8:
            line.extend(between[i])
    hull = []
    for p in line:
        while len(hull) >= 2:
            a, b = hull[-2], hull[-1]
            if (b[1] - a[1]) * (p[0] - a[0]) <= (p[1] - a[1]) * (b[0] - a[0]) + 1e-9:
                hull.pop()
            else:
                break
        hull.append(p)
    weights = []
    slope = 0.0
    for a, b in zip(hull, hull[1:]):
        weight = max(share(b[0]) - share(a[0]), 0)
        weights.append(weight)
        if b[0] - a[0] > 1e-6:
            slope += (b[1] - a[1]) / (b[0] - a[0]) * weight
    base, on_edge = -1e9, False
    for p in hull:
        c = p[1] - slope * p[0]
        if c > base:
            base, on_edge = c, p[2] > 0
    if on_edge and bend > 0:
        mean = sum(w * ((base + slope * a[0] - a[1]) + (base + slope * b[0] - b[1])) / 2 for w, a, b in zip(weights, hull, hull[1:]))
        base -= max(min(3 * mean, bend, base - hull[0][1], base + slope - hull[-1][1]), 0)
    return base + slope * length / total, base


def surface(world, x, y):
    return world.hits(x, y, 1e9, -1e9)[0]


def pull(world, path, rule, length=2.0, rope=1.2, start=None, speed=1.3, step=0.03, bend=BEND):
    """Walk the rescuer along the path. Per step: (front height, rear height, gap 0.12 m inside its head end, under its
    middle, 0.12 m inside its foot end, deepest it lies in anything)."""
    front = list(start[0]) if start else [path[0][0] - rope, path[0][1]]
    rear = list(start[1]) if start else [front[0] - length, front[1]]
    lies = None
    rows = []
    for p in path:
        d = math.dist(p, front)
        if d > rope:
            front = [p[0] + (front[0] - p[0]) * rope / d, p[1] + (front[1] - p[1]) * rope / d]
        d = math.dist(front, rear)
        rear = [front[0] + (rear[0] - front[0]) * length / d, front[1] + (rear[1] - front[1]) * length / d]
        feet = surface(world, *p)
        if rule == "stiff":
            if lies is None:
                lies = drag_lie(world, front, rear, feet, None, p)
            lies = drag_lie(world, front, rear, feet, lies, p)
        else:
            if lies is None:
                lies = soft_lie(world, front, rear, feet, None, p, bend=bend)
            new = soft_lie(world, front, rear, feet, lies, p, bend=bend)
            fall = FALL * step / speed
            lies = tuple(n if n >= l - fall or l - fall - n >= 1.5 else l - fall for n, l in zip(new, lies))
        zf, zr = lies

        def board(s):
            return zr + (zf - zr) * s

        def pt(s):
            return rear[0] + (front[0] - rear[0]) * s, rear[1] + (front[1] - rear[1]) * s

        gaps = [board(s) - surface(world, *pt(s)) for s in (0.94, 0.5, 0.06)]
        sunk = max(surface(world, *pt(k / 80)) - board(k / 80) for k in range(81))
        rows.append((zf, zr, gaps[0], gaps[1], gaps[2], sunk))
    return rows


def line(x0, x1, y=0.0, step=0.03):
    n = int(round(abs(x1 - x0) / step))
    return [(x0 + (x1 - x0) * k / n, y) for k in range(n + 1)]


def stairs(risers, rise=0.2, tread=0.3, run=12.0):
    boxes = [(k * tread, (k + 1) * tread, -2, 2, (k + 1) * rise) for k in range(risers)]
    boxes.append((risers * tread, risers * tread + run, -2, 2, risers * rise))
    return World(boxes)


def worst(rows):
    return {
        "end": max(max(r[2], r[4]) for r in rows),
        "jump": max(max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(rows, rows[1:])),
        "sunk": max(r[5] for r in rows),
        "over30": sum(1 for r in rows if max(r[2], r[4]) > 0.30),
    }


def step_up(height):
    return World([(0, 30, -5, 5, height)]), line(-5, 8), None


def ledge_down(height):
    return World([(-30, 0, -5, 5, height)]), line(-5, 8), ((-6.2, 0), (-8.2, 0))


# ---- what it does over an edge -----------------------------------------------------------------------------------
@pytest.mark.parametrize("scene", [step_up, ledge_down])
@pytest.mark.parametrize("height", [0.12, 0.2, 0.3, 0.45, 0.74])
def test_over_one_edge_it_rolls_and_does_not_jump(scene, height):
    if scene is step_up and height > 0.45:
        return      # nobody steps up that
    world, path, start = scene(height)
    soft = worst(pull(world, path, "soft", start=start))
    stiff = worst(pull(world, path, "stiff", start=start))
    # the board jumped by the whole edge, twice (onto it or over it, and its other end after it)
    assert stiff["jump"] == pytest.approx(height, abs=0.02)
    # now no end moves more in a step of 3 cm than it falls in that time (5.8 cm)
    assert soft["jump"] <= FALL * 0.03 / 1.3 + 1e-6
    # it never lies deeper in the edge than it can bend (and a little where the edge is between two places)
    assert soft["sunk"] <= BEND + 0.02
    # an end is over 30 cm in the air for less of the way than before, and never where the edge is no higher than that
    assert soft["over30"] <= stiff["over30"]
    if height <= 0.3:
        assert soft["over30"] == 0


@pytest.mark.parametrize("height,most", [(0.12, 0.0), (0.2, 0.03), (0.3, 0.08), (0.45, 0.16), (0.74, 0.31)])
def test_with_the_edge_under_its_middle_both_ends_are_half_the_edge_up_less_what_it_bends(height, most):
    world = World([(0, 30, -5, 5, height)])
    zf, zr = soft_lie(world, (1.0, 0), (-1.0, 0), height, lies=(height, 0.0), hand_xy=(2.2, 0))
    assert zf - height == pytest.approx(max(height / 2 - BEND, 0), abs=0.012)
    assert zr == pytest.approx(max(height / 2 - BEND, 0), abs=0.012)
    assert max(zf - height, zr) <= most + 0.012
    # the board: one end on the ground, the other the whole edge up, or flat on the step with the other end as far up
    sf, sr = drag_lie(world, (1.0, 0), (-1.0, 0), height, lies=(height, 0.0), hand_xy=(2.2, 0))
    assert max(sf - height, sr) == pytest.approx(height, abs=0.02)


def test_it_tips_little_by_little_as_the_edge_passes_under_it():
    world = World([(-30, 0, -5, 5, 0.45)])
    lean = []
    for k in range(0, 40):
        over = 0.05 * k                     # how far its head end is past the edge
        zf, zr = soft_lie(world, (over, 0), (over - 2.0, 0), 0.0, lies=(0.45, 0.45), hand_xy=(over + 1.2, 0))
        lean.append(zr - zf)
    assert lean[0] == pytest.approx(0, abs=1e-6)
    assert max(abs(b - a) for a, b in zip(lean, lean[1:])) < 0.06
    # with the edge under its middle it leans by the height of the edge (each end half of that from its ground, less
    # what it bends), and it leans on the edge from there until its trailing end comes off
    assert lean[20] == pytest.approx(0.45, abs=0.01) and 0.45 < max(lean) < 0.6 and lean[39] > 0.4
    # the board stood level until its middle was over the edge, and was down in the next step
    stiff = [(lambda r: r[1] - r[0])(drag_lie(world, (0.05 * k, 0), (0.05 * k - 2.0, 0), 0.0, lies=(0.45, 0.45), hand_xy=(0.05 * k + 1.2, 0))) for k in range(0, 40)]
    assert max(abs(b - a) for a, b in zip(stiff, stiff[1:])) > 0.4


def test_the_edge_is_found_between_two_places():
    # an edge 9 cm behind a place: the board saw it only where a place crossed it (every 25 cm), now it is found to 2 cm
    world = World([(-30, 0, -5, 5, 0.3)])
    a = soft_lie(world, (0.59, 0), (-1.41, 0), 0.0, lies=(0.3, 0.3), hand_xy=(1.8, 0))
    b = soft_lie(world, (0.61, 0), (-1.39, 0), 0.0, lies=(0.3, 0.3), hand_xy=(1.8, 0))
    assert abs(a[0] - b[0]) < 0.01 and abs(a[1] - b[1]) < 0.01
    sa = drag_lie(world, (0.74, 0), (-1.26, 0), 0.0, lies=(0.3, 0.3), hand_xy=(1.9, 0))
    sb = drag_lie(world, (0.76, 0), (-1.24, 0), 0.0, lies=(0.3, 0.3), hand_xy=(1.9, 0))
    assert sa == sb or abs(sa[0] - sb[0]) > 0.05      # the board: no change, or a jump


def test_its_pulled_end_is_lifted_to_a_step_ahead_of_it():
    world = World([(0, 30, -5, 5, 0.2)])
    heights = [soft_lie(world, (-d, 0), (-d - 2.0, 0), 0.2, lies=(0.0, 0.0), hand_xy=(1.2 - d, 0))[0] for d in (0.3, 0.2, 0.1, 0.02)]
    assert heights[0] == pytest.approx(0.0, abs=1e-6)
    assert heights == sorted(heights) and heights[3] == pytest.approx(0.2, abs=0.03)
    assert all(b - a < 0.1 for a, b in zip(heights, heights[1:]))
    # not along a kerb he walks beside: the step is not between it and him
    kerb = World([(-30, 30, 0.1, 5, 0.2)])
    assert soft_lie(kerb, (0.0, 0.0), (-2.0, 0.0), 0.0, lies=(0.0, 0.0), hand_xy=(1.2, 0.0)) == pytest.approx((0.0, 0.0))


def test_on_a_rise_of_the_terrain_it_does_not_lie_in_the_ground():
    world = World(terrain=lambda x, y: min(max(x, 0.0), 3) * 0.3)
    rows = pull(world, line(-5, 9), "soft")
    assert max(r[5] for r in rows) < 0.03


# ---- what stays as it was ----------------------------------------------------------------------------------------
def test_on_even_ground_and_on_a_slope_it_lies_as_the_board():
    for world in (World(), World(terrain=lambda x, y: 0.5 * x), World(terrain=lambda x, y: -0.3 * x + 0.1 * y)):
        for x in (-3.0, 0.4, 2.2):
            feet = world.terrain(x + 1.2, 0.3)
            assert soft_lie(world, (x, 0.3), (x - 2.0, 0.1), feet, hand_xy=(x + 1.2, 0.3)) == pytest.approx(
                drag_lie(world, (x, 0.3), (x - 2.0, 0.1), feet, hand_xy=(x + 1.2, 0.3)), abs=1e-6)


@pytest.mark.parametrize("rise,tread", [(0.2, 0.3), (0.17, 0.28), (0.25, 0.25)])
def test_stairs_are_followed_up_and_down_without_jumps(rise, tread):
    world = stairs(8, rise, tread)
    top = 8 * tread + 6
    for path, start in ((line(-5, 9), None), (line(top, -6), ((top + 1.2, 0), (top + 3.2, 0)))):
        soft = worst(pull(world, path, "soft", start=start))
        stiff = worst(pull(world, path, "stiff", start=start))
        assert soft["jump"] <= FALL * 0.03 / 1.3 + 1e-6 < stiff["jump"]
        assert soft["sunk"] <= BEND + 0.03
        # (a flight as steep as 45 degrees: about as long as the board; else a third of it or less)
        assert soft["over30"] <= (stiff["over30"] + 4 if rise >= tread else stiff["over30"] / 2)
        assert soft["end"] <= stiff["end"] * 0.7
    if tread * 8 < 2.3:
        return
    # in the middle of the flight it lies along the noses (the board, with its nine places, a little steeper)
    mid = 2.25
    feet = surface(world, mid + 1.2, 0)
    a = soft_lie(world, (mid, 0), (mid - 2.0, 0), feet, hand_xy=(mid + 1.2, 0))
    b = drag_lie(world, (mid, 0), (mid - 2.0, 0), feet, hand_xy=(mid + 1.2, 0))
    assert a[0] - a[1] == pytest.approx(2.0 * rise / tread, abs=0.03)
    assert abs((a[0] + a[1]) / 2 - (b[0] + b[1]) / 2) < 0.06


def test_the_floor_of_a_building_beside_the_way_is_still_not_its_ground():
    barn = World([(-20, 20, 0.0, 12, 0.63)])
    assert soft_lie(barn, (1.0, 0.05), (-1.0, 0.05), 0.0, lies=(0.0, 0.0), hand_xy=(2.2, -0.3)) == pytest.approx((0.0, 0.0))
    corner = World([(0, 20, 0.0, 12, 0.63)])
    path = line(4.0, -0.4, -0.4) + [(-0.4, -0.4 + 0.03 * k) for k in range(1, 120)]
    rows = pull(corner, path, "soft", start=((5.2, -0.4), (7.2, -0.4)))
    assert max(max(r[0], r[1]) for r in rows) == pytest.approx(0.0)


# ---- the functions themselves ------------------------------------------------------------------------------------
def test_fn_drag_lie_keeps_the_board_for_what_is_stiff():
    src = flat(read("fn_dragLie.sqf"))
    assert '["_ceilings",[]], ["_lies",[]], ["_bend", -1]];' in src
    assert "if (_bend < 0 || {_ceilings isNotEqualTo []}) then {" in src
    stiff = src[src.index("if (_bend < 0 ||"):src.index("} else {", src.index("if (_bend < 0 ||") + 600)]
    assert "if (_a <= 4 && {_b >= 4}) then {" in stiff and "if (abs _slope < _least) then {" in stiff


def test_fn_drag_lie_numbers_are_the_mirrors():
    src = flat(read("fn_dragLie.sqf"))
    assert "if (abs (_za - _zb) > 0.10) then {" in src
    assert "private _far = 0.25 min _ahead;" in src and "if (_zTo > (_z select 8) + 0.06) then {" in src
    assert 'for "_k" from 0 to 3 do {' in src
    assert "private _share = {if (_this <= 0.5) then {2 * _this * _this} else {1 - 2 * (1 - _this) * (1 - _this)}};" in src
    assert "(((((3 * _mean) min _bend) min (_base - ((_hull select 0) select 1))) min (_base + _slope - (_last select 1))) max 0)" in src
    assert "if (_onEdge && {_bend > 0}) then {" in src
    assert " sort " not in src


def test_fn_drag_local_bends_only_what_is_dragged_flat():
    src = flat(read("fn_dragLocal.sqf"))
    # only what is dragged by a strap (the SKED): not the Talon II (taken by its handles, no strap), the wheeled carrier,
    # a casualty, a chest or a crate
    assert ('private _bend = -1; if (_lift <= 0 && {getNumber (configOf _body >> "acmeDragStrap") > 0}) then { '
            '(0 boundingBoxReal _body) params ["_low", "_high"]; _bend = ((((_high select 2) - (_low select 2)) * 0.25) max 0) min 0.08; };') in src
    talon = (ROOT / "addons/acme_sked_ace/Talon.hpp").read_text(encoding="utf-8")
    assert "acmeDragStrap = 0;" in talon and "acmeDragLift = 0.65;" in talon
    for config in (ROOT / "addons").glob("*/*.[ch]pp"):
        if config.parent.name != "acme_sked":
            assert not re.search(r"acmeDragStrap\s*=\s*[1-9]", config.read_text(encoding="utf-8", errors="replace")), config
    # after the wheeled carrier has been given its lift, and handed to the per-frame part
    assert src.index("_lift = _cartLift;") < src.index("private _bend = -1;") < src.index("private _pfh = [{")
    assert '"_strapped", "_pickup", ["_bend", -1]];' in src
    assert "_limp, _lift, _strapped, _pickup, _bend]] call CBA_fnc_addPerFrameHandler;" in src
    # riding and following ask with it; the bed under a carried litter and the set down of one (fn_dragStop.sqf) do not
    assert src.count("_bend] call acme_sked_fnc_dragLie") == 2
    assert "_support = [_towAt,_endAt,getPosASL _unit,_body,_unit,0,[_frontZ,_rearZ]] call acme_sked_fnc_dragLie;" in src
    assert "_bend" not in read("fn_dragStop.sqf")


def test_fn_drag_local_lets_it_come_down_no_faster_than_it_falls():
    src = flat(read("fn_dragLocal.sqf"))
    # counted from where its ends were drawn in the last frame (kept while it follows and while it rides), not from
    # where they are now: when he has stepped up in between, it is up there with him, and held there it would hop
    assert ("private _settling = false; if (_bend >= 0 && {_state select 3}) then { private _fall = %s * (diag_deltaTime min 0.1); "
            "private _was = _state param [24, []]; if (count _was < 3 || {(_was select 2) < diag_frameNo - 1}) then {_was = _liesNow;}; { "
            "private _low = (_was select _forEachIndex) - _fall; if (_x < _low && {_low - _x < 1.5}) then { "
            "if (_forEachIndex == 0) then {_zFront = _low;} else {_zRear = _low;}; _settling = true; }; } forEach [_zFront, _zRear]; }; "
            "_state set [24, [_zFront, _zRear, diag_frameNo]];" % FALL) in src
    riding = src.index("if (_state select 0) then { _state set [24, [(_towNow select 2) - _rise - (_state select 20), "
                       "(_rearNow select 2) - _rise - (_state select 21), diag_frameNo]]; };")
    assert src.index("_state set [0, false]; _state set [1, -1]; };") < riding < src.index("if (_state select 0) exitWith {")
    assert src.count("_state set [24,") == 2


def test_riding_it_is_judged_where_it_will_be_drawn_not_where_it_was():
    # (2026-12-10: where a thing that hangs on him is seen in the per-frame part is where it was drawn in the last
    # frame; when he had stepped up 0.2 to 0.47 m it was drawn that far over the ground for a frame)
    src = flat(read("fn_dragLocal.sqf"))
    seen = src.index("private _towNow = _body modelToWorldVisualWorld _tow; private _rearNow = _body modelToWorldVisualWorld _rear; "
                     "private _ridesAt = getPosWorldVisual _body;")
    drawn = src.index('if (_bend >= 0) then { (_state select 16) params ["_place", "_placeDir", "_placeUp"]; '
                      "private _ahead = _unit vectorModelToWorldVisual _placeDir; private _upward = _unit vectorModelToWorldVisual _placeUp; "
                      "private _right = _ahead vectorCrossProduct _upward; _ridesAt = _unit modelToWorldVisualWorld _place; "
                      "_towNow = ((_ridesAt vectorAdd (_right vectorMultiply (_tow select 0))) vectorAdd (_ahead vectorMultiply (_tow select 1))) "
                      "vectorAdd (_upward vectorMultiply (_tow select 2)); "
                      "_rearNow = ((_ridesAt vectorAdd (_right vectorMultiply (_rear select 0))) vectorAdd (_ahead vectorMultiply (_rear select 1))) "
                      "vectorAdd (_upward vectorMultiply (_rear select 2)); };")
    assert seen < drawn < src.index("private _ax = (_towNow select 0) - (_rearNow select 0);")
    # only what is dragged flat (the SKED): the Talon II, the wheeled carrier and a casualty are judged as before
    assert drawn < src.index("private _middle = _ridesAt select 2;") < src.index("private _overFront = _middle - _lieFront;")
    # (B434: the other one is the pre-climb history sample, kept for putting it back where it lay)
    # (B435: two more in the guard that fixes the wheeled carrier on its drag helper again when it is drawn far off it)
    # The transition in both directions also snapshots the displayed transform.
    assert "_from = [getPosWorldVisual _body, vectorDirVisual _body, vectorUpVisual _body];" in src
    assert '["acme_drag_blend", [[getPosWorldVisual _body, vectorDirVisual _body, vectorUpVisual _body], diag_tickTime]]' in src
    assert src.count("getPosWorldVisual _body") == 6
    assert src.count("(getPosWorldVisual _body) distance (getPosWorldVisual _carrier)") == 2
    assert "_history pushBack [diag_tickTime, _feetZ, getPosWorldVisual _body," in src
    # its place on him is the one that was set last while it followed
    assert src.index("_state set [16, [_place, _placeDir, _placeUp]];") > drawn
    # it does not begin to ride on him while an end is still coming down
    assert "private _steady = _reachTakenUp && {!_adjusting} && {!_settling} && {isNull _mate}" in src
    assert src.index("_liesNow, _bend] call acme_sked_fnc_dragLie") < src.index("private _settling = false;") < src.index("private _rearLevel =")


# ---- fn_dragLie.sqf itself, run in SQF-VM over the same world ----------------------------------------------------
def sqf(value):
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(sqf(v) for v in value) + "]"
    return repr(float(value)) if not isinstance(value, bool) else str(value).lower()


def run_lie(world_boxes, cases):
    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required")
    body = read("fn_dragLie.sqf")
    # (the VM has no terrain: the part that leans it to the side with the terrain is left out)
    body = body[:body.index("// How it leans to the side")] + "_best"
    ground = """
    acme_sked_fnc_dragGround = {
        params ["_x", "_y", "_from", "_ignore1", "_ignore2", ["_reach", 0.8], ["_top", 1e9]];
        private _up = 0.5 + _reach;
        private _down = 0.5 + 1.5 * _reach;
        private _terrain = 0;
        private _height = if (_terrain < _from - _down) then {_from} else {_terrain};
        private _found = [];
        {
            _x params ["_x0", "_x1", "_y0", "_y1", "_h"];
            if (_x0 <= (_this select 0) && {(_this select 0) <= _x1} && {_y0 <= (_this select 1)} && {(_this select 1) <= _y1}) then {_found pushBack _h;};
        } forEach B433_boxes;
        _found pushBack _terrain;
        _found sort false;
        private _hit = _found findIf {_x <= _from + _up && {_x >= _from - _down}};
        if (_hit >= 0 && {(_found select _hit) <= _top} && {(_found select _hit) > _terrain}) then {_height = _found select _hit;};
        _height
    };
    """
    code = "B433_boxes = %s;\n%s\nB433_lie = {%s};\n{diag_log format [\"B433|%%1\", (_x call B433_lie) apply {str _x}];} forEach %s;" % (
        sqf(world_boxes), ground, body, "[" + ",".join(
            "[%s,%s,%s,objNull,objNull,0,[],%s,%s]" % (sqf(front), sqf(rear), sqf(hand), sqf(lies) if lies else "[]", sqf(bend))
            for front, rear, hand, lies, bend in cases) + "]")
    with tempfile.TemporaryDirectory(prefix="acme-b433-lie-") as directory:
        path = Path(directory) / "case.sqf"
        path.write_text(code, encoding="utf-8")
        result = subprocess.run([vm, "--automated", "--suppress-welcome", "--no-execute-print", "--no-work-print", "--input-sqf", str(path)],
                                capture_output=True, text=True, timeout=120)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and "[ERR]" not in output, output[-3000:]
    rows = re.findall(r'B433\|\["([-\d.e+]+)","([-\d.e+]+)"\]', output)
    assert len(rows) == len(cases), output[-3000:]
    return [(float(a), float(b)) for a, b in rows]


def vm_ground(world, x, y, known, reach=0.8, top=1e9):
    """The ground function of the VM run: the first surface in reach from the top must itself be under the limit."""
    up, down = 0.5 + reach, 0.5 + 1.5 * reach
    height = known if 0 < known - down else 0.0
    for z in world.hits(x, y, known + up, known - down):
        if z <= top and z > 0:
            height = z
        break
    return height


@pytest.mark.parametrize("boxes", [
    [(0, 30, -5, 5, 0.3)],
    [(-30, 0, -5, 5, 0.45)],
    [(k * 0.3, (k + 1) * 0.3, -2, 2, (k + 1) * 0.2) for k in range(4)] + [(1.2, 2.7, -2, 2, 0.8)],
])
def test_the_function_itself_gives_what_the_mirror_gives(boxes, monkeypatch):
    world = World(boxes)
    cases = []
    for k in range(0, 60):
        x = -2.5 + 0.11 * k
        feet = surface(world, x + 1.2, 0.02)
        for lies in (None, (surface(world, x, 0), surface(world, x - 2.0, 0.1))):
            for bend in (BEND, 0.02, -1):
                cases.append(((x, 0.0), (x - 2.0, 0.1), (x + 1.2, 0.02, feet), lies, bend))
    got = run_lie(boxes, cases)
    import test_b433_sked_floor_beside as beside
    monkeypatch.setattr(beside, "drag_ground", vm_ground)
    monkeypatch.setitem(globals(), "drag_ground", vm_ground)
    for (front, rear, hand, lies, bend), result in zip(cases, got):
        if bend < 0:
            want = beside.drag_lie(world, front, rear, hand[2], lies, hand[:2])
        else:
            want = soft_lie(world, front, rear, hand[2], lies, hand[:2], bend=bend)
        assert result == pytest.approx(want, abs=2e-4), (front, lies, bend)
