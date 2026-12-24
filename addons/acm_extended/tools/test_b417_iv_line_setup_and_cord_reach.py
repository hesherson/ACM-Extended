"""B417 (2026-12-04): "fix the weird IV artifact/glitch with the IV line exploding and becoming really big when
setting it up" and "increase the distance detection of applicable bags on the 550 cords".

The source is read as text, and the maths of the tube (fn_pinnedCord.sqf) and of the cord's reach
(fn_ivCordReach.sqf, fn_ivCordClip.sqf) is carried over to Python with the numbers taken from the source. The port
leaves out what only the game has (lineIntersectsSurfaces against objects; the ground is flat at height 0). How the
line looks, and whether the engine really leaves an attached helper at the map's corner for the frame it is made in,
is judged in game."""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FUNCTIONS = "addons/acm_extended/functions/"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def fn(name):
    return read(FUNCTIONS + f"fn_{name}.sqf")


def code(text):
    """The source without its comments (a string holding // would be cut: none of these files has one)."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


# ---------------------------------------------------------------- vectors
def add(a, b): return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
def sub(a, b): return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
def mul(a, s): return [a[0] * s, a[1] * s, a[2] * s]
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def mag(a): return math.sqrt(dot(a, a))
def dist(a, b): return mag(sub(a, b))


def unit(a):
    m = mag(a)
    return [0, 0, 0] if m == 0 else mul(a, 1 / m)


# ---------------------------------------------------------------- fn_pinnedCord.sqf, the IV tube (_pinnedTube)
GROUND = 0.005  # getTerrainHeightASL _p + 0.005 on flat ground at 0


def lay(a, b, length, count):
    """_lay: a parabola of the paid-out length between the ends, not under the ground."""
    delta = sub(b, a)
    slack = 0.5 * math.sqrt(max(0, length ** 2 - dist(a, b) ** 2))
    points = []
    for i in range(count + 1):
        t = i / count
        p = add(a, mul(delta, t))
        p[2] = max(p[2] - 4 * t * (1 - t) * slack, GROUND)
        points.append(p)
    return points


def solve(points, prev, a, b, length, dt, axis=(0, 0, 1)):
    """One pass of the handler's default branch (gravity, six relaxation passes, bend limit, ground)."""
    count = len(points) - 1
    points[0], points[count] = list(a), list(b)
    step = max(length, dist(a, b)) / count
    gravity = [0, 0, -9.81 * dt * dt]
    for i in range(1, count):
        p = points[i]
        points[i] = add(add(p, mul(sub(p, prev[i]), 0.90)), gravity)
        prev[i] = p
    for sweep in range(1, 7):
        for j in range(count):
            i = j if sweep % 2 else count - 1 - j
            left, right = points[i], points[i + 1]
            d = sub(right, left)
            r = mag(d)
            if r > 0.0001:
                w = 1 if (i == 0 or i + 1 == count) else 0.5
                correction = mul(d, w * (1 - step / r))
                if i > 0:
                    points[i] = add(left, correction)
                if i + 1 < count:
                    points[i + 1] = sub(right, correction)
        near = sub(points[count - 1], b)
        projection = dot(near, axis)
        if projection < .025:
            points[count - 1] = add(b, add(near, mul(list(axis), .025 - projection)))
        if sweep % 2 == 0:
            for i in range(1, count):
                lo, hi = points[i - 1], points[i + 1]
                mid = add(lo, mul(sub(hi, lo), .5))
                deflection = sub(points[i], mid)
                limit = .5 * dist(lo, hi) * math.tan(math.radians(18))
                if mag(deflection) > limit:
                    points[i] = add(mid, mul(unit(deflection), limit))
    for i in range(1, count):
        points[i][2] = max(points[i][2], GROUND)


def stretches(points, links, nominal=.05):
    """What each link would be scaled by: three links a point, on the quadratic blend the handler draws."""
    count = len(points) - 1
    render = []
    for j in range(links + 1):
        f = j / 3
        i = int(math.floor(f + 0.5))
        p = points[i]
        t = f - i + .5
        lo, hi = points[max(i - 1, 0)], points[min(i + 1, count)]
        point = add(p, add(mul(sub(lo, p), .5 * (1 - t) ** 2), mul(sub(hi, p), .5 * t ** 2)))
        if i == 0:
            point = add(p, mul(sub(hi, p), f))
        if i == count:
            point = add(p, mul(sub(lo, p), count - f))
        render.append(point)
    return [dist(render[i + 1], render[i]) / nominal for i in range(links)]


def point_count(length):
    return min(max(math.ceil(length / 0.15), 3), 40)


def guard_numbers():
    """The limits, read out of the handler."""
    cord = code(fn("pinnedCord"))
    reach = re.search(r"_span <= ([\d.]+) \* \(_length max _made max \(\[([\d.]+),([\d.]+)\] select _pinnedTube\)\) \+ ([\d.]+)", cord)
    jump = re.findall(r"\(_[ab] vectorDistance _last[AB]\) <= ([\d.]+)", cord)
    limit = re.search(r"_x setObjectScale \(\(_stretch max 0\.01\) min ([\d.]+)\);", cord)
    show = re.search(r"private _show = _placed >= (\d+) && \{_worst <= ([\d.]+)\};", cord)
    grow = re.search(r"if \(_pinnedTube && \{_want > (\d+) \* _count\}\) then \{", cord)
    assert reach and len(jump) == 2 and jump[0] == jump[1] and limit and show and grow
    assert float(show.group(2)) == float(limit.group(1))
    return {"factor": float(reach.group(1)), "floor": float(reach.group(3)), "margin": float(reach.group(4)),
            "jump": float(jump[0]), "limit": float(limit.group(1)), "passes": int(show.group(1)),
            "grow": int(grow.group(1))}


