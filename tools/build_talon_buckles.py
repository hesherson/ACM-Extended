"""Refit the Talon II buckles on the r8e litter and fitted patient webbing.

From the original r8e inputs only, run python tools/build_talon_buckles.py [--rig PATH] in a source copy. The rig
argument is the unpacked authoring MLOD, never the game's open model. No need to
cut fold parts again. Refit grips, support the coarse deck and repair folded shading.
Reference in _review/talon-b435/ref/field: litter_deck_patient_straps_buckles
and litter_folded_flat_strap_buckle. Distances below in mm, X along the strap,
Y out of the buckle, Z across the web. P3D face normals point inwards.
"""
import argparse
from pathlib import Path
import struct
import numpy as np
from build_talon_knuckles import ADDON, read, write

PLASTIC = (b"acme_talon\\data\\talon_hw_co.paa", b"acme_talon\\data\\talon_buckle.rvmat")
WEB = (b"acme_talon\\data\\talon_web_co.paa", b"acme_talon\\data\\talon_web.rvmat")
FILES = ["talon_open", "talon_folded", "talon_fold_2", "talon_fold_3"] + [
    f"talon_strap_{part}_{fit}" for part in ("legs", "chest") for fit in ("bare", "hpmk")]


def unit(v):
    return v / np.linalg.norm(v)


def mould(level, folded):
    """Loft rounded cross sections. Each piece has closed ends and shared rings."""
    fine = level <= 2
    if level == 4:
        # Keep the span intact when switching to the last visual LOD.
        yield "l", PLASTIC, [(-44, 28, -2, 3), (-20, 29, -2, 4)]
        yield "r", PLASTIC, [(-19.9, 29, -3, 6), (2, 26, -3, 6), (44, 28, -2, 3)]
        return
    # Socket. Concave shoulders expose the two sprung release buttons.
    profile = [(-19,29.8), (-16,29.6), (-12,29), (-9.6,28.6),
               (-8.4,25), (-7,22.6), (-5,20.9), (-2.5,20.1), (0,20),
               (3,20.4), (6,21.6), (9,23.6), (12,26), (15,27.8),
               (18,28.6), (22,29), (28.5,29)]
    if not fine:
        profile = [profile[i] for i in (0,3,5,8,10,12,14,16)]
    yield "r", PLASTIC, [(x,w,-3.45,7.2-0.0025*(x-1)**2) for x,w in profile]
    yield "l", PLASTIC, [(-28.5,29,-2.8,4.4), (-19.45,29.4,-2.8,4.7)]
    # Tongue below the split blocks daylight through the locked joint.
    yield "l", PLASTIC, [(-20,19,-2.3,1.6),(-6,17,-2.3,1.6)]
    # The prongs travel with the male half on the left strap bone.
    for edge in (-1,1):
        tab = [(-20,3.2,-1.9,2.6), (-10,3.5,-2.2,2.4), (-7,3.35,-2.4,3.4),
               (-3,3.65,-2.4,4.0), (1,3.5,-2.3,3.75), (5,2.8,-2,2.9),
               (8,2.1,-1.5,2.6)]
        yield "l", PLASTIC, [(x,w,b,t,edge*24.9) for x,w,b,t in (tab if fine else tab[::2])]
    yield "r", PLASTIC, [(-10,26,-3.35,-2.65),(0,25,-3.35,-2.65),(10,25,-3.35,-2.65)]
    # 50 mm patient webbing and 55 mm bundle bands. The original patient
    # loops turn around bars at x=-34.78 and +41.76 in the open model.
    inner = 28 if folded else 25.6
    outer = inner + 3.5
    for sign, side in [(-1,"l"), (1,"r")]:
        def mirror(rows):
            return sorted([(sign*x,*rest) for x,*rest in rows])
        for edge in (-1,1):
            yield side, PLASTIC, mirror([(26.2,2.1,-2.8,4.3,edge*(inner+1.7)),
                                         (38,1.8,-2.6,5.75,edge*(inner+1.7)),
                                         (42,1.6,-.8,7.35,edge*(inner+1.5)),
                                         (45,1,4.6,7.6,edge*(inner+.5))])
        yield side, PLASTIC, mirror([(42,outer-.35,4.95,7.35),
                                     (44.8,outer-1.2,4.95,7.9),
                                     (46.8,outer-4,4.95,7.3)])
        yield side, PLASTIC, mirror([(36.35,inner+1,-1.55,1.55),
                                     (40.15,inner+1,-1.55,1.55)])
        if folded:
            # The bundle already has a continuous lower band. Return over
            # the adjuster and tuck into the band outside each end wall.
            yield side, WEB, mirror([(33.6,27.4,-4.85,-3.5), (34.1,27.4,-3.9,.1),
                                     (35,27.4,-.1,2.3), (37,27.4,1.75,3.35),
                                     (41,27.4,1.85,3.45), (46.8,27.4,2.55,4.15),
                                     (50,27.4,.1,1.7), (54,27.4,-5.6,-4),
                                     (58,27.4,-8.8,-7.15)])


