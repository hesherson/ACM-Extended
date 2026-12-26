"""Verify carrier hardware in the shipped resolution mesh (metres, Y up)."""
import numpy as np
import pytest

import build_wheeled_carrier as w
from build_sked_folds import lod
from build_talon_knuckles import ADDON


@pytest.fixture(scope="module")
def points():
    data = (ADDON / "carrier/wheel_carrier.p3d").read_bytes()
    return np.asarray(lod(data, 12)[0])[:, :3]


@pytest.mark.parametrize("side", [-1, 1])
def test_stays_and_grips(points, side):
    x, y, z = points.T
    # Two adjacent barrels and a thrust washer, rather than a single
    # rectangular tube running through the hinge.
    r = np.hypot(y - w.PIVOT_Y, z - w.PIVOT_Z)
    for edge in (.003, .043):  # bevel reduces the 19 mm barrel radius by 1 mm
        assert np.count_nonzero((abs(side*x - edge) < .0001) & (abs(r - .018) < .0001)) >= 8
    assert np.any((abs(x) < .002) & (abs(r - .0175) < .0001))
    # Cylindrical grips flare out from the receivers to clear the litter.
    tip = (side*.406, w.GRIP_Y, w.HANDLE_Z)
    assert np.count_nonzero(np.linalg.norm(points - tip, axis=1) < .017) >= 10


@pytest.mark.parametrize("side", [-1, 1])
def test_brake_pins_span_both_post_faces(points, side):
    x, y, z = points.T
    for u, height in (w.BRK_P, w.BRK_F):
        assert abs(u) + .0035 < w.POST_DEPTH
        r = np.hypot(y - height, z - w.AXLE_Z - u)
        shank = (side*x - w.RAIL)[abs(r - .0035) < .00002]
        assert shank.min() <= -w.POST and shank.max() >= w.POST


@pytest.mark.parametrize("side", [-1, 1])
def test_coil_eye_surrounds_stud(points, side):
    x, y, z = points.T
    r = np.hypot(side*x - w.SPRING_ANCHOR, z - w.REAR_Z)
    under_nut = abs(y - (w.CROSS_Y + w.SPRING_R)) < .0027
    eye = points[under_nut & (r > .004) & (r < .010)]
    angle = np.arctan2(eye[:, 2] - w.REAR_Z, eye[:, 0]*side - w.SPRING_ANCHOR)
    assert np.unique(np.floor(angle * 4 / np.pi)).size >= 7
