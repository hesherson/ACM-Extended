"""B433 (2026-12-10), the SKED set down beside a wall. mavis was shown: "if you set it down right beside a stall wall
it can end up on top of the wall", and answered "fix both" (the other: door steps, test_b433_sked_steps.py).

Measured before (hidden run, _review/sked-surface-qa, the brown barn in Mehland): a lifted SKED hangs on the lead
rescuer and passes through walls; set down while it reached through a stall wall, it was thrown by the wall and came
to rest on its side on top of it (2 of 3 runs). A dragged SKED passes through walls the same way, and was let go
with its head end inside one (the large barn).

Now fn_clearSpot.sqf tries its outline against solid shapes where it is to be put down, and gives the nearest clear
place on the same floor: slid up to 1.2 m, toward whoever puts it down first, else turned where it is and slid, else
slid up to 1.8 m. fn_srvSetDown.sqf (set down from a carry) and fn_dragStop.sqf (a SKED let go from a drag) put it
there, and it lies still.

Measured with that (hidden run 2, the same stall, 5 set downs): 2 were still bad. Slid toward the rescuer, it was put
under his own feet: he stood on its foot end, pressed it through the floor, and it was thrown onto the stall wall two
seconds later. So a clear place is also one where nobody stands in it or lies beside it. And it was set down on the
highest floor between its handles while its head end, beyond them, lay 0.11 m inside a heap of bedding: now on the
highest under all of its outline.

The function is mirrored here over a small world of walls and floors, and fn_clearSpot.sqf itself is run in SQF-VM
against the mirror.
"""
import math
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
ADDON = ROOT / "addons/acme_sked_ace"
F = ADDON / "functions"

# the wrapped SKED: its bounding box, the root of its drag strap (its head end)
BOX = ((-0.408, -1.049, -0.003), (0.408, 2.521, 0.383))
ROOT_Y = 0.998
HEIGHTS = (0.12, 0.3)
FAR = (0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2)
FARTHER = (1.5, 1.8)
STANDS, LIES = -0.05, 0.5
ROUND = (0, 45, -45, 90, -90, 135, -135, 180)
TURNS = (0, 30, -30, 60, -60, 90)


def read(name):
    return (F / name).read_text(encoding="utf-8")


def flat(source):
    source = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))
    return " ".join(source.split())


def sind(a):
    return math.sin(math.radians(a))


def cosd(a):
    return math.cos(math.radians(a))


# ---- a small world ---------------------------------------------------------------------------------------------
class Scene:
    """solids: (x0, x1, y0, y1, z0, z1, kind) with kind "wall", "man" or "hanging"; floors: (x0, x1, y0, y1, top);
    men: who else is near, (x, y, lies). The terrain is flat at 0."""

    def __init__(self, solids=(), floors=(), men=()):
        self.solids = list(solids)
        self.floors = list(floors)
        self.men = list(men)

    def ray(self, a, b):
        """What a line from a to b enters, nearest first: (part of the way, normal, kind). Like the engine, a line that
        starts inside a shape does not meet it."""
        hits = []
        for x0, x1, y0, y1, z0, z1, kind in self.solids:
            t0, t1, axis, miss = 0.0, 1.0, -1, False
            for k, (lo, hi) in enumerate(((x0, x1), (y0, y1), (z0, z1))):
                p, d = a[k], b[k] - a[k]
                if abs(d) < 1e-5:      # (as in the VM, where a number this small divides as zero)
                    if p < lo or p > hi:
                        miss = True
                else:
                    ta, tb = (lo - p) / d, (hi - p) / d
                    if ta > tb:
                        ta, tb = tb, ta
                    if ta > t0:
                        t0, axis = ta, k
                    t1 = min(t1, tb)
            if not miss and t0 <= t1 and axis >= 0:
                normal = [0, 0, 0]
                normal[axis] = 1
                hits.append((t0, tuple(normal), kind))
        return sorted(hits)

    def floor(self, x, y, z_from, z_to):
        tops = [h for x0, x1, y0, y1, h in self.floors if x0 <= x <= x1 and y0 <= y <= y1 and z_to <= h <= z_from]
        return max(tops) if tops else None


def solid(hit):
    return hit[2] == "wall" and abs(hit[1][2]) < 0.7


# ---- the mirror of fn_clearSpot.sqf ------------------------------------------------------------------------------
ROOM = 0.1      # a new place has this to spare beyond each of its ends


def outline(box=BOX, root_y=ROOT_Y, grow=0.0):
    (x0, y0, _), (x1, y1, _) = box
    if root_y is not None:
        y1 = min(y1, root_y + 0.05)
    ya, yb = y0 - grow, y1 + grow
    lines = [(x0, ya + (yb - ya) * i / 8, x1, ya + (yb - ya) * i / 8) for i in range(9)]
    lines += [(x, ya, x, yb) for x in (x0, (x0 + x1) / 2, x1)]
    lines += [(x0, ya, x1, yb), (x1, ya, x0, yb)]
    return x0, x1, y0, y1, lines