def loft(rows, level, material):
    points, faces, rings = [], [], []
    for x,w,b,t,*shift in rows:
        r = min(1.12, (t-b)*.29, w*.42)
        crown = .95 if w>16 and t>4.4 else .13
        section = [(t-r,-w),(t-.23*r,-w+.27*r),(t,-w+r),
                   (t+.78*crown,-.5*w),(t+crown,0),(t+.78*crown,.5*w),
                   (t,w-r),(t-.23*r,w-.27*r),(t-r,w),(b+r,w),
                   (b,w-r),(b,-w+r),(b+r,-w)]
        if level == 2:
            section = [section[i] for i in (0,2,4,6,8,9,10,11,12)]
        if level >= 3 or material == WEB:
            section = [(t,-w),(t,w),(b,w),(b,-w)]
        ring = []
        for y,z in section:
            ring.append(len(points))
            points.append([x,y,z+(shift[0] if shift else 0)])
        if rings:
            prev = rings[-1]
            for i in range(len(ring)):
                faces.append([prev[i-1],ring[i-1],ring[i],prev[i]])
        rings.append(ring)
    for ring in [rings[0], rings[-1][::-1]]:
        mid = len(points)
        points.append(np.mean([points[i] for i in ring],axis=0))
        for i in range(len(ring)):
            faces.append([mid,ring[i-1],ring[i]])
    return np.array(points), faces


def arc_frame(pts, z):
    # Fit one rigid plane through the two fabric turns. The HPMK under
    # them slopes both across the body and along it. Ease only the web near
    # the bars to the plane so the solid body cannot warp with the cloth.
    left, right = [], []
    for side, xs in ((left,(-32,-30)), (right,(37,39))):
        for zz in (z-25,z+25):
            window = pts[(abs(pts[:,2]-zz)<.1) & (pts[:,0]>xs[0]-.5) & (pts[:,0]<xs[1]+.5)]
            side.append(window[:,1].min()*.5 + window[:,1].max()*.5)
    y = np.mean([left,right])
    dx = (np.mean(right)-np.mean(left))/76.54
    dz = np.mean([left[1]-left[0], right[1]-right[0]])/50
    x_axis, normal = unit(np.array([1.,dx,0])), unit(np.array([-dx,1.,-dz]))
    for sign, target in ((-1,left),(1,right)):
        mask = pts[:,0]*sign>0
        x,h,s = pts[mask].T
        weight = np.clip((73-abs(x-3.49))/30,0,1)
        change = y + sign*38.27*dx + dz*(s-z) - np.interp(s-z,[-25,25],target)
        pts[mask,1] += weight*change
    return [3.49,y,z], np.array([x_axis,normal,np.cross(x_axis,normal)])


