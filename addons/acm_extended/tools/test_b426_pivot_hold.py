"""B426 (2026-12-09), mavis:

"you limited the movement of the talon litter. i want it to be like it was before where i could spin 360 but depending
on the direction i am looking, it will still always pivot off the wheels and not physically turn the litter just
because i spun around. it worked before but you decided to add 2 options to move the litter instead of just
integrating it into the litter movement"

"also fix the sound for the wheels. it should behave just like a vehicle with the sfx"

One movement, the pivot hold (fn_dragLocal.sqf), for the wheeled carrier (empty or docked) and a Talon held at its
handles, modelled in tools/carrier_pull_sim.py (Pivot); the rolling sound (fn_cartSoundLocal.sqf, fn_cartSoundLevel.sqf)
mirrored here.
"""
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import carrier_pull_sim as S                         # noqa: E402

SKED = ROOT / "addons/acme_sked_ace"
F = SKED / "functions"


def read(path):
    return path.read_text(encoding="utf-8")


def code(source):
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))


def flat(source):
    return " ".join(code(source).split())


def wrap(a):
    return (np.asarray(a) + 180.0) % 360.0 - 180.0


MODELS = {"empty": S.carrier_pivot(False), "docked": S.carrier_pivot(True), "talon": S.talon_pivot()}


# ---- the model ---------------------------------------------------------------------------------------------------

def test_a_without_the_slide_it_is_b424s_pull():
    """(a) With the stand-off slide off and B424's own steering point (0.364 m with 0.164 lean), the carrier's path is
    B424's pull (Carrier with no fold guard) for the same walk."""
    segs = [(1.2, 0, 1), (1.2, 45, 2), (1.2, 0, 2), (0, 90, 2), (0.8, -30, 3)]
    new = S.carrier_pivot(False, steer=0.364, steer_lean=0.164, stand_off=0.364, slide=False)
    old = lambda feet, face: S.Carrier(feet, face, 0.364, 0.164, 0.26)         # noqa: E731
    a = [(m.rear.copy(), S.heading(m.h)) for _, _, _, m in S.drive(new, segs)]
    b = [(m.rear.copy(), S.heading(m.h)) for _, _, _, m in S.drive(old, segs)]
    pos = max(np.linalg.norm(x[0] - y[0]) for x, y in zip(a, b))
    yaw = max(abs(float(wrap(x[1] - y[1]))) for x, y in zip(a, b))
    assert pos < 1e-6 and yaw < 1e-6, (pos, yaw)


def spin(factory, rate):
    seg = [(0, rate, 360.0 / abs(rate)), (0, 0, 0.5)]
    yaws, slip, gap = [], 0.0, 9.0
    for _, feet, face, m in S.drive(factory, seg):
        before = getattr(spin, "_rear", None)
        yaws.append(S.heading(m.h))
        gap = min(gap, float(np.linalg.norm(m.held() - feet)))
    return np.array(yaws), gap


@pytest.mark.parametrize("which", list(MODELS))
@pytest.mark.parametrize("rate", [90, -200, 600])
def test_b_free_360_spin(which, rate):
    """(b) Spun a full turn on the spot (slowly, fast, a flick): it turns only a few degrees about its pivot and comes
    back (B424's pull came round up to 49 degrees), its pivot never slips sideways, and the held point is never nearer
    his middle than 0.35 m."""
    factory = MODELS[which]
    m = factory(np.array([0.0, 0.0]), 0.0)
    yaw0 = S.heading(m.h)
    worst_slip, gap, yaws = 0.0, 9.0, []
    feet, face = np.array([0.0, 0.0]), 0.0
    for _ in range(int(round(360.0 / abs(rate) / S.DT)) + 30):
        face += (rate if len(yaws) < round(360.0 / abs(rate) / S.DT) else 0) * S.DT
        rear = m.rear.copy()
        m.step(feet, face)
        d = m.rear - rear
        side = np.array([m.h[1], -m.h[0]])
        worst_slip = max(worst_slip, abs(float(d @ side)))
        yaws.append(S.heading(m.h))
        gap = min(gap, float(np.linalg.norm(m.held() - feet)))
    off = wrap(np.array(yaws) - yaw0)
    # docked 8.0 (was 7.5): since 2026-12-15 (Talon r8) the docked Talon sits 0.275 m nearer the wheels and he holds
    # its head handles only 0.08 m past the grips (acmeHoldLean 0.007), so a full spin swung it about 7.6 degrees;
    # r8b: rail_seat 0.175, handles 0.18 m past the grips (acmeHoldLean -0.093), about 7.1 degrees
    limit = {"empty": 10.0, "docked": 8.0, "talon": 5.5}[which]
    assert np.abs(off).max() < limit, (which, rate, np.abs(off).max())
    assert abs(off[-1]) < 1.0, off[-1]
    assert worst_slip < 1e-9
    assert gap >= 0.35, gap


