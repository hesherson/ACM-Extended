"""B431: the oxygen hose is the IV tube's kind of line (5 cm links, solved every frame, the same bend limit), and its
first link at the regulator's barb and at the mask's or the bag's nipple is rigid along that fitting."""
from pathlib import Path
import re
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / 'addons/acm_extended'
FUN = EXT / 'functions'
MODELS = EXT / 'models'


def read(name):
    return (FUN / name).read_text()


def levels(path):
    """The points and named selections of each level of an unbinarized model (as tools/build_pocket_bvm.py writes)."""
    b = Path(path).read_bytes()
    assert b[:4] == b'MLOD'
    count = struct.unpack_from('<II', b, 4)[1]
    o = 12
    out = []
    for _ in range(count):
        assert b[o:o + 4] == b'P3DM'
        _, _, points, normals, faces, _ = struct.unpack_from('<6I', b, o + 4)
        o += 28
        pts = np.array([struct.unpack_from('<3f', b, o + 16 * i) for i in range(points)]).reshape(-1, 3)
        o += 16 * points + 12 * normals
        for _ in range(faces):
            o += 72
            for _ in range(2):
                o = b.index(b'\0', o) + 1
        assert b[o:o + 4] == b'TAGG'
        o += 4
        selections = {}
        while True:
            end = b.index(b'\0', o + 1)
            name = b[o + 1:end].decode('latin1')
            size = struct.unpack_from('<I', b, end + 1)[0]
            data = b[end + 5:end + 5 + size]
            o = end + 5 + size
            if name == '#EndOfFile#':
                break
            if not name.startswith('#'):
                selections[name] = [i for i in range(min(points, len(data))) if data[i]]
        resolution = struct.unpack_from('<f', b, o)[0]
        o += 4
        out.append((resolution, pts, selections))
    return out


def fitting(model, point, near=0.012):
    """The fitting's tip and the way it points, in the game's model axes (x, the file's z, the file's y)."""
    all_levels = levels(MODELS / model)
    memory = next(level for level in all_levels if level[0] > 1e14)
    tip = memory[1][memory[2][point][0]]
    shape = all_levels[0][1]
    close = shape[np.linalg.norm(shape - tip, axis=1) < near]
    middle = close.mean(axis=0)
    axis = np.linalg.eigh(np.cov((close - middle).T))[1][:, 2]
    if axis @ (tip - middle) < 0:
        axis = -axis
    return np.array((tip[0], tip[2], tip[1])), np.array((axis[0], axis[2], axis[1]))


def vector(text):
    return np.array([float(x) for x in text.split(',')])