def refit(L, name):
    level = int(L["res"])
    folded, arc = name=="talon_folded", "talon_strap_" in name
    faces, pts, normals = L["faces"], L["pts"], L["nrm"]
    oldp, oldf = len(pts), len(faces)
    # Only replace a contiguous hardware tail. Reject a different authoring layout.
    start = next((i for i,f in enumerate(faces) if f[3]==PLASTIC[1] or
                  (arc and f[3].endswith(b"talon_hw.rvmat"))),oldf)
    assert start<oldf or level==4, (name,level)
    assert all(f[3]==PLASTIC[1] or (folded and f[3]==WEB[1]) or
               (arc and f[3].endswith(b"talon_hw.rvmat")) for f in faces[start:])
    cut = min((v[0] for vs,*_ in faces[start:] for v in vs),default=oldp)
    assert all(v[0]<cut for vs,*_ in faces[:start] for v in vs)
    del faces[start:]
    del pts[cut:]
    del normals[1+max(v[1] for vs,*_ in faces for v in vs):]
    labels, face_labels = [], []
    if folded:
        web = np.array([pts[v[0]][:3] for vs,_,_,m in faces if m==WEB[1] for v in vs])*1000
        frames = []
        for s, h in [(1,195),(-1,335)]:
            high = max(s*a[2] for a in web if abs(a[1]-h)<29)
            frames.append(("", [0,h,s*(high+4.4)], np.array([[1,0,0],[0,0,s],[0,-s,0]])))
    elif arc:
        q = np.array(pts)[:,:3]*1000
        frames = [("", *arc_frame(q,246 if "chest" in name else -190))]
        for p, xyz in zip(pts,q):
            p[:3] = xyz/1000
    else:
        frames = [(num,[3.49,124.85,z],np.eye(3)) for num,z in (("2",-190),("3",246))
                  if "fold_" not in name or name.endswith(num)]
    for num, centre, rotation in frames:
        for side, material, rows in mould(level,folded):
            q, polygons = loft(rows,level,material)
            world = (q@rotation+centre)/1000
            base = len(pts)
            pts.extend([*xyz,0] for xyz in world)
            bone = "t"+side+num+"h" if num else ""
            labels.extend([bone]*len(q))
            face_labels.extend([bone]*len(polygons))
            # Angle-limited shading keeps the seam and slot edges distinct.
            adjacent = [[] for _ in q]
            ns = []
            for poly in polygons:
                a,b,c = world[poly[:3]]
                n = unit(np.cross(b-a,c-a))
                ns.append(n)
                for i in poly:
                    adjacent[i].append(n)
            for poly,n in zip(polygons,ns):
                vs = []
                for i in poly:
                    smooth = unit(sum(v for v in adjacent[i] if v@n > .54))
                    x,y,z = q[i]
                    uv = (.636+.0006*x+.00018*y,.826+.00062*z+.00016*y)
                    if material==WEB:
                        uv = (.18+.005*abs(x)+.001*y,.625+z/220)
                    vs.append([base+i,len(normals),*uv])
                    normals.append(smooth)
                faces.append([vs,0,*material])
    tags = []
    if frames[0][0] and not any(k=="buckle" for _,k,_ in L["tags"]):
        L["tags"].append([1,"buckle",bytearray(oldp+oldf)])
    for active,key,data in L["tags"]:
        if key=="#UVSet#":
            assert data[:4]==bytes(4)
            idx = 4+8*sum(len(f[0]) for f in faces[:start])
            data = data[:idx]+b"".join(struct.pack("<ff",*v[2:]) for vs,*_ in faces[start:] for v in vs)
        elif key=="#SharpEdges#":
            assert max(np.frombuffer(data,"<u4"),default=0)<cut
        elif not key.startswith("#"):
            assert len(data)==oldp+oldf
            data = (data[:cut]+bytes(int(key in ("buckle",b)) for b in labels)
                    +data[oldp:oldp+start]+bytes(int(key in ("buckle",b)) for b in face_labels))
        else:
            assert key=="#Property#",key
        tags.append([active,key,data])
    L["tags"] = tags
    assert np.isfinite(normals).all() and np.isfinite(np.array(pts)).all()
    print(name,level,len(pts),len(faces),len(faces)-start)


