"""Talon carry bag, 2026-12-23 (mavis: the bag sat off the left shoulder with its straps dangling).
1. Both models: the two hip-belt wings that hung free 31 cm below the bag (to mid-thigh) are taken off (stowed).
2. talon_carry_bag.p3d (no backpack): the 10-degree slouch is taken out (its bottom swung 15 cm out past the left of
   his back) and the carrier moves 5 cm in toward the spine. Only what lies behind his back moves; the
   strap over his shoulder, down his chest and under his arm stays where it was fitted to the body scan.
python fixbag.py <in.p3d> <out.p3d> [--warp]"""
import sys, math, collections, numpy as np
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
def main(src, dst, do_warp):
    ver,lods,tail=mlod.read(src)
    for L in lods:
        if not L.points: continue
        T=to_torso([p[:3] for p in L.points])
        if L.faces:
            root=np.array(components(L)); used=collections.defaultdict(list)
            for fc in L.faces:
                for v in fc[1][:fc[0]]: used[root[v[0]]].append(v[0])
            drop=set()
            for r,ids in used.items():
                q=T[ids,0]
                if q.min()>0.30 and q.max()>0.55: drop.add(r)
            n0=len(L.faces)
            L.faces=[fc for fc in L.faces if root[fc[1][0][0]] not in drop]
            print('lod %g: %d of %d faces dropped (%d pieces)'%(L.res, n0-len(L.faces), n0, len(drop)))
        if do_warp:
            w=weight(T[:,1]); W=to_file(warp(T,w))
            for p,q in zip(L.points,W): p[0],p[1],p[2]=map(float,q)
            if L.normals:
                nw=np.zeros(len(L.normals))
                for fc in L.faces:
                    for v in fc[1][:fc[0]]: nw[v[1]]=w[v[0]]
                N=vec_file(warp_vec(vec_torso([n for n in L.normals]),nw))
                for n,q in zip(L.normals,N): n[0],n[1],n[2]=map(float,q)
    mlod.write(dst,ver,lods,tail)
if __name__=='__main__':
    main(sys.argv[1], sys.argv[2], '--warp' in sys.argv)