def test_the_hose_is_given_the_way_each_fitting_points():
    hose = read('fn_bvmTubeDraw.sqf')
    barb = vector(re.search(r'private _barbAxis = \[([-\d.,]+)\];', hose).group(1))
    ports = re.search(r'private _portAxis = \[\[([-\d.,]+)\],\[([-\d.,]+)\]\] select \(_inlet isKindOf "ACME_PBVM_Bag_Visual"\);', hose)
    mask, bag = vector(ports.group(1)), vector(ports.group(2))
    for model, point, written in (('acme_nrb_mask.p3d', 'o2_inlet', mask), ('acme_pbvm_bag.p3d', 'o2_inlet', bag)):
        assert abs(np.linalg.norm(written) - 1) < 0.002
        assert fitting(model, point)[1] @ written > 0.9995, model      # within about 2 degrees
    # The barb points back along the cylinder at its shoulder, inside the cylinder's radius: the rigid link leans
    # 12 degrees out from the cylinder's axis, and with that clears the shoulder over its whole 5 cm.
    assert abs(np.linalg.norm(barb) - 1) < 0.002
    for model in ('acme_o2_dcyl.p3d', 'acme_o2_m9.p3d'):
        tip, axis = fitting(model, 'o2_barb')
        assert abs(np.degrees(np.arccos(axis @ barb)) - 12) < 1, model
        shape = levels(MODELS / model)[0][1]                       # file axes: x, y up, z along the cylinder
        body = shape[np.abs(shape[:, 2]) < 0.05]
        height = (body[:, 1].max() + body[:, 1].min()) / 2         # the cylinder's axis above the ground
        radius = (body[:, 1].max() - body[:, 1].min()) / 2
        around = np.hypot(shape[:, 0], shape[:, 1] - height)
        own = np.hypot(shape[:, 0] - tip[0], shape[:, 1] - tip[2]) < 0.008      # the barb's own points
        start = tip + np.array((0, 0.008, 0))
        out = np.array((tip[0], tip[2] - height))                  # from the axis to the barb, across the cylinder
        assert barb[:2] @ np.array((out[0] / np.linalg.norm(out), 0)) > 0.15    # it leans away from the axis
        for along in np.arange(0.0, 0.0501, 0.005):
            at = start + barb * along                              # game axes: x, along the cylinder, up
            near = (np.abs(shape[:, 2] - at[1]) < 0.006) & (around <= radius + 0.002) & ~own
            if near.any():
                assert np.hypot(at[0], at[2] - height) > around[near].max() + 0.0032, (model, along)
    config = (EXT / 'CfgVehicles_pbvm.hpp').read_text()
    assert 'class ACME_PBVM_Bag_Visual: ACME_PBVM_Visual_Base' in config
    # pushed on over the fitting, and handed over with the tube mesh and both axes
    assert '(_cylinder selectionPosition ["o2_barb","Memory"]) vectorAdd [0,0.008,0];' in hose
    assert '(_inlet selectionPosition ["o2_inlet","Memory"]) vectorDiff (_portAxis vectorMultiply 0.006);' in hose
    assert ('[_rope,_cylinder,_inlet,_length,true,_barb,_port,-1,"acm_extended\\models\\acme_o2_tube_link.p3d",_barbAxis,_portAxis] '
            'call ACME_fnc_pinnedCord;') in hose


def test_the_hose_link_is_the_iv_links_length():
    def length(name):
        points = levels(MODELS / name)[0][1]
        return float(points[:, 1].max() - points[:, 1].min()), float(np.abs(points[:, [0, 2]]).max())
    long, radius = length('acme_o2_link.p3d')
    short, same = length('acme_o2_tube_link.p3d')
    assert abs(long - 0.15) < 1e-6 and abs(short - 0.05) < 1e-6 and abs(radius - same) < 1e-6
    iv = levels(MODELS / 'acme_iv_link.p3d')[0][1]
    assert abs(float(iv[:, 1].max() - iv[:, 1].min()) - short) < 0.002
    assert 'cylinder("acme_o2_tube_link.p3d", 0.0032, 0.05' in (ROOT / 'tools/build_pinned_cord.py').read_text()