def test_b_b424_was_worse():
    old = lambda feet, face: S.Carrier(feet, face, 0.364, 0.164, 0.26)         # noqa: E731
    yaws = [S.heading(m.h) for _, _, _, m in S.drive(old, [(0, 90, 4)])]
    assert np.abs(wrap(np.array(yaws) - yaws[0])).max() > 30


def steer_look(course, model, gain=1.0, most=15.0):
    """Where a player looks to take a Talon through a door: at the far side, plus as much again as it points off it
    (never more than `most`)."""
    err = float(wrap(course - S.heading(-model.h)))
    return course + max(-most, min(most, gain * err))


def face_it(factory):
    """It lies behind him; he turns round on the spot to face it."""
    m = factory(np.array([0.0, 0.0]), 180.0)
    feet, face = np.array([0.0, 0.0]), 180.0
    for _ in range(int(2.0 / S.DT)):
        face += 90 * S.DT
        m.step(feet, face)
    return m, feet, face


def test_c_the_talon_goes_where_he_looks():
    """(c) A Talon held at its handles, faced and walked: 2 m straight, then looking 25 degrees right for 4 m, then
    20 degrees left of the start for 3 m. It stays ahead of him and comes round to where he looks (within 5 degrees by
    the end of each leg), its far end pushed round on the ground; standing still it never turned."""
    m, feet, face = face_it(S.talon_pivot())
    start, front = S.heading(-m.h), 9.0
    for look, metres in ((0, 2.0), (25, 4.0), (-20, 3.0)):
        walked = 0.0
        while walked < metres:
            f = start + look + 3.0 * math.sin(walked * 2.0)        # (and his look wanders a little)
            feet = feet + S.unit(f) * S.DT
            walked += S.DT
            m.step(feet, f)
            front = min(front, float((m.held() - feet) @ S.unit(f)))
        assert abs(float(wrap(S.heading(-m.h) - (start + look)))) < 5, look
    assert front > 0.2, front


@pytest.mark.parametrize("docked", [False, True])
def test_c_the_carrier_pushed_goes_where_its_wheels_point(docked):
    """(c) The carrier, faced and walked into, is B424's pull walked into: it never slips its wheels, so it goes where
    they point, and he keeps it ahead by walking after its nose (his look within a few degrees of it). It stays ahead
    of him at the stand-off. (Looking away from its nose does not turn it that way: B424 the same. A carrier that
    turns where he looks would have to skid its wheels; asked in the B426 report.)"""
    m, feet, face = face_it(S.carrier_pivot(docked))
    front, look_off = 9.0, 0.0
    walked = 0.0
    while walked < 5.0:
        nose = S.heading(-m.h)
        f = nose + 2.0 * math.sin(walked * 2.0)
        look_off = max(look_off, abs(float(wrap(f - nose))))
        feet = feet + S.unit(f) * S.DT
        walked += S.DT
        m.step(feet, f)
        front = min(front, float((m.held() - feet) @ S.unit(f)))
    assert front > 0.35, front
    assert look_off <= 2.0 + 1e-9
    # B424's own pull, walked into the same way, does the same
    old = lambda feet, face: S.Carrier(feet, face, 0.364, 0.164, 0.26)   # noqa: E731
    o, feet, face = face_it(old)
    walked = 0.0
    while walked < 5.0:
        f = S.heading(-o.h) + 2.0 * math.sin(walked * 2.0)
        feet = feet + S.unit(f) * S.DT
        walked += S.DT
        o.step(feet, f)
    assert abs(float(wrap(S.heading(-o.h) - face))) < 30


