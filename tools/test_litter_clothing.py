"""Check the shipped restraint geometry against in-game clothing scans."""
import numpy as np
import pytest

from build_litter_clothing import ASSETS, LOWER, UPPER
from build_talon_strap_arcs import ROOT, read_lod0


@pytest.mark.parametrize("litter,band,fit", [
    (litter, band, fit)
    for litter, bands in (("talon", ("legs", "chest")),
                          ("sked", ("pelvis", "knee", "feet", "belly", "chest")))
    for band in bands
    for fit in ((*UPPER, "padded") if litter == "sked" and band in ("chest", "belly") else UPPER if band in ("chest", "belly") else LOWER)
])
def test_clearance(litter, band, fit):
    sample = {"uniform": "fatigue", "padded": "heavy"}.get(fit, fit)
    if fit == "padded" and band in ("chest", "belly"):
        sample = "padded"
    with np.load(ASSETS / f"{litter}_clothing.npz") as data:
        heights = data[sample]
    name = f"{litter}_strap_{band}_{fit}.p3d"
    points, normals, faces, _ = read_lod0(ROOT.with_name("acme_" + litter) / name)
    assert faces and np.isfinite(normals).all()
    x, y, z = np.asarray(points)[:, :3].T
    # Top-down depth is a clearance constraint only across the exposed
    # run. The side returns, under-thigh tabs and heel loops pass below it.
    over = (abs(x) < (.21 if band == "pelvis" else .23)) & (y > (.20 if litter == "talon" else .110))
    if band == "feet":
        over &= (z > -.91) & (z < -.57)
    if band == "chest" and litter == "sked":
        over &= z < .535
    i = np.rint((x + .35) * 200).astype(int)
    j = np.rint((z + 1.10) * 200).astype(int)
    assert over.sum() > 100
    gap_mm = y[over]*1000 - heights[i[over], j[over]]
    assert 0 < gap_mm.min() < 18, name


@pytest.mark.parametrize("band", ["chest", "legs"])
def test_talon_buckle_moves_as_one_piece(band):
    def hardware(fit):
        pts, _, faces, _ = read_lod0(ROOT / f"talon_strap_{band}_{fit}.p3d")
        ids = sorted({v[0] for vs, _, _, mat in faces if b"buckle" in mat for v in vs})
        assert ids
        return np.array(pts)[ids, :3]
    bare = hardware("bare")
    for fit in UPPER if band == "chest" else LOWER:
        delta = hardware(fit) - bare
        assert np.ptp(delta, axis=0).max() < .00001
