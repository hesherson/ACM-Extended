"""Check the exported Low Profile sling geometry in the shell coordinate frame."""
import numpy as np
import pytest

from build_sked_folds import ROOT, components, lod, point_ids


@pytest.mark.parametrize("patient", ["bare", "covered"])
def test_two_continuous_one_inch_slings_through_four_eyes(patient):
    points, _, faces, _, _ = lod((ROOT/f"sked_slings_{patient}.p3d").read_bytes(), 12)
    xyz = np.array(points)[:,:3]
    slings = [part for part in components(faces) if part[0][2].endswith(b"drag_nylon_co.paa")]
    assert len(slings) == 2
    shell, _, records, _, _ = lod((ROOT/"sked_wrapped.p3d").read_bytes(), 12)
    shell = np.array(shell)[:,:3]
    fittings = [shell[point_ids(part)] for part in components(records) if len(part)==144]
    eyes = [(points.min(0)+points.max(0))*.5 for points in fittings]
    for part in slings:
        rings = xyz[point_ids(part)].reshape(-1,4,3)
        centres = rings.mean(1)
        np.testing.assert_allclose(np.linalg.norm(rings[:,1]-rings[:,0],axis=1), .0254, atol=2e-6)
        assert centres[0,1] > .74 and centres[-1,1] > .74
        middle = centres[np.argmin(centres[:,1])]
        for side in (-1,1):
            eye, = [p for p in eyes if abs(p[2]-middle[2])<.001 and side*p[0]>.1]
            nearest = np.argmin(np.linalg.norm(centres-eye,axis=1))
            assert np.linalg.norm(centres[nearest]-eye)<.001
            outside = centres[nearest-3:nearest+4,0]*side-eye[0]*side
            assert min(outside)<-.005 and max(outside)>.005
        assert len(part) == 4*(len(rings)-1)
