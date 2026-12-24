import mlod, numpy as np, math
c,s=math.cos(math.radians(55)),math.sin(math.radians(55)); cy,cz=-0.04,-0.24
def to_torso(a):
    a=np.asarray(a,float); fp=a[:,1]-cy; lp=a[:,2]-cz
    return np.c_[a[:,0], fp*c - lp*s + cy, fp*s + lp*c + cz]
def components(L, weld=0.0):
    n=len(L.points); par=list(range(n))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for fc in L.faces:
        idx=[v[0] for v in fc[1][:fc[0]]]
        for i in idx[1:]:
            a,b=f(idx[0]),f(i)
            if a!=b: par[a]=b
    if weld>0:
        P=np.array([p[:3] for p in L.points]); key={}
        for i,p in enumerate(np.round(P/weld).astype(int)):
            k=tuple(p)
            if k in key:
                a,b=f(i),f(key[k]); 
                if a!=b: par[a]=b
            else: key[k]=i
    return [f(i) for i in range(n)]
