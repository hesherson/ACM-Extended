"""Check the actual exported fasteners and the exposed web at each distance."""
import numpy as np
import pytest
from build_litter_webbing import ROOT, SKED, TALON, WEB, CLASP, socket_path
from build_sked_folds import components,lod,point_ids
from test_sked_sling_fit import assert_disjoint,triangle_vertices


def test_eye_passages_and_split_halves():
    raw=(ROOT/"addons/acme_sked/sked_open.p3d").read_bytes()
    pos=12
    for level,n in enumerate((15,11,9,7,5)):
        p,_,f,_,pos=lod(raw,pos)
        xyz=np.asarray(p)[:,:3]*1000
        g=components(f)
        shell=max(g,key=len)
        eyes=[part for part in g if part[0][2].endswith(b"eyes_co.paa")]
        for sign in (-1,1):
            run,=[part for part in g if part[0][2]==WEB[0] and len(point_ids(part))==n*42
                  and xyz[part[0][0][0][0],0]*sign>0]
            q=xyz[point_ids(run)].reshape(21,2,n,3)
            centre=socket_path(sign)
            # Both sides of the curled section are present below and above the rim.
            assert q[0,:,:,1].max()<0 and q[5,:,:,1].min()>11
            strip=q[2].mean(0)
            # Recover material width from the chords of the 4.6 radian turn. Each LOD samples the same radius.
            chords=np.linalg.norm(np.diff(strip,axis=0),axis=1)
            assert abs(chords.sum()/np.sinc(2.30/(np.pi*(n-1)))-28)<.01
            assert np.max(np.linalg.norm(strip-centre[2],axis=1))<6.2
            assert abs(q[-1].mean((0,1))-centre[-1]).max()<.01
            if level<3:
                tab,=[part for part in g if part[0][2]==WEB[0] and
                      xyz[point_ids(part),2].min()<-1145 and xyz[point_ids(part),2].max()<-700
                      and xyz[part[0][0][0][0],0]*sign>0]
                mesh=triangle_vertices(xyz,[tab,run])
                fixed=triangle_vertices(xyz,[shell,*eyes])
                fixed=fixed[fixed[:,:,2].min(1)<-660]
                assert_disjoint(mesh*.001,fixed*.001)
            clips=[xyz[point_ids(part)] for part in g if part[0][3]==CLASP[1]
                   and xyz[part[0][0][0][0],0]*sign>0 and xyz[point_ids(part),2].mean()<-700]
            male=np.vstack([a for a in clips if a[:,2].mean()<-799])
            female=np.vstack([a for a in clips if a[:,2].mean()>-799])
            assert female[:,2].min()>male[:,2].max()
            assert np.ptp(male[:,0])>30 and np.ptp(female[:,0])>30


@pytest.mark.parametrize("name",SKED[1:])
def test_loaded_dark_buckles(name):
    p,_,f,_,_=lod((ROOT/("addons/acme_sked/sked_"+name+".p3d")).read_bytes(),12)
    g=components(f)
    bars=[part for part in g if len(part)==20 and part[0][3]==CLASP[1]]
    # Only the narrow black restraint web gets acetal buckles.
    metal=[part for part in g if len(part)==20 and part[0][3].endswith(b"sked.rvmat")]
    assert len(metal)==(2 if "feet" in name else 4 if "pelvis" in name or "chest" in name else 0)
    assert len(bars)==(6 if "feet" in name else 0 if "pelvis" in name else 2)
    assert any(part[0][3]==CLASP[1] and len(part)>120 for part in g)==bool(bars)
    for j,part in enumerate(metal):
        q=np.array(p)[point_ids(part),:3]
        expected=(.052,.049685)[j%2]
        assert abs(np.linalg.norm(q-q.mean(0),axis=1).max()*2-expected) < .0001


