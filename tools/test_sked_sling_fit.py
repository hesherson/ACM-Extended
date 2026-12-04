"""Check the exported Low Profile sling geometry in the shell coordinate frame."""
import numpy as np
import pytest

from build_sked_folds import ROOT, components, lod, point_ids


def test_two_continuous_one_inch_slings_through_four_eyes():
    points, _, faces, _, _ = lod((ROOT/"sked_slings_bare.p3d").read_bytes(), 12)
    xyz = np.array(points)[:,:3]
    slings = [part for part in components(faces) if part[0][2].endswith(b"drag_nylon_co.paa")]
    assert len(slings) == 2
    shell, _, records, _, _ = lod((ROOT/"sked_wrapped.p3d").read_bytes(), 12)
    shell = np.array(shell)[:,:3]
    fittings = [shell[point_ids(part)] for part in components(records) if len(part)==144]
    eyes = [(points.min(0)+points.max(0))*.5 for points in fittings]
    for part in slings:
        rings = xyz[point_ids(part)].reshape(-1,6,3)
        centres = (rings[:,1]+rings[:,4])/2
        np.testing.assert_allclose(np.linalg.norm(rings[:,1]-rings[:,0],axis=1)+np.linalg.norm(rings[:,2]-rings[:,1],axis=1), .0254, atol=2e-6)
        assert centres[0,1] > .74 and centres[-1,1] > .74
        middle = centres[np.argmin(centres[:,1])]
        for side in (-1,1):
            eye, = [p for p in eyes if abs(p[2]-middle[2])<.001 and side*p[0]>.1]
            nearest = np.argmin(np.linalg.norm(centres-eye,axis=1))
            assert np.linalg.norm(centres[nearest]-eye)<.001
            outside = centres[nearest-3:nearest+4,0]*side-eye[0]*side
            assert min(outside)<-.005 and max(outside)>.005
        assert len(part) == 6*(len(rings)-1)


def test_four_distinct_stitched_eyes_share_the_550_cord_connector():
    points,_,faces,_,_ = lod((ROOT/"sked_slings_bare.p3d").read_bytes(),12)
    xyz = np.asarray(points)[:,:3]
    clip = ROOT.parent/"acm_extended/models/iv_carabiner.p3d"
    native,_,hardware,_,_ = lod(clip.read_bytes(),12)
    source=np.asarray(native)[:,:3]
    hardware_xyz=xyz[-len(source):]
    # A translation and uniform scale preserve the IV-bag clip gate and spine axes.
    np.testing.assert_allclose(hardware_xyz-hardware_xyz.mean(0),
                               1.65*(source-source.mean(0)),atol=1e-6)
    assert [f[2:] for f in faces[-len(hardware):]] == [f[2:] for f in hardware]
    patches = [xyz[[v[0] for v in vs]].mean(0) for vs,_,tex,_ in faces
               if tex.endswith(b"head_stitch_ca.paa")]
    assert len(patches)==8  # front and back of each doubled end
    assert len({(np.sign(p[0]),np.sign(p[2]+.050)) for p in patches}) == 4