def old_line(a_at, b_at, length=3.0, ticks=240, dt=1 / 60):
    """Before B417: laid where the ends were in the frame it was made (tick -1), drawn from the first pass on."""
    count = point_count(length)
    points = lay(a_at(-1), b_at(-1), length, count)
    prev = [list(p) for p in points]
    worst = []
    for tick in range(ticks):
        solve(points, prev, a_at(tick), b_at(tick), length, min(dt, 0.045))
        worst.append(max(stretches(points, count * 3)))
    return worst, points


def new_line(a_at, b_at, length=3.0, ticks=240, dt=1 / 60, made=None):
    """B417: the same line behind the handler's guard. Returns, pass by pass, the largest scale a link is
    SHOWN at (None while the line is hidden), and the points at the end."""
    g = guard_numbers()
    made = length if made is None else made
    count = point_count(made)
    links = count * 3
    points = lay(a_at(-1), b_at(-1), made, count)
    prev = [list(p) for p in points]
    last_a, last_b = a_at(-1), b_at(-1)
    placed = 0
    seen = []
    for tick in range(ticks):
        a, b = a_at(tick), b_at(tick)
        span = dist(a, b)
        in_place = (span <= g["factor"] * max(length, made, g["floor"]) + g["margin"]
                    and dist(a, last_a) <= g["jump"] and dist(b, last_b) <= g["jump"])
        last_a, last_b = a, b
        if not in_place:
            placed = 0
            seen.append(None)
            continue
        if placed == 0:
            want = min(max(math.ceil(max(length, span) / 0.15), 3), 40)
            if want > g["grow"] * count:
                links += (want - count) * 3
                count = want
            points = lay(a, b, max(length, made), count)
            prev = [list(p) for p in points]
        solve(points, prev, a, b, length, min(dt, 0.045))
        worst = max(stretches(points, links))
        placed = min(placed + 1, g["passes"])
        shown = placed >= g["passes"] and worst <= g["limit"]
        seen.append(min(worst, g["limit"]) if shown else None)
    return seen, points


CORNER = [0, 0, 0]              # where fn_ivLineAnchor.sqf makes the helper, and the bag is made
SITE = [5000, 5000, 0.15]       # the casualty's forearm, lying
OUTLET = [5001.2, 5000, 1.4]    # the chamber under a bag on a pole


def test_the_mechanism_an_end_still_at_the_maps_corner_blew_the_links_up_for_a_second():
    # both ends where they were made, in the frame the line was made: the old line was laid from there
    worst, _ = old_line(lambda t: CORNER if t < 0 else SITE, lambda t: CORNER if t < 0 else OUTLET)
    assert worst[0] > 5000                       # thousands of times a link's size on the first frame it is drawn
    assert sum(1 for w in worst if w > 3) >= 45  # and three times too thick or worse for most of a second (60 fps)
    assert max(worst[150:]) < 1.1                # then it settles, which is why only the setting up showed it
    # the helper on the casualty alone (the bag already by the provider's hand)
    worst, _ = old_line(lambda t: CORNER if t < 0 else SITE, lambda t: OUTLET)
    assert worst[0] > 5000
    # with both ends in place from the start nothing of the kind happens: the solver is not the fault
    worst, _ = old_line(lambda t: SITE, lambda t: OUTLET)
    assert max(worst) < 1.8 and max(worst[10:]) < 1.1


def test_the_same_setups_never_show_a_link_past_its_limit_now():
    g = guard_numbers()
    assert g == {"factor": 1.5, "floor": 3.0, "margin": 0.5, "jump": 1.5, "limit": 2.0, "passes": 3, "grow": 2}
    setups = {
        "both ends at the corner when made": (lambda t: CORNER if t < 0 else SITE, lambda t: CORNER if t < 0 else OUTLET),
        "helper on the casualty two frames late": (lambda t: CORNER if t < 2 else SITE, lambda t: OUTLET),
        "bag 36 m off for five frames": (lambda t: SITE, lambda t: [5030, 5020, 0] if t < 5 else OUTLET),
        "bag made at the corner, on its hook a frame later": (lambda t: SITE, lambda t: CORNER if t < 1 else OUTLET),
        "in place from the start": (lambda t: SITE, lambda t: OUTLET),
        "bag low in the hand, then raised": (lambda t: SITE, lambda t: [5000.5, 5000, 0.9 + min(max(t, 0) / 60, 1.0)]),
    }
    for name, (a_at, b_at) in setups.items():
        seen, _ = new_line(a_at, b_at)
        shown = [s for s in seen if s is not None]
        first = next(i for i, s in enumerate(seen) if s is not None)
        assert shown and max(shown) <= 1.25, (name, max(shown))   # a settled line is 0.94 to 1.02
        assert g["passes"] - 1 <= first <= 10, (name, first)          # hidden for a few frames, not for long
        assert all(s is not None for s in seen[first:]), name          # and it does not blink afterwards
        assert abs(shown[-1] - 1) < 0.1, (name, shown[-1])
    # 22 frames a second
    seen, _ = new_line(lambda t: CORNER if t < 0 else SITE, lambda t: CORNER if t < 0 else OUTLET, dt=0.045, ticks=120)
    assert max(s for s in seen if s is not None) <= 1.3