@pytest.mark.parametrize("name",TALON)
def test_tail_tips_and_bones(name):
    raw=(ROOT/("addons/acme_talon/talon_"+name+".p3d")).read_bytes()
    cursor=12
    for _ in range(4 if name=="open" else 1):
        p,_,faces,tags,cursor=lod(raw,cursor)
        xyz=np.array(p)[:,:3]
        tips=[face for face in faces if face[3].endswith(b"talon_web.rvmat") and face[2].startswith(b"#(")]
        assert len(tips)==13*(4 if name=="open" else 2)
        all_ids={v[0] for face in tips for v in face[0]}
        assert np.min(np.abs(xyz[list(all_ids),0]))>.29
        if "strap_" not in name:
            selections=dict((k,b) for _,k,b in tags)
            assert all(selections[b"strap"][i] for i in all_ids)
            assert all(sum(bool(b[i]) for k,b in selections.items() if k.startswith((b"tl",b"tr")) and k.endswith(b"t"))==1 for i in all_ids)


@pytest.mark.parametrize("name",SKED)
def test_returns_clear_mouldings(name):
    """Both slots must pass the actual strap. Include folded male and female ends."""
    p,_,faces,_,_=lod((ROOT/("addons/acme_sked/sked_"+name+".p3d")).read_bytes(),12)
    xyz=np.asarray(p)[:,:3]
    g=components(faces)
    if "pelvis" in name:
        assert not any(part[0][3]==CLASP[1] for part in g)
        return
    moulds=triangle_vertices(xyz,[part for part in g if part[0][3]==CLASP[1]])
    assert len(moulds)
    lo,hi=moulds.min(1),moulds.max(1)
    for part in g:
        if part[0][2]!=WEB[0]:continue
        web=triangle_vertices(xyz,[part])
        mask=((lo<=web.max((0,1)))&(hi>=web.min((0,1)))).all(1)
        if mask.any():assert_disjoint(web,moulds[mask])


def test_fitted_cinch_travel_and_knot_clearance():
    from build_sked_loose import stock,distance
    from sked_clasps import EXTRA
    import sked_web_finish as seal
    budgets=dict(stock())
    p,_,faces,_,_=lod((ROOT/"addons/acme_sked/sked_strap_feet_hpmk.p3d").read_bytes(),12)
    xyz=np.asarray(p)[:,:3]
    tails=[g for g in components(faces) if g[-1][-1]==seal.MATERIAL]
    assert len(tails)==4
    for j,g in enumerate(tails[-2:],2):
        run=xyz[point_ids(g)].reshape(-1,4,3)
        assert abs(distance(run.mean(1))[-1]-budgets["feet",j,0][1]-EXTRA*.001)<.00001
        assert run[:,:,2].min()>-.981
    assert_disjoint(*[triangle_vertices(xyz,[g]) for g in tails[-2:]])


def test_talon_hands_rest_along_thighs():
    from build_litter_poses import read_rtm, body_frame, joint
    names, mats = read_rtm(ROOT / "addons/acme_sked_ace/anim/acme_litter_talon.rtm")
    pose = {n.lower(): mats[0, i] for i, n in enumerate(names)}
    origin, _, left, up = body_frame(pose)
    for hand, sign in (("lefthand", 1), ("righthand", -1)):
        for key in ("", "middle1", "middle3", "pinky3", "index3"):
            lateral = sign * ((joint(pose, hand + key) - origin) @ left)
            assert .177 < lateral < .205
        assert (joint(pose, hand + "thumb3") - joint(pose, hand + "pinky3")) @ up > .1


