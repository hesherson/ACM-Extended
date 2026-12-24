"""Pay web back through the open SKED adjusters. Run after the fitted straps.

Use the original folded sked_open.p3d as the argument for a fresh bake.
The two loose foot clips fold onto the deck. Fixed eyelets, sewn joints
and the tow system stay in place.
"""
import json
import sys
from pathlib import Path
from struct import pack, pack_into

import numpy as np

import sked_web_finish as seal
from build_sked_folds import ROOT, lod, components, point_ids
from build_sked_strap_hpmk import PROFILES, ROWS, EYE_ROWS, talon, geometric

# Main cage, fitted group/band, return, adjuster wrap, payout direction,
# and free intervals between fixed stitching, hardware and crossovers.
ROUTES = (
    (16,"chest",2,0,18,1, ((16,29),(43,56),(56,66))),
    (19,"belly",0,0,21,1, ((18,30),(44,57),(57,65))),
    (22,"knee",0,0,24,1, ((16,27),(41,52),(52,61))),
    (25,"feet",0,0,27,1, ((12,23),(37,49),(49,57))),
    (1,"feet",1,0,3,1, ((181,191),(191,198),(210,222))),
    (4,"chest",0,0,5,-1, ((9,16),(34,42))),
    (7,"chest",1,0,8,-1, ((9,16),(34,42))),
    (10,"pelvis",0,0,12,1, ((2,11),(11,19))),
    (13,"pelvis",0,1,15,1, ((3,10),(10,19))),
    (28,"feet",2,0,29,-1, ((12,22),(23,35))),
    (32,"feet",3,0,33,-1, ((13,25),(25,35))),
)


def distance(path):
    return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]


def stock(root=ROOT):
    profiles=json.loads(PROFILES.read_text())["straps"]
    for name,item in profiles.items():
        xyz=np.array(talon.read_lod0(root/name,pattern=True)[0])[:,:3]
        for b,band in enumerate(item["bands"]):
            line=xyz[slice(*band["points"])].reshape(2,ROWS,-1,3).mean((0,1))
            feed=distance(line)[-1]
            for a,z,i,side,route in item["anchors"]:
                if i!=b:continue
                count=ROWS if route.endswith("tab") else EYE_ROWS
                end=xyz[a:z].reshape(-1,2,count,3).mean((1,2))
                feed+=distance(np.vstack([line[0 if side<0 else -1],end]))[-1]
            tails=[distance(xyz[slice(*t["points"])].reshape(-1,4,3).mean(1))[-1]
                   for t in item["returns"] if t["band"]==b]
            for j,tail in enumerate(tails):
                yield (name[11:-9],b,j),(feed,tail)


def solve(length, target):
    lo,hi=0.,.25
    for _ in range(30):
        mid=(lo+hi)/2
        if length(mid)<target:lo=mid
        else:hi=mid
    assert abs(length(hi)-target)<1e-6
    return hi


def ripple(rings, zones, extra, index):
    centre=rings.mean(1)
    offsets=np.zeros_like(centre)
    for j,(a,b) in enumerate(zones):
        t=np.linspace(0,1,b-a+1)
        phase=np.sin(1.7*index+2.8*j)
        t+=.064*phase*np.sin(np.pi*t)
        # A soft lateral sweep on the deck, one raised fold with a
        # longer run down one side. Keep both ends of the interval fixed.
        arch=np.sin(t*np.pi)**2
        offsets[a:b+1,1]=arch*(.84+.32*phase)
        offsets[a:b+1,2]=arch*(.33*np.cos(np.pi*t)+.43*phase)
        if index in (28,32):
            offsets[a:b+1,0]=arch*np.sign(centre[a,0])*.65
    amp=solve(lambda a: distance(centre+a*offsets)[-1],distance(centre)[-1]+extra)
    result=rings+amp*offsets[:,None]
    # Rotate the narrow edge around the width axis to preserve cloth
    # thickness on steep slopes. Leave fitted stations completely alone.
    for k in np.flatnonzero(offsets[:,1]>.001):
        row=result[k]
        width=row[1]-row[0]
        normal=np.cross(result[k+1].mean(0)-result[k-1].mean(0),width)
        normal/=np.linalg.norm(normal)
        thick=row[3]-row[0]
        if normal@thick<0:normal=-normal
        row+=np.outer([-.5,-.5,.5,.5],normal*np.linalg.norm(thick)-thick)
    return result


def short_end(wrap,direction,length):
    # Start at the crown of the existing wrap and settle onto the feed.
    c=wrap.mean(1)
    p=wrap[2]
    along=(c[0]-c[-1])*direction
    along[1]=0.
    along/=np.linalg.norm(along)
    axis=p[1]-p[0]
    axis/=np.linalg.norm(axis)
    t=np.linspace(0.,1.,9)
    fall=.0057*np.sin(t*1.92)**2-.001*t**4
    drape=np.outer(t*t*.0025,axis)-np.outer(fall,[0,1,0])
    scale=solve(lambda a:distance(drape+np.outer(t*a,along))[-1],length)
    return seal.sealed(p+(drape+np.outer(t*scale,along))[:,None,:])