def test_a_settled_line_is_the_line_it_was():
    # ends in place from the start: the guarded line ends up point for point where the old one did
    _, old = old_line(lambda t: SITE, lambda t: OUTLET)
    _, new = new_line(lambda t: SITE, lambda t: OUTLET)
    assert max(dist(p, q) for p, q in zip(old, new)) < 1e-9
    # and a line that had to wait for its ends settles on the same curve
    _, late = new_line(lambda t: CORNER if t < 3 else SITE, lambda t: CORNER if t < 1 else OUTLET, ticks=400)
    _, old = old_line(lambda t: SITE, lambda t: OUTLET, ticks=400)
    assert max(dist(p, q) for p, q in zip(old, late)) < 0.02


def test_an_end_that_jumps_or_is_out_of_reach_hides_the_line_instead_of_stretching_it():
    # the casualty is moved 4 m by script at pass 100: hidden while it is laid anew, never drawn across the gap
    seen, _ = new_line(lambda t: SITE if t < 100 else add(SITE, [4, 0, 0]), lambda t: OUTLET if t < 100 else add(OUTLET, [4, 0, 0]))
    assert seen[99] is not None and seen[100] is None and seen[103] is not None
    assert max(s for s in seen if s is not None) <= 1.25
    # an end further off than the line could ever reach (1.5 lengths and half a metre): not drawn at all
    seen, _ = new_line(lambda t: SITE, lambda t: add(SITE, [5.1, 0, 1]), ticks=30)
    assert all(s is None for s in seen)
    # pulled past its length it stretches as before, up to the limit, and is hidden past it
    seen, _ = new_line(lambda t: SITE, lambda t: add(OUTLET, [1.5 * t / 60, 0, 0]), ticks=200)
    shown = [s for s in seen if s is not None]
    assert 1.5 < max(shown) <= 2.0 and seen[-1] is None


def test_a_line_made_with_no_length_gets_links_instead_of_fat_ones():
    # a rope made 0.12 m long (ACME_hang_lineLength -1 measured between helpers still at the corner) had
    # 3 points, 9 links, for a 1.7 m run: each link 3.9 times its size, for as long as it hung
    count = point_count(0.12)
    assert count == 3 and dist(SITE, OUTLET) / (count * 3) / .05 > 3.5
    seen, points = new_line(lambda t: SITE, lambda t: OUTLET, length=0.12, made=0.12, ticks=120)
    assert len(points) - 1 == math.ceil(dist(SITE, OUTLET) / 0.15)
    assert max(s for s in seen if s is not None) <= 1.25
    # the standard 3 m line is never touched by this: 20 points, as before
    seen, points = new_line(lambda t: SITE, lambda t: OUTLET)
    assert len(points) - 1 == 20