def test_an_oxygen_hose_is_solved_and_drawn_as_the_iv_tube_with_a_rigid_link_at_each_fitting():
    cord = read('fn_pinnedCord.sqf')
    made, handler = cord.split('[{\n    params ["_state","_id"];', 1)
    assert '["_tubeMesh",""],["_aAxis",[]],["_bAxis",[]],["_linkMesh",""]];' in made
    # (the 550 cord alone may have more than 40 pieces, B445)
    assert ('private _count = (ceil (_length / 0.15) max 3) min ([40,80] select '
            '(!_oxygen && {_tubeMesh == ""} && {_linkMesh == ""}));') in made
    assert ('private _ends = [[],[_aAxis,_bAxis]] select (_oxygen && {_pinnedTube} && {_aAxis isNotEqualTo []} '
            '&& {_bAxis isNotEqualTo []});') in made
    # the IV set's own parts stay the IV set's
    assert 'if (_pinnedTube && {!_oxygen}) then {\n    _luer = ["acm_extended\\models\\iv_luer_lock.p3d",_parent' in made
    assert handler.count('if (_pinnedTube && {!_oxygen}) then {') == 1
    # the same handler rate, engine rope hidden, and never the engine rope's own shape
    assert '},[[0.033,0.1] select (_sectionSag >= 0),0] select _pinnedTube,[' in handler
    assert 'if (_pinnedTube || {!_oxygen}) then {\n    _rope hideObject true;' in made
    assert 'private _native = !_pinnedTube &&' in handler
    # the solved line's ends stand half a piece beyond the two rigid links, so the drawn hose leaves them straight on
    assert 'private _piece = ((_length - .1) max .15) / (_count + 1);' in handler and '_length = _piece * _count;' in handler
    assert '_a = _tipA vectorAdd (_dirA vectorMultiply (.05 + _piece / 2));' in handler
    assert '_b = _tipB vectorAdd (_dirB vectorMultiply (.05 + _piece / 2));' in handler
    assert 'private _per = _drawn / (_count + ([0,1] select _stubbed));' in handler
    assert "private _f = _j / _per - ([0,.5] select _stubbed);" in handler
    assert 'if (_i == 0) then {_lo = _p vectorDiff (_dirA vectorMultiply (_length / _count));};' in handler
    assert 'if (_i == _count) then {_hi = _p vectorDiff (_dirB vectorMultiply (_length / _count));};' in handler
    assert 'if (!_stubbed && {_i == 0 || {_i == _count}}) then {' in handler
    # laid by ACME_fnc_hoseLay, not in a V
    assert 'if (_oxygen && {_pinnedTube}) exitWith {' in made
    assert '} forEach ([_a,_b,_length,_count,_wayA,_wayB] call ACME_fnc_hoseLay);' in made
    assert 'class hoseLay {};' in (EXT / 'config.cpp').read_text()
    assert '} forEach [[1,_a,_dirA],[_count-1,_b,_dirB]];' in handler
    assert 'private _drawn = (count _links) - ([0,2] select _stubbed);' in handler
    assert 'if (_stubbed) then {_render = [_tipA] + _render + [_tipB];};' in handler
    # folds are opened by keeping the points on either side of a joint apart, the same 36 degrees
    assert 'private _least = 2 * _step * .9511;' in handler and abs(np.cos(np.radians(18)) - 0.9511) < 1e-4
    assert '[_a,_b,_length max _made,_count,_oxygen,_pinnedTube,_points,_prev,_dirA,_dirB] call _lay;' in handler
    solve = handler.index('for "_pass" from 1 to ([3,6] select (_mode >= 2 && {_far <= 15})) do {')
    assert solve < handler.index('if (_stubbed) then {\n                // B431') < handler.index('private _render = _points;')


def hose_lay(a, b, length, count, way_a=(0, 0, 0), way_b=(0, 0, 0)):
    """fn_hoseLay.sqf, line for line."""
    a, b, way_a, way_b = (np.array(v, dtype=float) for v in (a, b, way_a, way_b))
    delta = b - a
    sin, cos = (lambda d: np.sin(np.radians(d))), (lambda d: np.cos(np.radians(d)))
    best, error = None, 1e9
    if np.hypot(*way_a[:2]) > 0.3 and np.hypot(*way_b[:2]) > 0.3:
        head_a = np.degrees(np.arctan2(way_a[1], way_a[0]))
        head_b = np.degrees(np.arctan2(-way_b[1], -way_b[0]))
        away = 1 if ((a[0] - b[0]) * -sin(head_a) + (a[1] - b[1]) * cos(head_a)) >= 0 else -1
        for turn in (away, -away):
            radius = 1.0
            while radius >= 0.25 and error > 0.06:
                c1 = (a[0] - turn * radius * sin(head_a), a[1] + turn * radius * cos(head_a))
                c2 = (b[0] - turn * radius * sin(head_b), b[1] + turn * radius * cos(head_b))
                dx, dy = c2[0] - c1[0], c2[1] - c1[1]
                straight = np.hypot(dx, dy)
                head = head_a if straight < 0.001 else np.degrees(np.arctan2(dy, dx))
                first = (np.fmod(turn * (head - head_a), 360) + 360) % 360
                second = (np.fmod(turn * (head_b - head), 360) + 360) % 360
                for more in (0, 1, 2):
                    long = radius * (first + 360 * more + second) * np.pi / 180 + straight
                    if abs(long - length) < error:
                        error = abs(long - length)
                        best = (turn, radius, c1, c2, head, first + 360 * more, straight, long)
                radius -= 0.005
    points = []
    if error <= 0.3:
        turn, radius, c1, c2, head, first, straight, long = best
        arc = radius * first * np.pi / 180
        for i in range(count + 1):
            s = long * i / count
            if s <= arc:
                h = head_a + turn * (s / radius) * 180 / np.pi
                p = (c1[0] + turn * radius * sin(h), c1[1] - turn * radius * cos(h))
            elif s <= arc + straight:
                t = s - arc
                p = (c1[0] + turn * radius * sin(head) + t * cos(head), c1[1] - turn * radius * cos(head) + t * sin(head))
            else:
                h = head + turn * ((s - arc - straight) / radius) * 180 / np.pi
                p = (c2[0] + turn * radius * sin(h), c2[1] - turn * radius * cos(h))
            points.append(np.array((p[0], p[1], a[2] + delta[2] * i / count)))
        points[0], points[count] = a.copy(), b.copy()
        return points
    side = np.cross(delta, (0, 0, 1.0))
    side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-9 else np.array((1.0, 0, 0))
    if (way_a + way_b) @ side < 0:
        side = -side
    flat = np.cross((0, 0, 1.0), side)
    chord = max(abs(delta @ flat), 0.01)
    if delta @ flat < 0:
        flat = -flat
    least, most = 0.001, np.pi
    for _ in range(24):
        half = (least + most) / 2
        if np.sin(half) / half > chord / max(length, chord):
            least = half
        else:
            most = half
    half = (least + most) / 2
    radius = chord / (2 * np.sin(half))
    centre = a + delta * 0.5 - side * radius * np.cos(half)
    for i in range(count + 1):
        t = i / count
        at = half * (2 * t - 1)
        p = centre + flat * radius * np.sin(at) + side * radius * np.cos(at)
        p[2] = a[2] + delta[2] * t
        points.append(p)
    return points