def clear_spot(scene, at, heading, feet=None, box=BOX, root_y=ROOT_Y, carried=False):
    x0, x1, y0, y1, lines = outline(box, root_y)
    roomy = outline(box, root_y, ROOM)[4]
    mx, my, z = at

    def floor(cx, cy, sin, cos):
        high, over, under, rows = -1e9, -1e9, 1e9, []
        for x in ((x0 + x1) / 2, x0, x1):
            rows.append([])
            for part in (0, 0.25, 0.5, 0.75, 1):
                y = y0 + (y1 - y0) * part
                here = 0.0
                top = scene.floor(cx + x * cos + y * sin, cy - x * sin + y * cos, z + 0.3, z - 3)
                if top is not None and top > here:
                    here = top
                if x == (x0 + x1) / 2:
                    high = max(high, here)
                over, under = max(over, here), min(under, here)
                rows[-1].append(here)
        # even: no place more than 0.15 m off the line between its neighbours along it, or 0.1 m across it
        even = True
        mid, left, right = rows
        for i in range(5):
            if abs(left[i] - 2 * mid[i] + right[i]) > 0.1:
                even = False
            if 0 < i < 4 and any(abs(row[i - 1] - 2 * row[i] + row[i + 1]) > 0.15 for row in rows):
                even = False
        return high, over, under, even

    def walled(cx, cy, sin, cos, ground, tried):
        for ax, ay, bx, by in tried:
            for h in HEIGHTS:
                a = (cx + ax * cos + ay * sin, cy - ax * sin + ay * cos, ground + h)
                b = (cx + bx * cos + by * sin, cy - bx * sin + by * cos, ground + h)
                if any(solid(hit) for hit in scene.ray(a, b)) or any(solid(hit) for hit in scene.ray(b, a)):
                    return True
        return False

    sin0, cos0 = sind(heading), cosd(heading)
    # who stands or lies near (the rescuer too): its outline keeps this far from him
    men = [(x, y, LIES if lies else STANDS) for x, y, lies in scene.men]
    if feet is not None and math.hypot(feet[0] - mx, feet[1] - my) <= 5:
        men.append((feet[0], feet[1], STANDS))
    if feet is not None and math.hypot(feet[0] - mx, feet[1] - my) > 4:
        feet = None
    high0, over0, under0, even0 = floor(mx, my, sin0, cos0)
    walled0 = walled(mx, my, sin0, cos0, high0, lines)
    # a carried litter's floor is the one he stands on, where there is a step under it
    spread0 = over0 - under0
    if carried and not even0 and feet is not None and abs(feet[2] - high0) > 0.3:
        high0 = feet[2]
        spread0 = 0
        walled0 = walled0 or walled(mx, my, sin0, cos0, high0, lines)
    if not walled0 and (not carried or even0):
        return []

    def fits(cx, cy, direction, only_even):
        sin, cos = sind(direction), cosd(direction)
        for px, py, keep in men:
            if off_outline(px, py, cx, cy, direction, box, root_y) < keep:
                return 0
        high, over, under, even = floor(cx, cy, sin, cos)
        if abs(high - high0) > 0.3 or over - under > spread0 + 0.25 or (only_even and not even):
            return 0
        if walled(cx, cy, sin, cos, high, roomy):
            return 0
        if feet is None:
            return 2
        rx, ry = feet[0] - cx, feet[1] - cy
        nx = min(max(rx * cos - ry * sin, x0), x1)
        ny = min(max(rx * sin + ry * cos, y0), y1)
        near = (cx + nx * cos + ny * sin, cy - nx * sin + ny * cos, high + 0.3)
        eye = (feet[0], feet[1], feet[2] + 0.5)
        return 1 if any(solid(hit) for hit in scene.ray(eye, near)) else 2

    found, spare = [], []
    toward = heading + 90 if feet is None else math.degrees(math.atan2(feet[0] - mx, feet[1] - my))
    for slides, only_even in (((0,) + FAR, True), ((0,) + FAR, False), (FARTHER, False))[:3 if walled0 else 1]:
        for turn in (TURNS if walled0 else (0,)):
            for far in slides:
                if far == 0 and turn == 0:
                    continue
                for angle in (ROUND if far else (0,)):
                    east, north = far * sind(toward + angle), far * cosd(toward + angle)
                    fit = fits(mx + east, my + north, heading + turn, only_even)
                    if fit == 2:
                        found = [east, north, turn]
                        break
                    if fit == 1 and not spare:
                        spare = [east, north, turn]
                if found:
                    break
            if found:
                break
        if found or (spare and not only_even):
            break
    return found or (spare if walled0 else [])


def off_outline(px, py, cx, cy, direction, box=BOX, root_y=ROOT_Y):
    """How far a place is from its outline when its middle is at cx, cy: less than nothing inside it."""
    x0, x1, y0, y1, _ = outline(box, root_y)
    sin, cos = sind(direction), cosd(direction)
    rx, ry = px - cx, py - cy
    lx, ly = rx * cos - ry * sin, rx * sin + ry * cos
    dx, dy = max(x0 - lx, lx - x1), max(y0 - ly, ly - y1)
    if dx > 0 or dy > 0:
        return math.hypot(max(dx, 0), max(dy, 0))
    return max(dx, dy)


def off_him(at, heading, shift, man):
    east, north, turn = shift if shift else (0, 0, 0)
    return off_outline(man[0], man[1], at[0] + east, at[1] + north, heading + turn)


def corners(at, heading, shift=(), box=BOX, root_y=ROOT_Y):
    x0, x1, y0, y1, _ = outline(box, root_y)
    east, north, turn = shift if shift else (0, 0, 0)
    cx, cy, sin, cos = at[0] + east, at[1] + north, sind(heading + turn), cosd(heading + turn)
    return [(cx + x * cos + y * sin, cy - x * sin + y * cos) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def overlaps(scene, at, heading, shift=(), ground=0.0):
    """Independent of the lines the function draws: does its outline, as a rectangle, overlap a wall (walls here are
    boxes along the axes: separating axes of the two rectangles)."""
    pts = corners(at, heading, shift)
    for x0, x1, y0, y1, z0, z1, kind in scene.solids:
        if kind != "wall" or z1 < ground + 0.12 or z0 > ground + 0.3:
            continue
        wall = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        apart = False
        for poly in (pts, wall):
            for i in range(4):
                ex, ey = poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]
                ax, ay = -ey, ex
                pa = [p[0] * ax + p[1] * ay for p in pts]
                pb = [p[0] * ax + p[1] * ay for p in wall]
                if max(pa) < min(pb) or max(pb) < min(pa):
                    apart = True
        if not apart:
            return True
    return False


