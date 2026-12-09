"""Verify the actual collar-drag keyframes, HPMK exclusions and release states."""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_litter_poses as L

ADDON = ROOT / "addons/acme_sked_ace"
STATES = ("rest", "limp", "trail_left", "trail_right")


def pose(name):
    names, frames = L.read_rtm(ADDON / "anim" / f"acme_drag_{name}.rtm")
    assert len(frames) == 2
    np.testing.assert_array_equal(frames[0], frames[1])
    return dict(zip(map(str.lower, names), frames[0]))


@pytest.mark.parametrize("name", STATES)
def test_held_pose_never_cycles_or_puts_a_relaxed_limb_through_the_ground(name):
    bones = pose(name)
    origin, _, left, _ = L.body_frame(bones)
    for side, sign in (("left", 1), ("right", -1)):
        for joint in ("forearm", "hand"):
            assert sign * ((L.joint(bones, side + joint) - origin) @ left) > .2
        for joint in ("foot", "hand", "handindex3"):
            assert L.joint(bones, side + joint)[2] > .01


def test_ground_drag_preserves_the_lying_head_and_spine_while_limbs_trail():
    rest, pull, left, right = map(pose, STATES)
    names, frames = L.read_rtm(L.SOURCE)
    source = dict(zip(map(str.lower, names), frames[0]))
    for held in (rest, pull, left, right):
        for bone in ("head", "neck", "spine3", "spine1", "pelvis"):
            np.testing.assert_allclose(held[bone], source[bone], atol=1e-6)
    for held in (rest, pull, left, right):
        for side in ("left", "right"):
            upper = L.joint(held, side + "arm") - L.joint(held, side + "forearm")
            lower = L.joint(held, side + "hand") - L.joint(held, side + "forearm")
            assert 120 < np.degrees(np.arccos(upper @ lower / (np.linalg.norm(upper) * np.linalg.norm(lower)))) < 155
    for bone in ("lefthand", "righthand", "leftfoot", "rightfoot"):
        centre = L.joint(pull, bone)
        a, b = (L.joint(p, bone) - centre for p in (left, right))
        assert a @ b < 0
        assert .016 < np.linalg.norm(a) < .1
        assert abs(a[2]) < .012 and abs(b[2]) < .012


def test_grip_is_a_held_left_arm_gesture():
    pose("grip")
    cfg = (ADDON / "config.cpp").read_text()
    mask = re.search(r"ACME_CollarHand\[\] = \{([^}]+)", cfg)[1]
    assert all(b.startswith("Left") for b in re.findall(r'"([^"]+)"', mask))
    assert 'mask = "ACME_CollarHand"' in cfg


def test_wrapped_patient_and_clone_are_checked_before_pose_and_after_release():
    drag = (ADDON / "functions/fn_dragLocal.sqf").read_text()
    assert "!(_body call _wrapped)" in drag and "!(_target call _wrapped)" in drag
    assert 'if (_target call _wrapped' in drag
    receiver = (ADDON / "XEH_postInit.sqf").read_text().split("_body switchMove")[0]
    for unit in ("_body", "_target"):
        assert unit + ' getVariable ["ACME_hpmk_state"' in receiver
    for path in ("fn_dragStop.sqf", "fn_dragFree.sqf", "fn_releaseLocal.sqf"):
        src = (ADDON / "functions" / path).read_text()
        assert '["wrapped", "exposed"]' in src and '"ACME_Litter_Side"' in src
    for path in ("fn_dragStop.sqf", "fn_dragFree.sqf"):
        src = (ADDON / "functions" / path).read_text().lower()
        assert all("acme_drag_" + name in src for name in STATES)