def test_the_tube_handler_hides_lays_and_limits_as_the_port_does():
    cord = fn("pinnedCord")
    made, handler = cord.split("[{\n    params [\"_state\",\"_id\"];", 1)
    # made hidden, links and the luer lock
    # (B438: every link and the luer lock is made by ACME_tubeLinkMake, hidden, as a link-class object or a simple object)
    assert made.count("_link hideObject true;") == 2
    assert made.index("ACME_tubeLinkMake = {") < made.index("_links pushBack ([_mesh,_parent,getPosWorld _from] call ACME_tubeLinkMake);")
    assert '_luer = ["acm_extended\\models\\iv_luer_lock.p3d",_parent,getPosWorld _from] call ACME_tubeLinkMake;' in made
    # one way of laying the line, used when it is made and by the handler
    assert made.count("private _lay = {") == 1 and "_points resize 0;" in made and "_prev resize 0;" in made
    assert "[_a,_b,_length,_count,_oxygen,_pinnedTube,_points,_prev] call _lay;" in made
    assert '"_luer","_placed","_shown","_made","_lay","_ends","_virtual","_movedAt","_verified","_contacts","_cursor","_staticBase","_solvedAt","_lastMode","_settle","_laidAt"];' in handler
    assert "_outletWorld,_luer,0,false,_length,_lay,_ends,\n" in handler
    assert handler.rstrip().endswith('[],0,missionNamespace getVariable ["ACME_perf_tubePhysics",2],0,diag_tickTime,_parent,_linkMesh != ""]] call CBA_fnc_addPerFrameHandler;')
    assert "_state param [37,false]" in handler
    # the guard comes before anything is solved or drawn
    guard = handler.index("if (!_inPlace) exitWith {")
    assert handler.index("private _span = _a vectorDistance _b;") < guard < handler.index("if (_placed == 0) then {") \
        < handler.index("private _thermal =") < handler.index("switch (true) do {")
    out = handler[guard:handler.index("if (_placed == 0) then {")]
    for line in ("_state set [8,0];", "_state set [9,_a];", "_state set [10,_b];", "_state set [21,0];",
                 "{_x hideObject true;} forEach _links;", "_state set [22,false];"):
        assert line in out
    relay = handler[handler.index("if (_placed == 0) then {"):handler.index("private _thermal =")]
    assert "private _want = (ceil ((_length max _span) / 0.15) max 3) min 40;" in relay
    assert "[_a,_b,_length max _made,_count,_oxygen,_pinnedTube,_points,_prev,_dirA,_dirB] call _lay;" in relay and "_quiet = 0;" in relay
    # links swapped for another mesh are made hidden too and shown by the same rule, in the same pass
    swap = handler[handler.index("if (_desired != _renderMesh) then {"):handler.index("// The engine may publish rope segments")]
    assert "_links set [_forEachIndex,[_desired,_state select 36,_a] call ACME_tubeLinkMake];" in swap and "_shown = false;" in swap and "_state set [22,false];" in swap
    # no link is scaled without the limit; (B438) placed first (attached to the line's parent), then turned, then scaled
    # (v1.4.1.2: a line riding a litter's frame is drawn by its own branch, bounded by its span and link count:
    # test_a_line_riding_a_litter_frame_keeps_its_links_within_the_limit)
    assert cord.count("setObjectScale") == 2
    assert cord.count("_x setObjectScale ((_stretch max 0.01) min 2);") == 1
    assert riding_branch(handler).count("setObjectScale") == 1
    draw = handler[handler.index("private _nominal = [.15,.05] select _pinnedTube;"):]
    assert draw.index("if (isNull attachedTo _x) then {_x setPosWorld _p;} else {_x attachTo [_parent,_p vectorDiff _origin];};") \
        < draw.index("_x setVectorDirAndUp [") < draw.index("_x setObjectScale ((_stretch max 0.01) min 2);")
    assert "private _stretch = vectorMagnitude _delta / _nominal;" in draw and "_worst = _worst max _stretch;" in draw
    assert "_placed = (_placed + 1) min 3;" in draw and "_state set [21,_placed];" in draw
    assert "if (_show isNotEqualTo _shown) then {" in draw and "{_x hideObject !_show;} forEach _links;" in draw
    assert "if (!isNull _luer) then {_luer hideObject !_show;};" in draw and "_state set [22,_show];" in draw
    # nothing here divides by a length that can be nothing: the point count has a floor, the solver's guard stays
    # (B445: the 550 cord may have 80 links, every other line 40)
    assert 'private _count = (ceil (_length / 0.15) max 3) min ([40,80] select (!_oxygen && {_tubeMesh == ""} && {_linkMesh == ""}));' in made
    assert "_count = round (_length / 0.15) max 1 min 40;" in made
    assert "if (_r > 0.0001) then {" in handler


def riding_branch(handler):
    """The branch that draws a line whose two ends ride one litter frame."""
    begin = handler.index("    if (_fixed) exitWith {\n")
    return handler[begin:handler.index("\n    };\n", begin)]


def riding_scales(delta, count, side, heading):
    """That branch: the scale of each link from the casualty's end to the bag, in the frame's axes."""
    span, n = mag(delta), 3 * count
    bow = mul([math.sin(heading), math.cos(heading), 0], min(.085, span * .24) * side)
    bow[2] = -.04
    points = [add(mul(delta, i / n), mul(bow, math.sin(math.pi * i / n))) for i in range(n + 1)]
    return [dist(points[i + 1], points[i]) / .05 for i in range(n)]


def test_a_line_riding_a_litter_frame_keeps_its_links_within_the_limit():
    handler = fn("pinnedCord").split("[{\n    params [\"_state\",\"_id\"];", 1)[1]
    ride = riding_branch(handler)
    # the numbers of the port
    for line in ("private _bow = [sin _heading,cos _heading,0] vectorMultiply ((.085 min (_span*.24)) * _side);",
                 "_bow set [2,-.04];", "private _n = count _links;", "private _t = (_forEachIndex+1)/_n;",
                 "private _q = (_start vectorAdd (_delta vectorMultiply _t)) vectorAdd (_bow vectorMultiply sin(180*_t));"):
        assert line in ride, line
    # placed, turned, scaled, and only then shown
    order = ("_x attachTo [_root,_p];", "_x setVectorDirAndUp [_face,_axis];",
             "_x setObjectScale (((_q vectorDistance _p)/.05) min 2);", "_x hideObject false;", "_p = _q;")
    assert [ride.index(line) for line in order] == sorted(ride.index(line) for line in order)
    # only a litter line rides, only within this span, and with links for the length it has now
    length = "_length = _length min (_span + .12);"
    relay = ("if (abs (_length-_oldLength) > .10 || {abs (_length-.15*_count) > .21 && {_count > 3 || {_length > .66}}}) then {\n"
             "            _placed = 0;")
    seated = "if (_fixed && {_span > 1.65 || {_span < .04}}) exitWith {};"
    resize = ("while {count _links > 3*_want} do {deleteVehicle (_links deleteAt (count _links - 1))};",
              "while {count _links < 3*_want} do {")
    assert "private _root = if (_litterLine) then {attachedTo _to} else {objNull};" in handler
    assert "private _fixed = !isNull _root && {" in handler
    steps = [handler.index(s) for s in (length, relay, seated, "if (_placed == 0) then {", *resize)] + [handler.index(ride)]
    assert steps == sorted(steps)
    assert "ACME_hang_lineLength    = 3;" in fn("initHangBagRuntime")   # longer than any seated span and its slack
    # every span and link count that can meet: laid for this length, or kept because the length moved too little
    limit, worst = guard_numbers()["limit"], 0
    for millimetres in range(40, 1651, 10):
        span = millimetres / 1000
        paid = min(3, span + .12)
        counts = {point_count(max(paid, span))}
        counts |= {c for c in range(3, 41) if not (abs(paid - .15 * c) > .21 and (c > 3 or paid > .66))}
        for count in counts:
            for tilt in range(-90, 91, 15):
                for heading in range(0, 360, 30):
                    delta = [span * math.cos(math.radians(tilt)), 0, span * math.sin(math.radians(tilt))]
                    worst = max(worst, *(max(riding_scales(delta, count, side, math.radians(heading))) for side in (-1, 1)))
    assert 1 < worst <= limit, worst


