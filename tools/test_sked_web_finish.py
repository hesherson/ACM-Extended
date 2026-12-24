"""Geometric checks on the open, occupied and insulated SKED webbing."""
import json

import numpy as np
import pytest

from build_sked_folds import ROOT, lod, components, point_ids
from build_sked_loose import ROUTES, stock, distance
from build_sked_strap_hpmk import PROFILES
from sked_web_finish import MATERIAL, DARK, BROWN
from test_sked_sling_fit import triangle_vertices, assert_disjoint


def check_seals(faces,count):
    fused=[f for f in faces if f[-1]==MATERIAL]
    assert len(fused)==13*count
    assert all(f[2] in (DARK,BROWN) for f in fused)


@pytest.mark.parametrize("version",["bare","hpmk"])
def test_every_fitted_adjuster_has_a_fused_end(version):
    for section,count in (("chest",3),("belly",1),("pelvis",2),("knee",1),("feet",4)):
        name=f"sked_strap_{section}_{version}.p3d"
        _,_,faces,_,_=lod((ROOT/name).read_bytes(),12)
        check_seals(faces,count)


def test_loose_ends_and_webbing_budget():
    data=(ROOT/"sked_open.p3d").read_bytes()
    fitted=dict(stock())
    start=12
    for level in range(4):
        pts,ns,faces,tags,start=lod(data,start)
        assert np.isfinite(ns).all()
        check_seals(faces,11)
        if level!=1:continue
        xyz=np.asarray(pts)[:,:3]
        groups=components(faces)
        for route,g in zip(ROUTES,groups[-len(ROUTES):]):
            k,section,band,num,bar,_,zones=route
            feed,tail=fitted[section,band,num]
            tip=xyz[point_ids(g)].reshape(-1,4,3)
            # The original five-ring Cobra wrap pays out at its crown.
            # The black ladder lock pays out at the end of its half-turn.
            wrap=xyz[point_ids(groups[bar])].reshape(-1,4,3)
            crown=wrap[2 if k in (1,4,7,10,13) else -1]
            np.testing.assert_allclose(tip[0],crown,atol=1e-6)
            short=distance(tip.mean(1))[-1]
            from sked_clasps import EXTRA
            reserve = EXTRA*.001 if k in (28,32) else 0
            assert .020<short-reserve<tail*.35
            if reserve:assert abs(short-reserve-tail/3)<.00015
            runs=xyz[point_ids(groups[k])].reshape(-1,4,3).mean(1)
            if k in (28,32):
                # Both sides now carry web. Include the new socket run
                # plus the male plug feed and its full cinch tail.
                side=np.sign(runs[0,0])
                socket,=[xyz[point_ids(piece)] for piece in groups
                         if len(point_ids(piece))==462 and piece[0][2].endswith(b"web_co.paa")
                         and side*xyz[piece[0][0][0][0],0]>0]
                from build_litter_webbing import socket_path
                assert np.ptp(runs[25:41,1])>.007
                assert abs(distance(runs)[-1]+distance(socket_path(side))[-1]*.001+short-feed-tail-reserve)<.00001
            else:
                for a,b in zones:
                    assert np.ptp(runs[a:b+1,1])>.007
            if k in (1,16,19,22,25):
                span=runs[166:-166] if k==1 else runs
                assert abs(distance(span)[-1]+short-feed-tail)<1e-5
            assert_disjoint(triangle_vertices(xyz,[g]),triangle_vertices(xyz,[groups[k]]))


def test_threaded_ends_clear_the_shell_and_hardware():
    points,_,faces,_,_=lod((ROOT/"sked_wrapped.p3d").read_bytes(),12)
    groups=components(faces)
    eyes=[g for g in groups if len(g)==144 and b"eyes." in g[0][-1]]
    assert len(eyes)==34
    fixed=triangle_vertices(np.array(points)[:,:3],eyes+[max(groups,key=len)])
    low,high=fixed.min(1),fixed.max(1)
    for name,item in json.loads(PROFILES.read_text())["straps"].items():
        p,_,sections,_,_=lod((ROOT/name).read_bytes(),12)
        for a,z,*_ in item["anchors"]:
            panels=[f for f in sections if any(a<=v[0]<z for v in f[0])]
            web=triangle_vertices(np.asarray(p)[:,:3],[panels])
            near=((web.min((0,1))<=high)&(web.max((0,1))>=low)).all(1)
            assert_disjoint(web,fixed[near])


def test_foot_restraints_stay_on_the_open_apron():
    data=(ROOT/"sked_open.p3d").read_bytes()
    start=12
    for level in range(5):
        pts,_,faces,_,start=lod(data,start)
        xyz=np.asarray(pts)[:,:3]
        # The upturned plastic lip is the rearmost part, including at distance.
        assert xyz[:,2].min()>-1.215
        groups=components(faces)
        deck=triangle_vertices(xyz,[max(groups,key=len)])
        straps=[]
        for part in groups:
            q=xyz[point_ids(part)]
            if (part[0][2].endswith(b"web_co.paa") and q[:,2].min()<-1.145
                    and -.87<q[:,2].max()<-.72):
                straps.append(part)
                assert np.max(np.abs(q[:,0]))<.175
                assert q[:,1].min()>.002
                mesh=triangle_vertices(xyz,[part])
                # The first stations pass through the original eyelet.
                main=mesh[mesh[:,:,2].min(1)>-1.14]
                assert len(main)>0
                assert_disjoint(main,deck[deck[:,:,2].min(1)<-.70])
                if level==1:
                    run=q.reshape(-1,4,3).mean(1)
                    expected=.442517 if run[0,0]<0 else .429677
                    assert abs(distance(run)[-1]-expected)<.00001
                    assert .003<run[-1,1]<.008
                    assert_disjoint(mesh[:8*23],mesh[8*24:8*45])
        assert len(straps)==2
