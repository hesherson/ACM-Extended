import struct

import numpy as np
import pytest

from build_litter_poses import OUTPUT, joint, read_rtm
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


@pytest.mark.parametrize("stance", ["standing","crouched"])
def test_ground_pickup_reaches_then_rises_on_planted_feet(stance):
    names, frames = read_rtm(OUTPUT / ("sked_pickup_"+stance+".rtm"))
    def position(bone):
        return np.array([joint(dict(zip((n.lower() for n in names),frame)),bone) for frame in frames])
    hand = position("lefthand")
    assert hand[14,2] < .105
    assert hand[0,2] - hand[14,2] > .55
    assert hand[-1,2] - hand[14,2] > .55
    for bone in ("leftfoot","rightfoot"):
        assert np.max(np.ptp(position(bone),axis=0)) < .003

