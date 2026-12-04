"""Refine the four-corner authoring cage for close views at the SKED eyelets.

Preserve the original cage as the next visual LOD so the fitted-harness tools
can still work from its rings and the original buckle assemblies.
"""
from pathlib import Path
from struct import pack, unpack_from
import numpy as np
from build_sked_strap_hpmk import components

ROOT = Path(__file__).resolve().parents[1]/"addons/acme_sked"


def lod(data, start):
    nv,nn,nf=unpack_from("<3I",data,start+12)
    p=start+28
    pts=[unpack_from("<3fI",data,p+16*i) for i in range(nv)]
    p+=16*nv
    normals=[unpack_from("<3f",data,p+12*i) for i in range(nn)]
    p+=12*nn
    faces=[]
    for _ in range(nf):
        count=unpack_from("<I",data,p)[0]
        vs=[unpack_from("<IIff",data,p+4+16*j) for j in range(count)]
        a=data.index(0,p+72)
        b=data.index(0,a+1)
        faces.append((vs,unpack_from("<I",data,p+68)[0],data[p+72:a],data[a+1:b]))
        p=b+1
    assert data[p:p+4]==b"TAGG"
    p+=4
    tags=[]
    while True:
        e=data.index(0,p+1)
        n=unpack_from("<I",data,e+1)[0]
        name=data[p+1:e]
        tags.append((data[p],name,data[e+5:e+5+n]))
        p=e+5+n
        if name==b"#EndOfFile#":
            break
    return pts,normals,faces,tags,p+4


def point_ids(piece):
    return sorted({v[0] for f in piece for v in f[0]})


