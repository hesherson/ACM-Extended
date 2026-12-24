"""Talon II runtime asset checks. Run with python -m pytest tools/test_talon_buckles.py."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_talon_buckles import ADDON, FILES, PLASTIC, WEB, read


def hardware(lod):
    ids = sorted({v[0] for vs,_,_,m in lod["faces"] if m == PLASTIC[1] for v in vs})
    assert ids, "no matte buckle in this visual LOD"
    return np.array(ids), np.array(lod["pts"])[ids,:3] * 1000


@pytest.mark.parametrize("name", FILES)
def test_matte_hardware_and_webbing(name):
    for lod in read(ADDON/(name+".p3d"))[1]:
        if lod["res"] > 4:
            continue
        ids, pts = hardware(lod)
        tags = {n:b for _,n,b in lod["tags"]}
        npnt, nf = len(lod["pts"]), len(lod["faces"])
        for key, b in tags.items():
            if not key.startswith("#"):
                assert len(b)==npnt+nf, key
        if "#UVSet#" in tags:
            assert len(tags["#UVSet#"])==4+sum(8*len(vs) for vs,*_ in lod["faces"])
        assert np.isfinite(pts).all()
        if name=="talon_folded":
            for sign,level in ((1,195),(-1,335)):
                band = pts[sign*pts[:,2]>0]
                assert abs((band[:,1].max()+band[:,1].min())*.5-level)<.1
                assert np.ptp(band[:,0])>90
        elif name.startswith("talon_strap_"):
            assert all(m in (PLASTIC[1],WEB[1]) for _,_,_,m in lod["faces"])
            assert abs((pts[:,2].min()+pts[:,2].max())*.5-(246 if "chest" in name else -190))<1
            assert np.ptp(pts[:,0])>90
        else:
            assert all(tags["buckle"][i] for i in ids)
            for num, centre in (("2",-190), ("3",246)):
                if "fold_" in name and not name.endswith(num):
                    continue
                which = abs(pts[:,2]-centre)<50
                local = pts[which]
                assert abs((local[:,2].min()+local[:,2].max())*.5-centre)<.05
                assert np.ptp(local[:,0])>87
                for side in ("l","r"):
                    bone = tags["t"+side+num+"h"]
                    assert any(bone[i] for i in ids[which])
                for i in ids[which]:
                    assert sum(tags["t"+s+num+"h"][i] for s in "lr")==1


def test_fold_parts_match_the_open_deck():
    _, deck = hardware(read(ADDON/"talon_open.p3d")[1][0])
    parts = [hardware(read(ADDON/f"talon_fold_{i}.p3d")[1][0])[1] for i in (2,3)]
    np.testing.assert_allclose(deck,np.vstack(parts),atol=1e-4)


def test_far_deck_stops_sagging_before_the_rails():
    far = read(ADDON/"talon_open.p3d")[1][3]
    sag = next(b for _,key,b in far["tags"] if key=="sag")
    for vs,*_ in far["faces"]:
        if any(sag[v[0]] for v in vs):
            assert max(abs(far["pts"][v[0]][0]) for v in vs)<.22401


def test_fold_sources_and_pose():
    hpp = (ADDON.parent/"acme_sked_ace/Talon.hpp").read_text(encoding="utf8")
    part = hpp.split("class ACME_Talon_FoldPart_1:",1)[1].split("class ACME_Talon_FoldPart_2:",1)[0]
    for key in ("strap_legs_over","strap_chest_over"):
        assert f'class {key} {{source = "user"; animPeriod = 0.01; initPhase = 0;' in part
    assert 'acmeLitterCoveredPose = "ACME_Litter_Side";' in hpp


@pytest.mark.parametrize("name", ["talon_open","talon_fold_1","talon_fold_4"])
def test_grips_and_retainer_bones(name):
    from build_talon_buckles import RUBBER, STEEL
    for lod in read(ADDON/(name+".p3d"))[1]:
        if lod["res"]>4:
            continue
        tags = {n:b for _,n,b in lod["tags"]}
        bones = [n for n in ("hfl","hfr","hhl","hhr") if n in tags]
        assert len(bones)==(4 if name=="talon_open" else 2)
        for bone in bones:
            materials = [m for vs,_,_,m in lod["faces"] if all(tags[bone][v[0]] for v in vs)]
            assert RUBBER in materials
            if lod["res"]<=2:
                assert STEEL[1] in materials
            assert set(materials) <= {RUBBER, STEEL[1]}