def test_each_open_groin_buckle_has_two_sewn_rail_overlaps_at_every_visual_lod():
    data=(ROOT/"sked_open.p3d").read_bytes()
    cursor=12
    for level in range(4):
        points,_,faces,_,cursor=lod(data,cursor)
        xyz=np.asarray(points)[:,:3]
        groups=components(faces)
        candidates=[]
        for group in groups:
            ids=point_ids(group)
            if group[0][2].endswith(b"web_co.paa") and len(ids)%4==0 and len(group)==len(ids)-2:
                candidates.append(xyz[np.asarray(ids).reshape(-1,4)])
        if level==0:
            # The close mesh adds interior fold vertices after the original cage.
            _,_,cage,_,_=lod(data,cursor)
            rail=xyz[np.asarray(point_ids(components(cage)[1])).reshape(-1,4)]
        else:
            rail=max(candidates,key=lambda r:np.linalg.norm(np.diff(r.mean(1),axis=0),axis=1).sum())
        belts=[r for r in candidates if .16 < r[0,:,2].mean() < .21
               and .09 < r[-1,:,2].mean() < .14 and abs(r[0,:,0].mean())>.30]
        assert len(belts)==2
        for belt in belts:
            for end in (belt[0],belt[-1]):
                x,y,z=end.mean(0)
                strip=rail[np.argmin(abs(rail.mean(1)[:,2]-z)+(rail.mean(1)[:,0]*x<0)*10)]
                assert strip[:,0].min()+.004 < x < strip[:,0].max()-.004
                surface=strip[:2][np.argsort(strip[:2,0])]
                h=np.interp(x,surface[:,0],surface[:,1])
                assert 0 <= y-h < .004

def triangle_vertices(xyz,groups):
    return np.array([[xyz[v[q][0]] for q in (0,i,i+1)]
                     for group in groups for v,*_ in group for i in range(1,len(v)-1)])


def crossing_points(first,second):
    ab=second[:,1]-second[:,0]
    ac=second[:,2]-second[:,0]
    for j in range(3):
        edge=first[:,(j+1)%3]-first[:,j]
        h=np.cross(edge,ac)
        det=(ab*h).sum(1)
        det[abs(det)<1e-12]=np.nan
        delta=first[:,j]-second[:,0]
        u=(delta*h).sum(1)/det
        q=np.cross(delta,ab)
        v=(edge*q).sum(1)/det
        along=(ac*q).sum(1)/det
        hit=(u>0)&(v>0)&(u+v<1)&(along>.0001)&(along<.9999)
        yield first[hit,j]+edge[hit]*along[hit,None]


@pytest.mark.parametrize("model", ["open", "wrapped"])
def test_all_web_clears_the_sheet_and_side_handle_seams_close(model):
    data = (ROOT/f"sked_{model}.p3d").read_bytes()
    cursor = 12
    for level in range(4):
        points, _, faces, _, cursor = lod(data, cursor)
        xyz = np.asarray(points)[:, :3]
        groups = components(faces)
        if level == 0:
            assert sum(g[0][2].endswith(b"eyes_co.paa") and len(g)==144 for g in groups) == 34
        sheet = triangle_vertices(xyz, [g for g in groups if b"hdpe" in g[0][2]])
        lower, upper = sheet.min(1), sheet.max(1)
        handles = 0
        for group in groups:
            if b"web_co" not in group[0][2]:
                continue
            vertices = xyz[point_ids(group)]
            if (np.ptp(vertices[:, 0]) > .09 and np.ptp(vertices[:, 2]) > .09
                    and abs(vertices[:, 0]).max() > .39 and abs(vertices[:, 2]).max() < .51):
                ends = [xyz[[v[0] for v in face[0]]] for face in group[-2:]]
                distance = np.linalg.norm(ends[0][:, None]-ends[1], axis=2)
                assert distance.min(1).max() < 1e-6, (model, level)
                handles += 1
            web = triangle_vertices(xyz, [group])
            lo, hi = web.min(1), web.max(1)
            nearby = ((lower <= hi.max(0)) & (upper >= lo.min(0))).all(1)
            local, low, high = sheet[nearby], lower[nearby], upper[nearby]
            for start in range(0, len(web), 64):
                wl, wh = lo[start:start+64], hi[start:start+64]
                cells = np.flatnonzero(((low <= wh.max(0)) & (high >= wl.min(0))).all(1))
                wi, si = np.where(((wl[:, None] <= high[cells]) & (wh[:, None] >= low[cells])).all(2))
                a, b = web[start+wi], local[cells[si]]
                for first, second in ((a,b), (b,a)):
                    for hits in crossing_points(first, second):
                        assert len(hits) == 0, (model, level, hits[:1])
        assert handles == 4