# ---- the cases ---------------------------------------------------------------------------------------------------
STALL_WALL = (0.9, 1.0, -3.0, 3.0, 0.0, 1.3, "wall")       # a wall along y at x = 0.9 to 1.0, 1.3 m high
# a corridor 1.0 m wide between rows of walls (it is wider than the rows are apart: it fits between none of them), a
# wall across the corridor and its end 1.5 m beyond that
CORRIDOR = ([(side * (0.5 + 0.5 * k), side * (0.6 + 0.5 * k), -9, 9, 0, 2, "wall") for side in (-1, 1) for k in range(6)]
            + [(-0.5, 0.5, -0.05, 0.05, 0, 2, "wall"), (-0.5, 0.5, 1.5, 1.6, 0, 2, "wall")])
CORRIDOR = [(min(a, b), max(a, b)) + tuple(rest) for a, b, *rest in CORRIDOR]


def test_in_the_open_it_is_put_down_where_it_is():
    assert clear_spot(Scene(), (0, 0, 0.55), 0, (0.4, 1.0, 0)) == []
    # a wall beside it that it does not touch
    assert clear_spot(Scene([STALL_WALL]), (0.4, 0, 0.55), 0, (0, 1.0, 0)) == []
    assert not overlaps(Scene([STALL_WALL]), (0.4, 0, 0.55), 0)


def test_through_a_stall_wall_it_goes_to_his_side_of_it():
    scene = Scene([STALL_WALL])
    # the lead stands west of the wall at its head handle; it lies along the wall, its east half in it
    at, feet = (0.7, 0, 0.55), (0.25, 1.0, 0)
    assert overlaps(scene, at, 0)
    shift = clear_spot(scene, at, 0, feet)
    assert shift and shift[2] == 0
    assert not overlaps(scene, at, 0, shift)
    assert shift[0] < 0                                     # west, to his side
    # 0.7 + 0.408 - 0.9 = 0.21 m in the wall; he stands at the corner of its head end, and is not left standing in it
    assert off_him(at, 0, (), feet) == pytest.approx(0.042, abs=1e-3)
    assert off_him(at, 0, shift, feet) >= STANDS
    assert math.hypot(shift[0], shift[1]) <= 0.45 + 1e-9
    # the same from the other side of the wall
    at, feet = (1.2, 0, 0.55), (1.7, 1.0, 0)
    shift = clear_spot(scene, at, 0, feet)
    assert shift and shift[0] > 0 and not overlaps(scene, at, 0, shift)
    assert off_him(at, 0, shift, feet) >= STANDS


def test_it_is_not_put_under_anybodys_feet():
    scene = Scene([STALL_WALL])
    # (the stall of the hidden run: he holds it at his right side, its middle 0.39 m right of him and 0.24 m behind
    # him, 2 cm inside its outline; its other side is 0.3 m in the wall)
    at = (0.8, 0, 0.55)
    feet = (at[0] - 0.39, at[1] + 0.24, 0)
    assert overlaps(scene, at, 0)
    assert off_him(at, 0, (), feet) == pytest.approx(-0.018, abs=1e-3)
    shift = clear_spot(scene, at, 0, feet)
    assert shift and not overlaps(scene, at, 0, shift)
    assert off_him(at, 0, shift, feet) >= STANDS
    assert math.hypot(shift[0], shift[1]) <= 1.2 + 1e-9
    # without him it would simply have gone 0.3 m his way
    alone = clear_spot(scene, at, 0, None)
    assert math.hypot(alone[0], alone[1]) < math.hypot(shift[0], shift[1])
    # somebody else who stands where it would go: not there either
    other = (at[0] + shift[0], at[1] + shift[1], False)
    crowded = Scene([STALL_WALL], men=[other])
    moved = clear_spot(crowded, at, 0, feet)
    assert moved and moved != shift and not overlaps(crowded, at, 0, moved)
    assert off_him(at, 0, moved, other) >= STANDS and off_him(at, 0, moved, feet) >= STANDS
    # and it keeps half a metre from somebody who lies there
    lying = (at[0] - 0.9, at[1] - 0.6, True)
    beside = Scene([STALL_WALL], men=[lying])
    moved = clear_spot(beside, at, 0, feet)
    assert moved and not overlaps(beside, at, 0, moved)
    assert off_him(at, 0, moved, lying) >= LIES
    # where it hangs with nothing solid in it, it is put down as before, whoever stands at it
    assert clear_spot(Scene(men=[(0.1, 0.2, False)]), (0, 0, 0.55), 0, (-0.39, 0.24, 0)) == []


