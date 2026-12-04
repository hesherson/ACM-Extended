from collections import Counter
from pathlib import Path

import pytest

from build_talon_strap_arcs import read_lod0


ASSETS = Path(__file__).resolve().parents[1] / "addons/acme_sked_ace/anim"


@pytest.mark.parametrize("name,width,thickness,length", [
    ("drag_web_short", .032, .004, .09692),
    ("drag_web_long", .032, .004, .13192),
    ("drag_tow_handle", .0324, .0301, .1320),
])
def test_tow_parts_are_closed_solids(name, width, thickness, length):
    points, _, faces, _ = read_lod0(ASSETS / f"{name}.p3d")
    faces = [face for face in faces if not face[2].endswith(b"0,0,0,0,ca)")]
    solid = [points[c[0]] for corners, *_ in faces for c in corners]
    dimensions = [max(axis) - min(axis) for axis in list(zip(*solid))[:3]]
    assert dimensions == pytest.approx((width, thickness, length), abs=.0001)
    edges = Counter()
    for corners, *_ in faces:
        ids = [corner[0] for corner in corners]
        edges.update(tuple(sorted(edge)) for edge in zip(ids, ids[1:] + ids[:1]))
    assert set(edges.values()) == {2}


def test_open_hand_starts_at_the_grip_and_unfolds():
    import numpy as np
    from build_litter_poses import read_rtm

    names, grip = read_rtm(ASSETS / "acme_drag_grip.rtm")
    release_names, opening = read_rtm(ASSETS / "acme_drag_hand_open.rtm")
    assert release_names == names
    np.testing.assert_allclose(opening[0], grip[0])
    assert len(opening) > 2
    for finger in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
        joint = [name.lower() for name in names].index(f"lefthand{finger.lower()}2")
        assert not np.allclose(opening[-1, joint], opening[0, joint])


def test_held_thumb_bends_and_crosses_toward_middle_finger():
    import numpy as np
    import build_litter_poses as rig

    for name in ("acme_drag_grip", "acme_drag_rifle_grip"):
        bones, frames = rig.read_rtm(ASSETS / (name+".rtm"))
        pose = dict(zip(map(str.lower,bones),frames[0]))
        def joint(name):
            return rig.joint(pose,"lefthand"+name)
        first = rig.unit(joint("thumb2")-joint("thumb1"))
        second = rig.unit(joint("thumb3")-joint("thumb2"))
        distal = pose["lefthandthumb3"][:3,:3] @ rig.unit(rig.PIV["lefthandthumb3"]-rig.PIV["lefthandthumb2"])
        assert first @ second < .8
        assert distal @ rig.unit(joint("middle2")-joint("index2")) > .4
        # The thumb pad lies over the folded middle finger and all four pads
        # return toward the heel of the hand, around the handle.
        assert np.linalg.norm(joint("thumb3") + distal*.020 - joint("middle3")) < .016
        forward = rig.unit(joint("middle1")-joint(""))
        for finger in ("index","middle","ring","pinky"):
            bone = "lefthand"+finger
            direction = pose[bone+"3"][:3,:3] @ rig.unit(rig.PIV[bone+"3"]-rig.PIV[bone+"2"])
            pad = joint(finger+"3") + direction*.018
            assert (pad-joint(finger+"1")) @ forward < -.020


@pytest.mark.parametrize("name", ["acme_drag_grip", "acme_drag_rifle_grip", "acme_drag_hand_open"])
def test_loaded_arm_and_release_keep_a_neutral_wrist(name):
    import numpy as np
    import build_litter_poses as rig

    names, frames = rig.read_rtm(ASSETS / (name + ".rtm"))
    for frame in frames:
        pose = dict(zip(map(str.lower, names), frame))
        shoulder, elbow, wrist, knuckle = (rig.joint(pose, b) for b in (
            "leftarm", "leftforearm", "lefthand", "lefthandmiddle1"))
        forearm = rig.unit(wrist - elbow)
        assert forearm @ rig.unit(knuckle - wrist) > np.cos(np.radians(15))
        bend = np.degrees(np.arccos(rig.unit(elbow - shoulder) @ forearm))
        assert 12 < bend < 50
        # A roll about the wrist axis can leave all joint positions plausible.
        for child, parent in (("leftforearmroll", "leftforearm"), ("lefthand", "leftforearmroll")):
            relative = pose[parent][:3, :3].T @ pose[child][:3, :3]
            assert (np.trace(relative) - 1) / 2 > np.cos(np.radians(15))


def test_span_has_one_shared_ring_at_every_bend():
    points, _, faces, _ = read_lod0(ASSETS / "webbing/drag_span.p3d")
    edges = Counter()
    for corners, *_ in faces:
        ids = [corner[0] for corner in corners]
        edges.update(tuple(sorted(edge)) for edge in zip(ids,ids[1:]+ids[:1]))
    # The only boundary faces are the caps at the two actual ends.
    for (a,b), count in edges.items():
        if 0 < points[a][2] < 1 or 0 < points[b][2] < 1:
            assert count == 2
    assert len(set(round(p[2],5) for p in points)) == 17


@pytest.mark.parametrize("name", ["drag_web_long", "drag_web_short"])
def test_woven_faces_have_texture_coordinates(name):
    _, _, faces, _ = read_lod0(ASSETS / f"{name}.p3d")
    woven = [corners for corners, _, texture, _ in faces if texture.endswith(b"drag_nylon_co.paa")]
    assert woven and (ASSETS / "drag_nylon_co.paa").is_file()
    for corners in woven:
        assert len({c[2] for c in corners}) > 1
        assert len({c[3] for c in corners}) > 1

def test_tail_is_woven_continuously_through_the_cupped_corner():
    points, _, faces, _ = read_lod0(ASSETS / "webbing/drag_tail.p3d")
    woven = [corners for corners, _, tex, _ in faces if tex.endswith(b"drag_nylon_co.paa")]
    assert len(woven) == 16*20
    # Each corner panel shares its cross-section with the next panel.
    for i in range(1, 16):
        def vertices(row):
            return {c[0] for face in woven[20*row:20*(row+1)] for c in face}
        assert len(vertices(i-1) & vertices(i)) == 20
    end = [points[c[0]] for face in woven[-20:] for c in face if points[c[0]][2] > .98]
    middle = max(z for x, _, z, _ in end if abs(x) < .00001)
    for sign in (-1, 1):
        edge = max(z for x, _, z, _ in end if abs(x-sign*.0145) < .00001)
        assert .0025 < edge-middle < .0035
