"""Talon carry bag, 2026-12-23 (mavis: the bag sat off the left shoulder with its straps dangling).
1. Both models: the two hip-belt wings that hung free 31 cm below the bag (to mid-thigh) are taken off (stowed).
2. talon_carry_bag.p3d (no backpack): the 10-degree slouch is taken out (its bottom swung 15 cm out past the left of
   his back) and the carrier moves 5 cm in toward the spine. Only what lies behind his back moves; the
   strap over his shoulder, down his chest and under his arm stays where it was fitted to the body scan.
3. What no face uses any more (points, normals, sharp edges) goes from every level that has faces.

build_v10.py runs this on each model it writes. By hand:

    python fixbag.py <in.p3d> <out.p3d> [--warp]

Without --warp a fixed file may be run again (nothing more is found to remove). --warp needs the belt wings still on:
a file without them has been straightened already, and would be turned and moved a second time."""
import sys, math, struct, collections, numpy as np
import mlod
from comps import components
c,s=math.cos(math.radians(55)),math.sin(math.radians(55)); cy,cz=-0.04,-0.24
def to_torso(a):
    a=np.asarray(a,float); fp=a[:,1]-cy; lp=a[:,2]-cz
    return np.c_[a[:,0], fp*c - lp*s + cy, fp*s + lp*c + cz]
def to_file(t):
    t=np.asarray(t,float); f=t[:,1]-cy; l=t[:,2]-cz
    return np.c_[t[:,0], f*c + l*s + cy, -f*s + l*c + cz]
def vec_torso(v):
    v=np.asarray(v,float); return np.c_[v[:,0], v[:,1]*c - v[:,2]*s, v[:,1]*s + v[:,2]*c]
def vec_file(v):
    v=np.asarray(v,float); return np.c_[v[:,0], v[:,1]*c + v[:,2]*s, -v[:,1]*s + v[:,2]*c]
PSI, DZ, PIV = 10.0, 0.05, (-0.14, -0.09)
def weight(y): return np.clip((-0.10 - y) / 0.10, 0.0, 1.0)
def warp(T, w):
    r=np.radians(PSI)*w; x=T[:,0]-PIV[0]; z=T[:,2]-PIV[1]; out=T.copy()
    out[:,0]=x*np.cos(r)+z*np.sin(r)+PIV[0]; out[:,2]=z*np.cos(r)-x*np.sin(r)+PIV[1]-DZ*w
    return out
def warp_vec(V, w):
    r=np.radians(PSI)*w; out=V.copy()
    out[:,0]=V[:,0]*np.cos(r)+V[:,2]*np.sin(r); out[:,2]=V[:,2]*np.cos(r)-V[:,0]*np.sin(r)
    return out
def wing_faces(L):
    """Per face of a level: does it belong to a belt wing (a connected piece wholly below x 0.30, reaching 0.55)?"""
    x=np.array([p[0] for p in L.points],float)      # x runs down his spine, in the file as in the torso frame
    root=components(L); used=collections.defaultdict(set)
    for fc in L.faces: used[root[fc[1][0][0]]].update(v[0] for v in fc[1][:fc[0]])
    wing={r for r,ids in used.items() if x[list(ids)].min()>0.30 and x[list(ids)].max()>0.55}
    return np.array([root[fc[1][0][0]] in wing for fc in L.faces],bool), len(wing)
def shrink(L, keep):
    """Keep only the faces `keep` (a bool per face) of a level that has faces, and only the points and normals those
    faces use; everything the file stores per point, per face or per face corner follows. (Never for the memory
    level: its points belong to no face.)"""
    n_pts,n_faces=len(L.points),len(L.faces); sizes=[fc[0] for fc in L.faces]
    faces=[fc for fc,k in zip(L.faces,keep) if k]
    pts=sorted({v[0] for fc in faces for v in fc[1][:fc[0]]}); nrm=sorted({v[1] for fc in faces for v in fc[1][:fc[0]]})
    new_p={o:i for i,o in enumerate(pts)}; new_n={o:i for i,o in enumerate(nrm)}
    kept_faces=np.flatnonzero(keep); tags=[]
    for act,name,data in L.tags:
        if name=='#SharpEdges#':
            pairs=struct.unpack('<%dI'%(len(data)//4),data)
            data=b''.join(struct.pack('<II',new_p[a],new_p[b]) for a,b in zip(pairs[::2],pairs[1::2]) if a in new_p and b in new_p)
        elif name=='#UVSet#':                       # the set's number, then u and v of every corner of every face
            uv=np.frombuffer(data[4:],'<f4').reshape(-1,2); assert len(uv)==sum(sizes)
            data=data[:4]+uv[np.repeat(keep,sizes)].tobytes()
        elif name=='#Mass#': data=np.frombuffer(data,'<f4')[pts].tobytes()
        elif name=='#Animation#': data=data[:4]+np.frombuffer(data[4:],'<f4').reshape(n_pts,3)[pts].tobytes()
        elif name in ('#Property#','#EndOfFile#'): pass
        elif not name.startswith('#') or name in ('#Selected#','#Lock#','#Hide#'):    # a byte per point, then per face
            b=np.frombuffer(data,np.uint8); assert len(b)==n_pts+n_faces,(name,len(b))
            data=b[pts].tobytes()+b[n_pts+kept_faces].tobytes()
        else: raise SystemExit('fixbag: level %g holds %s, which it cannot renumber'%(L.res,name))
        tags.append([act,name,data])
    L.points=[L.points[i] for i in pts]; L.normals=[L.normals[i] for i in nrm]; L.tags=tags
    # (a triangle's fourth corner is padding: 0 stays 0)
    L.faces=[[nv,[[new_p[v[0]],new_n[v[1]],v[2],v[3]] if k<nv else [0,0,v[2],v[3]] for k,v in enumerate(vs)],fl,tex,mat]
             for nv,vs,fl,tex,mat in faces]
def main(src, dst, do_warp):
    ver,lods,tail=mlod.read(src)
    wings={id(L):wing_faces(L) for L in lods if L.faces}
    if do_warp and not any(n for _,n in wings.values()):
        raise SystemExit('fixbag: %s has no belt wings, so it is fixed already: --warp would turn and move it again'%src)
    for L in lods:
        if not L.points: continue
        if L.faces:
            wing,pieces=wings[id(L)]; was=len(L.points),len(L.normals),len(L.faces)
            shrink(L,~wing)
            print('lod %g: %d of %d faces dropped (%d pieces), %d of %d points, %d of %d normals'%(L.res,
                was[2]-len(L.faces),was[2],pieces,was[0]-len(L.points),was[0],was[1]-len(L.normals),was[1]))
        if do_warp:
            T=to_torso([p[:3] for p in L.points]); w=weight(T[:,1]); W=to_file(warp(T,w))
            for p,q in zip(L.points,W): p[0],p[1],p[2]=map(float,q)
            if L.normals:
                nw=np.zeros(len(L.normals))
                for fc in L.faces:
                    for v in fc[1][:fc[0]]: nw[v[1]]=w[v[0]]
                N=vec_file(warp_vec(vec_torso([n for n in L.normals]),nw))
                for n,q in zip(L.normals,N): n[0],n[1],n[2]=map(float,q)
    mlod.write(dst,ver,lods,tail)
if __name__=='__main__':
    files=[a for a in sys.argv[1:] if not a.startswith('--')]
    if len(files)!=2: raise SystemExit(__doc__)
    main(files[0], files[1], '--warp' in sys.argv)