@pytest.mark.parametrize("fit", ["bare", "hpmk"])
def test_overhand_knots_clear_flap_and_their_own_crossings(fit):
    folder=ROOT/"addons/acme_sked"
    shell,_,records,_,_=lod((folder/"sked_wrapped.p3d").read_bytes(),12)
    groups=components(records)
    fixed=triangle_vertices(np.asarray(shell)[:,:3],[max(groups,key=len)]+
                            [g for g in groups if g[0][2].endswith(b"eyes_co.paa")])
    fixed=fixed[fixed[:,:,2].min(1)<-.97]
    p,_,f,_,_=lod((folder/f"sked_strap_feet_{fit}.p3d").read_bytes(),12)
    xyz=np.asarray(p)[:,:3]
    knots=[g for g in components(f) if g[0][2]==WEB[0] and xyz[point_ids(g),2].max()<-.98]
    assert len(knots)==2
    for g in knots:
        mesh=triangle_vertices(xyz,[g])
        rings=xyz[point_ids(g)].reshape(-1,4,3)
        assert abs(np.linalg.norm(rings[-1,1]-rings[-1,0])-.028)<.00001
        assert_disjoint(mesh,fixed)
        assert_disjoint(mesh[:-4],mesh[:-4],same_eye=True)

        # Sweep across the centre of the knot in the plane of the flap.
        # A hollow between two turns shows through even on collision-free
        # geometry. Merge projected triangle spans at 0.2 mm intervals.
        side=np.sign(rings[0,:,0].mean())
        local=mesh*1000-[92*side,332.332,-992.916]
        xy=local@np.array([[side,0],[0,-.711085],[0,-.703107]])
        x,y=xy.transpose(2,0,1)
        u,v=np.roll(x,-1,axis=1),np.roll(y,-1,axis=1)
        for row in np.arange(15.1,35,0.2):
            edge=(y>row)!=(v>row)
            cuts=x[edge]+(row-y[edge])*(u[edge]-x[edge])/(v[edge]-y[edge])
            spans=np.sort(cuts.reshape(-1,2),axis=1)
            end=-9.
            for lo,hi in spans[spans[:,0].argsort()]:
                if lo>end+.05:break
                end=max(end,hi)
            assert end>=9.,(fit,side,row,end)


def test_gathered_foot_ends_clear_the_flap_and_its_eyes():
    # The insulated diagonals end inside the flap, at its two eyes.
    folder=ROOT/"addons/acme_sked"
    shell,_,records,_,_=lod((folder/"sked_wrapped.p3d").read_bytes(),12)
    groups=components(records)
    fixed=triangle_vertices(np.asarray(shell)[:,:3],[max(groups,key=len)]+
                            [g for g in groups if g[0][2].endswith(b"eyes_co.paa")])
    p,_,f,_,_=lod((folder/"sked_strap_feet_hpmk.p3d").read_bytes(),12)
    xyz=np.asarray(p)[:,:3]
    ends=[g for g in components(f) if g[0][2]==WEB[0]
          and xyz[point_ids(g),2].min()<-.985 and xyz[point_ids(g),2].max()>-.95]
    assert sorted(np.sign(xyz[point_ids(g),0].mean()) for g in ends)==[-1,1]
    for g in ends:
        mesh=triangle_vertices(xyz,[g])
        near=((fixed.min(1)<=mesh.max((0,1)))&(fixed.max(1)>=mesh.min((0,1)))).all(1)
        assert near.any()
        assert_disjoint(mesh,fixed[near])


def test_free_end_of_the_foot_crossing_lies_on_its_strap():
    # Its clasp leans back on the boots. The web leaves the pin square, turns
    # gradually and neither goes into its strap nor runs back at an edge.
    p,_,f,_,_=lod((ROOT/"addons/acme_sked/sked_strap_feet_hpmk.p3d").read_bytes(),12)
    xyz=np.asarray(p)[:,:3]
    web=[(g,xyz[point_ids(g)]) for g in components(f) if g[0][2]==WEB[0]]
    crossing=[(g,q) for g,q in web if abs(q[:,2].mean()+.727)<.02 and np.ptp(q[:,2])<.06]
    # Only the free end carries the melted bead.
    (tail,q),=[(g,q) for g,q in crossing if g[-1][3].endswith(b"sked_seal.rvmat")]
    band,=[g for g,q in crossing if q[:,0].max()>.2 and q[:,0].min()>-.09 and len(g)>300]
    rings=q.reshape(-1,4,3)
    middle=np.diff(rings.mean(1),axis=0)
    size=np.linalg.norm(middle,axis=1)
    way=middle/size[:,None]
    for edge in ((0,3),(1,2)):
        along=(np.diff(rings[:,list(edge)].mean(1),axis=0)*way).sum(1)/size
        assert .7<along.min() and along.max()<1.3,(edge,along.round(2))
    assert_disjoint(triangle_vertices(xyz,[tail]),triangle_vertices(xyz,[band]))


