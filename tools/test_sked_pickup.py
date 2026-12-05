import re
import struct

import numpy as np
import pytest

from build_litter_poses import OUTPUT, PIV, read_rtm, tree
from build_sked_pickup import FLIP, MARKER_OFFSET, PALM, SAMPLE_TIMES, pelvis_basis
from build_sked_folds import ROOT, lod
from build_sked_head_stitching import THREAD


@pytest.mark.parametrize("model", ["sked_open", "sked_wrapped", "sked_hoist_shell"])
def test_four_reinforced_overlaps_in_each_visible_head_mesh(model):
    model = (ROOT / (model+".p3d")).read_bytes()
    cursor = 12
    levels = []
    for _ in range(struct.unpack_from("<I",model,8)[0]):
        points, _, faces, _, cursor = lod(model, cursor)
        patches = [vs for vs,_,tex,_ in faces if tex == THREAD]
        if not patches:
            continue
        levels.append(struct.unpack_from("<f",model,cursor-4)[0])
        # The four overlaps each cover the whole decal once, from edge to edge.
        area = 0
        for vs in patches:
            uv = np.array([v[2:] for v in vs])
            area += np.prod(np.ptp(uv,axis=0))
            xyz = np.array([points[v[0]][:3] for v in vs])
            assert np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[3]-xyz[0])) > 1e-7
        assert area == pytest.approx(4)
    assert levels == [0,.75,1]


@pytest.fixture(scope="module", params=[("Kneel","crouched"),("Prone","prone")])
def bank(request):
    tag, suffix = request.param
    names, frames = read_rtm(OUTPUT / f"sked_pickup_{suffix}.rtm")
    cfg = (OUTPUT.parent / f"TowPickup{tag}.hpp").read_text()
    points = np.array([[float(v) for v in row.split(",")]
                       for row in re.findall(r"\{([-\d.,]+)\}",cfg)])
    assert len(frames) == len(points)*len(SAMPLE_TIMES)
    return tag, list(map(str.lower,names)), frames.reshape(len(points),len(SAMPLE_TIMES),len(names),4,4), points


def test_reach_uses_native_feet_and_a_real_contact_in_every_slot(bank):
    tag,names,slots,points = bank
    assert all("leg" not in n and "foot" not in n and "toe" not in n for n in names)
    hand = slots[:,SAMPLE_TIMES.index(.45),names.index("lefthand")]
    palm = hand[:,:3,:3] @ PALM + hand[:,:3,3]
    basis,origin = pelvis_basis(tag)
    expected = (palm @ FLIP.T-origin) @ basis + MARKER_OFFSET
    np.testing.assert_allclose(points,expected,atol=.00001)
    assert np.ptp(expected,axis=0).min() > .18


def test_fingers_close_on_the_stationary_sleeve_before_lifting(bank):
    _,names,slots,_ = bank
    contact = [SAMPLE_TIMES.index(t) for t in (.45,.52)]
    hand = slots[:,contact,names.index("lefthand")]
    palm = hand[:,:,:3,:3] @ PALM + hand[:,:,:3,3]
    np.testing.assert_allclose(palm[:,0],palm[:,1],atol=.001)
    index = slots[:,contact,names.index("lefthandindex3")]
    fingertip = index[:,:,:3,:3] @ PIV["lefthandindex3"] + index[:,:,:3,3]
    assert np.all(np.linalg.norm(fingertip[:,1]-fingertip[:,0],axis=1) > .01)


@pytest.mark.parametrize("hold", ["acme_drag_grip","acme_drag_rifle_grip"])
def test_all_reaches_hand_off_the_entire_arm_in_the_towing_grip(bank,hold):
    _,names,slots,_ = bank
    grip_names,frames = read_rtm(OUTPUT/f"{hold}.rtm")
    grip = dict(zip(map(str.lower,grip_names),frames[0]))
    for bone in tree("leftshoulder"):
        chest = slots[:,SAMPLE_TIMES.index(.92):,names.index("spine3")]
        held = slots[:,SAMPLE_TIMES.index(.92):,names.index(bone)]
        expected = chest @ np.linalg.inv(grip["spine3"]) @ grip[bone]
        np.testing.assert_allclose(held,expected,atol=.00001)


def test_hook_reach_interpolates_from_ground_to_gate_without_moving_the_boots():
    from build_sked_hook_reach import SIZE, START, STEP

    names, frames = read_rtm(OUTPUT/"sked_hoist_reach.rtm")
    assert all("foot" not in name and "leg" not in name and "toe" not in name for name in names)
    assert len(frames) == int(np.prod(SIZE))
    hands = frames[:,names.index("lefthand")]
    palms = (hands[:,:3,:3] @ PALM + hands[:,:3,3]) @ FLIP.T + pelvis_basis("Kneel")[0] @ MARKER_OFFSET
    grid = palms.reshape((*SIZE,3))
    # Two reachable columns, beside the knee and farther forward. Height is
    # the continuous RTM phase between keys in the same vertical column.
    for ix, iy in [(3,4),(5,6)]:
        for height in [.023,.12,.29,.48,.61]:
            z = (height-START[2])/STEP[2]
            lo = int(z)
            palm = grid[ix,iy,lo]*(1-(z-lo)) + grid[ix,iy,lo+1]*(z-lo)
            target = START + STEP*np.array([ix,iy,z])
            assert np.linalg.norm(palm-target) < .018