def test_a_place_where_the_floor_is_even_comes_first():
    # (the side door of the grey barn: a step 0.2 m high beside the wall it reaches into)
    wall = (0.9, 1.0, -3.0, 3.0, 0.0, 2.0, "wall")
    edge = 0.2
    step = (-1.5, edge, -3.0, 3.0, 0.2)                     # a step along the wall, its edge under where it would go
    at = (0.7, 0, 0.55)
    plain = clear_spot(Scene([wall]), at, 0, None)
    xs = [x for x, _ in corners(at, 0, plain)]
    assert plain and min(xs) < edge < max(xs)               # by itself it would go across the step's edge
    scene = Scene([wall], floors=[step])
    shift = clear_spot(scene, at, 0, None)
    assert shift and shift != plain and not overlaps(scene, at, 0, shift)
    xs = [x for x, _ in corners(at, 0, shift)]
    assert min(xs) >= edge - 1e-9 or max(xs) <= edge + 1e-9         # now all of it on the step or all of it off it
    assert math.hypot(shift[0], shift[1]) <= 1.2 + 1e-9
    # where there is no even place within 1.2 m it still goes clear of the wall: steps 0.3 m wide everywhere
    stairs = Scene([wall], floors=[(-9 + 0.6 * k, -9 + 0.6 * k + 0.3, -9, 9, 0.2) for k in range(30)])
    shift = clear_spot(stairs, at, 0, None)
    assert shift and not overlaps(stairs, at, 0, shift)


def test_a_carried_litter_is_not_set_down_across_a_step():
    # (the ramp at the side door of the grey barn, 2026-12-10: set down across its corner, it leaned 17 degrees)
    step = (-3.0, 0.0, -3.0, 3.0, 0.25)                     # a step whose edge runs under its middle; no wall
    scene = Scene(floors=[step])
    at, feet = (0.1, 0, 0.8), (-0.3, 0.3, 0.25)
    # let go from a drag it lies where it was pulled to
    assert clear_spot(scene, at, 0, feet) == []
    shift = clear_spot(scene, at, 0, feet, carried=True)
    assert shift
    xs = [x for x, _ in corners(at, 0, shift)]
    assert min(xs) >= -1e-9 or max(xs) <= 1e-9              # all of it on the step or all of it off it
    assert off_him(at, 0, shift, feet) >= STANDS
    assert math.hypot(shift[0], shift[1]) <= 1.2 + 1e-9
    # on even ground, on a slope and along a ramp it is set down where it is
    assert clear_spot(Scene(), at, 0, feet, carried=True) == []
    ramp = Scene(floors=[(-3, 3, -3 + 0.1 * k, -2.9 + 0.1 * k, 0.05 * k) for k in range(60)])     # rises 0.5 m per metre
    assert clear_spot(ramp, (0, 0, 2.0), 0, None, carried=True) == []
    # on stairs with no even place near it stays
    stairs = Scene(floors=[(-9, 9, -9 + 0.3 * k, -8.7 + 0.3 * k, 0.17 * k) for k in range(60)])
    assert clear_spot(stairs, (0, 0, 5.6), 0, None, carried=True) == []


def test_a_last_look_farther_off():
    # no place within 1.2 m, one 1.5 m back along the corridor
    scene = Scene(CORRIDOR)
    at = (0, 0.3, 0.55)
    assert overlaps(scene, at, 0)
    shift = clear_spot(scene, at, 0, None)
    assert shift and not overlaps(scene, at, 0, shift)
    assert 1.2 < math.hypot(shift[0], shift[1]) <= 1.8 + 1e-9


def test_mostly_beyond_the_wall_it_still_comes_back_to_him():
    scene = Scene([STALL_WALL])
    # only its edge is on his side: the near clear place is beyond the wall, where he cannot reach it
    at, feet = (1.3, 0, 0.55), (0.3, 1.0, 0)
    shift = clear_spot(scene, at, 0, feet)
    assert shift and not overlaps(scene, at, 0, shift)
    assert at[0] + shift[0] + 0.408 <= 0.9 + 1e-9


def test_across_a_wall_it_is_slid_along_itself_to_him():
    wall = (-3.0, 3.0, 0.3, 0.4, 0.0, 2.5, "wall")          # a wall along x: it reaches through it lengthways
    scene = Scene([wall])
    at, feet = (0, 0.3, 0.55), (0.4, -0.6, 0)                # he is at its foot end, south of the wall
    assert overlaps(scene, at, 0)
    shift = clear_spot(scene, at, 0, feet)
    assert shift and not overlaps(scene, at, 0, shift)
    assert all(y <= 0.3 + 1e-9 for _, y in corners(at, 0, shift))    # all of it south of the wall, on his side
    assert off_him(at, 0, shift, feet) >= STANDS
    assert math.hypot(shift[0], shift[1]) <= 1.2 + 1e-9


def test_in_a_narrow_stall_it_is_turned_along_it():
    # two walls 1.3 m apart; it lies across both; no slide of 1.2 m clears both: it is turned along the stall
    scene = Scene([(-0.75, -0.65, -4, 4, 0, 1.3, "wall"), (0.65, 0.75, -4, 4, 0, 1.3, "wall")])
    at, feet = (0.0, 0.0, 0.55), (0.0, 0.3, 0)
    assert overlaps(scene, at, 90)
    shift = clear_spot(scene, at, 90, feet)
    assert shift and shift[2] != 0
    assert not overlaps(scene, at, 90, shift)
    assert all(-0.65 <= x <= 0.65 for x, _ in corners(at, 90, shift))
    assert off_him(at, 90, shift, feet) >= STANDS


def test_nobody_there_it_takes_the_nearest_clear_place():
    scene = Scene([STALL_WALL])
    at = (0.7, 0, 0.55)
    shift = clear_spot(scene, at, 0, None)
    assert shift and not overlaps(scene, at, 0, shift)
    assert math.hypot(shift[0], shift[1]) <= 0.45 + 1e-9
    # a rescuer who is far away (gone) counts as nobody
    assert clear_spot(scene, at, 0, (30, 0, 0)) == shift