@pytest.mark.parametrize("which", ["empty", "docked"])
def test_d_walking_away_it_trails_as_b424(which):
    """(d) Walking away round a bend, it trails as B424's pull did: within 6 degrees empty; docked within 12 (the Talon's
    handles are held, 0.43 m further from the wheels than B424's grips, so it comes round a little later)."""
    segs = [(1.2, 0, 1), (1.2, 45, 2), (1.2, 0, 2), (1.2, -30, 3)]
    new = [S.heading(m.h) for _, _, _, m in S.drive(S.carrier_pivot(which == "docked"), segs)]
    old = [S.heading(m.h) for _, _, _, m in S.drive(lambda f, a: S.Carrier(f, a, 0.364, 0.164, 0.26), segs)]
    assert np.abs(wrap(np.array(new) - np.array(old))).max() < (12 if which == "docked" else 6)


def test_e_the_talon_trails_and_never_jumps():
    """(e) A Talon held at its handles: walked away it trails on its foot end; turned round to face it and walked on,
    it goes ahead; the handles never jump (a walking step at 60 frames a second at most)."""
    m = S.talon_pivot()(np.array([0.0, 0.0]), 0.0)
    feet, face = np.array([0.0, 0.0]), 0.0
    for speed, turn, secs in [(1.0, 0, 2), (1.0, 40, 2), (0, 120, 1.5), (1.0, 0, 3), (0, -120, 1.5), (1.0, 0, 2)]:
        for _ in range(int(round(secs / S.DT))):
            face += turn * S.DT
            feet = feet + S.unit(face) * speed * S.DT
            m.step(feet, face)
    assert m.max_step < 0.035, m.max_step


@pytest.mark.parametrize("offset", [0.0, 0.3, 0.5])
def test_e_talon_through_a_doorway(offset):
    """(e) He walks the Talon ahead of him through a 1.2 m doorway (the Talon is 0.58 m wide), from up to 0.5 m off its
    middle line, 5 m back, looking at a point past the door."""
    feet, face = np.array([offset, -5.0]), 0.0
    m = S.talon_pivot(ahead=True)(feet, face)
    worst, target = -9.0, np.array([0.0, 3.0])
    for _ in range(int(12 / S.DT)):
        # he looks at the door's far side, with the small corrections of test_c
        face = steer_look(S.heading(target - feet), m)
        feet = feet + S.unit(face) * S.DT
        m.step(feet, face)
        c = m.corners()
        for a, b in ((c[0], c[3]), (c[1], c[2])):
            if a[1] * b[1] <= 0 and abs(b[1] - a[1]) > 1e-6:
                x = a[0] + (b[0] - a[0]) * (0.0 - a[1]) / (b[1] - a[1])
                worst = max(worst, abs(x) - 0.6)
        if feet[1] > 1.5:
            break
    assert worst < -0.03, (offset, worst)


@pytest.mark.parametrize("docked", [False, True])
@pytest.mark.parametrize("name", ["straight", "turn-in-place-90", "turn-in-place-180", "flick-90", "walk-bend-90", "u-turn", "sidestep"])
def test_his_body_stays_clear(docked, name):
    parts = S.carrier_parts() + (S.talon_parts() if docked else [])
    keep = S.PACK
    S.PACK = (0.0, -0.2, -0.2, 5.0, 5.0)
    try:
        gap = S.min_gap(S.carrier_pivot(docked), name, parts)
    finally:
        S.PACK = keep
    assert gap > 0.0, (docked, name, gap)


# ---- the SQF is the model ----------------------------------------------------------------------------------------

