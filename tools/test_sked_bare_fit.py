"""Geometry checks on the exported bare SKED, including the far-side fixings."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_sked_strap_hpmk as straps


def component_points(points, faces):
    return points[sorted({v[0] for face in faces for v in face[0]})]


@pytest.mark.parametrize(("group", "bars"), [("pelvis", 4), ("belly", 2), ("chest", 6), ("knee", 2), ("feet", 8)])
def test_bare_web_is_continuous_around_each_axle(group, bars):
    points, normals, faces, _ = straps.talon.read_lod0(straps.ROOT / f"sked_strap_{group}_bare.p3d")
    points = np.array(points)[:, :3]
    assert np.isfinite(points).all()
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1., atol=2e-6)
    parts = straps.components(faces)
    web = [part for part in parts if b"web" in part[0][2]]
    axles = [component_points(points, part) for part in parts if len(part) == 20]
    assert len(web) == len(axles) == bars
    threaded = set()
    for part in web:
        rings = component_points(points, part).reshape(-1, 4, 3)
        mid = rings.mean(1)
        assert len(part) == 4*(len(rings)-1) + 2
        sections = np.array([[v[3] for v in part[4*j][0]] for j in range(len(rings)-1)])
        pitch = abs(sections[:, 2]-sections[:, 1]) / np.linalg.norm(np.diff(mid, axis=0), axis=1)
        np.testing.assert_allclose(pitch, 1/.30, rtol=.002)
        # Check both triangles of each panel, including the narrow stitched edges.
        for k in range(4):
            corners = np.array([[v[0] for v in f[0]] for f in part[k:-2:4]])
            a, b, c, d = points[corners].transpose(1, 0, 2)
            assert (np.sum(np.cross(b-a, c-a)*np.cross(c-a, d-a), axis=1) > 0.).all()
        thickness = np.linalg.norm(rings[:, 2]-rings[:, 1], axis=1)
        for i, axle in enumerate(axles):
            origin = axle.mean(0)
            metal = axle-origin
            axis = np.linalg.svd(metal, full_matrices=False)[2][0]
            radius = np.linalg.norm(metal-np.outer(metal@axis, axis), axis=1).max()
            v = mid-origin
            radial = v-np.outer(v@axis, axis)
            gap = np.linalg.norm(radial, axis=1)-radius-thickness/2
            contact = np.flatnonzero((abs(v@axis) < .00025) & (abs(gap) < .0003))
            if len(contact) < 6:
                continue
            # One uninterrupted half turn sits directly against this axle.
            assert (np.diff(contact) == 1).all()
            directions = radial[contact] / np.linalg.norm(radial[contact], axis=1)[:, None]
            assert directions[0] @ directions[-1] < -.99
            assert i not in threaded
            threaded.add(i)
            break
        else:
            pytest.fail(f"{group} has a run without web threaded around its axle")
    assert len(threaded) == bars


def test_lower_runs_pass_through_both_shell_eyelets():
    points, _, faces, selections = straps.talon.read_lod0(straps.SOURCE)
    moving = set.union(*selections.values())
    static = [f for f in faces if all(v[0] not in moving for v in f[0])]
    eyes = [component_points(np.asarray(points)[:, :3], part).mean(0)
            for part in straps.components(static) if len(part) == 144]
    for name, stations in (("knee", [-.407]), ("feet", [-.600, -.715, -.782, -.993])):
        points, _, faces, _ = straps.talon.read_lod0(straps.ROOT / f"sked_strap_{name}_bare.p3d")
        runs = [component_points(np.asarray(points)[:, :3], part).reshape(-1, 4, 3).mean(1)
                for part in straps.components(faces) if b"web" in part[0][2]]
        for z in stations:
            for side in (-1, 1):
                eye, = [p for p in eyes if abs(p[2]-z) < .001 and side*p[0] > .05]
                assert min(np.linalg.norm(run-eye, axis=1).min() for run in runs) < .0006