def test_the_other_lines_that_use_the_handler_keep_within_its_limits():
    g = guard_numbers()
    # the 550 cord between two clips: round(L / 0.15) links of 15 cm, so a settled link is 0.75 to 1.5 of its size
    for millimetres in range(100, 6001, 7):
        length = millimetres / 1000
        links = min(max(math.floor(length / 0.15 + 0.5), 1), 40)
        span = (length - 0.005) / 1.006       # fn_ivRigPreview.sqf: length = span * 1.006 + 0.005
        assert span / links / 0.15 < 1.51 < g["limit"]
        assert span <= g["factor"] * max(length, 0.5) + g["margin"]
    preview = fn("ivRigPreview")
    assert "private _length = ((_origin vectorDistance _target) * 1.006 + 0.005) max 0.10 min (_reach + 0.15);" in preview
    assert "private _reach = 11.7;" in preview
    assert "[_line,_start,_to,_made,false,[0,0,0],[0,0,0],_sag] call ACME_fnc_pinnedCord;" in preview
    # B445: no engine rope for any section of a cord, nor for the cord being walked out: a local line record
    assert "ropeCreate" not in code(preview) and "ropeUnwind" not in code(preview)
    assert 'call ACME_fnc_ivLineCreate;' in preview and "[_rope] call ACME_fnc_ivLineDestroy;" in preview
    # the cord being walked out is made for 1.5, 3, 6 or 11.85 m, a link per 15 cm (at most 80), and made again for
    # the next size when the medic walks past it: its links stay between half and full size
    assert 'private _size = {params ["_wanted","_reach"]; ([1.5,3,6] select {_x >= _wanted}) param [0,_reach + 0.15]};' in preview
    sizes = [1.5, 3, 6, 11.7 + 0.15]
    for i, made in enumerate(sizes):
        links = min(max(math.ceil(made / 0.15), 3), 80)
        assert made / links / 0.15 <= 1 + 1e-9
        low = sizes[i - 1] if i else 0.18
        if i:
            assert low / links / 0.15 >= 0.5
    hose = fn("bvmTubeDraw")
    # (B431: the hose is drawn as the IV tube is, three 5 cm links a point, less one rigid link at each fitting)
    assert "_length = 6;" in hose and "[_rope,_cylinder,_inlet,_length,true,_barb,_port,-1," in hose
    assert (6 - 0.1) / (3 * point_count(6) - 2) / 0.05 <= 1


def test_the_helper_and_the_pole_bag_are_put_by_their_parent_before_they_are_attached():
    anchor = fn("ivLineAnchor")
    assert "createVehicleLocal [0, 0, 0]" in anchor
    spot = anchor.index("_anchor setPosWorld (_parent modelToWorldVisualWorld _spot);")
    assert anchor.index("private _spot = if (_bone == \"\") then {_offset} else {(_parent selectionPosition _bone) vectorAdd _offset};") < spot
    assert spot < anchor.index("_anchor attachTo [_parent, _offset];") < anchor.index("_anchor attachTo [_parent, _offset, _bone, true];")
    # The cable now uses a plug at the port instead of two rope helpers.
    cable = read(FUNCTIONS + "fn_megacodeCableBuild.sqf")
    assert cable.index("_plug setPosWorld (_laptop modelToWorldWorld _port);") < cable.index("_plug attachTo [_laptop, _port];")
    visual = fn("ivStandVisual")
    made = visual.index("private _bag = createSimpleObject [_model, [0, 0, 0], true];")
    assert made < visual.index("_bag setPosWorld (getPosWorld _stand);") < visual.index("[_stand,_bag,_model] call ACME_fnc_ivRigBag;") \
        < visual.index("call ACME_fnc_ivPoleBag") < visual.index("call ACME_fnc_ivDripChamber")
    assert "_bag attachTo [_stand,_hook];" in fn("ivPoleBag")
    # everything hung on the bag is made where the bag is
    hardware = fn("ivSetHardware")
    assert "private _object = createSimpleObject [_path,getPosWorld _bag,true];" in hardware
    assert "private _fitting = createSimpleObject [_chamberClass,getPosWorld _bag,true];" in fn("ivDripChamber")