def test_the_sqf_is_the_model():
    drag = flat(read(F / "fn_dragLocal.sqf"))
    for step in (
        'private _pivots = _lift > 0 && {!_strapped} && {getNumber (configOf _body >> "acmeHoldStandOff") > 0};',
        'if (_body isKindOf "ACME_WheeledLitterCarrier" || {_pivots}) then {_axle = _length;};',
        'if (_pivotHold isNotEqualTo [] && {isNull _mate}) then {',
        "private _vx = (_feet select 0) - (sin _face) * _steer + _hx * _steerLean;",
        "private _ux = _vx - (_rearAt select 0);",
        "private _want = _fu - (_axle - _holdLean + _standOff);",
        "_ff = (_ff max (_want min 0)) min (_want max 0);",
        "private _roll = _ff + (_want - _ff) * (1 - exp (-_dt / _ease));",
        "private _px = (_rearAt select 0) + _ux * _roll;",
        "_towAt set [0, _px + _ux * _axle];",
    ):
        assert step in drag, step
    # gone: B425's fold guard and the Talon's separate "ahead" mode with its limits
    for gone in ("acme_cartHold", "_fold", "acme_litterAheadCfg", "acmeDragAhead", "_aRate", "_aMax", "_offAt", "acme_cartFolds"):
        assert gone not in drag, gone
    assert "_pull = _pull min (6 * diag_deltaTime);" in drag
    hold = flat(read(F / "fn_carrierHold.sqf"))
    for key in ("acmeSteerReach", "acmeSteerLean", "acmeHoldLean", "acmeHoldStandOff", "acmeHoldLift"):
        assert '"%s"' % key in hold, key
    hpp = read(SKED / "WheelCarrier.hpp")
    assert "acmeSteerReach = 0.2;" in hpp and "acmeHoldStandOff[] = {0.40, 0.42};" in hpp and "acmeHoldEase = 0.05;" in hpp
    assert "acmeHoldFold" not in hpp
    talon = read(SKED / "Talon.hpp")
    assert "acmeSteerReach = 0.2;" in talon and "acmeHoldStandOff = 0.45;" in talon and "acmeDragAhead" not in talon
    command = flat(read(F / "fn_carrierCommand.sqf"))
    assert 'vectorAdd [0,-(_standOff - _holdLean),0])' in command
    assert '_unit setVariable ["acme_pivotHold", nil];' in flat(read(F / "fn_dragStop.sqf"))


# ---- the sound ---------------------------------------------------------------------------------------------------

def level(speed, hard):
    """fn_cartSoundLevel.sqf."""
    x = min(max((speed - 0.12) / 0.38, 0.0), 1.0)
    x = x * x * (3 - 2 * x)
    pace = min(speed / 2.5, 1.0)
    vol = 0.07 * (1.0 if hard else 0.6) * x * (0.35 + 0.65 * pace)
    return (vol if x > 0 else 0.0), 0.95 + 0.3 * min(speed / 2.5, 1.2)


def test_the_sqf_level_is_this():
    src = flat(read(F / "fn_cartSoundLevel.sqf"))
    for part in ("private _in = (((_speed - 0.12) / 0.38) max 0) min 1;", "_in = _in * _in * (3 - 2 * _in);",
                 "private _pace = (_speed / 2.5) min 1;",
                 "private _volume = 0.07 * ([0.6, 1] select _hard) * _in * (0.35 + 0.65 * _pace);",
                 "[[0, _volume] select (_in > 0), 0.95 + 0.3 * ((_speed / 2.5) min 1.2)]"):
        assert part in src, part


def test_volume_and_pitch_rise_smoothly_with_wheel_speed():
    speeds = np.linspace(0, 4, 401)
    for hard in (True, False):
        v = np.array([level(s, hard)[0] for s in speeds])
        p = np.array([level(s, hard)[1] for s in speeds])
        assert v[speeds < 0.12].max() == 0                     # a pivot on the spot, a stop: silent
        assert np.all(np.diff(v) >= -1e-12) and np.all(np.diff(p) >= -1e-12)
        assert np.abs(np.diff(v)).max() < 0.004                 # no steps (0.01 m/s apart)
        assert np.abs(np.diff(p)).max() < 0.002
    assert level(1.4, True)[0] > level(1.4, False)[0]           # a hard floor is louder than loose ground
    assert 0.03 < level(1.4, True)[0] < 0.07 and 1.05 < level(1.4, True)[1] < 1.2