def add_end(pts,ns,faces,rings,template):
    base=len(pts)
    pts.extend([(*v,0) for v in rings.reshape(-1,3)])
    start=.5 if template[0][0][2]>.5 else 0.
    run=distance(rings.mean(1))
    def panel(keys,inside):
        corners=[(base+4*i+j,len(ns),start+(.03 if j in (0,3) else .47),run[i]/.30)
                 for i,j in keys]
        q=np.array([rings[i,j] for i,j in keys])
        n=geometric(q)
        if n@(q.mean(0)-inside)>0:
            corners.reverse()
            n=-n
        ns.append(n/np.linalg.norm(n))
        faces.append((corners,*template[1:]))
    for i in range(len(rings)-1):
        for j in range(4):
            l=(j+1)%4
            panel([(i,j),(i,l),(i+1,l),(i+1,j)],rings[i:i+2].mean((0,1)))
    for i,j in [(0,1),(len(rings)-1,len(rings)-2)]:
        panel([(i,k) for k in range(4)],rings[j].mean(0))
    seal.finish(faces,start>.25)


def layout(cage,groups):
    moves={}
    ends=[]
    fitted=dict(stock())
    for k,section,band,num,bar,direction,zones in ROUTES:
        feed,tail=fitted[section,band,num]
        strip=cage[point_ids(groups[k])].reshape(-1,4,3)
        wrap=cage[point_ids(groups[bar])].reshape(5,4,3)
        # Each adjuster keeps about one third of its cinched free end.
        tip=tail/3
        old=distance(strip.mean(1))
        # Only the transverse bands have identical endpoints on both
        # cages. The shin strap shares the long perimeter rail. Split
        # straps have different fixed portions, so conserve the adjustable
        # stock and pay the entire difference back to the loose side.
        if k in (16,19,22,25,1):
            length=old[-167]-old[166] if k==1 else old[-1]
            tip=min(tip,(feed+tail-length)*.58)
            extra=feed+tail-length-tip
        else:
            extra=tail-tip
        assert extra>0
        new=ripple(strip,zones,extra,k)
        uv=(old-distance(new.mean(1)))/.30
        for i in range(len(strip)):
            if np.max(abs(new[i]-strip[i]))>1e-7 or abs(uv[i])>1e-6:
                for p,q in zip(strip[i],new[i]):
                    moves[tuple(p)]=(q,uv[i])
        rings=short_end(wrap,direction,tip)
        ends.append((rings,groups[bar][0]))
        print(section,band,num,"cinched tip, loose tip, payout (mm)",
              np.round([tail*1000,tip*1000,extra*1000],1))
    return moves,ends


def bake(data):
    _,_,_,tags,cursor=lod(data,12)
    if any(name==b"lp_takeup" for _,name,_ in tags):
        raise ValueError("Use the original folded open model as input.")
    cage,_,faces,_,_=lod(data,cursor)
    moves,ends=layout(np.asarray(cage)[:,:3],components(faces))
    out=bytearray(data[:12])
    cursor=12
    from sked_foot_stow import stow
    plans={}
    for level in range(5):
        pts,ns,faces,tags,end=lod(data,cursor)
        nv,nf=len(pts),len(faces)
        changes={}
        for i,p in enumerate(pts):
            hit=moves.get(p[:3])
            if hit is None:continue
            q,dv=hit
            pts[i]=(*q,p[3])
            changes[i]=dv
        print("LOD",level,len(changes),"matched webbing vertices")
        smooth={}
        wide=[]
        for i,(vs,flags,tex,mat) in enumerate(faces):
            if not any(v[0] in changes for v in vs):continue
            n=geometric([pts[v[0]][:3] for v in vs])
            if np.linalg.norm(n)<1e-10:continue
            ns.append(n/np.linalg.norm(n))
            faces[i]=([(j,len(ns)-1,u,v+changes.get(j,0.)) for j,_,u,v in vs],flags,tex,mat)
            if np.ptp([v[2] for v in vs])>.25 and np.ptp([v[3] for v in vs])>1e-5:
                wide.append(i)
                for j,_,_,_ in vs:
                    smooth[j]=smooth.get(j,0.)+ns[-1]
        # Keep a hard selvage but share shading across the broad weave.
        normals={}
        for idx,n in smooth.items():
            if np.linalg.norm(n)>1e-9:
                normals[idx]=len(ns)
                ns.append(n/np.linalg.norm(n))
        for i in wide:
            vs,*rest=faces[i]
            faces[i]=([(j,normals.get(j,ni),u,v) for j,ni,u,v in vs],*rest)
        if level<4:
            for rings,template in ends:
                add_end(pts,ns,faces,rings,template)
        stow(pts,ns,faces,level,plans)
        head=bytearray(data[cursor:cursor+28])
        pack_into("<3I",head,12,len(pts),len(ns),len(faces))
        out.extend(head)
        for v in pts:out.extend(pack("<3fI",*v))
        for n in ns:out.extend(pack("<3f",*n))
        for vs,flags,tex,mat in faces:
            out.extend(pack("<I",len(vs)))
            for v in vs+[(0,0,0,0)]*(4-len(vs)):out.extend(pack("<IIff",*v))
            out.extend(pack("<I",flags)+tex+b"\0"+mat+b"\0")
        out.extend(b"TAGG")
        for on,name,blob in tags:
            if name==b"#UVSet#":
                blob=blob[:4]+b"".join(pack("<ff",*v[2:]) for vs,*_ in faces for v in vs)
            elif not name.startswith(b"#"):
                assert len(blob)==nv+nf
                blob=blob[:nv]+bytes(len(pts)-nv)+blob[nv:]+bytes(len(faces)-nf)
            elif name==b"#EndOfFile#":
                size=len(pts)+len(faces)
                out.extend(b"\1lp_takeup\0"+pack("<I",size)+bytes(size))
            out.extend(bytes([on])+name+b"\0"+pack("<I",len(blob))+blob)
        out.extend(data[end-4:end])
        cursor=end
    return bytes(out)+data[cursor:]


if __name__=="__main__":
    (ROOT/"sked_open.p3d").write_bytes(bake(Path(sys.argv[1]).read_bytes()))