def support_rails(L):
    """Add the missing zero-sag edge loop on the coarse occupied deck.
    Without it, the last 70 mm quad spans the hinge plate diagonally.
    Interpolate in the flat pose and inherit the rigid sleeve endpoint's weights.
    """
    pts, normals = L["pts"], L["nrm"]
    oldp = len(pts)
    sag = next(b for _,n,b in L["tags"] if n=="sag")
    edges, parents, src, faces = {}, [], [], []

    def boundary(u,v):
        if abs(pts[u[0]][0]) > abs(pts[v[0]][0]):
            u,v = v,u
        i,j = u[0],v[0]
        a,b = np.array(pts[i][:3]),np.array(pts[j][:3])
        t = (.224-abs(a[0]))/(abs(b[0])-abs(a[0]))
        assert 0 < t < 1 and sag[j]==0
        if (i,j) not in edges:
            parents.append(j)
            edges[i,j] = len(pts)
            pts.append([*(a*(1-t)+b*t),pts[j][3]])
        normal = unit(np.array(normals[u[1]])*(1-t)+np.array(normals[v[1]])*t)
        normals.append(normal)
        return [edges[i,j],len(normals)-1,*(np.array(u[2:])*(1-t)+np.array(v[2:])*t)]

    for i,face in enumerate(L["faces"]):
        vs = face[0]
        src.append(i)
        xs = [abs(pts[v[0]][0]) for v in vs]
        if min(xs) >= .22399 or max(xs) <= .22401 or not any(sag[v[0]] for v in vs):
            faces.append(face)
            continue
        assert len(vs)==4
        j = next(k for k in range(4) if xs[k]<.224<xs[(k+1)%4])
        a,b,c,d = vs[j:]+vs[:j]
        p,q = boundary(a,b),boundary(d,c)
        faces.extend([[[a,p,q,d],*face[1:]],[[p,b,c,q],*face[1:]]])
        src.append(i)
    for tag in L["tags"]:
        _,key,data = tag
        if key=="#UVSet#":
            tag[2] = data[:4]+b"".join(struct.pack("<ff",*v[2:]) for vs,*_ in faces for v in vs)
        elif not key.startswith("#"):
            tag[2] = data[:oldp]+bytes(data[j] for j in parents)+bytes(data[oldp+j] for j in src)
    L["faces"] = faces


def folded_normals(L):
    """Repair shading carried through the fold facing against the final surface.
    Keep authored hard edges, UVs, winding and points. Average only like-facing
    incident faces at a shared point with the same original normal.
    """
    points = np.array(L["pts"])[:,:3]
    normals = L["nrm"]
    adjacent, wrong = {}, []
    for count in (3,4):
        polys = [vs for vs,*_ in L["faces"] if len(vs)==count]
        if not polys:
            continue
        idx = np.array(polys)[:,:,:2].astype(int)
        p = points[idx[:,:,0]]
        area = np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        if count==4:
            area += np.cross(p[:,2]-p[:,0],p[:,3]-p[:,0])
        directions = area/np.linalg.norm(area,axis=1)[:,None]
        old = np.array(normals)[idx[:,:,1]]
        bad = (old.mean(1)*directions).sum(1)<-.5
        for vs,n,fix in zip(polys,directions,bad):
            if fix:
                wrong.append((vs,n))
            for v in vs:
                adjacent.setdefault(tuple(v[:2]),[]).append(n)
    for vs,n in wrong:
        for v in vs:
            new = unit(sum(m for m in adjacent[tuple(v[:2])] if n@m>.6))
            v[1] = len(normals)
            normals.append(new)




RUBBER = b"acme_talon\\data\\talon_grip.rvmat"
STEEL = (b"acme_talon\\carrier\\data\\wlc_co.paa", b"acme_talon\\carrier\\data\\wlc.rvmat")


