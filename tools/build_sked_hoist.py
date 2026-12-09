"""Horizontal-lift geometry, from the Low Profile 2022 manual, pp. 7-8."""
import math
from struct import pack, unpack_from
import numpy as np

import build_sked_bare_fit as fit
from build_sked_folds import ROOT, lod, point_ids
from build_pocket_bvm import PModel, RES_PROPS, write, col, unit

BLACK=r"acme_sked_ace\anim\sked_tow_co.paa"
OLIVE=r"acme_sked_ace\anim\drag_nylon_co.paa"
MATERIAL=r"acme_sked_ace\anim\drag_nylon.rvmat"


def curl(points):
    result=points.copy()
    radius=.215
    dist=np.maximum(0,points[:,2]-.79)
    theta=dist/radius
    result[:,1]=radius*(1-np.cos(theta))+points[:,1]*np.cos(theta)
    result[:,2]+=radius*np.sin(theta)-dist-points[:,1]*np.sin(theta)
    return result,theta


def hood():
    path=ROOT/"sked_wrapped.p3d"
    data=path.read_bytes()
    cursor=12
    rewritten=bytearray(data[:12])
    levels=[]
    for _ in range(unpack_from("<I",data,8)[0]):
        p,n,faces,tags,end=lod(data,cursor)
        res=unpack_from("<f",data,end-4)[0]
        section=data[cursor:end]
        if res<10:
            xyz=np.asarray(p)[:,:3]
            moving=set()
            for _,name,flags in tags:
                if name in (b"tow_strap",b"strap_chest",b"strap_u"):
                    moving.update(i for i,b in enumerate(flags[:len(p)]) if b)
            keep=[]; selected=set()
            for piece in fit.straps.components(faces):
                ids=point_ids(piece)
                if b"hdpe" in piece[0][2] or (xyz[ids,2].min()>.67 and not moving.intersection(ids)):
                    selected.update(ids);keep.extend(piece)
            if keep:
                ids=sorted(selected)
                pts,theta=curl(xyz[ids])
                remap={a:j for j,a in enumerate(ids)}
                normals=[];out=[]
                for vs,_,tex,mat in keep:
                    cs=[]
                    for a,j,u,v in vs:
                        k=remap[a];ang=theta[k]
                        x,y,z=n[j]
                        normals.append((x,y*math.cos(ang)+z*math.sin(ang),z*math.cos(ang)-y*math.sin(ang)))
                        cs.append((k,len(normals)-1,u,v))
                    out.append((cs,tex.decode(),mat.decode()))
                levels.append(dict(res=res,points=pts,normals=normals,faces=out,weights={},props=RES_PROPS))
                if not any(name==b"hoist_sheet" for _,name,_ in tags):
                    membership=set(map(id,keep))
                    payload=bytes(1 if i in selected else 0 for i in range(len(p)))+bytes(id(f) in membership for f in faces)
                    pos=section.rindex(b"\x01#EndOfFile#\0")
                    section=section[:pos]+b"\x01hoist_sheet\0"+pack("<I",len(payload))+payload+section[pos:]
        rewritten.extend(section);cursor=end
    path.write_bytes(rewritten)
    write(ROOT/"sked_hoist_shell.p3d",levels)


def ribbon(mesh,path,width,tex,across,*,bias=False):
    path=np.asarray(path)
    uv=0
    prev=None
    for i,centre in enumerate(path):
        tangent=unit(path[min(i+1,len(path)-1)]-path[max(i-1,0)])
        side=across if bias else unit(across-np.dot(across,tangent)*tangent)
        up=unit(np.cross(tangent,side))
        outline=[(-width/2,-.001),(width/2,-.001),(width/2,.001),(-width/2,.001)]
        row=[mesh.addf(centre+side*x+up*z) for x,z in outline]
        if prev is not None:
            length=np.linalg.norm(centre-path[i-1])/.06
            for j in range(len(row)):
                k=(j+1)%len(row)
                dx,dz=np.subtract(outline[k],outline[j])
                normal=unit(side*dz-up*dx)
                mesh.quad([prev[j],prev[k],row[k],row[j]],tex,normal,False,
                          [(.5+outline[j][0]/width,uv),(.5+outline[k][0]/width,uv),
                           (.5+outline[k][0]/width,uv+length),(.5+outline[j][0]/width,uv+length)],MATERIAL)
            uv+=length
        prev=row