def test_men_and_what_hangs_on_something_are_not_solid():
    box = (0.2, 0.5, -0.3, 0.3, 0.0, 1.8)
    assert clear_spot(Scene([box + ("man",)]), (0, 0, 0.55), 0, (0, 1.2, 0)) == []
    assert clear_spot(Scene([box + ("hanging",)]), (0, 0, 0.55), 0, (0, 1.2, 0)) == []
    assert clear_spot(Scene([box + ("wall",)]), (0, 0, 0.55), 0, (0, 1.2, 0)) != []     # a post or a crate is


def test_a_low_sill_and_a_floor_are_not_walls():
    # a sill 10 cm high across it, and the floor it lies on
    scene = Scene([(-3, 3, 0.2, 0.3, 0.0, 0.10, "wall"), (-5, 5, -5, 5, -0.2, 0.0, "wall")], floors=[(-5, 5, -5, 5, 0.0)])
    assert clear_spot(scene, (0, 0, 0.55), 0, (0.4, 1.0, 0)) == []


def test_it_stays_on_the_floor_it_was_over():
    # a floor 0.6 m over the ground that ends at x = 0; a wall on the floor at x = 0.5: the clear places to the west
    # hang over the edge of the floor, so it goes east past the wall or along it, never off the floor
    floor = (0.0, 6.0, -6.0, 6.0, 0.6)
    wall = (0.5, 0.6, -1.5, 1.5, 0.6, 2.0, "wall")
    scene = Scene([wall], floors=[floor])
    at, feet = (0.45, 0, 1.15), (0.45, 1.3, 0.6)
    assert overlaps(scene, at, 0, ground=0.6)
    shift = clear_spot(scene, at, 0, feet)
    assert shift and not overlaps(scene, at, 0, shift, ground=0.6)
    assert all(x >= -1e-9 for x, y in corners(at, 0, shift))        # all of it over the floor
    # without the floor's edge it would simply have gone west, to him
    west = clear_spot(Scene([wall], floors=[(-6.0, 6.0, -6.0, 6.0, 0.6)]), at, 0, feet)
    assert west[0] < 0 and math.hypot(west[0], west[1]) < math.hypot(shift[0], shift[1])


def test_carried_outside_a_raised_floor_it_stays_on_the_ground_he_stands_on():
    # (the grey barn, 2026-12-10: its floor is 0.6 m over the ground outside; carried along the outside of its wall
    # with its end reaching in over that floor, it was left where it was, through the wall)
    inside = (0.6, 6.0, -6.0, 6.0, 0.6)                     # the barn's floor, east of its wall
    wall = (0.5, 0.6, -6.0, 6.0, 0.0, 3.0, "wall")
    scene = Scene([wall], floors=[inside])
    at, feet = (0.3, 0, 0.55), (-0.1, 0.25, 0)              # he is on the ground outside
    assert overlaps(scene, at, 60, ground=0)
    shift = clear_spot(scene, at, 60, feet, carried=True)
    assert shift and not overlaps(scene, at, 60, shift, ground=0)
    assert all(x <= 0.5 + 1e-9 for x, y in corners(at, 60, shift))      # all of it outside, on the ground
    assert off_him(at, 60, shift, feet) >= STANDS


def test_no_clear_place_near_it_is_left_where_it_is():
    # a cell that is shorter than it is long both ways
    scene = Scene([(-0.9, -0.8, -9, 9, 0, 2, "wall"), (0.8, 0.9, -9, 9, 0, 2, "wall"),
                   (-9, 9, -0.9, -0.8, 0, 2, "wall"), (-9, 9, 0.8, 0.9, 0, 2, "wall")])
    assert clear_spot(scene, (0, 0, 0.55), 0, None) == []
    assert clear_spot(scene, (0, 0, 0.55), 0, (0.3, 0.3, 0)) == []


# ---- the sources -------------------------------------------------------------------------------------------------
def test_fn_clear_spot_is_a_function_of_the_addon():
    config = (ADDON / "config.cpp").read_text(encoding="utf-8")
    assert "class clearSpot {};" in config
    assert (F / "fn_clearSpot.sqf").exists()