def grips(L, folded=False, open_ids=None):
    """Use the handle selections, never the collars/buttons on the pole.
    The static bundle has identical vertex numbering on the grips but no bones.
    The tiny silver retainer in field/litter_handle_endcap is covered when shut.
    """
    pts, normals, faces = L["pts"],L["nrm"],L["faces"]
    p0, f0 = len(pts),len(faces)
    tags = {n:b for _,n,b in L["tags"]}
    ids = {k:np.flatnonzero(np.frombuffer(tags[k],np.uint8,count=p0))
           for k in ("hfl","hfr","hhl","hhr") if k in tags}
    if folded:
        ids = open_ids
    use = {int(i) for a in ids.values() for i in a}
    touched = set()
    for face in faces:
        if all(v[0] in use for v in face[0]):
            assert face[3].endswith(b"talon_hw.rvmat")
            touched.update(v[0] for v in face[0])
            face[3] = RUBBER
    assert touched == use
    if folded:
        return
    labels, polys = [], []
    for key,idx in ids.items():
        sx = -1 if key[-1]=="l" else 1
        sz = -1 if key[1]=="f" else 1
        centre = np.array([sx*256.75,118.6])
        for i in idx:
            p = pts[i]
            z = abs(p[2])*1000
            if 1023 < z < 1131.6:
                delta = np.array(p[:2])*1000-centre
                radius = np.linalg.norm(delta)
                if 12 < radius < 18:
                    # Softer finger scallops and a cylindrical land behind the cap.
                    target = radius + .47*(17.4-radius)
                    target += np.clip((z-1114)/8,0,1)*(17.3-target)
                    p[:2] = (centre+delta*(target/radius))/1000
        if L["res"]>2:
            continue
        rings = []
        sides = 12 if L["res"]==1 else 8
        for depth,r in [(15.2,1.95),(17.45,1.95),(17.85,1.57),(17.85,.84),(17.22,.64)]:
            ring = []
            for j in range(sides):
                phi = j*2*np.pi/sides
                ring.append(len(pts))
                pts.append([(centre[0]+sx*depth)/1000,(centre[1]+r*np.cos(phi))/1000,
                            (sz*1124+sx*r*np.sin(phi))/1000,0])
                labels.append(key)
            if rings:
                prev = rings[-1]
                for j in range(sides):
                    polys.append((key,[prev[j-1],ring[j-1],ring[j],prev[j]]))
            rings.append(ring)
        for ring in (rings[0],rings[-1][::-1]):
            for j in range(2,sides):
                polys.append((key,[ring[0],ring[j-1],ring[j]]))
    for _,poly in polys:
        a,b,c = np.array([pts[j][:3] for j in poly[:3]])
        n = unit(np.cross(b-a,c-a))
        uv = [(.8,.335),(.8125,.335),(.8125,.359),(.8,.359)]
        faces.append([[[i,len(normals),*uv[j]] for j,i in enumerate(poly)],0,*STEEL])
        normals.append(n)
    for tag in L["tags"]:
        _,name,b = tag
        if name=="#UVSet#":
            b.extend(b"".join(struct.pack("<ff",*v[2:]) for vs,*_ in faces[f0:] for v in vs))
        elif not name.startswith("#"):
            tag[2] = (b[:p0]+bytes(int(name in (k,"handle")) for k in labels)
                      +b[p0:]+bytes(int(name in (k,"handle")) for k,_ in polys))
    return ids



def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--rig",type=Path)
    rig = arg.parse_args().rig
    paths = [ADDON/(n+".p3d") for n in FILES] + ([rig] if rig else [])
    paths.extend(ADDON/f"talon_fold_{i}.p3d" for i in (1,4))
    for path in paths:
        if RUBBER in path.read_bytes():
            raise SystemExit(f"{path.name} is already converted. Use the original r8e inputs.")
    handle_ids = {}
    for path in paths:
        ver,lods = read(path)
        for L in lods:
            if L["res"] in (1,2,3,4):
                if path.stem=="talon_open" and L["res"]==4:
                    support_rails(L)
                if path.stem=="talon_folded":
                    folded_normals(L)
                if path.stem not in ("talon_fold_1","talon_fold_4"):
                    refit(L,path.stem)
                if path.stem=="talon_folded":
                    grips(L,True,handle_ids[L["res"]])
                elif "strap_" not in path.stem:
                    result = grips(L)
                    if path.stem=="talon_open":
                        handle_ids[L["res"]] = result
        write(path,ver,lods)


if __name__ == "__main__":
    main()