def rig():
    pieces = []
    mesh=PModel()
    # Each lifting strap cradles the underside. The two eyes from each
    # strap double around the same steel connector above the patient.
    shell_pts, _, records, _, _ = lod((ROOT/"sked_wrapped.p3d").read_bytes(),12)
    xyz = np.asarray(shell_pts)[:,:3]
    fittings = [xyz[point_ids(part)] for part in fit.straps.components(records) if len(part)==144]
    eye_centres = [(points.min(0)+points.max(0))*.5 for points in fittings]
    # fn_ivRigInit seats a bag clip with native forward and up axes.
    # Keep the gate upright and hang the four eyes in the lower basket.
    clip_path = ROOT.parent/"acm_extended/models/iv_carabiner.p3d"
    points,normals,faces,_,_ = lod(clip_path.read_bytes(),12)
    steel = 1.65*np.asarray(points)[:,:3] + [0,1.224,-.035]
    triangles = np.array([[steel[v[i][0]] for i in (0,j,j+1)]
                          for v,*_ in faces for j in range(1,len(v)-1)])
    def rail(z):
        # Intersect the exact underside and inside of the spine at this station.
        a,b,c = triangles.transpose(1,0,2)
        e,f = b-a,c-a
        det=e[:,0]*f[:,2]-f[:,0]*e[:,2]
        det[np.abs(det)<1e-12]=np.nan
        u=(-a[:,0]*f[:,2]-(z-a[:,2])*f[:,0])/det
        v=(e[:,0]*(z-a[:,2])+e[:,2]*a[:,0])/det
        hits=np.sort((a[:,1]+u*e[:,1]+v*f[:,1])[(u>=0)&(v>=0)&(u+v<=1)])
        lower,upper=np.unique(hits.round(7))[:2]
        return (lower+upper)/2,(upper-lower)/2
    # All four one-inch eyes share the middle of the basket. Size the innermost
    # bend to clear the entire steel cross section under its two selvages.
    basket_z = -.052
    basket_height = rail(basket_z)[0]
    inner_z = basket_z - 1.5*.0034
    section = [rail(z) for z in np.linspace(inner_z-.0127, inner_z+.0127, 33)]
    inner_radius = max(abs(mid-basket_height)+r for mid,r in section) + .0032
    for target_z, flat in ((.475,.218),(-.600,.154)):
        # MLOD coordinates at the two large pairs of eyes. Climb the
        # outside of the HDPE, then enter the bore from its outer mouth.
        def sling_half(side):
            eye, = [p for p in eye_centres if abs(p[2]-target_z)<.002 and side*p[0]>.1]
            half, height, z = abs(eye[0]),eye[1],eye[2]
            stations = [(0,-.003),(flat,-.003),(flat+.022,.001),
                        (half-.024,.012),(half-.011,.025),(half+.001,.039),
                        (half+.008,height-.009),(half+.010,height-.005),
                        (half+.008,height-.003),(half,height),
                        (half-.008,height+.003),(half-.014,height+.010)]
            path = [np.array([side*x,y,z]) for x,y in stations]
            # Nest the eyes like four layers of flat webbing. Carry both leaves
            # down parallel to the steel until they have fanned into separate
            # lanes, then sew each short end back onto its own standing strap.
            layer = (2 if z > 0 else 0) + (1 if side > 0 else 0)
            radius = inner_radius + .0029*layer
            crown_z = basket_z + .0034*(layer-1.5)
            lane_z = basket_z + .028*(layer-1.5)
            crown = np.array([0., basket_height, crown_z])
            depth = .014
            neck = np.array([side*radius, basket_height-depth, lane_z])
            start = path[-1]
            # The sewn section continues along the same straight line as the
            # load-bearing span. Bending is confined to the bearing at the clip.
            bottom = neck + unit(start-neck)*.088
            path.extend(np.linspace(start, bottom, 40)[1:])
            path.extend(np.linspace(bottom, neck, 15)[1:])

            def fan(t, sign):
                # Match the exit slope of the fabric to the grommet. The eyes
                # separate along the steel before they turn toward their anchors.
                dz = (start[2]-neck[2])/(neck[1]-start[1])
                blend = t*t*(3-2*t)
                return crown + [sign*radius, -depth*t,
                                (lane_z-crown_z)*blend + depth*dz*t*t*(t-1)]

            path.extend(fan(t, side) for t in np.linspace(1,0,17)[1:])
            for angle in np.linspace(0,np.pi,25)[1:]:
                path.append(crown+[side*radius*np.cos(angle), radius*np.sin(angle), 0])
            path.extend(fan(t, -side) for t in np.linspace(0,1,17)[1:])

            down = unit(start-neck)
            across = unit(np.array([0.,0.,1.])-down[2]*down)
            normal = unit(np.cross(down,across))
            if normal[0]*side > 0:
                normal *= -1
            back = path[-1].copy()
            for t in np.linspace(0,1,22)[1:]:
                offset = (back-neck)*(1-t)**2 + normal*.003*(1-(1-t)**2)
                path.append(neck + down*(.050*t) + offset)
            path.extend(np.linspace(path[-1], bottom + normal*.003,9)[1:])
            pieces.append((side, np.array(path[:len(stations)]), np.array(path[len(stations)+38:])))
            return path
        left,right = sling_half(-1),sling_half(1)
        ribbon(mesh,left[:0:-1]+right,.0254,OLIVE,np.array([0.,0.,1.]),bias=True)
        for half_path in (left,right):
            end = half_path[-1]
            along = unit(end-half_path[-2])
            width = np.array([0.,0.,1.])
            normal = unit(np.cross(along,width))
            for sign in (-1,1):
                panel = [mesh.addf(end+along*y+width*x+sign*.0013*normal)
                         for x,y in ((-.011,-.027),(.011,-.027),(.011,-.002),(-.011,-.002))]
                mesh.quad(panel,r"acme_sked\data\head_stitch_ca.paa",sign*normal,False,
                          [(0,0),(1,0),(1,1),(0,1)])
    level=mesh.level(1,RES_PROPS)
    vi,ni=len(level["points"]),len(level["normals"])
    level["points"].extend(steel)
    level["normals"].extend(normals)
    for verts,_,tex,mat in faces:
        level["faces"].append(([(vi+i,ni+j,u,v) for i,j,u,v in verts],tex.decode(),mat.decode()))
    # The airborne mesh is the swivel pivot. Its bearing stays at model zero.
    level["points"] = np.asarray(level["points"]) - PIN
    write(ROOT/"sked_slings_bare.p3d",[level])
    build_resting_slings(pieces, steel, normals, faces)