def test_fn_clear_spot_draws_these_lines():
    src = flat(read("fn_clearSpot.sqf"))
    assert 'params ["_litter", "_at", "_heading", ["_who", objNull], ["_carried", false]];' in src
    # its outline without its drag strap
    assert ('if (count _root == 3 && {getNumber (configOf _litter >> "acmeDragStrap") > 0}) then '
            "{_y1 = _y1 min ((_root select 1) + 0.05);};") in src
    assert "([0.12, 0.3] findIf {" in src
    # both ways: a line that starts inside a shape does not meet it
    assert src.count('lineIntersectsSurfaces [_a, _b, _litter, _who, true, -1, "GEOM", "NONE"]') == 1
    assert src.count('lineIntersectsSurfaces [_b, _a, _litter, _who, true, -1, "GEOM", "NONE"]') == 1
    # men, what hangs on something, the ground and what faces up are not in its way
    assert ('!isNull _thing && {!(_thing isKindOf "CAManBase")} && {isNull attachedTo _thing} '
            "&& {abs ((_this select 1) select 2) < 0.7}") in src
    assert "} forEach (_slides select {_x > 0 || {_turn != 0}});" in src
    # first where the floor is even, then where it is no more uneven than it was, then farther off
    assert ("} forEach ([[[0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2], true], [[0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2], false], "
            "[[1.5, 1.8], false]] select [0, [1, 3] select _walled0]);") in src
    assert "if (_found isNotEqualTo [] || {!_onlyEven && {_spare isNotEqualTo []}}) exitWith {};" in src
    assert "if (abs ((_left select _i) - 2 * _x + (_right select _i)) > 0.1) then {_even = false;};" in src
    assert "if (abs ((_x select (_i - 1)) - 2 * (_x select _i) + (_x select (_i + 1))) > 0.15) then {_even = false;};" in src
    # nobody is left standing in it, and it keeps off somebody who lies
    assert ('private _men = ((ASLToAGL _at) nearEntities ["CAManBase", 5]) select {isNull attachedTo _x && {isNull objectParent _x}};') in src
    assert '[_p select 0, _p select 1, [-0.05, 0.5] select (stance _x == "PRONE" || {lifeState _x == "INCAPACITATED"})]' in src
    assert ("private _off = if (_dx > 0 || {_dy > 0}) then {sqrt (((_dx max 0) ^ 2) + ((_dy max 0) ^ 2))} else {_dx max _dy}; "
            "_off < (_x select 2) }) >= 0) exitWith {0};") in src
    # (looked at first: it costs no lines)
    assert src.index("_off < (_x select 2)") < src.index('([_cx, _cy, _sin, _cos] call _floor) params ["_high", "_over", "_under", "_even"];')
    assert "} forEach ([[0, 45, -45, 90, -90, 135, -135, 180], [0]] select (_far == 0));" in src
    assert "} forEach ([[0], [0, 30, -30, 60, -60, 90]] select _walled0);" in src
    assert "if (abs (_high - _high0) > 0.3 || {_over - _under > _spread0 + 0.25} || {_onlyEven && {!_even}}) exitWith {0};" in src
    assert "private _spread0 = _over0 - _under0;" in src
    # the floor is looked at under all of it, and it is set down on what is under its middle line
    assert "} forEach [(_x0 + _x1) / 2, _x0, _x1];" in src and "[_high, _over, _under, _even] };" in src
    assert "private _walled0 = [_mx, _my, _sin0, _cos0, _high0, _lines] call _walled;" in src
    # a carried litter's floor is his where there is a step under it
    assert ("if (_carried && {!_even0} && {_feet isNotEqualTo []} && {abs ((_feet select 2) - _high0) > 0.3}) then { "
            "_high0 = _feet select 2; _spread0 = 0; if (!_walled0) then {_walled0 = [_mx, _my, _sin0, _cos0, _high0, _lines] call _walled;}; };") in src
    assert src.index("private _feet = ") < src.index("private _walled0 = ")
    # with nothing solid in it only a carried litter is moved, and only to an even place on his side
    assert "if (!_walled0 && {!_carried || {_even0}}) exitWith {[]};" in src
    # a new place has 0.1 m to spare beyond its ends
    assert "private _lines = 0 call _drawn; private _roomy = 0.1 call _drawn;" in src
    assert "if ([_cx, _cy, _sin, _cos, _high, _roomy] call _walled) exitWith {0};" in src
    assert src.rstrip().endswith("if (_found isEqualTo [] && {_walled0}) then {_found = _spare;}; _found")


def test_set_down_from_a_carry_uses_it():
    src = flat(read("fn_srvSetDown.sqf"))
    ask = src.index('private _spot = [_litter, _mid, _dir, _litter getVariable ["acme_sked_lead", objNull], true] call acme_sked_fnc_clearSpot;')
    # asked while it still hangs on the lead and he is still known; the floor is then looked for at the place it gives
    assert ask < src.index("} forEach _points;") < src.index("detach _litter;")
    # on the highest floor under all of it: between its handles, and from end to end under its middle and its sides
    # (as far out as it is solid: 0.7 of its box, not the edge of its box, which is 8 cm outside what is solid of it)
    assert ("private _points = [0, 0.25, 0.5, 0.75, 1] apply {((_ends select 0) vectorMultiply (1 - _x)) vectorAdd "
            "((_ends select 1) vectorMultiply _x)};") in src
    assert ("{ private _px = _x; {_points pushBack [_px, _y0 + (_y1 - _y0) * _x, 0];} forEach [0, 0.25, 0.5, 0.75, 1]; } "
            "forEach [((_low select 0) + (_top select 0)) / 2, (_low select 0) * 0.7, (_top select 0) * 0.7];") in src
    assert ('if (count _root == 3 && {getNumber (configOf _litter >> "acmeDragStrap") > 0}) then '
            "{_y1 = _y1 min ((_root select 1) + 0.05);};") in src
    assert ask < src.index('_litter setVariable ["acme_sked_lead", nil, true];')
    assert '_spot params [["_east", 0], ["_north", 0], ["_turn", 0]];' in src
    assert ("if (_spot isNotEqualTo []) then { private _rx = (_from select 0) - (_mid select 0); private _ry = (_from select 1) - (_mid select 1); "
            "_from = [(_mid select 0) + _east + _rx * cos _turn + _ry * sin _turn, (_mid select 1) + _north - _rx * sin _turn + _ry * cos _turn, _from select 2]; };") in src
    assert '["ace_common_setDir", [_litter, _dir + _turn], _litter] call CBA_fnc_targetEvent;' in src
    # and it lies still, where it is local
    assert '["acme_sked_still", [_litter], _litter] call CBA_fnc_targetEvent;' in src
    events = flat((ADDON / "XEH_postInit.sqf").read_text(encoding="utf-8"))
    assert ('["acme_sked_still", { params ["_thing"]; if (!isNull _thing && {isNull attachedTo _thing}) then '
            "{_thing setVelocity [0, 0, 0];}; }] call CBA_fnc_addEventHandler;") in events


