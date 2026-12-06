"""Check the exported Low Profile sling geometry in the shell coordinate frame."""
import numpy as np
import pytest

from build_sked_folds import ROOT, components, lod, point_ids


def loaded_in_shell_frame():
    from build_sked_hoist import PIN
    points, _, faces, _, _ = lod((ROOT/"sked_slings_bare.p3d").read_bytes(), 12)
    return np.asarray(points)[:,:3] + PIN, faces


def test_crown_has_same_pivot_on_ground_and_under_load():
    clip, *_ = lod((ROOT.parent/"acm_extended/models/iv_carabiner.p3d").read_bytes(), 12)
    vertices = []
    for model in ("sked_sling_eyes", "sked_slings_bare"):
        points, *_ = lod((ROOT/(model+".p3d")).read_bytes(), 12)
        vertices.append(np.asarray(points)[-len(clip):,:3])
    np.testing.assert_allclose(*vertices, atol=1e-6)
    assert -.01 < vertices[0][:,1].max() < .012


def test_two_continuous_one_inch_slings_through_four_eyes():
    xyz, faces = loaded_in_shell_frame()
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
        assert centres[0,1] > .72 and centres[-1,1] > .72
        middle = centres[np.argmin(centres[:,1])]
        for side in (-1,1):
            eye, = [p for p in eyes if abs(p[2]-middle[2])<.001 and side*p[0]>.1]
            nearest = np.argmin(np.linalg.norm(centres-eye,axis=1))
            assert np.linalg.norm(centres[nearest]-eye)<.001
            outside = centres[nearest-3:nearest+4,0]*side-eye[0]*side
            assert min(outside)<-.005 and max(outside)>.005
        assert len(part) == 4*(len(rings)-1)


def test_four_distinct_stitched_eyes_share_the_550_cord_connector():
    xyz, faces = loaded_in_shell_frame()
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


def assert_disjoint(a, b, same_eye=False):
    low, high = b.min(1), b.max(1)
    for start in range(0, len(a), 64):
        batch = a[start:start+64]
        i, j = np.where(((batch.min(1)[:, None] <= high) &
                         (batch.max(1)[:, None] >= low)).all(2))
        if same_eye:
            # Adjacent rings intentionally share vertices and edges.
            keep = abs((start+i)//8 - j//8) > 1
            i, j = i[keep], j[keep]
        for first, second in ((batch[i], b[j]), (b[j], batch[i])):
            assert all(len(hit) == 0 for hit in crossing_points(first, second))

@pytest.mark.parametrize("fit", ["bare", "hpmk"])
def test_loaded_slings_clear_the_occupied_chest_restraints(fit):
    xyz, faces = loaded_in_shell_frame()
    sling = triangle_vertices(xyz, [g for g in components(faces) if g[0][2].endswith(b"drag_nylon_co.paa")])
    for name in (f"sked_strap_chest_{fit}", "sked_waist_" + ("bare" if fit == "bare" else "covered")):
        points, _, records, _, _ = lod((ROOT / (name + ".p3d")).read_bytes(), 12)
        restraint = triangle_vertices(np.asarray(points)[:, :3], [records])
        assert_disjoint(sling, restraint)


def test_hoist_eyes_overlap_flat_and_clear_the_clip_and_other_layers():
    xyz, faces = loaded_in_shell_frame()
    groups = components(faces)
    crowns, eyes, stitch_panels, hardware = [], [], [], []
    for group in groups:
        material = group[0][2]
        triangles = triangle_vertices(xyz, [group])
        if material.endswith(b"head_stitch_ca.paa"):
            stitch_panels.append(triangles)
        elif material.endswith(b"drag_nylon_co.paa"):
            rings = xyz[point_ids(group)].reshape(-1, 4, 3)
            # Each continuous sling runs from one sewn eye, under the sheet,
            # to the other eye. The midpoint is on the underside.
            for half in (rings[:len(rings)//2], rings[len(rings)//2:]):
                crowns.append(half[half.mean(1)[:, 1].argmax()])
            for half in np.split(triangles, 2):
                eyes.append(half[half[:, :, 1].max(1) > .24])
        else:
            hardware.append(triangles)

    assert len(crowns) == 4 and len(stitch_panels) == 8
    # All four flat eyes overlap across at least 14 mm of the same bearing rail.
    common = min(r[:, 2].max() for r in crowns) - max(r[:, 2].min() for r in crowns)
    assert common > .014
    highest = sorted(crowns, key=lambda r: r.mean(0)[1])
    for inner, outer in zip(highest, highest[1:]):
        assert .0006 < outer[:, 1].min() - inner[:, 1].max() < .0013

    clip = np.concatenate(hardware)
    for i, eye in enumerate(eyes):
        assert_disjoint(eye, clip)
        assert_disjoint(eye, eye, same_eye=True)
        for other in eyes[:i]:
            assert_disjoint(eye, other)
        for stitch in stitch_panels:
            assert_disjoint(stitch, eye)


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

def test_staged_webbing_preserves_each_loaded_length_and_lies_beside_the_board():
    import json
    config = (ROOT.parent/"acme_sked_ace/hoistPaths.hpp").read_text().splitlines()
    tables = {line.split("[]")[0]: np.array(json.loads(line.split(" = ")[1][:-1]
              .replace("{", "[").replace("}", "]"))) for line in config[1:]}
    for state in ("bare", "covered"):
        for path, socket in zip(tables[state], tables["sockets"]):
            taut = np.linalg.norm(tables["loadedPin"]+socket-path[0])
            assert abs(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()-taut)<.002
            assert path[:,2].max()<.32 and path[:,0].max()>.38
    assert tables["restPin"][0]>.50 and tables["restPin"][2]<.03


def test_loaded_standing_parts_remain_straight_until_the_bearing():
    xyz, faces = loaded_in_shell_frame()
    for group in components(faces):
        if not group[0][2].endswith(b"drag_nylon_co.paa"):
            continue
        path=xyz[point_ids(group)].reshape(-1,4,3).mean(1)
        mid=len(path)//2
        for half in (path[mid::-1],path[mid:]):
            # After the under-board routing, the web rises from the last
            # eyelet station to the lower rail. Its sewn return is at the end.
            start=np.flatnonzero(half[:,1]>.05)
            start=start[np.argmax(np.diff(half[start,1])>.009)]
            peak=half[:,1].argmax()
            standing=half[start:peak]
            standing=standing[standing[:,1]<half[peak,1]-.04]
            assert np.ptp(standing[:,1])>.95
            axis=standing[-1]-standing[0]
            assert np.linalg.norm(np.cross(standing-standing[0],axis),axis=1).max()/np.linalg.norm(axis)<.001