# Model file axes are across, up, headwards. The running game uses across,
# headwards, up. The pin is the inside of the upper rail where the hook bears.
PIN = np.array([0., 1.286, -.051])
REST_PIN = np.array([.626, .015, -.051])
REST_ANGLE = math.radians(100)
REST_ROT = np.array([[math.cos(REST_ANGLE), math.sin(REST_ANGLE), 0.],
                     [-math.sin(REST_ANGLE), math.cos(REST_ANGLE), 0.], [0.,0.,1.]])


def drape(start, end, side, surface, length):
    """Centreline from the inner mouth of a grommet to the doubled sewn end."""
    z = start[2]
    sense = np.sign(z)
    if side < 0:
        # The far end crosses the occupied surface, then falls over the near lip.
        run = end - start
        def cross(x, height):
            t = (x - start[0]) / run[0]
            return [x, height, start[2] + t * run[2]]
        knots = [start, cross(start[0]+.032,.17), cross(-.10,.17),
                 cross(.09,.12), cross(.23,.13), cross(.285,.154),
                 cross(.33,.115), cross(.365,.080), cross(.39,.065), end]
    else:
        # A return over the lip and a loose bight laid out on the ground.
        knots = [start, [start[0]-.016,start[1]+.047,z+.026*sense],
                 [start[0]+.008,.148,z+.052*sense], [.325,.115,z+.072*sense],
                 [.36,.035,z+.090*sense], [.415,.007,z+.095*sense],
                 [.49,.006,z+.048*sense], [.51,.006,z-.15*sense],
                 [.50,.008,end[2]+.11*sense], end]
    knots=np.asarray(knots)
    # Catmull-Rom interpolation retains the laid-out bights and rounds the lip.
    dense = []
    for i,(a,b) in enumerate(zip(knots,knots[1:])):
        m=(b-knots[max(0,i-1)])*.5
        n=(knots[min(len(knots)-1,i+2)]-a)*.5
        for t in np.arange(12)/12:
            q=(2*t**3-3*t*t+1)*a + (t**3-2*t*t+t)*m + (-2*t**3+3*t*t)*b + (t**3-t*t)*n
            if side < 0 and i > 0 and q[0] < .29:
                heights=[g.at(q[0]+dx,q[2]+dz) for g in surface for dx,dz in
                         ((0,0),(.012,0),(-.012,0),(0,.012),(0,-.012))]
                q[1]=max([q[1]]+[h+.012 for h in heights if h is not None])
            dense.append(q)
    dense=np.array(dense+[end])
    if side < 0:
        # Bridge narrow hollows between limbs. A strap supported at either
        # side of a hollow follows the chord until it meets the body again.
        distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(dense[:,[0,2]],axis=0),axis=1))]
        lip = np.flatnonzero(dense[:,0] >= .32)[0]
        supports = []
        for i in range(lip+1):
            while len(supports) >= 2:
                a,b = supports[-2:]
                if ((dense[b,1]-dense[a,1])*(distance[i]-distance[b]) >=
                        (dense[i,1]-dense[b,1])*(distance[b]-distance[a])):
                    break
                supports.pop()
            supports.append(i)
        dense[:lip+1,1] = np.interp(distance[:lip+1], distance[supports], dense[supports,1])
    # Lay any spare length in the bight outside the rim. Both poses use
    # exactly the same length between the grommet and the sewn return.
    free=np.flatnonzero(dense[:,0]>.34)[0]
    bump=np.zeros(len(dense))
    bump[free:]=np.sin(np.linspace(0,np.pi,len(dense)-free))**2
    def laid(amplitude):
        p=dense.copy()
        p[:,0]+=amplitude*bump
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        return np.array([np.interp(np.linspace(0,d[-1],17),d,v) for v in p.T]).T
    lo,hi=0.,.50
    for _ in range(26):
        mid=(lo+hi)/2
        if np.linalg.norm(np.diff(laid(mid),axis=0),axis=1).sum()<length:
            lo=mid
        else:
            hi=mid
    return laid((lo+hi)/2)