def test_a_sked_let_go_from_a_drag_uses_it_and_nothing_else_does():
    src = flat(read("fn_dragStop.sqf"))
    # only what is dragged by a strap (the SKED): not the Talon II, the wheeled carrier or a casualty
    ask = src.index('if (_geometry isNotEqualTo [] && {getNumber (configOf _body >> "acmeDragStrap") > 0} && {isNull objectParent _body}) then { '
                    "_spot = if (_before isEqualTo []) then { "
                    "[_body, getPosASLVisual _body, (_dir select 0) atan2 (_dir select 1), _unit] call acme_sked_fnc_clearSpot")
    assert src.index("private _spot = [];") < ask < src.index("detach _body;")
    # (B434: put back where it lay before he climbed or got into a vehicle, it is cleared from there, without him)
    assert "[_body, _at, (_dir select 0) atan2 (_dir select 1), objNull] call acme_sked_fnc_clearSpot" in src
    assert src.count("acme_sked_fnc_clearSpot") == 2
    # at the place it gives it is laid on the ground as a litter that was held by its handles is
    assert "{(_geometry select 4) > 0 || {(_motion param [20,0]) > 0} || {_spot isNotEqualTo []}}" in src
    assert "_front = _front call _put; _back = _back call _put; _at = _at call _put;" in src
    assert '["acme_drag_setDown", [_body, _at, _dir, _up], _body] call CBA_fnc_targetEvent;' in src
    for name in ("acme_talon", "acme_equipment"):
        config = ROOT / "addons" / name / "config.cpp"
        if config.exists():
            assert not re.search(r"acmeDragStrap\s*=\s*[1-9]", config.read_text(encoding="utf-8", errors="replace"))


def test_the_turn_is_the_same_everywhere():
    # a heading grows clockwise: a point east of the middle goes south when it turns right
    turn = 90
    rx, ry = 1.0, 0.0
    assert (rx * cosd(turn) + ry * sind(turn), -rx * sind(turn) + ry * cosd(turn)) == pytest.approx((0, -1))
    for name in ("fn_srvSetDown.sqf", "fn_dragStop.sqf"):
        assert "+ _rx * cos _turn + _ry * sin _turn, (_mid select 1) + _north - _rx * sin _turn + _ry * cos _turn" in flat(read(name))
    # (and in its own axes in fn_clearSpot.sqf: across is east at heading 0, along is north)
    assert "private _a = [_cx + _ax * _cos + _ay * _sin, _cy - _ax * _sin + _ay * _cos, 0];" in flat(read("fn_clearSpot.sqf"))


# ---- fn_clearSpot.sqf itself, run in SQF-VM over the same world ----------------------------------------------------
def sqf(value):
    if isinstance(value, str):
        return '"%s"' % value
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(sqf(v) for v in value) + "]"
    return repr(float(value))


def call_first(source, command, function):
    """`command [ ... ]` -> `([ ... ] call function)` (the VM has no such command)."""
    out, at = [], 0
    while True:
        k = source.find(command + " [", at)
        if k < 0:
            return "".join(out) + source[at:]
        start = k + len(command) + 1
        depth, end = 0, start
        while True:
            depth += {"[": 1, "]": -1}.get(source[end], 0)
            end += 1
            if depth == 0:
                break
        out.append(source[at:k] + "(" + source[start:end] + " call " + function + ")")
        at = end


VM_WORLD = """
B433_things = [];
{B433_things pushBack ("Land_Wall" createVehicle [0, 0, 0]);} forEach B433_solids;
B433_ground = "Land_Wall" createVehicle [0, 0, 0];
B433_rays = {
    params ["_a", "_b", "", "", "", "", "_lod"];
    private _hits = [];
    if (_lod == "ROADWAY") then {
        private _tops = [];
        {
            _x params ["_x0", "_x1", "_y0", "_y1", "_h"];
            if (_x0 <= (_a select 0) && {(_a select 0) <= _x1} && {_y0 <= (_a select 1)} && {(_a select 1) <= _y1} && {_h <= (_a select 2)} && {_h >= (_b select 2)}) then {_tops pushBack _h;};
        } forEach B433_floors;
        _tops sort false;
        {_hits pushBack [[_a select 0, _a select 1, _x], [0, 0, 1], B433_ground, B433_ground];} forEach _tops;
    } else {
        private _found = [];
        {
            private _box = _x;
            private _thing = B433_things select _forEachIndex;
            private _t0 = 0; private _t1 = 1; private _axis = -1; private _miss = false;
            {
                private _p = _a select _forEachIndex;
                private _d = (_b select _forEachIndex) - _p;
                private _lo = _box select (2 * _forEachIndex);
                private _hi = _box select (2 * _forEachIndex + 1);
                if (abs _d < 1e-5) then {
                    if (_p < _lo || {_p > _hi}) then {_miss = true;};
                } else {
                    private _ta = (_lo - _p) / _d; private _tb = (_hi - _p) / _d;
                    if (_ta > _tb) then {private _s = _ta; _ta = _tb; _tb = _s;};
                    if (_ta > _t0) then {_t0 = _ta; _axis = _forEachIndex;};
                    _t1 = _t1 min _tb;
                };
            } forEach [0, 1, 2];
            if (!_miss && {_t0 <= _t1} && {_axis >= 0}) then {
                private _normal = [0, 0, 0];
                _normal set [_axis, 1];
                _found pushBack [_t0, _normal, _thing];
            };
        } forEach B433_solids;
        {_hits pushBack [[0, 0, 0], _x select 1, _x select 2, _x select 2];} forEach _found;
    };
    _hits
};
"""