def loop(a, b, length, count):
    return hose_lay(a, b, length, count)


def bend(points, i):
    u, v = points[i] - points[i - 1], points[i + 1] - points[i]
    return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))


# [a, b, the way the hose leaves a, the way it leaves b]: a bottle lying by a casualty's head with the mask's nipple
# toward it, fittings side by side and pointing the same way, facing each other, back to back, and far apart
LAYS = [
    ((0.42, -0.25, 0.06), (0.1, 0.0, 0.2), (-0.21, -0.98, 0.0), (0.99, 0.07, -0.1)),
    ((0.0, 0.0, 0.1), (0.4, 0.0, 0.1), (0.0, 1.0, 0.0), (0.0, 1.0, 0.0)),
    ((0.0, 0.0, 0.1), (0.6, 0.0, 0.3), (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    ((0.0, 0.0, 0.1), (0.5, 0.2, 0.1), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
    ((3.0, 1.0, 0.0), (0.2, -2.6, 0.5), (0.6, 0.8, 0.0), (-0.8, 0.6, 0.0)),
    ((0.0, 0.0, 0.1), (0.4, 0.3, 0.1), (0.7, -0.7, 0.14), (0.0, -0.9, -0.43)),
]
HOSE = 5.9 * 40 / 41


def test_the_spare_hose_is_laid_in_round_turns_leaving_each_fitting_straight_on():
    for a, b, way_a, way_b in LAYS:
        points = hose_lay(a, b, HOSE, 40, way_a, way_b)
        a, b, way_a, way_b = (np.array(v) for v in (a, b, way_a, way_b))
        assert len(points) == 41 and np.linalg.norm(points[0] - a) < 1e-9 and np.linalg.norm(points[-1] - b) < 1e-9
        pieces = [np.linalg.norm((points[i + 1] - points[i])[:2]) for i in range(40)]
        assert abs(sum(pieces) - HOSE) < 0.09 and max(pieces) < 1.05 * HOSE / 40 and min(pieces) > 0.9 * HOSE / 40
        flat = [np.array((p[0], p[1], 0.0)) for p in points]
        assert max(bend(flat, i) for i in range(1, 40)) < 36
        # it leaves each fitting the way that fitting points (half a piece's turn at most)
        for first, way in ((flat[1] - flat[0], way_a), (flat[-2] - flat[-1], way_b)):
            level = np.array((way[0], way[1], 0.0))
            assert np.degrees(np.arccos(first @ level / np.linalg.norm(first) / np.linalg.norm(level))) < 18
    # a fitting that points up or down: one arc on the line between the ends, to the side the fittings point to
    for span in (0.05, 0.3, 0.6, 1.5, 3.0, 5.5):
        a, b = np.array((1.0, 2.0, 0.2)), np.array((1.0 + span * 0.6, 2.0 + span * 0.8, 0.2))
        for way in ((0.0, 0.0, -1.0), (0.16, -0.12, -0.98), (-0.16, 0.12, -0.98)):
            points = hose_lay(a, b, HOSE, 40, way, (0, 0, 1.0))
            assert np.linalg.norm(points[0] - a) < 1e-4 and np.linalg.norm(points[-1] - b) < 1e-4
            pieces = [np.linalg.norm(points[i + 1] - points[i]) for i in range(40)]
            assert abs(sum(pieces) - HOSE) < 0.01 and max(pieces) - min(pieces) < 1e-6
            assert max(bend(points, i) for i in range(1, 40)) < 10
            bulge = points[20] - (a + b) / 2
            assert way[0] == 0 or bulge[:2] @ np.array(way[:2]) > 0


def test_the_lay_runs_as_written():
    from test_menu_death_lifecycle import execute
    cases = []
    for a, b, way_a, way_b in LAYS + [((1.0, 2.0, 0.2), (1.18, 2.24, 0.2), (0.16, -0.12, -0.98), (0.0, 0.0, 1.0))]:
        expected = [[round(float(x), 5) for x in p] for p in hose_lay(a, b, HOSE, 40, way_a, way_b)]
        cases.append('[%s,%s,%s,%s,%s]' % (tuple(str(list(v)) for v in (a, b, way_a, way_b)) + (str(expected),)))
    execute('ACME_fnc_hoseLay={' + read('fn_hoseLay.sqf') + '};' + """
        {
            _x params ["_a","_b","_wayA","_wayB","_expected"];
            private _points = [_a,_b,%r,40,_wayA,_wayB] call ACME_fnc_hoseLay;
            private _worst = 0;
            {_worst = _worst max (_x vectorDistance (_expected select _forEachIndex));} forEach _points;
            [count _points == 41 && {_worst < 0.002},format ["lay %%1: %%2 points, %%3 m off",_forEachIndex,count _points,_worst]] call _check;
        } forEach [%s];
    """ % (HOSE, ','.join(cases)))


def test_a_folded_hose_opens_into_a_round_turn():
    """The handler's passes for a hose (pieces' lengths, the way out of each rigid link, joints kept open), from the
    worst start there is: both fittings side by side and pointing the same way, the hose laid in its loop behind
    them. Settled, no joint bends past the limit and no piece is squeezed."""
    count, piece = 40, 5.9 / 41
    dir_a = dir_b = np.array((0.0, 1.0, 0.0))
    a, b = np.array((0.0, 0.0, 0.0)), np.array((0.4, 0.0, 0.0))
    points = loop(a, b, piece * count, count)
    # (the loop lies to -y of the chord here, the fittings point to +y)
    least = 2 * piece * 0.9511
    for frame in range(400):
        for sweep in range(1, 7):
            for j in range(count):
                i = j if sweep % 2 else count - 1 - j
                d = points[i + 1] - points[i]
                r = np.linalg.norm(d)
                w = 1 if (i == 0 or i + 1 == count) else 0.5
                c = d * (w * (1 - piece / r))
                if i > 0:
                    points[i] = points[i] + c
                if i + 1 < count:
                    points[i + 1] = points[i + 1] - c
            for i, tip, way in ((1, a, dir_a), (count - 1, b, dir_b)):
                near = points[i] - tip
                reach = np.linalg.norm(near)
                along = near @ way
                if along < reach * 0.809:
                    aside = near - way * along
                    if np.linalg.norm(aside) < 1e-4:
                        aside = np.cross(way, (0, 0, 1.0))
                    points[i] = tip + way * reach * 0.809 + aside / np.linalg.norm(aside) * reach * 0.588
            for i in range(1, count):
                d = points[i + 1] - points[i - 1]
                r = np.linalg.norm(d)
                if r < least:
                    held = (i == 1, i + 1 == count)
                    push = d * ((least - r) / r * (1 if any(held) else 0.5))
                    if not held[0]:
                        points[i - 1] = points[i - 1] - push
                    if not held[1]:
                        points[i + 1] = points[i + 1] + push
    pieces = [np.linalg.norm(points[i + 1] - points[i]) for i in range(count)]
    assert 0.9 * piece < min(pieces) and max(pieces) < 1.1 * piece
    for i in range(1, count):
        u, v = points[i] - points[i - 1], points[i + 1] - points[i]
        assert np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))) < 45
    for i, tip, way in ((1, a, dir_a), (count - 1, b, dir_b)):
        near = points[i] - tip
        assert near @ way > 0.78 * np.linalg.norm(near)


