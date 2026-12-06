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


@pytest.mark.parametrize("standing", [False, True])
def test_hook_is_grasped_before_the_clip_and_the_boots_stay_planted(standing):
    import struct
    from build_sked_hook_reach import SIZE, START, STEP, GROUND, PHASES

    filename = "sked_hoist_reach_stand.rtm" if standing else "sked_hoist_reach.rtm"
    with (OUTPUT/filename).open("rb") as bank:
        bank.seek(20)
        count, bones = struct.unpack("<II",bank.read(8))
        names = [bank.read(32).rstrip(b"\0").decode() for _ in range(bones)]
        assert count == np.prod(SIZE)*len(GROUND)*PHASES
        assert {"pelvis","rightfoot","leftfoot"}.issubset(names)
        start = bank.tell()

        def transform(slot, phase, bone):
            key = slot*PHASES+phase
            bank.seek(start+key*(4+bones*80)+4+names.index(bone)*80+32)
            flat = np.array(struct.unpack("<12f",bank.read(48))).reshape(4,3)[:,[0,2,1]]
            return flat[[0,2,1]].T, flat[3]

        def palm(slot, phase, bone):
            rotation, offset = transform(slot, phase, bone)
            xyz = rotation @ (PALM*([-1,1,1] if bone=="righthand" else [1,1,1])) + offset
            return FLIP @ xyz + MARKER_OFFSET

        cell = (2,3,3)
        seat = np.array(START)+np.array(STEP)*cell
        slot = np.ravel_multi_index(cell,SIZE)*len(GROUND)+3
        for bone in ("rightfoot", "leftfoot"):
            transforms = [transform(slot, k, bone) for k in range(PHASES)]
            ankles = [r @ PIV[bone] + t for r,t in transforms]
            np.testing.assert_allclose(ankles, np.broadcast_to(ankles[0], (PHASES,3)), atol=.001)
        hip_before = transform(slot,0,"pelvis")[0]
        hip_reach = transform(slot,3,"pelvis")[0]
        assert np.linalg.norm(hip_reach-hip_before) > .2
        # The gaze shifts while the pickup glove is still resting by the knee.
        head0 = transform(slot,0,"head")[0]
        head1 = transform(slot,1,"head")[0]
        assert np.linalg.norm(head1-head0) > .15
        assert np.linalg.norm(palm(slot,0,"lefthand")-palm(slot,1,"lefthand")) < .003
        assert np.linalg.norm(palm(slot,0,"righthand")-palm(slot,1,"righthand"))>.15
        for k in range(1,8):
            assert np.linalg.norm(palm(slot,k,"righthand")-(seat+[.032,-.012,.166]))<.035
        assert np.linalg.norm(palm(slot,3,"lefthand")-[0,GROUND[3],.015])<.045
        assert np.linalg.norm(palm(slot,7,"lefthand")-seat)<.025
        assert np.linalg.norm(palm(slot,8,"lefthand")-seat)>.05
        assert np.linalg.norm(palm(slot,8,"righthand")-palm(slot,7,"righthand"))<.035
        assert np.linalg.norm(palm(slot,9,"righthand")-palm(slot,7,"righthand"))>.15
