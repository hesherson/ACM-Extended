"""Staged horizontal-lift geometry, from the Low Profile 2022 manual, pp. 7–8."""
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
    radius=.166
    dist=np.maximum(0,points[:,2]-.622)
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


def ribbon(mesh,path,width,tex,across):
    path=np.asarray(path)
    uv=0
    prev=None
    for i,centre in enumerate(path):
        tangent=unit(path[min(i+1,len(path)-1)]-path[max(i-1,0)])
        side=unit(across-np.dot(across,tangent)*tangent)
        up=unit(np.cross(tangent,side))
        row=[mesh.addf(centre+side*x+up*z) for x,z in
             [(-width/2,-.001),(width/2,-.001),(width/2,.001),(-width/2,.001)]]
        if prev is not None:
            length=np.linalg.norm(centre-path[i-1])/.06
            for j in range(4):
                k=(j+1)%4
                normal=[-up,side,up,-side][j]
                mesh.quad([prev[j],prev[k],row[k],row[j]],tex,normal,False,
                          [(0,uv),(1,uv),(1,uv+length),(0,uv+length)],MATERIAL)
            uv+=length
        prev=row


def rig(covered):
    mesh=PModel()
    body=fit.patient_surface()
    grids=[body]
    if covered:
        verts,tris=fit.straps.read_obj(fit.straps.BAGS["closed"])
        grids.append(fit.straps.Grid.of_mesh(verts,tris,-.35,.35,-1.10,1.0))
    def top(x,z):
        return max([.008]+[h for g in grids if (h:=g.at(x,z)) is not None])
    # Each lifting strap cradles the underside. The two eyes from each
    # strap double around the same steel connector above the patient.
    shell_pts, _, records, _, _ = lod((ROOT/"sked_wrapped.p3d").read_bytes(),12)
    xyz = np.asarray(shell_pts)[:,:3]
    fittings = [xyz[point_ids(part)] for part in fit.straps.components(records) if len(part)==144]
    eye_centres = [(points.min(0)+points.max(0))*.5 for points in fittings]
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
            # The eye folds around the long lower rail of the carabiner.
            # Its short return lies against the standing web at the bar tacks.
            layer = np.sign(z)*.002
            centre = np.array([layer,.818,-.035])
            end = centre+np.array([side*.005,-.001,0])
            start = path[-1]
            path.extend(np.linspace(start,end,25)[1:])
            for angle in np.linspace(0,np.pi,13)[1:]:
                path.append(centre+[side*.005*np.cos(angle),-.001+.005*np.sin(angle),0])
            tail = path[-1]+.065*unit(start-end)
            path.extend(np.linspace(path[-1],tail,10)[1:])
            return path
        left,right = sling_half(-1),sling_half(1)
        ribbon(mesh,left[:0:-1]+right,.0254,OLIVE,np.array([0.,0.,1.]))
        for half_path in (left,right):
            end = half_path[-1]
            along = unit(end-half_path[-2])
            width = unit(np.array([0.,0.,1.])-along[2]*along)
            normal = unit(np.cross(along,width))
            for offset in (.009,.018,.027):
                mid = end-offset*along
                for sign in (-1,1):
                    centre = mid+sign*.00125*normal
                    points = [mesh.addf(centre+x*width+y*along) for x,y in
                              ((-.011,-.0015),(.011,-.0015),(.011,.0015),(-.011,.0015))]
                    mesh.quad(points,r"acme_sked\data\seam_ca.paa",sign*normal,False,
                              [(.375,.5),(.5,.5),(.5,.625),(.375,.625)])
    # Closed oval with an offset gate and a knurled locking sleeve.
    metal=col(.24,.25,.25)
    for i in range(44):
        u=i*math.tau/44; v=(i+1)*math.tau/44
        def pt(a):return np.array([.006*np.sin(a),.849+.031*np.cos(a),-.035+.018*np.sin(a)])
        a,b=pt(u),pt(v); tangent=unit(b-a); right=unit(np.cross(tangent,[1,0,0]));up=np.cross(right,tangent)
        radius=.0054 if 1.0<u<2.1 else .0035
        for j in range(8):
            normals=[math.cos(t)*right+math.sin(t)*up for t in (j*math.tau/8,(j+1)*math.tau/8)]
            face=[mesh.addf(p+radius*n) for p,n in ((a,normals[0]),(a,normals[1]),(b,normals[1]),(b,normals[0]))]
            mesh.quad(face,metal,sum(normals),True)
    # Same black drag strap as the deployed tow, secured at belt number two.
    grip_z=.140
    tied_height=top(0,grip_z)+.026
    for side in (-1,1):
        origin=curl(np.array([[side*.08,.002,.998]]))[0][0]
        tie=np.array([side*.007,tied_height,grip_z])
        path=fit.taut_span(origin,tie,.029,np.linspace(0,1,42),lambda x,z:top(x,z)+.012)
        ribbon(mesh,path,.029,BLACK,np.array([1.,0.,0.]))
    t=np.linspace(-.5,math.tau+.8,32)
    knot=[(.017*math.sin(q),tied_height+.009*math.cos(q),grip_z+.016*math.sin(2*q)) for q in t]
    knot.extend([(.034,tied_height-.003,grip_z-.016),(.063,tied_height-.004,grip_z-.033)])
    ribbon(mesh,knot,.023,BLACK,np.array([1.,.25,.3]))
    write(ROOT/("sked_slings_"+("covered" if covered else "bare")+".p3d"),[mesh.level(1,RES_PROPS)])


if __name__=="__main__":
    hood()
    rig(False)
    rig(True)