def test_the_drawn_hose_keeps_its_links_at_their_size():
    """The handler's drawing, for a settled straight hose and for one lying in its loop: an end link is exactly
    5 cm along its fitting, the hose leaves it straight on, and no link is stretched or squeezed."""
    def render(points, links, tip_a, tip_b, dir_a, dir_b, piece):
        count = len(points) - 1
        drawn = links - 2
        per = drawn / (count + 1)
        out = []
        for j in range(drawn + 1):
            f = j / per - 0.5
            i = min(max(int(np.floor(f + 0.5)), 0), count)
            p = points[i]
            t = f - i + 0.5
            lo, hi = points[max(i - 1, 0)], points[min(i + 1, count)]
            if i == 0:
                lo = p - dir_a * piece
            if i == count:
                hi = p - dir_b * piece
            out.append(p + 0.5 * (1 - t) ** 2 * (lo - p) + 0.5 * t ** 2 * (hi - p))
        return [tip_a] + out + [tip_b]

    def angle(u, v):
        return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))

    count, links, length = 40, 120, 6.0
    piece = (length - 0.1) / (count + 1)
    tip_a, dir_a = np.zeros(3), np.array((0.0, -1.0, 0.0))
    a = tip_a + (0.05 + piece / 2) * dir_a
    # straight: the other fitting faces this one
    points = [a + np.array((0.0, -piece * i, 0.0)) for i in range(count + 1)]
    dir_b = -dir_a
    tip_b = points[-1] - dir_b * (0.05 + piece / 2)
    drawn = render(points, links, tip_a, tip_b, dir_a, dir_b, piece)
    sizes = [np.linalg.norm(drawn[i + 1] - drawn[i]) / 0.05 for i in range(links)]
    assert len(drawn) == links + 1 and max(sizes) < 1.001 and min(sizes) > 0.999
    # the loop the hose is laid in, both fittings pointing the way the loop leaves them
    tip_b = np.array((0.5, 0.0, 0.0))
    for dir_a, dir_b in ((np.array((-0.6, -0.8, 0.0)), np.array((0.6, -0.8, 0.0))), (np.array((0.0, -1.0, 0.0)), np.array((0.0, -1.0, 0.0)))):
        a, b = tip_a + (0.05 + piece / 2) * dir_a, tip_b + (0.05 + piece / 2) * dir_b
        points = loop(a, b, piece * count, count)
        drawn = render(points, links, tip_a, tip_b, dir_a, dir_b, piece)
        sizes = [np.linalg.norm(drawn[i + 1] - drawn[i]) / 0.05 for i in range(links)]
        assert abs(sizes[0] - 1) < 1e-9 and abs(sizes[-1] - 1) < 1e-9
        assert np.linalg.norm(drawn[1] - (tip_a + 0.05 * dir_a)) < 1e-9 and np.linalg.norm(drawn[-2] - (tip_b + 0.05 * dir_b)) < 1e-9
        assert 0.75 < min(sizes) and max(sizes) < 1.25
        # the first drawn link of the hose goes on from the rigid link within a few degrees
        assert angle(drawn[2] - drawn[1], dir_a) < 12 and angle(drawn[-3] - drawn[-2], dir_b) < 12