def refine(data, eye_centres, model):
    pts,normals,faces,tags,end=lod(data,12)
    if any(tag==b"lp_detail" for _,tag,_ in tags):
        return data
    xyz=np.array(pts)[:,:3]
    groups=components(faces)
    # Locate the side rail on the empty deck and lay the last 30 mm of
    # each thigh tab flat onto it, tapering the displacement into the belt.
    if model=="sked_open":
        rail=xyz[point_ids(groups[1])].reshape(-1,4,3).mean(1)
        for group in (groups[10],groups[13]):
            ids=np.array(point_ids(group)).reshape(-1,4)
            start=xyz[ids[0]].mean(0)
            contact=rail[np.argmin(np.linalg.norm(rail-start,axis=1))]
            for i,weight in enumerate((1,.85,.5,.2)):
                for idx in ids[i]:
                    delta=(contact-start+[0,.002,0])*weight
                    xyz[idx]+=delta
                    pts[idx]=(*xyz[idx],pts[idx][3])
    joint_faces = []
    appended=[]
    replacements={}
    eyes=np.asarray(eye_centres)
    for group in groups:
        ids=point_ids(group)
        if b"web_co" not in group[0][2] or len(ids)%4 or len(group)!=len(ids)-2 or len(ids)<28:
            continue
        ids=np.array(ids).reshape(-1,4)
        r=xyz[ids]
        mid=r.mean(1)
        width=np.linalg.norm(r[:,1]-r[:,0],axis=1)
        nominal=np.percentile(width,85)
        distance=np.linalg.norm(mid[:,None]-eyes,axis=2).min(1)
        active=(distance<.034)&(width<nominal*.85)
        if not active.any():
            continue
        rows={}
        for k in range(len(r)):
            if not active[max(0,k-1):k+2].any():
                continue
            # Match the measured chord in the eye. Bending a strip of full
            # breadth around an arc produces this chord without losing cloth.
            ratio=min(1.,width[k]/nominal)
            angle=np.interp(ratio, np.sinc(np.linspace(2.75,0,256)/np.pi), np.linspace(2.75,0,256)) if active[k] else 0.
            normal=r[k,2]-r[k,1]
            normal/=max(np.linalg.norm(normal),1e-8)
            for a,b in [(0,1),(3,2)]:
                row=[ids[k,a]]
                for q in range(1,6):
                    t=q/6
                    scale=(np.sin((2*t-1)*angle)/np.sin(angle)+1)/2 if angle>.001 else t
                    depth=nominal*(np.cos((2*t-1)*angle)-np.cos(angle))/(2*angle) if angle>.001 else 0.
                    pos=r[k,a]+scale*(r[k,b]-r[k,a])+normal*depth
                    row.append(len(pts)); pts.append((*pos,pts[ids[k,a]][3]))
                    appended.append(int(ids[k,a if t<.5 else b]))
                row.append(ids[k,b]);rows[k,a]=row
        for k in range(len(r)-1):
            if not (active[k] or active[k+1]):
                continue
            for j,a in [(0,0),(1,3)]:
                face=group[4*k+j]
                v,flags,tex,mat=face
                if len(v)!=4 or set(x[0] for x in v)!={ids[k,a],ids[k+1,a],ids[k,1 if a==0 else 2],ids[k+1,1 if a==0 else 2]}:
                    continue
                uv={x[0]:np.asarray(x[2:]) for x in v}
                lo,hi=rows[k,a],rows[k+1,a]
                old_n=np.array(normals[v[0][1]])
                panels=[]
                for q in range(6):
                    ids4=[lo[q],lo[q+1],hi[q+1],hi[q]]
                    us=[uv[row[0]]+(uv[row[-1]]-uv[row[0]])*t/6 for row,t in ((lo,q),(lo,q+1),(hi,q+1),(hi,q))]
                    if v[0][0]!=lo[0]:
                        ids4=ids4[::-1];us=us[::-1]
                    p=np.array([pts[int(i)][:3] for i in ids4]); n=np.cross(p[1]-p[0],p[2]-p[0])
                    n/=max(np.linalg.norm(n),1e-12)
                    if n@old_n<0:n=-n
                    panels.append(([(i,len(normals),*u) for i,u in zip(ids4,us)],flags,tex,mat))
                    normals.append(tuple(n))
                replacements[id(face)]=panels
        for station, cap in ((0,group[-2]),(len(r)-1,group[-1])):
            if (station,0) not in rows:
                continue
            v,flags,tex,mat=cap
            if set(x[0] for x in v) != set(ids[station]):
                continue
            top,bottom=rows[station,0],rows[station,3]
            panels=[]
            for q in range(6):
                corners=[top[q],top[q+1],bottom[q+1],bottom[q]]
                positions=np.asarray([pts[i][:3] for i in corners])
                normal=np.cross(positions[1]-positions[0],positions[2]-positions[0])
                if normal @ normals[v[0][1]] < 0:
                    corners.reverse()
                panels.append(([(i,*v[0][1:]) for i in corners],flags,tex,mat))
            replacements[id(cap)]=panels
    if model=="sked_open":
        for group in (groups[10],groups[13]):
            ids=np.array(point_ids(group)).reshape(-1,4)
            # The stock two outer bar tacks frame the tab. Add the middle
            # reinforcement on the exposed top of its overlap with the rail.
            adjacent=xyz[ids[1:3,:2]]
            lift=np.array([0.,.00024,0.])
            vs=[]
            for t,u in ((.1,0),(.1,1),(.6,1),(.6,0)):
                edge=(1-t)*adjacent[0]+t*adjacent[1]
                pos=edge[0]+(.06+.88*u)*(edge[1]-edge[0])+lift
                vs.append((len(pts),group[4][0][0][1],.375+.125*u,.5+.125*(t>.2)))
                parent=ids[1,u]
                pts.append((*pos,pts[parent][3]))
                appended.append(parent)
            # Use the winding of the top face in this station.
            if np.cross(adjacent[0,1]-adjacent[0,0],adjacent[1,0]-adjacent[0,0])[1]>0:
                vs.reverse()
            joint_faces.append(((vs,group[4][1],b"acme_sked\\data\\seam_ca.paa",group[4][3]),faces.index(group[4])))
    if not replacements:
        return data
    # Original vertices on the two short sidewalls still form the selvages.
    outfaces=[];parents=[]
    for i,face in enumerate(faces):
        sub=replacements.get(id(face),[face])
        outfaces.extend(sub);parents.extend([i]*len(sub))
    for seam,parent in joint_faces:
        outfaces.append(seam)
        parents.append(parent)
    nv=len(xyz)
    b=bytearray(data[12:40])
    from struct import pack_into
    pack_into("<3I",b,12,len(pts),len(normals),len(outfaces))
    for p in pts:b.extend(pack("<3fI",*p))
    for n in normals:b.extend(pack("<3f",*n))
    for vs,flags,tex,mat in outfaces:
        b.extend(pack("<I",len(vs)))
        for v in vs+[(0,0,0,0)]*(4-len(vs)):b.extend(pack("<IIff",*v))
        b.extend(pack("<I",flags)+tex+b"\0"+mat+b"\0")
    b.extend(b"TAGG")
    def tag(on,name,payload):
        b.extend(bytes([on])+name+b"\0"+pack("<I",len(payload))+payload)
    for on,name,blob in tags:
        if name==b"#UVSet#":
            blob=blob[:4]+b"".join(pack("<ff",v[2],v[3]) for vs,*_ in outfaces for v in vs)
        elif not name.startswith(b"#"):
            assert len(blob)==nv+len(faces)
            blob=blob[:nv]+bytes(blob[i] for i in appended)+bytes(blob[nv+i] for i in parents)
        elif name==b"#EndOfFile#":
            tag(1,b"lp_detail",bytes(len(pts)+len(outfaces)))
        tag(on,name,blob)
    b.extend(pack("<f",0.0))
    orig=data[12:end-4]+pack("<f",.75)
    return data[:8]+pack("<I",unpack_from("<I",data,8)[0]+1)+b+orig+data[end:]


def main():
    for state in ("open","wrapped"):
        path=ROOT/f"sked_{state}.p3d"
        data=path.read_bytes()
        p,_,faces,tags,_=lod(data,12)
        if any(name==b"lp_detail" for _,name,_ in tags):
            continue
        xyz=np.array(p)[:,:3]
        eyes=[xyz[point_ids(c)].mean(0) for c in components(faces) if len(c)==144 and b"sked_co" in c[0][2]]
        assert len(eyes)>20
        path.write_bytes(refine(data,eyes,path.stem))


if __name__=="__main__":
    main()

