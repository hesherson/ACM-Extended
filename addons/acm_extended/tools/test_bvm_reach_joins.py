"""The bag's reach (acme_bvm_*_in.rtm) and its way back (_out) join the poses on both sides of them.

2026-12-24: the compressions for the Talon II had been made again, 12.5 mm lower, and the reaches that start from them had
not. In the standing sets the far hand began 17 cm short of the chest and the head 32 cm off its place, because the
whole reach had the trunk already turned to the face. Nothing noticed. Here every set is measured: where the reach
starts, where it ends, how fast each joint goes and which way the elbows bend.

After a change to the poses: tools/build_cpr_raised.py, tools/build_bvm_poses.py, tools/build_standing_poses.py.
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
BVM = ROOT / "addons/acm_extended/animations"
CPR = ROOT / "addons/circulation/anim"
sys.path.insert(0, str(ROOT / "tools"))
import build_standing_poses as standing                         # noqa: E402

HANDS = ("lefthand", "righthand")
BODY = ("head", "pelvis", "leftleg", "rightleg", "leftfoot", "rightfoot")       # (a "leg" bone's joint is the knee)
HAND_OFF, BODY_OFF = 0.01, 0.02         # metres a reach may start from the pose it comes from
SAME = 3e-4                             # and end from the first frame of its hold: a rounding (0.17 mm at a rifle's bone)

# the casualty's height (ground, _lo ACE's low pose, _t Talon II, _st Talon II on the wheeled carrier), without and with
# an airway in, his head to the provider's left and to his right (_l)
SIDE = [(tag, aw, left) for tag in ("", "_lo", "_t", "_st") for aw in ("", "_aw") for left in ("", "_l")]
SIDE_CPR = {"": "acme_cpr_loop%s", "_lo": "acme_cpr_loop%s", "_t": "acme_cpr_loop%s_t", "_st": "acme_cpr_loop%s_s"}
HEAD = ["head" + tag + aw for tag in ("", "_lo", "_t") for aw in ("", "_aw")]
HEAD_ST = ["head_st", "head_st_aw"]
PRONE = ["prone" + tag + aw for tag in ("", "_lo") for aw in ("", "_aw")]
SETS = ["side%s%s%s" % s for s in SIDE] + HEAD + HEAD_ST + PRONE

# The game's own idle poses the other reaches come from (AmovPpneMstpSnonWnonDnon, AmovPercMstpSnonWnonDnon), read from
# the game's files: x the provider's left, y up, z behind him.
GAME_PRONE = {"lefthand": (0.207, 0.036, -0.885), "righthand": (-0.131, 0.040, -0.948), "head": (0.014, 0.244, -0.653),
              "pelvis": (0.000, 0.119, 0.000), "leftleg": (0.258, 0.059, 0.443), "rightleg": (-0.237, 0.073, 0.441),
              "leftfoot": (0.263, 0.173, 0.863), "rightfoot": (-0.192, 0.124, 0.871)}
GAME_STAND = {"lefthand": (0.289, 0.929, -0.046), "righthand": (-0.293, 0.927, 0.070), "head": (0.005, 1.670, -0.004),
              "pelvis": (0.000, 1.006, 0.000), "leftleg": (0.153, 0.543, -0.072), "rightleg": (-0.126, 0.539, 0.013),
              "leftfoot": (0.173, 0.117, 0.018), "rightfoot": (-0.102, 0.117, 0.118)}


@lru_cache(None)
def rtm(path, frames=None):
    """{bone: (turns, places)} of an animation, or of its first `frames` frames."""
    head = path.open("rb").read(28)
    assert head[:8] == b"RTM_0101", path.name
    count, bones = np.frombuffer(head, "<i4", 2, 20)
    names = [n.decode().lower() for n in np.memmap(path, "S32", "r", 28, (bones,))]
    frame = np.dtype([("time", "<f4"), ("bone", [("name", "S32"), ("m", "<f4", (4, 3))], (bones,))])
    assert path.stat().st_size == 28 + 32 * bones + count * frame.itemsize, path.name
    m = np.array(np.memmap(path, frame, "r", 28 + 32 * int(bones), (count,))[:frames]["bone"]["m"], float)
    return {n: (m[:, k, :3].swapaxes(1, 2), m[:, k, 3]) for k, n in enumerate(names)}


@lru_cache(None)
def joints(path, frames=None):
    """{bone: its joint's place in each frame}, metres."""
    return {b: R @ standing.PIV[b] + T for b, (R, T) in rtm(path, frames).items() if b in standing.PIV}


def file(name, part):
    return BVM / ("acme_bvm_%s_%s.rtm" % (name, part))


def cpr(tag, left):
    """The first frame of the compressions a side reach starts from."""
    return joints(CPR / (SIDE_CPR[tag] % left + ".rtm"), 1)


def off(name, pose):
    """How far each joint of a reach's first frame is from a pose."""
    way = joints(file(name, "in"))
    return {b: float(np.linalg.norm(way[b][0] - np.reshape(pose[b], (-1, 3))[0])) for b in HANDS + BODY}


def assert_starts_at(name, pose):
    d = off(name, pose)
    far = {b: "%.1f mm" % (1000 * v) for b, v in d.items() if v > (HAND_OFF if b in HANDS else BODY_OFF)}
    assert not far, (name, far)


def steps(name):
    """The longest way of each joint from one frame to the next."""
    return {b: float(np.linalg.norm(np.diff(at, axis=0), axis=1).max()) for b, at in joints(file(name, "in")).items()}


def test_every_reach_in_the_folder_is_measured_here():
    for part in ("in", "loop", "out"):
        assert {p.stem for p in BVM.glob("acme_bvm_*_%s.rtm" % part)} == {"acme_bvm_%s_%s" % (s, part) for s in SETS}


@pytest.mark.parametrize("tag, aw, left", SIDE)
def test_a_side_reach_starts_in_the_compressions(tag, aw, left):
    assert_starts_at("side%s%s%s" % (tag, aw, left), cpr(tag, left))


@pytest.mark.parametrize("name", HEAD)
def test_a_head_reach_starts_in_the_kneel(name):
    # (the compressions' own entry starts in the game's kneel)
    assert_starts_at(name, joints(CPR / "acme_cpr_in.rtm", 1))


@pytest.mark.parametrize("name", PRONE)
def test_a_prone_reach_starts_in_the_prone_idle(name):
    assert_starts_at(name, GAME_PRONE)


@pytest.mark.parametrize("name", HEAD_ST)
def test_a_standing_head_reach_starts_in_a_stand(name):
    # A made stand, arms hanging, the hips where the hold has them. It is not the game's own idle: up to 25 cm from it at
    # a hand, which ACME_fnc_bvmPose blends over in 0.2 s. This keeps it from getting further.
    d = off(name, GAME_STAND)
    assert max(d.values()) < 0.26, (name, d)


@pytest.mark.parametrize("name", SETS)
def test_a_reach_ends_on_the_first_frame_of_its_hold(name):
    way, hold = rtm(file(name, "in")), rtm(file(name, "loop"), 1)
    assert set(way) == set(hold)
    for bone in way:
        for a, b in zip(way[bone], hold[bone]):
            assert np.abs(a[-1] - b[0]).max() <= SAME, (name, bone)


@pytest.mark.parametrize("name", SETS)
def test_the_way_back_is_the_reach_reversed(name):
    way, back = rtm(file(name, "in")), rtm(file(name, "out"))
    for bone in way:
        for a, b in zip(way[bone], back[bone]):
            assert len(a) == len(b) and np.abs(a - b[::-1]).max() <= SAME, (name, bone)


@pytest.mark.parametrize("tag, aw, left", [s for s in SIDE if s[0] != "_st"])
def test_the_near_knee_stays_where_the_compressions_have_it(tag, aw, left):
    knee = ("left" if left else "right") + "leg"
    hold = joints(file("side%s%s%s" % (tag, aw, left), "loop"), 1)
    assert np.linalg.norm(hold[knee][0] - cpr(tag, left)[knee][0]) < 0.005


@pytest.mark.parametrize("tag, aw, left", [s for s in SIDE if s[0] in ("_t", "_st")])
def test_no_joint_of_a_raised_reach_is_faster_than_in_the_ground_reach(tag, aw, left):
    moves = (ROOT / "addons/acm_extended/BvmMoves.hpp").read_text(encoding="utf-8")
    name, ground = "side%s%s%s" % (tag, aw, left), "side%s%s" % (aw, left)

    def speeds(which):
        speed = re.search(r'acme_bvm_%s_in\.rtm"; speed = ([0-9.]+);' % which, moves)
        n = len(joints(file(which, "in"))["head"]) - 1
        return {b: v * n * float(speed.group(1)) for b, v in steps(which).items()}

    mine, limit = speeds(name), speeds(ground)
    # (a joint that stays where it is trembles by a few mm: under 5 cm a second is no move)
    fast = {b: (round(v, 3), round(limit[b], 3)) for b, v in mine.items() if v > max(limit[b], 0.05)}
    assert not fast, (name, fast)


@pytest.mark.parametrize("aw, left", [(aw, left) for aw in ("", "_aw") for left in ("", "_l")])
def test_the_hands_of_a_standing_reach_take_the_talon_reach_s_way(aw, left):
    # so nothing of them goes into the casualty, the mask or the bag that does not there
    stand, talon = (joints(file("side%s%s%s" % (tag, aw, left), "in")) for tag in ("_st", "_t"))
    for bone in [b for b in stand if b.startswith(HANDS)]:
        assert len(stand[bone]) == len(talon[bone])
        assert np.linalg.norm(stand[bone] - talon[bone] - [0, standing.RISE, 0], axis=1).max() < 0.002, bone


def hinge(path, side, frames=None):
    """The axis an elbow bends about, in the upper arm's own frame, for each frame."""
    at = joints(path, frames)
    shoulder, elbow, wrist = (at[side + b] for b in ("arm", "forearm", "hand"))
    n = np.cross(elbow - shoulder, wrist - elbow)
    n = n / np.linalg.norm(n, axis=1)[:, None]
    return np.einsum("fji,fj->fi", rtm(path, frames)[side + "arm"][0], n)


@pytest.mark.parametrize("tag, aw, left", SIDE)
def test_the_elbows_bend_the_way_elbows_bend(tag, aw, left):
    # against the game's own kneel: 0 the same way, 90 sideways, 180 backward. The mask arm of the standing hold was at
    # 74 to 84.
    for side in ("left", "right"):
        natural = hinge(CPR / "acme_cpr_in.rtm", side, 1)[0]
        for part in ("in", "loop"):
            bent = np.degrees(np.arccos(np.clip(hinge(file("side%s%s%s" % (tag, aw, left), part), side) @ natural, -1, 1)))
            assert bent.max() < 55, (tag, aw, left, side, part, int(bent.argmax()), float(bent.max()))
