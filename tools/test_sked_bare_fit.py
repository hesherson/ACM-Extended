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
    strips = [part for part in parts if b"web" in part[0][2]]
    knots = [p for p in strips if component_points(points,p)[:,2].max()<-.98]
    assert len(knots)==(2 if group=="feet" else 0)
    for knot in knots:
        assert (np.ptp(component_points(points,knot),axis=0)>[.025,.04,.02]).all()
    web = [part for part in strips if part not in knots]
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


@pytest.mark.parametrize("covered", [False, True])
def test_head_web_clears_the_temple_without_a_kink(covered):
    from build_sked_bare_fit import patient_surface, secured_surface
    surface = patient_surface() if covered else secured_surface()
    if covered:
        verts, tris = straps.read_obj(straps.BAGS["closed"])
        bag = straps.Grid.of_mesh(verts, tris, -.35, .35, -1.10, 1.0)
        surface.top = np.fmax(surface.top, bag.top)
    name = "covered" if covered else "bare"
    points, _, faces, _ = straps.talon.read_lod0(straps.ROOT / f"sked_waist_{name}.p3d")
    runs = [component_points(np.array(points)[:,:3], part).reshape(-1,4,3)
            for part in straps.components(faces) if len(part)>400]
    assert len(runs) == 2
    for run in runs:
        centre = run.mean(1)
        tangent = np.diff(centre, axis=0)
        tangent /= np.linalg.norm(tangent,axis=1)[:,None]
        head = centre[1:-1,2] > .54
        assert (tangent[:-1]*tangent[1:]).sum(1)[head].min() > np.cos(np.deg2rad(4))
        clearance = [p[1]-h for ring in run for p in ring if p[2]>.54
                     and (h:=surface.at(p[0],p[2])) is not None]
        assert min(clearance) > .003


def test_tan_chest_webbing_clears_both_rendered_arms():
    from build_sked_bare_fit import ArmSurface
    arm = ArmSurface()
    xyz, _, faces, _ = straps.talon.read_lod0(straps.ROOT / "sked_strap_chest_bare.p3d")
    sides = set()
    for part in straps.components(faces):
        if b"web" not in part[0][2]:
            continue
        rings = component_points(np.asarray(xyz)[:, :3], part).reshape(-1, 4, 3)
        root = rings[0].mean(0)
        if abs(root[2] - .245) > .002 or abs(root[0]) < .26:
            continue
        sides.add(np.sign(root[0]))
        gaps = []
        for ring in np.concatenate((rings, .5 * (rings[:-1] + rings[1:]))):
            x, y, z = ring.mean(0)
            if .20 < abs(x) and .205 < z < .33 and .085 < y < .215:
                for a, b in ((ring[0], ring[1]), (ring[3], ring[2])):
                    for x, y, z in np.linspace(a, b, 9):
                        outer = arm.outside(x, y, z)
                        if outer > .21:
                            gaps.append(abs(x) - outer)
        assert min(gaps) > .001, (root, min(gaps))
    assert sides == {-1, 1}


@pytest.mark.parametrize(("band", "station", "min_x", "max_x", "limit"), [
    ("belly", .140, 0., .10, .006),
    ("knee", -.407, .05, .14, .009),
    ("feet", -.782, .06, .14, .009),
    ("feet", -.660, .06, .14, .009),
])
def test_secured_bands_bear_on_the_rendered_patient(band, station, min_x, max_x, limit):
    from build_sked_bare_fit import secured_surface
    skin = secured_surface()
    points, _, faces, _ = straps.talon.read_lod0(straps.ROOT / f"sked_strap_{band}_bare.p3d")
    gaps = []
    for part in straps.components(faces):
        if b"web" not in part[0][2]:
            continue
        rings = component_points(np.asarray(points)[:, :3], part).reshape(-1, 4, 3)
        for x, y, z in rings.mean(1):
            if min_x <= abs(x) <= max_x and abs(z-station) < .005 and y > .10:
                height = skin.at(x,z)
                if height is not None:
                    gaps.append(y-height)
    assert gaps and 0 < min(gaps) < limit