def run_spot(scene, cases):
    """The cases do not depend on each other: a quarter of them in each of four VMs (one VM took minutes for a corridor)."""
    parts = [cases[k::4] for k in range(4)]
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda part: run_part(scene, part), parts))
    return [done[k % 4][k // 4] for k in range(len(cases))]


def run_part(scene, cases):
    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required")
    body = read("fn_clearSpot.sqf")
    # (the VM has no world: its lines, its terrain, the litter's box and config, and who hangs or is a man come from here)
    body = call_first(body, "lineIntersectsSurfaces", "B433_rays")
    for old, new, count in (
            ("getTerrainHeightASL _from", "0", 1),
            ("(0 boundingBoxReal _litter)", "B433_box", 1),
            ('getArray (configOf _litter >> "acmeTowRoot")', "B433_root", 1),
            ('getNumber (configOf _litter >> "acmeDragStrap")', "1.45", 1),
            ("isNull attachedTo _thing", "!(_thing in B433_hanging)", 1),
            ("isNull attachedTo (_x select 2)", "true", 1),
            ('(_thing isKindOf "CAManBase")', "(_thing in B433_men)", 1),
            ("if (isNull _litter) exitWith {[]};", "", 1),
            ("if (isNull _who) then {[]} else {getPosASL _who}", "_who", 1),
            ('((ASLToAGL _at) nearEntities ["CAManBase", 5]) select {isNull attachedTo _x && {isNull objectParent _x}}',
             "B433_near + ([[], [_who]] select (_who isNotEqualTo []))", 1),
            ("private _p = getPosASL _x;", "private _p = _x;", 1),
            ('(stance _x == "PRONE" || {lifeState _x == "INCAPACITATED"})', "((_x param [3, 0]) > 0)", 1)):
        assert body.count(old) == count, old
        body = body.replace(old, new)
    kinds = [s[6] for s in scene.solids]
    code = "B433_solids = %s;\nB433_floors = %s;\nB433_box = %s;\nB433_root = [0, %r, 0.002];\n%s\n" % (
        sqf([s[:6] for s in scene.solids]), sqf(scene.floors), sqf(BOX), ROOT_Y, VM_WORLD)
    code += "B433_near = %s;\n" % sqf([(x, y, 0, 1 if lies else 0) for x, y, lies in scene.men])
    code += "B433_men = [%s];\nB433_hanging = [%s];\n" % (
        ",".join("B433_things select %d" % i for i, k in enumerate(kinds) if k == "man"),
        ",".join("B433_things select %d" % i for i, k in enumerate(kinds) if k == "hanging"))
    code += "B433_spot = {%s};\n{diag_log format [\"B433|%%1\", (_x call B433_spot) apply {str _x}];} forEach %s;" % (
        body, "[" + ",".join("[objNull,%s,%s,%s,%s]" % (sqf(at), sqf(heading), sqf(feet) if feet else "[]", "true" if carried else "false")
                               for at, heading, feet, carried in cases) + "]")
    with tempfile.TemporaryDirectory(prefix="acme-b433-spot-") as directory:
        path = Path(directory) / "case.sqf"
        path.write_text(code, encoding="utf-8")
        result = subprocess.run([vm, "--automated", "--suppress-welcome", "--no-execute-print", "--no-work-print", "--input-sqf", str(path)],
                                capture_output=True, text=True, timeout=900)   # 94 s here; four at once on four cores
    output = result.stdout + result.stderr
    assert result.returncode == 0 and "[ERR]" not in output, output[-3000:]
    rows = re.findall(r"B433\|\[([^\]]*)\]", output)
    assert len(rows) == len(cases), output[-3000:]
    return [[float(v.strip('"')) for v in row.split(",")] if row else [] for row in rows]


@pytest.mark.parametrize("scene", [
    Scene([STALL_WALL]),
    Scene([(-3.0, 3.0, 0.3, 0.4, 0.0, 2.5, "wall")]),
    Scene([(-0.75, -0.65, -4, 4, 0, 1.3, "wall"), (0.65, 0.75, -4, 4, 0, 1.3, "wall")]),
    Scene([(0.5, 0.6, -1.5, 1.5, 0.6, 2.0, "wall"), (0.2, 0.5, -0.3, 0.3, 0.6, 2.4, "man"), (-0.4, -0.2, 0.5, 0.7, 0.6, 2.4, "hanging")],
          floors=[(0.0, 6.0, -6.0, 6.0, 0.6)]),
    Scene([STALL_WALL], men=[(0.2, -0.9, False), (-0.6, 0.4, True)]),
    Scene(CORRIDOR),
    Scene([(0.9, 1.0, -3.0, 3.0, 0.0, 2.0, "wall")], floors=[(-1.5, 0.2, -3.0, 3.0, 0.2)]),
    Scene(floors=[(-3.0, 0.0, -3.0, 3.0, 0.25)]),
])
def test_the_function_itself_gives_what_the_mirror_gives(scene):
    cases = []
    lifted = 0.55 + (0.6 if scene.floors else 0)
    for k in range(9):
        x = -0.6 + 0.3 * k
        for heading in (0, 35, 90, 200):
            for feet in (None, (x - 0.45, 0.9, lifted - 0.55), (x + 0.5, -0.8, lifted - 0.55)):
                cases.append(((x, 0.1 * k, lifted), heading, feet, (k + heading) % 2 == 0))
    got = run_spot(scene, cases)
    moved = 0
    for (at, heading, feet, carried), result in zip(cases, got):
        want = clear_spot(scene, at, heading, feet, carried=carried)
        assert len(result) == len(want), (at, heading, feet, result, want)
        assert result == pytest.approx(want, abs=1e-4), (at, heading, feet)
        if want:
            moved += 1
            assert not overlaps(scene, at, heading, want, ground=lifted - 0.55), (at, heading, feet, want)
    assert moved > (10 if scene.solids else 5)      # (with no wall only a carried litter is moved, off a step)