def test_the_y_limbs_and_the_sling_are_never_stretched_to_an_end_that_is_not_there():
    leads = fn("ivYLeads")
    assert leads.count("setObjectScale") == 1
    fit = leads[leads.index("private _fitCurve = {"):leads.index("private _pose = {")]
    assert "private _fits = (_a vectorDistance _d) <= 3 * _nominal * (count _segments);" in fit
    assert fit.index("[_x,vectorNormalized _delta] call _orient;") < fit.index("_x setObjectScale ((vectorMagnitude _delta / _nominal) max 0.01 min 3);") \
        < fit.index("_x setPosWorld _prev;") < fit.index("_x hideObject !_fits;")
    # made hidden: only _fitCurve shows a limb's links
    links = leads[leads.index("private _links = {"):leads.index("private _legs = [];")]
    assert "_link hideObject true;" in links and "_result pushBack _link;" in links
    # a chamber that would hang more than a metre from its bag waits for the spikes
    pose = leads[leads.index("private _pose = {"):]
    assert pose.index("private _mount = (_primary worldToModelVisual (ASLToAGL _mid)) vectorDiff [.050,0,.182];") \
        < pose.index("if (vectorMagnitude _mount > 1) exitWith {};") < pose.index("_tail attachTo [_primary,_mount];")
    # the limits leave every limb as it hangs when it has settled: two bags 21 cm apart on a pole or a hand,
    # 25 to 50 cm apart on a cord's clips, bags of unlike size up to 10 cm out of level
    assert "[_mesh,2] call _links,[_mesh,8] call _links" in leads and '["acm_extended\\models\\qtts_link.p3d",16] call _links' in leads
    assert "_clampIn vectorDiff (_axis vectorMultiply .014),_clampIn,.025] call _fitCurve;" in leads
    assert "_d vectorDiff (_barb vectorMultiply .032),_d,.025] call _fitCurve;" in leads
    for apart in (0.21, 0.25, 0.375, 0.50):
        for level in (0, 0.10):
            spike_to_socket = math.sqrt((apart / 2) ** 2 + (0.20 + level) ** 2)
            below = spike_to_socket - 0.074                # from the clamp's far side (3.2 + 4.2 cm down the limb)
            assert below <= 3 * .025 * 8 * 0.75            # drawn, with room
            assert below * 1.25 / 8 / .025 < 3             # and its links (the curve is a little longer) under the limit
            assert math.hypot(apart / 2, 0.20 + level + 0.25) < 1   # the chamber's mount, from the bag's origin
    assert math.hypot(.012, .032) <= 3 * .025 * 2          # the two links between spike and clamp
    hardware = fn("ivSetHardware")
    assert hardware.count("setObjectScale") == 1
    assert "_sling setObjectScale ((vectorMagnitude _delta / .19) max 0.5 min 2);" in hardware
    assert 0.5 < math.hypot(0.21, 0.035) / .19 < 2 and 0.5 < math.hypot(0.25, 0.035) / .19 < 2


# ---------------------------------------------------------------- the 550 cord's reach
def rig_layout(start, end):
    """fn_ivRigLayout.sqf: the pins and the clips between them."""
    span, width = dist(start, end), math.hypot(end[0] - start[0], end[1] - start[1])
    if span > 11.7 or width < 0.8:
        return []
    padding = min(max(0.12 * width, 0.14), 0.36)
    half = width / 2 - padding
    pairs = min(math.floor(half / 0.25), 6)
    delta = sub(end, start)
    dip = min(0.22, 0.055 * span)
    nodes = [start]
    for i in range(-pairs, pairs + 1):
        t = 0.5 + i * half / (pairs * width)
        p = add(start, mul(delta, t))
        nodes.append(sub(p, [0, 0, 4 * dip * t * (1 - t)]))
    nodes.append(end)
    return nodes


def cord_distance(nodes, at):
    """fn_ivCordReach.sqf: from the casualty to the nearest point of the span, pin to pin through the clips."""
    near = 1e9
    for i in range(1, len(nodes)):
        start = nodes[i - 1]
        run = sub(nodes[i], start)
        square = dot(run, run)
        share = 0 if square < 0.0001 else min(max(dot(sub(at, start), run) / square, 0), 1)
        near = min(near, dist(at, add(start, mul(run, share))))
    return near


def reach_numbers():
    reach = code(fn("ivCordReach"))
    numbers = re.search(r'_near <= \(\(missionNamespace getVariable \["ACME_hang_cordLeash", ([\d.]+)\]\) max \(missionNamespace getVariable \["ACME_hang_leash", ([\d.]+)\]\)\)', reach)
    assert numbers
    return float(numbers.group(1)), float(numbers.group(2))


