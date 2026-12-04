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


def seat_groin_tabs(pts, xyz, groups):
    """Lay the two folded ends of each thigh loop onto the upper rail face."""
    rail = xyz[np.asarray(point_ids(groups[1])).reshape(-1,4)]
    for group in groups:
        if b"web_co" not in group[0][2]:
            continue
        indices = point_ids(group)
        if len(indices) % 4 or len(indices) < 32:
            continue
        ids = np.array(indices).reshape(-1,4)
        ring = xyz[ids].copy()
        mid = ring.mean(1)
        if not (.16 < mid[0,2] < .21 and .095 < mid[-1,2] < .14 and abs(mid[0,0]) > .30):
            continue
        side = np.sign(mid[0,0])
        # Project onto the sloping rail at the same fore/aft station.
        def rail_top(x,z):
            band = rail[np.argmin(np.abs(rail.mean(1)[:,2]-z) + (side*rail.mean(1)[:,0]<.25)*10)]
            pair = band[:2][np.argsort(band[:2,0])]
            return np.interp(x,pair[:,0],pair[:,1]), band.mean(0)[0]
        extension = max(0.,abs(rail_top(*mid[-1,[0,2]])[1])+.014-abs(mid[-1,0]))
        if extension < .00002:
            continue
        for k in range(len(ids)):
            progress = np.clip((abs(mid[k,0])-.192)/(.260-.192),0,1) if k > len(ids)*.71 else 0.
            for j, idx in enumerate(ids[k]):
                pos=ring[k,j].copy()
                pos[0] += side*extension*progress
                height, centre = rail_top(pos[0],pos[2])
                shoulder=np.clip((side*(pos[0]-centre)+.035)/.012,0,1)
                surface=height+.00025+(.0018 if j<2 else 0.)
                pos[1] += shoulder*max(0.,surface-pos[1])
                xyz[idx] = pos
                pts[idx] = (*pos,pts[idx][3])
        # Relocate both existing pairs of bar tacks onto the actual overlaps.
        for piece in groups:
            if len(piece)!=1 or b"seam_ca" not in piece[0][2]:
                continue
            verts=point_ids(piece)
            centre=xyz[verts].mean(0)
            approach,station = (0,0) if abs(centre[2]-.185)<.009 else (-1,.115)
            if side*centre[0]<0:
                continue
            if not ((approach==0 and .302<abs(centre[0])<.33) or
                    (approach==-1 and abs(centre[2]-station)<.005 and .208<abs(centre[0])<.228)):
                continue
            # Both rows sit between the inner and outer edges of the rail.
            x=rail_top(*centre[[0,2]])[1]+side*(.007 if abs(centre[0])>(.315 if approach==0 else .218) else -.006)
            i = (np.arange(len(ids))<len(ids)//2) if approach==0 else np.arange(len(ids))>len(ids)*.71
            path=xyz[ids[i],:][:,:2].mean(1)
            order=np.argsort(path[:,0])
            for idx in verts:
                pos=xyz[idx].copy()
                pos[0]+=x-centre[0]
                pos[1]=np.interp(pos[0],path[order,0],path[order,1])+.00035
                xyz[idx]=pos
                pts[idx]=(*pos,pts[idx][3])


def same_winding(face, cycle):
    order=[v[0] for v in face]
    return order[(order.index(cycle[0])+1)%len(order)] == cycle[1]


def skin_clearance(pts, xyz, groups, eyes, axes, bores, appended):
    """Conform both selvages to the curved sheet, preserving through-bore stations."""
    tri=np.array([[xyz[v[k][0]] for k in (0,i,i+1)]
                  for v,*_ in groups[0] for i in range(1,len(v)-1)])
    lo,hi=tri.min(1),tri.max(1)
    from collections import defaultdict
    children=defaultdict(list)
    for i,parent in enumerate(appended,len(xyz)):
        children[parent].append(i)
    for eye,axis,bore in zip(eyes,axes,bores):
        if axis @ [-eye[0],.35,0] < 0:
            axis=-axis
        nearby=tri[((lo<eye+.12)&(hi>eye-.12)).all(1)]
        a,b,c=nearby.transpose(1,0,2)
        ab=b-a;ac=c-a
        h=np.cross(np.broadcast_to(axis,ac.shape),ac)
        det=(ab*h).sum(1)
        det[abs(det)<1e-10]=np.nan
        def hits(pos):
            delta=pos-a
            u=(delta*h).sum(1)/det
            q=np.cross(delta,ab)
            v=(q@axis)/det
            d=(ac*q).sum(1)/det
            return d[(u>=0)&(v>=0)&(u+v<=1)&(abs(d)<.055)]
        for j,group in enumerate(groups):
            tow = len(group)>100 and b"web_co" in group[0][2] and xyz[point_ids(group),2].max()>2.
            if j != 1 and not tow:
                continue
            rings=np.asarray(point_ids(group)).reshape(-1,4)
            mids=xyz[rings].mean(1)
            lengths=np.linalg.norm(mids-eye,axis=1)
            nearest=np.linalg.norm(mids[:,None]-eyes,axis=2).argmin(1)
            own=np.linalg.norm(eyes-eye,axis=1).argmin()
            for k in np.flatnonzero((lengths<.09)&(nearest==own)):
                # The continuous rail doubles under the shell edge, enters
                # the shoulder eye, then returns beneath the shell at the shin.
                station=min(k,len(rings)-1-k)
                side=-1 if 69<=station<=76 or 167<=station<=175 else 1
                throat=station in (75,76,77,78,165,166,167,168) and not tow
                if tow:
                    side=1
                    throat=k<=1
                for parent in rings[k]:
                    for idx in [parent,*children[parent]]:
                        pos=np.array(pts[idx][:3])
                        if throat:
                            height=(pos-eye)@axis
                            radial=pos-eye-height*axis
                            radial*=min(1.,.80*bore/max(np.linalg.norm(radial),1e-9))
                            if station in (75,78,165,168) or (tow and k==1):
                                height=side*max(side*height,.006)
                            pos=eye+radial+height*axis
                            pts[idx]=(*pos,pts[idx][3])
                            continue
                        ds=hits(pos)
                        if not len(ds):
                            continue
                        # Protect the entire two-millimetre skin, keeping the
                        # authored thickness between the broad surfaces.
                        dz=side*(pos-mids[k])@axis
                        margin=.0025+max(-.001,min(.001,dz))
                        correction=max(0.,max(side*ds)+margin)
                        if correction>0:
                            pos+=axis*side*correction
                            pts[idx]=(*pos,pts[idx][3])


def refine(data, model):
    pts,normals,faces,tags,end=lod(data,12)
    if any(tag==b"lp_detail" for _,tag,_ in tags):
        return data
    xyz=np.array(pts)[:,:3]
    groups=components(faces)
    if model == "sked_open":
        seat_groin_tabs(pts, xyz, groups)
    appended=[]
    replacements={}
    fittings=[xyz[point_ids(g)] for g in groups if len(g)==144 and
              g[0][2].endswith((b"sked_co.paa",b"eyes_co.paa"))]
    eyes=np.array([p.mean(0) for p in fittings])
    axes=[]; bores=[]; lips=[]
    for eye, cloud in zip(eyes,fittings):
        plane=np.linalg.svd(cloud-eye,full_matrices=False)[2][-1]
        height=(cloud-eye)@plane
        rad=np.linalg.norm(cloud-eye-height[:,None]*plane,axis=1)
        axes.append(plane); bores.append(rad.min()); lips.append(abs(height).max())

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
            eye = np.linalg.norm(eyes-mid[k],axis=1).argmin()
            axis,bore,lip=axes[eye],bores[eye],lips[eye]
            centre=eyes[eye]
            heights=(mid-centre)@axis
            plane_dist=np.linalg.norm(mid-centre-heights[:,None]*axis,axis=1)
            local=range(max(0,k-7),min(len(mid),k+8))
            throat=min(local,key=lambda i:np.linalg.norm(mid[i]-centre))
            # At each mouth follow the side of the sheet from which this
            # length enters. A return on the underside often hugs the flange.
            step=1 if k>=throat else -1
            branch=np.clip(throat+step*np.arange(1,5),0,len(mid)-1)
            sign=np.sign(heights[branch[np.argmax(np.abs(heights[branch]))]]) or 1
            if abs(heights[k])>lip and plane_dist[k]<bore:
                sign=np.sign(heights[k])
            def clear(pos):
                diff=pos-centre
                h=diff@axis
                radial=diff-h*axis
                distance=np.linalg.norm(radial)
                if plane_dist[k]<bore*.40:
                    return centre+h*axis+radial*min(1.,(bore-.0008)/max(distance,1e-8))
                # Around the bend the fabric clears the rolled metal lip,
                # then settles back onto the appropriate face of the deck.
                weight=np.clip((.043-plane_dist[k])/.014,0,1)
                lift=max(0.,lip+.0013-sign*h)
                return pos+axis*sign*lift*weight
            for a,b in [(0,1),(3,2)]:
                for corner in (a,b):
                    idx=ids[k,corner]
                    pts[idx]=(*clear(r[k,corner]),pts[idx][3])
                row=[ids[k,a]]
                for q in range(1,6):
                    t=q/6
                    scale=(np.sin((2*t-1)*angle)/np.sin(angle)+1)/2 if angle>.001 else t
                    depth=nominal*(np.cos((2*t-1)*angle)-np.cos(angle))/(2*angle) if angle>.001 else 0.
                    # A shallow concertina fits the throat. A single deep U
                    # would protrude through the shell on the approach.
                    depth=min(depth,.0035)
                    pos=clear(r[k,a]+scale*(r[k,b]-r[k,a])+normal*depth)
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
                    if not same_winding(v,[lo[0],lo[-1],hi[-1],hi[0]]):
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
                if not same_winding(v,list(ids[station])):
                    corners.reverse()
                panels.append(([(i,*v[0][1:]) for i in corners],flags,tex,mat))
            replacements[id(cap)]=panels
    if not replacements:
        return data
    skin_clearance(pts,xyz,groups,eyes,axes,bores,appended)
    # Original vertices on the two short sidewalls still form the selvages.
    outfaces=[];parents=[]
    for i,face in enumerate(faces):
        sub=replacements.get(id(face),[face])
        outfaces.extend(sub);parents.extend([i]*len(sub))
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
            tag(1,b"lp_eyelets",bytes(len(pts)+len(outfaces)))
            tag(1,b"lp_detail",bytes(len(pts)+len(outfaces)))
        tag(on,name,blob)
    b.extend(pack("<f",0.0))
    # The next detail level shares the native cage. Retain its topology for
    # the fitted-restraint tools and transfer every corrected selvage to it.
    orig=bytearray(data[12:end-4]+pack("<f",.75))
    for i,pt in enumerate(pts[:nv]):
        pack_into("<3fI",orig,28+16*i,*pt)
    return data[:8]+pack("<I",unpack_from("<I",data,8)[0]+1)+b+orig+data[end:]



def distant_web(data):
    """Use the same routed ribbon at distance. Simplify between fittings only."""
    from struct import pack_into
    end_near=lod(data,12)[4]
    hi,hn,hf,ht,start=lod(data,end_near)
    hp=np.array(hi)[:,:3]
    hg=components(hf)
    eyes=np.array([hp[point_ids(g)].mean(0) for g in hg if len(g)==144 and
                   g[0][2].endswith((b"eyes_co.paa",b"sked_co.paa"))])
    def ribbons(groups,xyz):
        for g in groups:
            ids=np.array(point_ids(g))
            if not g[0][2].endswith(b"web_co.paa") or len(ids)<24 or len(ids)%4 or len(g)!=len(ids)-2:
                continue
            rows=ids.reshape(-1,4)
            path=xyz[rows].mean(1)
            length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
            sample=np.stack([np.interp(np.linspace(0,length[-1],13),length,v) for v in path.T],axis=1)
            yield g,rows,path,sample
    source=list(ribbons(hg,hp))
    result=bytearray(data[:start])
    while start<len(data):
        pts,ns,faces,tags,end=lod(data,start)
        res=unpack_from("<f",data,end-4)[0]
        if res not in (1,2) or any(n==b"lp_far_fit" for _,n,_ in tags):
            result.extend(data[start:end]);start=end;continue
        xyz=np.array(pts)[:,:3]
        # Wrapped closures use separate fitted restraints.
        if not any(n==b"strap_pelvis" for _,n,_ in tags):
            seat_groin_tabs(pts,xyz,components(faces))
        count=len(pts)
        skip=set()
        added=[]
        inherited=[]
        # Coarse stock shells cap small bores and flatten the wrapped sidewall.
        # Preserve the original shell surface at each fitting, then cluster the
        # remaining surface separately on each face of the thin sheet.
        shell=hg[0]
        shell_ids=np.asarray(point_ids(shell))
        positions=hp[shell_ids]
        near=np.linalg.norm(positions[:,None]-eyes,axis=2).min(1)<.073
        normal_at=np.zeros_like(hp)
        for vs,*_ in shell:
            for i,n,_,_ in vs:
                normal_at[i]+=hn[n]
        normals_at=normal_at[shell_ids]
        normals_at/=np.maximum(1e-9,np.linalg.norm(normals_at,axis=1))[:,None]
        clusters={}
        lookup={}
        for ix,(idx,pt,normal) in enumerate(zip(shell_ids,positions,normals_at)):
            key=(int(idx),) if near[ix] else (*np.floor(pt/(.028*res)),*np.rint(normal*1.6))
            if key not in clusters:
                clusters[key]=len(pts)
                pts.append(hi[idx]);inherited.append(int(idx))
            lookup[idx]=clusters[key]
        skip.update(map(id,components(faces)[0]))
        for face in shell:
            vs,flags,tex,mat=face
            unique={}
            for idx,n,u,v in vs:
                key=lookup[idx]
                if key not in unique:
                    ns.append(hn[n]);unique[key]=(key,len(ns)-1,u,v)
            if len(unique)>=3:
                added.append(((list(unique.values()),flags,tex,mat),id(face)))
        for group,rows,path,profile in ribbons(components(faces),xyz):
            matches=[np.max(np.linalg.norm(samples-profile,axis=1)) for _,_,_,samples in source]
            j=int(np.argmin(matches))
            if matches[j]>(.24 if source[j][0] is hg[1] else .10):
                continue
            g,rings,centres,_=source[j]
            near=np.linalg.norm(centres[:,None]-eyes,axis=2).min(1)
            if near.min()>.028:
                continue
            keep=np.flatnonzero((near<.09) | (np.arange(len(rings))%(3 if res==1 else 6)==0))
            keep=np.unique(np.r_[0,keep,len(rings)-1])
            skip.update(map(id,group))
            base=len(pts)
            for i in keep:
                for idx in rings[i]:
                    pts.append(hi[idx]);inherited.append(int(idx))
            for k,(left,right) in enumerate(zip(keep,keep[1:])):
                for edge in range(4):
                    v,flags,tex,mat=g[4*left+edge]
                    corners=[]
                    for idx,normal,u,w in v:
                        endrow,col=divmod(idx-int(rings[left,0]),4)
                        own=right-1 if endrow else left
                        old=g[4*own+edge][0]
                        cell=next(c for c in old if c[0]==rings[right if endrow else left,col])
                        ns.append(hn[cell[1]])
                        corners.append((base+(k+endrow)*4+col,len(ns)-1,cell[2],cell[3]))
                    added.append(((corners,flags,tex,mat),id(g[4*left+edge])))
            for k,i,cap in [(0,0,g[-2]),(len(keep)-1,-1,g[-1])]:
                v,flags,tex,mat=cap
                cs=[]
                for idx,normal,u,w in v:
                    ns.append(hn[normal]);cs.append((base+4*k+idx-int(rings[i,0]),len(ns)-1,u,w))
                added.append(((cs,flags,tex,mat),id(cap)))
        kept=[i for i,f in enumerate(faces) if id(f) not in skip]
        records=[faces[i] for i in kept]+[f for f,_ in added]
        b=bytearray(data[start:start+28])
        pack_into("<3I",b,12,len(pts),len(ns),len(records))
        for v in pts:b.extend(pack("<3fI",*v))
        for normal in ns:b.extend(pack("<3f",*normal))
        for vs,flags,tex,mat in records:
            b.extend(pack("<I",len(vs)))
            for v in vs+[(0,0,0,0)]*(4-len(vs)):b.extend(pack("<IIff",*v))
            b.extend(pack("<I",flags)+tex+b"\0"+mat+b"\0")
        b.extend(b"TAGG")
        htags={n:blob for _,n,blob in ht}
        refs={id(f):i for i,f in enumerate(hf)}
        for on,name,blob in tags:
            if name==b"#UVSet#":
                blob=blob[:4]+b"".join(pack("<ff",*v[2:]) for vs,*_ in records for v in vs)
            elif not name.startswith(b"#"):
                parent=htags.get(name,bytes(len(hi)+len(hf)))
                blob=(blob[:count]+bytes(parent[i] for i in inherited)+bytes(blob[count+i] for i in kept)
                      +bytes(parent[len(hi)+refs[f]] for _,f in added))
            elif name==b"#EndOfFile#":
                size=len(pts)+len(records)
                b.extend(b"\1lp_far_fit\0"+pack("<I",size)+bytes(size))
            b.extend(bytes([on])+name+b"\0"+pack("<I",len(blob))+blob)
        result.extend(b+data[end-4:end]);start=end
    return bytes(result)

def soft_band(values, start, stop, feather):
    """The plateau follows a run of webbing. Feather the offset into the next station."""
    t = np.clip(1 - np.maximum(start - values, values - stop) / feather, 0, 1)
    return t*t*(3 - 2*t)


def clear_web_spans(data, wrapped):
    """Fit the web between the bores, including the two sides of each sheet return."""
    from struct import pack_into
    points, _, faces, tags, cage_start = lod(data, 12)
    if any(name == b"lp_web_fit" for _, name, _ in tags):
        return data
    cage, _, cage_faces, _, _ = lod(data, cage_start)
    rows = np.asarray(point_ids(components(cage_faces)[1])).reshape(-1, 4)
    # Only the outside leaf of the doubled shoulder rail travels around this lip.
    outer_ids = rows[np.r_[70:74, len(rows)-74:len(rows)-70]].ravel()
    outer_points = {tuple(cage[i][:3]) for i in outer_ids}
    output = bytearray(data[:12])
    cursor = 12
    while cursor < len(data):
        points, _, faces, _, end = lod(data, cursor)
        resolution = unpack_from("<f", data, end-4)[0]
        if resolution > 2:
            output.extend(data[cursor:])
            break
        section = bytearray(data[cursor:end])
        original = np.asarray(points)[:, :3]
        xyz = original.copy()
        sewn = np.zeros(len(xyz), dtype=bool)
        for group in components(faces):
            ids = point_ids(group)
            fabric = group[0][2]
            vertices = xyz[ids]
            if (b"web_co" in fabric and np.ptp(vertices[:, 0]) > .09
                    and np.ptp(vertices[:, 2]) > .09 and abs(vertices[:, 0]).max() > .39
                    and abs(vertices[:, 2]).max() < .51):
                # Each side handle is one continuous loop. Align its cut ends across
                # the full 28 mm width even when their approach tangents differ.
                first, last = [np.array([v[0] for v in face[0]]) for face in group[-2:]]
                assert np.linalg.norm(xyz[first].mean(0)-xyz[last].mean(0)) < .0001
                matching = np.linalg.norm(xyz[first, None]-xyz[last], axis=2).argmin(1)
                assert len(set(matching)) == 4
                xyz[first] = xyz[last[matching]] = (xyz[first]+xyz[last[matching]])*.5
            is_eye = len(group) == 144 and fabric.endswith((b"eyes_co.paa", b"sked_co.paa"))
            if not is_eye and not any(name in fabric for name in (b"hdpe", b"badge", b"logo")):
                sewn[ids] = True

        # Apply each small fitting adjustment to the cloth, its seams and hardware
        # together. Axes in the source mesh are across (x), height (y), and length (z).
        fitted = xyz[sewn].copy()
        x, y, z = fitted.T.copy()
        across, side = abs(x), np.sign(x)
        if wrapped:
            hip = soft_band(z, -.14, .05, .10)*soft_band(across, .26, .30, .026)*soft_band(y, .035, .112, .04)
            shoulder = soft_band(z, .55, .67, .039)*soft_band(across, .20, .284, .04)*soft_band(y, .012, .085, .026)
            lip = (soft_band(z, .449, .492, .021)*soft_band(across, .281, .306, .014)
                   * soft_band(y, .085, .115, .012) * np.array([tuple(p) in outer_points for p in fitted]))
            grip = ((soft_band(z, .24, .25, .047) + soft_band(z, -.30, -.26, .046))
                    * soft_band(across, .237, .282, .019)*soft_band(y, .012, .05, .02))
            fitted[:, 0] += side*(-.006*hip - .006*shoulder + .009*lip - .006*grip)
            fitted[:, 1] += .003*hip + .0035*shoulder + .004*grip + .004*lip
            fitted[:, 1] += .015*soft_band(z, -.944, -.925, .035)*soft_band(across, .07, .12, .025)*soft_band(y, .345, .37, .025)
            fitted[:, 1] += .004*soft_band(z, 1.035, 1.059, .032)*soft_band(across, .06, .10, .015)
            if resolution >= 1:
                fitted[:, 1] += .008*soft_band(z, .54, .63, .05)*soft_band(across, 0, .27, .025)*soft_band(y, 0, .07, .03)
                fitted[:, 0] -= side*.007*soft_band(z, .22, .335, .055)*soft_band(across, .26, .295, .015)*soft_band(y, .05, .09, .025)
            nose = .86
        else:
            hip = soft_band(z, .045, .21, .065)*soft_band(across, .278, .35, .034)
            shin = soft_band(z, -.35, -.32, .035)*soft_band(across, .26, .30, .03)
            fitted[:, 1] += .0045*hip + .002*shin
            fitted[:, 1] += .007*soft_band(z, -1.22, -1.202, .025)*soft_band(across, .07, .12, .025)
            if resolution >= 1:
                fitted[:, 1] += .007*soft_band(z, .706, .86, .049)*soft_band(across, .18, .31, .04) + .003*shin
            nose = 1.031
        fitted[:, 1] += .004*soft_band(z, nose-.016, nose+.012, .029)*soft_band(across, 0, .035, .018)
        xyz[sewn] = fitted
        for i in np.flatnonzero(np.any(xyz != original, axis=1)):
            pack_into("<3f", section, 28+16*i, *xyz[i])
        if cursor == 12:
            pos = section.rindex(b"\x01#EndOfFile#\0")
            size = len(points) + len(faces)
            section[pos:pos] = b"\x01lp_web_fit\0" + pack("<I", size) + bytes(size)
        output.extend(section)
        cursor = end
    return bytes(output)


def main():
    for state in ("open","wrapped"):
        path=ROOT/f"sked_{state}.p3d"
        data=path.read_bytes()
        p,_,faces,tags,_=lod(data,12)
        if any(name==b"lp_eyelets" for _,name,_ in tags):
            path.write_bytes(clear_web_spans(distant_web(data), state == 'wrapped'))
            continue
        if any(name==b"lp_detail" for _,name,_ in tags):
            # The .75 LOD is the unmodified cage with the same selections.
            end=lod(data,12)[4]
            data=data[:8]+pack("<I",unpack_from("<I",data,8)[0]-1)+data[end:]
            p,_,faces,tags,_=lod(data,12)
        if state=="open":
            # Also seat the original cage and distant LODs. The close fold
            # builder reuses these vertex numbers for the upper and lower skins.
            from struct import pack_into
            raw=bytearray(data)
            cursor=12
            while cursor<len(raw):
                p,_,faces,_,end=lod(raw,cursor)
                if unpack_from("<f",raw,end-4)[0] < 10:
                    xyz=np.array(p)[:,:3]
                    seat_groin_tabs(p,xyz,components(faces))
                    for i,pt in enumerate(p):
                        pack_into("<3fI",raw,cursor+28+16*i,*pt)
                cursor=end
            data=bytes(raw)
            p,_,faces,_,_=lod(data,12)
        path.write_bytes(clear_web_spans(distant_web(refine(data,path.stem)), state == 'wrapped'))


if __name__=="__main__":
    main()

