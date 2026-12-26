"""Fold the two open SKED foot restraints onto the plastic apron.

All construction here is in mm. The first five stations and the detailed
pleat stay in the eye. The complete clip, wrap, stitching and heat-cut tail
move as one rigid unit. Only the loose web between them is reshaped.
"""
import numpy as np

from build_sked_folds import components, point_ids
from build_sked_strap_hpmk import geometric


def length(path):
    return np.r_[0.,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]


def unit(v):
    return v/np.linalg.norm(v)


def route(rings):
    old=rings.mean(1)
    sign=np.sign(old[0,0])
    left=sign<0
    # Aim the two loose clips in slightly different directions. Their
    # undersides lie on the flat part of the sheet, inboard of the feed.
    heading=-.32 if left else -.18
    theta=np.arctan2(heading*sign,-1.)-np.arctan2(*(old[-1]-old[38])[[0,2]])
    c,s=np.cos(theta),np.sin(theta)
    rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    radius=12. if left else 16.
    outer=132. if left else 117.
    slot=71. if left else 56.
    free=67. if left else 64.
    def centreline(turn):
        path=old.copy()
        # Roll over the upturned toe and descend onto the deck.
        x=abs(old[4,0])
        path[5:9]=[(sign*x,63,-1188),(sign*x,70,-1188),
                   (sign*x,74,-1182),(sign*x,74,-1171)]
        for i,t in enumerate(np.linspace(0,1,17)[1:],9):
            z=-1171+(turn+1171)*t
            h=np.interp(z,[-1171,-1145,-1110,-1080,-1050,-1015,-980],
                        [74,58,33,21,12,8,5.4])
            y=h+(8. if left else 13.)*np.sin(np.pi*np.clip((t-.57)/.32,0,1))**2
            a=x+(outer-x)*t*t*(3-2*t)+(6 if left else -4)*np.sin(2*np.pi*t)**2
            path[i]=(sign*a,y,z)
        # A rolled return, then a soft diagonal drop back to the buckle.
        for i,a in enumerate(np.linspace(0,np.pi,7)[1:],25):
            path[i]=(sign*(outer-5*(1-np.cos(a))),5.4+radius*(1-np.cos(a)),turn+radius*np.sin(a))
        for i,t in enumerate(np.linspace(0,1,9)[1:],31):
            u=t*t*(3-2*t)
            path[i]=(sign*((outer-10)*(1-u)+slot*u),5.4+2*radius*(1-u),turn-free*t)
        path[38:]=path[38]+(old[38:]-old[38])@rotation.T
        return path
    # The rolling point pays out precisely the available web. Do this
    # separately for each strap to keep the original adjustment and tail.
    stock=length(old)[-1]
    low,high=-880.,-720.
    for _ in range(36):
        turn=(low+high)/2
        path=centreline(turn)
        if length(path)[-1]<stock:low=turn
        else:high=turn
    assert abs(length(path)[-1]-stock)<.001
    offset=path[38]-rotation@old[38]
    out=rings.copy()
    out[38:]=rings[38:]@rotation.T+offset
    for i in range(5,38):
        tangent=unit(path[i+1]-path[i-1])
        w=np.array([-1.,0,0])
        if 9<=i<=23 or i>=31:
            w=unit(np.cross(tangent,[0,1,0]))*(1 if i<=23 else -1)
        n=unit(np.cross(tangent,w))
        w=unit(np.cross(n,tangent))
        out[i]=path[i]+np.outer([-14,14,14,-14],w)+np.outer([.9,.9,-.9,-.9],n)
    return out,rotation,offset


def stow(pts,ns,faces,level,plans):
    """Use corresponding stations at every visual LOD, including the coarsest mesh."""
    xyz=np.array(pts)[:,:3]*1000
    groups=components(faces)
    edits={}
    transform={}
    smooth={}
    for group in groups:
        ids=point_ids(group)
        cloud=xyz[ids]
        if cloud[:,2].min()>-1215:continue
        sign=int(np.sign(cloud[:,0].mean()))
        assert sign in (-1,1)
        main=cloud[:,2].max()>-1200
        if main and level==0:
            plans[sign]=route(cloud[:184].reshape(-1,4,3))
        web,rotation,offset=plans[sign]
        if main:
            sample=[range(46),range(46),
                    [0,1,2,3,4,5,6,7,9,12,15,18,21,24,26,28,30,33,36,38,41,45],
                    [0,1,2,3,4,6,8,12,17,21,24,27,30,34,38,41,45],
                    [0,1,2,4,7,16,24,30,45]][level]
            assert len(ids)==4*len(sample)+(50 if level==0 else 0)
            rows=np.array(ids[:4*len(sample)]).reshape(-1,4)
            dist=length(web.mean(1))
            for i,j in enumerate(sample):
                if j<=4:continue
                xyz[rows[i]]=web[j]
                if level==4 and j==45:
                    # Bridge the coarser plastic surface at the far clip.
                    xyz[rows[i],1]+=1.5
                for k in rows[i]:edits[k]=1.-dist[j]/300.
        else:
            # The medium detail buckle is one station farther down than
            # the close mesh. Register its axis to the same adjuster.
            is_tip=any(f[3].endswith(b'sked_seal.rvmat') for f in group)
            shift=np.zeros(3)
            if level==2 and not is_tip:shift=np.array([16*sign,-.8,26])
            xyz[ids]=(cloud+shift)@rotation.T+offset
            for k in ids:transform[k]=rotation
    new_normals={}
    for i,(vs,flags,tex,mat) in enumerate(faces):
        if vs[0][0] in transform:
            rot=transform[vs[0][0]]
            vs2=[]
            for j,n,u,v in vs:
                key=(n,int(np.sign(xyz[j,0])))
                if key not in new_normals:
                    new_normals[key]=len(ns)
                    ns.append(rot@ns[n])
                vs2.append((j,new_normals[key],u,v))
            faces[i]=(vs2,flags,tex,mat)
        elif any(j in edits for j,_,_,_ in vs):
            n=unit(geometric([xyz[j] for j,*_ in vs]))
            ni=len(ns)
            ns.append(n)
            faces[i]=([(j,ni,u,edits.get(j,v)) for j,_,u,v in vs],flags,tex,mat)
            if np.ptp([v[2] for v in vs])>.25 and np.ptp([v[3] for v in vs])>1e-6:
                for j,*_ in vs:smooth[j]=smooth.get(j,0)+n
    shared={}
    for j,n in smooth.items():
        shared[j]=len(ns)
        ns.append(unit(n))
    for i,(vs,*attr) in enumerate(faces):
        if any(j in edits for j,*_ in vs) and np.ptp([v[2] for v in vs])>.25 and np.ptp([v[3] for v in vs])>1e-6:
            faces[i]=([(j,shared[j],u,v) for j,_,u,v in vs],*attr)
    for j in (*edits,*transform):
        pts[j]=(*(.001*xyz[j]),pts[j][3])
    # Earlier simplification leaves unused vertices behind the apron in
    # the two middle distance meshes. Keep them out of the model bounds.
    used={v[0] for f in faces for v in f[0]}
    for j in np.flatnonzero(xyz[:,2]<-1215):
        assert j not in used
        pts[j]=(*(.001*plans[int(np.sign(xyz[j,0]))][0][-1,0]),pts[j][3])
    assert np.isfinite(ns).all()