def test_a_casualty_is_measured_to_the_nearest_point_of_the_cord_not_to_one_clip():
    cord_leash, pole_leash = reach_numbers()
    assert (cord_leash, pole_leash) == (4.0, 3.0)          # the old test: 3 m, in a straight line, from one clip
    # a number a mission can set, with its default beside the stands' other ones
    assert 'if (isNil "ACME_hang_cordLeash") then {ACME_hang_cordLeash = 4;};' in fn("ivStandInit")
    assert '["ACME_hang_cordLeash", 4]' in fn("ivStandMen")
    reach = fn("ivCordReach")
    assert 'private _nodes = ((_stand getVariable ["ACME_ivRigRoot", objNull]) getVariable ["ACME_ivRigNodes", []]) select {!isNull _x};' in reach
    assert "if (count _nodes < 2) exitWith {false};" in reach       # an IV pole keeps its own test
    assert "if (_square < 0.0001) then {0}" in reach                # never divided by a length near nothing
    assert "private _at = getPosASL _patient;" in reach and "getPosWorld (_nodes select (_i - 1))" in reach
    # a cord of 5.85 m at head height over a collection point
    nodes = rig_layout([0, 0, 2.0], [5.85, 0, 2.0])
    assert len(nodes) == 15
    clips = nodes[1:-1]
    under_far_end = [5.2, 2.6, 0]          # 2.6 m to the side of the cord's far end
    # before: from the clip at the near end he was 5.8 m away, and even from the clip above him 3.2 m: never offered
    assert dist(clips[0], under_far_end) > 5.5 and min(dist(c, under_far_end) for c in clips) > pole_leash
    assert cord_distance(nodes, under_far_end) <= cord_leash
    # along the ground the cord's bags are now offered 3.4 m to either side of it, all along it (was 2.2 m round one clip)
    assert math.sqrt(pole_leash ** 2 - 2.0 ** 2) < 2.3
    for x in (0.0, 1.0, 2.9, 4.4, 5.85):
        assert cord_distance(nodes, [x, 3.4, 0]) <= cord_leash < cord_distance(nodes, [x, 3.7, 0])
    # beyond a pin it is the pin that counts, and two nodes on one spot do not break it
    assert abs(cord_distance(nodes, [-3, 0, 2.0]) - 3) < 1e-9
    assert abs(cord_distance([[0, 0, 0], [0, 0, 0], [1, 0, 0]], [0, 2, 0]) - 2) < 1e-9
    # whatever was in reach of a clip before is in reach of the cord now
    for clip in clips:
        for offset in ([0, 2.2, -2.0], [2.0, 0, -2.0], [-1.5, 1.5, -2.0]):
            at = add(clip, offset)
            if dist(clip, at) <= pole_leash:
                assert cord_distance(nodes, at) <= cord_leash


def test_the_reach_is_what_three_metres_of_tubing_can_do_and_no_more():
    cord_leash, _ = reach_numbers()
    assert "ACME_hang_lineLength    = 3;" in fn("initHangBagRuntime")
    assert "ACME_hang_leash     = 3;" in fn("initHangBagRuntime")
    # the server still refuses a bag whose line does not reach, and takes down one that is pulled past it
    server = fn("ivStandServer")
    assert "if ((_span select 1) <= 0 || {(_span select 0) > (_span select 1)}) exitWith {" in server
    assert '"The line doesn\'t reach that stand." call _say;' in server
    tubing, drop, limb = 3.0, 0.45, 0.8     # the bag's outlet under the cord; the site on a limb stretched to the cord
    def needs(distance, height):
        """Line needed by a casualty lying `distance` (straight line) from a cord `height` up, at best."""
        along = math.sqrt(max(distance ** 2 - height ** 2, 0)) - limb
        return math.hypot(max(along, 0), height - drop - 0.15)
    for height in (1.6, 2.0, 2.2):
        assert needs(cord_leash, height) <= tubing + 0.05          # at the reach the line can just make it
        assert needs(cord_leash + 0.4, height) > tubing           # a little past it, it cannot from any clip
    # the outlet under the clip, per bag size: clip seat, the bag's hang radius, its port, the tail's outlet
    bag = fn("ivRigBag")
    assert "private _pivot = ACME_ivRigClipOffset vectorAdd [0,-0.015,-0.033839];" in bag
    assert "private _radius = 0.118069 * _scale + 0.004629;" in bag
    assert "ACME_ivRigClipOffset = [0,0.008,-0.032214];" in fn("ivRigInit")
    for scale, port, expected in ((2 / 3, 0.097935, 0.38), (1, 0.147501, 0.47), (4 / 3, 0.197066, 0.56)):
        under = 0.032214 + 0.033839 + 0.118069 * scale + 0.004629 + port + 0.136
        assert abs(under - expected) < 0.01 and abs(under - drop) < 0.12


def clip_choice(clips, free, asked, site, tubing=3.0):
    """fn_ivCordClip.sqf"""
    candidates = [i for i in range(len(clips)) if free[i]]
    if not candidates:
        return asked
    need = lambda i: dist(sub(clips[i], [0, 0, 0.45]), site)
    if asked in candidates and need(asked) <= tubing - 0.15:
        return asked
    return min(candidates, key=need)