def test_bare_cinches_feed_from_inside_and_retain_their_stock():
    from build_sked_loose import distance
    folder=ROOT/"addons/acme_sked"
    shell,_,records,_,_=lod((folder/"sked_wrapped.p3d").read_bytes(),12)
    shell_parts=components(records)
    wall=triangle_vertices(np.array(shell)[:,:3],[max(shell_parts,key=len)]+
                           [g for g in shell_parts if g[0][2].endswith(b"eyes_co.paa")])
    wall=wall[wall[:,:,2].min(1)<-.77]
    points,_,faces,_,_=lod((folder/"sked_strap_feet_bare.p3d").read_bytes(),12)
    xyz=np.array(points)[:,:3]
    runs=[(g,xyz[point_ids(g)].reshape(-1,4,3)) for g in components(faces) if g[0][2]==WEB[0]]
    # Measured webbing lengths through the clasp, including the free tail.
    for side,stock in [(-1,.574393),(1,.573790)]:
        parts=[(g,q) for g,q in runs if side*q[0,:,0].mean()>0 and q[:,:,2].min()<-.985]
        (knot,outer),(feed,inner)=sorted(parts,key=lambda pair:pair[1][:,:,2].max())
        np.testing.assert_allclose(outer[0],inner[0,[0,1,2,3] if side>0 else [1,0,3,2]],atol=1e-6)
        assert abs(distance(inner.mean(1))[-1]-stock)<.00001
        assert inner[:,:,1].max()<.36
        assert inner[-1,:,1].max()<.31 and abs(inner[-1,:,0].mean())<.065
        mesh=triangle_vertices(xyz,[feed])
        assert_disjoint(mesh,wall)
        assert_disjoint(mesh[:-4],mesh[:-4],same_eye=True)


def test_bare_foot_contacts_and_tail_drape():
    """Check the actual web faces against the two asymmetric toe profiles."""
    from build_sked_bare_fit import secured_surface
    skin=secured_surface()
    p,_,faces,_,_=lod((ROOT/"addons/acme_sked/sked_strap_feet_bare.p3d").read_bytes(),12)
    xyz=np.array(p)[:,:3]
    sides=set()
    for g in components(faces):
        if g[0][2]!=WEB[0]:continue
        rings=xyz[point_ids(g)].reshape(-1,4,3)
        if not (rings[:,:,2].min()<-.985 and rings[:,:,2].max()>-.94):continue
        side=np.sign(rings[0,:,0].mean())
        sides.add(side)
        # Sample each edge and the centre of the span, including between rings.
        gaps=[]
        for a,b in zip(rings,rings[1:]):
            if min(a[:,1].min(),b[:,1].min())<.18:continue
            for row in np.linspace(a,b,6):
                for u,v in ((0,1),(3,2)):
                    for x,y,z in np.linspace(row[u],row[v],9):
                        h=skin.at(x,z)
                        if h is not None:gaps.append(y-h)
        assert -.001 < min(gaps) < .004, (side,min(gaps))
        # The last 60 mm should hang toward the deck, not poke out horizontally.
        last=rings[-1].mean(0)-rings[-17].mean(0)
        assert last[1]<-.05 and -last[1]>.80*np.linalg.norm(last)
    assert sides=={-1,1}