def build_resting_slings(pieces, steel, normals, hardware):
    axis=np.array([0.,0.,1.])
    def rest(p):
        return (p-PIN) @ REST_ROT.T + REST_PIN
    def append_clip(mesh, points, ns):
        level=mesh.level(1,RES_PROPS)
        vi,ni=len(level["points"]),len(level["normals"])
        level["points"].extend(points)
        level["normals"].extend(ns)
        for verts,_,tex,mat in hardware:
            level["faces"].append(([(vi+i,ni+j,u,v) for i,j,u,v in verts],tex.decode(),mat.decode()))
        return level
    def seam(mesh,path):
        end=path[-1]
        along=unit(end-path[-2])
        width=unit(axis-along[2]*along)
        normal=unit(np.cross(along,width))
        for sign in (-1,1):
            panel=[mesh.addf(end+along*y+width*x+sign*.0013*normal)
                   for x,y in ((-.011,-.027),(.011,-.027),(.011,-.002),(-.011,-.002))]
            mesh.quad(panel,r"acme_sked\data\head_stitch_ca.paa",sign*normal,False,
                      [(0,0),(1,0),(1,1),(0,1)])
    def sqf_coords(p):
        return [round(float(k),5) for k in p[[0,2,1]]]
    fixed, crown=PModel(),PModel()
    for _,root,eye in pieces:
        ribbon(fixed,root,.0254,OLIVE,axis)
        ribbon(crown,eye-PIN,.0254,OLIVE,axis,bias=True)
        seam(crown,eye-PIN)
    write(ROOT/"sked_sling_roots.p3d",[fixed.level(1,RES_PROPS)])
    write(ROOT/"sked_sling_eyes.p3d",[append_clip(crown,steel-PIN,normals)])
    body=fit.patient_surface()
    verts,tris=fit.straps.read_obj(fit.straps.BAGS["closed"])
    cover=fit.straps.Grid.of_mesh(verts,tris,-.35,.35,-1.10,1.)
    cfg=[]
    for name,surface in (("bare",[body]),("covered",[body,cover])):
        mesh=PModel()
        paths=[]
        for side,root,eye in pieces:
            laid=drape(root[-1],rest(eye[0]),side,surface,np.linalg.norm(eye[0]-root[-1]))
            path=np.concatenate((root,laid[1:-1],rest(eye)))
            ribbon(mesh,path,.0254,OLIVE,axis)
            seam(mesh,path)
            paths.append([sqf_coords(p) for p in laid])
        level=append_clip(mesh,rest(steel),np.array(normals) @ REST_ROT.T)
        write(ROOT/f"sked_slings_staged_{name}.p3d",[level])
        cfg.append((name,paths))
        # Five-centimetre height field for grounded webbing contact. Include
        # the return of the HDPE rim where the sheet wraps the casualty.
        heights=[]
        for x in np.linspace(-.35,.35,15):
            row=[]
            for z in np.linspace(-.80,.70,31):
                rim=.142 if .25<=abs(x)<=.30 else .004
                top=max([rim]+[h for g in surface if (h:=g.at(x,z)) is not None])
                row.append(round(float(top),4))
            heights.append(row)
        cfg.append((name+"Surface",heights))

    import json
    # Hatchet vtx_hook visual LOD: the saddle inside the closed gate is
    # about 19 mm above its origin. Across the width of the hook the bore is 6-7 mm
    # below PIN. The two rings bear here when their planes cross.
    tables=[("hookPoint",[0.,.0015,.0262]),("restPin",sqf_coords(REST_PIN)),("loadedPin",sqf_coords(PIN)),
            ("sockets",[sqf_coords(eye[0]-PIN) for _,_,eye in pieces])]+cfg
    with (ROOT.parent/"acme_sked_ace"/"hoistPaths.hpp").open("w") as out:
        out.write("// Generated by tools/build_sked_hoist.py, in Arma model coordinates.\n")
        for key,value in tables:
            out.write(key+"[] = "+json.dumps(value).replace("[","{").replace("]","}")+";\n")