def grains_for(speeds, dt=1 / 60):
    """fn_cartSoundLocal.sqf's scheduling: [(start, pitch)] for a speed per frame (smoothed over 0.1 s)."""
    out, nxt, sm, t = [], 0.0, 0.0, 0.0
    for raw in speeds:
        t += dt
        sm = sm + (raw - sm) * (1 - math.exp(-dt / 0.1))
        vol, pitch = level(sm, True)
        if vol > 0 and t >= nxt:
            out.append((t, pitch))
            nxt = max(nxt, t - 0.05) + 0.30 / pitch
        if vol <= 0:
            nxt = 0.0
    return out


def test_grains_overlap_with_no_gap_while_it_rolls_and_stop_soon_after():
    """Start from rest, walk, jog, creep, stop: while it rolls each grain (0.40 s at pitch 1, its last 0.10 s a fade)
    starts before the last one has finished, so there is never a gap; after the wheels stop no grain starts more than
    0.4 s later."""
    dt = 1 / 60
    plan = [0.0] * 30 + [1.4] * 180 + [2.6] * 120 + [0.4] * 120 + [0.0] * 120
    g = grains_for(plan, dt)
    assert len(g) > 20
    for (t0, p0), (t1, _) in zip(g, g[1:]):
        if t1 - t0 < 1.0:                                        # back to back while rolling
            assert t1 - t0 <= 0.40 / p0 - 0.05, (t0, t1)
    stop_at = (30 + 180 + 120 + 120) * dt
    assert g[-1][0] < stop_at + 0.4


def test_a_spin_on_the_spot_is_near_silent():
    """Spun a full turn, the axle moves only as the carrier swings a few degrees: its speed stays under the creep."""
    m = S.carrier_pivot()(np.array([0.0, 0.0]), 0.0)
    feet, face, worst = np.array([0.0, 0.0]), 0.0, 0.0
    for _ in range(int(4 / S.DT)):
        face += 90 * S.DT
        r = m.rear.copy()
        m.step(feet, face)
        worst = max(worst, float(np.linalg.norm(m.rear - r)) / S.DT)
    assert worst < 0.12, worst


def test_the_sound_is_wired():
    local = flat(read(F / "fn_cartSoundLocal.sqf"))
    for part in ('nearestObjects [positionCameraToWorld [0, 0, 0], ["ACME_WheeledLitterCarrier"], 40]',
                 # (B443c: measured on its stand-in while that is drawn, fn_cartShown.sqf; until then the hidden carrier
                 # was silent and the stand-in had the drag scrape)
                 "private _at = ([_shown, _cart] select (isNull _shown)) modelToWorldVisualWorld _axle;",
                 "private _rolling = !isNull attachedTo _cart && {isNull objectParent _cart} && {!isObjectHidden _cart || {!isNull _shown}};",
                 "([_speed, _hard] call acme_sked_fnc_cartSoundLevel) params",
                 "playSound3D [_file, objNull, false, _at vectorAdd [0, 0, 0.12], _volume, _pitch, 20, 0, true];",
                 "_nextAt = (_nextAt max (_now - 0.05)) + 0.30 / _pitch;"):
        assert part in local, part
    post = read(SKED / "XEH_postInit.sqf")
    assert "[{call acme_sked_fnc_cartSoundLocal}, 0] call CBA_fnc_addPerFrameHandler;" in post
    cfg = read(SKED / "config.cpp")
    assert "class cartSoundLocal {};" in cfg and "class cartSoundLevel {};" in cfg and "ACME_CartRoll_" not in cfg
    assert 'if (_thing isKindOf "ACME_WheeledLitterCarrier" || {_thing isKindOf "ACME_WheeledLitterCarrier_Shown"}) exitWith {};' in flat(read(F / "fn_dragSoundLocal.sqf"))
    sounds = sorted(p.name for p in (SKED / "sounds").glob("cart_*.ogg"))
    assert sounds == ["cart_%s_%02d.ogg" % (s, i) for s in ("hard", "soft") for i in range(1, 11)]