def test_the_bag_goes_on_the_clip_its_line_reaches():
    clip = fn("ivCordClip")
    assert 'if (isNull _patient || {!(_stand isKindOf "ACME_IVCarabiner")}) exitWith {_stand};' in clip
    assert "if (_length <= 0) exitWith {_stand};" in clip and "if (_clips isEqualTo []) exitWith {_stand};" in clip
    assert "private _need = {((getPosWorld _this) vectorDiff [0, 0, 0.45]) vectorDistance _from};" in clip
    assert "if (_stand in _clips && {(_stand call _need) <= _length - 0.15}) exitWith {_stand};" in clip
    assert "if (_line < _least) then {_least = _line; _best = _x;};" in clip
    assert "_clips = _clips select {[_requester, _x] call ACME_fnc_ivStandInReach};" in clip
    assert '_patient selectionPosition [_bone, "FireGeometry", "AveragePoint"]' in clip
    # a free hook, as the server counts it
    assert "findIf {isNull (_slots select _x) && {(_staged select _x) isEqualTo []}}) >= 0" in clip
    server = fn("ivStandServer")
    request = server[server.index('case "request": {'):server.index('case "quantum": {')]
    route = request.index("_stand = [_stand, _patient, _part, (_match select 1) param [3, -1], (_match select 1) param [4, true], _requester] call ACME_fnc_ivCordClip;")
    # taking a bag down is still asked of the clip it hangs on; hanging picks the clip before any hook is counted
    assert request.index("if (!_attach) exitWith {") < request.index("private _match = [_patient, _part, _line] call ACME_fnc_ivRunningBag;") < route
    assert route < request.index('private _slots = _stand getVariable ["ACME_ivStand_slots", [objNull, objNull]];') < request.index("_visual call ACME_fnc_ivStandVisual;")
    nodes = rig_layout([0, 0, 2.0], [5.85, 0, 2.0])
    clips = nodes[1:-1]
    free = [True] * len(clips)
    site = [5.0, 2.0, 0.15]                         # a forearm 2 m to the side of the cord's far end
    assert dist(sub(clips[0], [0, 0, 0.45]), site) > 3   # the clip that was asked for: its line would not reach
    chosen = clip_choice(clips, free, 0, site)
    assert chosen != 0 and dist(sub(clips[chosen], [0, 0, 0.45]), site) <= 3 - 0.15
    assert abs(clips[chosen][0] - 5.0) < 0.3                # the clip over him
    assert clip_choice(clips, free, chosen, site) == chosen # and asked for that one, it stays there
    # a clip whose line reaches is kept although another is nearer
    near_side = [1.0, 1.0, 0.15]
    assert clip_choice(clips, free, 5, near_side) == 5
    # the clip over him taken: the next one
    free[chosen] = False
    other = clip_choice(clips, free, 0, site)
    assert other not in (0, chosen) and abs(other - chosen) == 1
    # nothing free: the clip that was asked for, and the server says all hooks are in use
    assert clip_choice(clips, [False] * len(clips), 3, site) == 3


def test_every_offer_of_a_cord_uses_the_cords_reach_and_a_pole_keeps_its_own():
    config = read("addons/acm_extended/config.cpp")
    for name in ("ivCordReach", "ivStandMen", "ivCordClip"):
        assert f"            class {name} {{}};\n" in config
        assert (ROOT / FUNCTIONS / f"fn_{name}.sqf").is_file()
    men = fn("ivStandMen")
    assert 'private _men = _stand nearEntities ["CAManBase", _radius];' in men       # a pole: as before
    assert "if (count _nodes < 2) exitWith {_men};" in men
    assert "if ([_stand, _x] call ACME_fnc_ivCordReach) then {_men pushBackUnique _x;};" in men
    assert "(_first vectorDistance _last) / 2" in men
    # "Hang IV bag": the running bags of the casualties near the cord (a pole: 5 m, unchanged)
    candidates = fn("ivStandCandidates")
    assert 'private _leash = ((missionNamespace getVariable ["ACME_hang_lineLength", 3]) max 3) + 2;' in candidates
    assert "} forEach ([_stand, _leash] call ACME_fnc_ivStandMen);" in candidates and "nearEntities" not in code(candidates)
    # B433: a stand no longer connects a staged bag itself, only a casualty's transfusion menu does (below)
    init = fn("ivStandInit")
    assert "ACME_fnc_ivStandMen" not in code(init) and "nearEntities" not in code(init)
    assert "Connect staged set" not in code(init) and "ACME_IVStandHook" not in code(init)
    assert '[_target, _player, "held"] call ACME_fnc_ivStandCandidates' in init
    assert 'if (_mode == "held") exitWith {' in candidates
    # the staged bags listed in a casualty's transfusion menu, taking one for him, and the server's own check
    extra = "&& {!([_stand,%s] call ACME_fnc_ivCordReach)}}) exitWith {};"
    assert '|| {_stand distance _target > (missionNamespace getVariable ["ACME_hang_leash",3]) ' + extra % "_target" in fn("ivStandRows")
    assert '|| {_patient distance _stand > (missionNamespace getVariable ["ACME_hang_leash",3]) ' + extra % "_patient" in fn("ivStandGive")
    assert "|| {!isNull _patient && {_stand distance _patient > _leash} " + extra % "_patient" in fn("ivStandServer")
    # reaching a clip with the hands is not changed
    assert 'eyePos _actor vectorDistance getPosWorld _stand <= getNumber (configOf _stand >> "ACME_placementReach") + .25' in fn("ivStandInReach")
    assert "ACME_placementReach = 7;" in config


def test_the_changed_files_have_their_brackets_in_pairs():
    pairs = {")": "(", "]": "[", "}": "{"}
    for name in ("pinnedCord", "ivYLeads", "ivSetHardware", "ivLineAnchor", "ivStandVisual", "ivCordReach", "ivStandMen",
                 "ivCordClip", "ivStandCandidates", "ivStandRows", "ivStandGive", "ivStandServer", "ivStandInit"):
        text = re.sub(r'"[^"\n]*"', '""', code(fn(name)))
        text = re.sub(r"'[^'\n]*'", "''", text)
        open_ones = []
        for character in text:
            if character in "([{":
                open_ones.append(character)
            elif character in pairs:
                assert open_ones and open_ones.pop() == pairs[character], name
        assert not open_ones, name