def head_web_path(origin, tie, width, surface, side, clearance):
    # Support the inner selvage around the temple. Fit one continuous envelope
    # from the waist to the head eye, including the full width of the webbing.
    z = np.linspace(tie[2], origin[2], 161)
    def envelope(bounds):
        hull = np.array(fit.litter_body.hull(list(zip(z, bounds))))
        y = np.interp(z, *hull.T)
        # Round the changes of tangent at measured contact stations while
        # preserving the two straight approaches and the two sewn ends.
        pad = 5
        ext = np.r_[y[0]+(y[1]-y[0])*np.arange(-pad,0), y,
                    y[-1]+(y[-1]-y[-2])*np.arange(1,pad+1)]
        smooth = np.convolve(ext, np.ones(2*pad+1)/(2*pad+1), mode="valid")
        return smooth
    lateral = np.linspace(abs(tie[0]), abs(origin[0]), len(z))
    for i, station in enumerate(z):
        if .65 < station < .835:
            # A rounded clearance envelope follows the forehead and temples.
            radius = .087 * math.sqrt(max(0, 1-((station-.742)/.095)**2))
            lateral[i] = max(lateral[i], radius+width/2+.004)
    x = side*envelope(lateral)
    y = [max(surface(px,station) for px in np.linspace(cx-width/2,cx+width/2,11))+clearance
         for cx,station in zip(x,z)]
    y[0], y[-1] = tie[1], origin[1]
    return np.column_stack((x,envelope(y),z))[::-1]


def waist(covered):
    mesh=PModel()
    body=fit.patient_surface() if covered else fit.secured_surface()
    grids=[body]
    if covered:
        verts,tris=fit.straps.read_obj(fit.straps.BAGS["closed"])
        grids.append(fit.straps.Grid.of_mesh(verts,tris,-.35,.35,-1.10,1.0))
    def top(x,z):
        return max([.008]+[h for g in grids if (h:=g.at(x,z)) is not None])
    # Same black drag strap as the deployed tow, secured at belt number two.
    grip_z=.140
    tied_height=top(0,grip_z)+.026
    if not covered:
        # The tow loop seats on the waist belt and crosses the chest harness.
        for name in ("belly", "chest"):
            points, _, faces, _ = fit.straps.talon.read_lod0(ROOT / f"sked_strap_{name}_bare.p3d")
            triangles = [[v[0][0], v[j][0], v[j+1][0]] for v, *_ in faces for j in range(1,len(v)-1)]
            grids.append(fit.straps.Grid.of_mesh(np.array(points)[:,:3], np.array(triangles), -.35,.35,-1.10,1.0))
        tied_height = top(0,grip_z) + .006
    for side in (-1,1):
        origin=curl(np.array([[side*.08,.002,.998]]))[0][0]
        tie=np.array([side*.007,tied_height,grip_z])
        path=head_web_path(origin,tie,.029,top,side,.012 if covered else .006)
        ribbon(mesh,path,.029,BLACK,np.array([1.,0.,0.]))
    t=np.linspace(-.5,math.tau+.8,32)
    knot=[(.017*math.sin(q),tied_height+.009*math.cos(q),grip_z+.016*math.sin(2*q)) for q in t]
    knot.extend([(.034,tied_height-.003,grip_z-.016),(.063,tied_height-.004,grip_z-.033)])
    ribbon(mesh,knot,.023,BLACK,np.array([1.,.25,.3]))
    write(ROOT/("sked_waist_"+("covered" if covered else "bare")+".p3d"),[mesh.level(1,RES_PROPS)])


if __name__=="__main__":
    hood()
    rig()
    waist(False)
    waist(True)

