"""Repair the Talon II ground loops and complete all three spreader joints.

Run once on the Dec 15 wear-detail meshes with --rig <authoring MLOD>.
Coordinates are millimetres in the open model. ACIS TALON II P-0003 and
P-0004 share a 6 mm bore at |x|244.4, y81.5. P-0004 and P-0005 share an
8 mm bore at |x|245, |z|610.4. P-0006 in game uses the shorter centre link.
"""
from pathlib import Path
import argparse,re,struct
from collections import defaultdict
import numpy as np
from build_talon_knuckles import read,write,kabsch,ADDON
from talon_contact_uv import zone,ATLAS,material
STEEL=(b'acme_talon\\carrier\\data\\wlc_co.paa',material('rivet'))
EYE=np.array([245.,64.5,610.4])
FRAMES=('talon_open','talon_fold_1','talon_fold_2','talon_fold_3','talon_fold_4')
FOLDED_SHIFT={1:-1323,2:-1144,3:-920}

def groups(lod):
    p=np.array(lod['pts'])[:,:3]*1000
    tags={n:b for _,n,b in lod['tags']}
    if 'spreader' not in tags:return {}
    vertices=np.flatnonzero(np.frombuffer(tags['spreader'],np.uint8,count=len(p)))
    parents={i:i for i in vertices}
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    for vs,*_ in lod['faces']:
        if vs[0][0] in parents:
            for v in vs[1:]:parents[root(v[0])]=root(vs[0][0])
    components=defaultdict(list)
    for i in vertices:components[root(i)].append(i)
    result={}
    for index in components.values():
        ids=np.array(index)
        q=p[ids]; x,y,z=q.mean(0)
        kind='foot' if q[:,1].min()<15 else 'post' if y>90 else 'link' if len(ids)==8 else 'bar'
        key=(int(np.sign(x)),int(np.sign(z)),kind)
        assert key not in result,key
        result[key]=(ids,q)
    return result

def pin(L,centre,axis,r,length,level,transform,owner,newp,newf):
    # Chamfered, flush-set heads. A single shank spans the full joint.
    R,t=transform
    n=(14,10,7,6)[level-1]
    h=length/2
    if level<=2:
        rings=[(-h-2.1,.56*r),(-h-1.74,1.24*r),(-h-.84,1.51*r),(-h+.17,1.51*r),
               (-h+.17,.957*r),(h-.17,.957*r),(h-.17,1.51*r),(h+.84,1.51*r),
               (h+1.74,1.24*r),(h+2.1,.56*r)]
    else:
        rings=[(-h-1.65,.98*r),(-h-.55,1.51*r),(-h+.35,1.51*r),
               (h-.35,1.51*r),(h+.55,1.51*r),(h+1.65,.98*r)]
    a=np.eye(3)[axis];b=np.eye(3)[(axis+1)%3];c=np.cross(a,b)
    P,N,F=L['pts'],L['nrm'],L['faces']
    base=len(P)
    for depth,radius in rings:
        for j in range(n):
            angle=2*np.pi*j/n
            q=centre+a*depth+radius*(b*np.cos(angle)+c*np.sin(angle))
            P.append([*((R@q+t)/1000),0])
            newp.append(owner)
    def emit(indices):
        # MLOD polygons wind inward. The cylindrical walls are smooth across the seam.
        ids=[base+i for i in indices]
        v=np.array([P[i][:3] for i in ids])
        normal=np.cross(v[1]-v[0],v[2]-v[0]);normal/=np.linalg.norm(normal)
        ax=R@a;na=normal@ax
        vs=[]
        for i in ids:
            d=(np.array(P[i][:3])*1000-t)-R@centre
            radial=d-ax*(d@ax)
            normal_i=na*ax-np.sqrt(max(0,1-na*na))*radial/np.linalg.norm(radial)
            uv=(.87+.006*(d@(R@b)),.40+.006*(d@(R@c)))
            vs.append([i,len(N),*uv]);N.append(tuple(normal_i))
        F.append([vs,0,*STEEL]);newf.append(owner)
    for j in range(n):
        k=(j+1)%n
        for a0 in range(0,(len(rings)-1)*n,n):emit([a0+j,a0+n+j,a0+n+k,a0+k])
    last=(len(rings)-1)*n
    for j in range(1,n-1):
        emit([0,j,j+1]);emit([last,last+j+1,last+j])

def refit(L,model,reference=None):
    level=int(L['res'])
    pieces=reference if reference is not None else groups(L)
    if not pieces:return
    folded=reference is not None
    off=FOLDED_SHIFT[level] if folded else 0
    points=np.array(L['pts'])[:,:3]*1000
    p0=len(points);f0=len(L['faces'])
    mirrored={};soles={};newp=[];newf=[]
    transforms={}
    for key,(src,q) in pieces.items():
        ids=src+off
        R,t=kabsch(q,points[ids]) if folded else (np.eye(3),np.zeros(3))
        assert np.max(np.abs(q@R.T+t-points[ids]))<.01,(model,level,key)
        transforms[key]=(R,t)
    for sx,sz,kind in pieces:
        key=sx,sz,kind
        src,q=pieces[key];ids=src+off;q=q.copy()
        R,t=transforms[key]
        if kind=='foot':
            if abs(q[:,0].mean())<235:
                # Two diagonal loops were reflected about the inner cheek.
                q[:,0]=470*sx-q[:,0]
                reflection=R@np.diag([-1,1,1])@R.T
                mirrored.update({i:reflection for i in ids})
            q[:,1]=np.maximum(q[:,1],0)
            soles.update(zip(ids,q))
        if kind in ('bar','link'):
            if kind=='bar':
                # Preserve the centre link. Rotate the small end correction into the arm.
                f=np.clip((np.abs(q[:,0])-45)/182,0,1)
                q[:,2]-=sz*.99128*f
                q[:,0]+=sx*.00144*f
            if folded:
                # Move both the arm and its link when changing the rotation origin.
                oldR,oldt=transforms[sx,sz,'post']
                eye=EYE*[sx,1,sz]
                t=oldR@eye+oldt-R@eye
                transforms[key]=R,t
        for i,v in zip(ids,(q@R.T+t)/1000):
            L['pts'][i][:3]=list(v)
    normal_ids={}
    for vs,_,tex,mat in L['faces']:
        if vs[0][0] in mirrored:
            vs.reverse()
            for v in vs:
                A=mirrored[v[0]]
                k=(v[1],tuple(A.round(5).ravel()))
                if k not in normal_ids:
                    normal_ids[k]=len(L['nrm'])
                    L['nrm'].append(tuple(A@L['nrm'][v[1]]))
                v[1]=normal_ids[k]
    for face in L['faces']:
        vs=face[0]
        if vs[0][0] in soles:
            q=np.array([soles[v[0]] for v in vs])
            z=zone(q,level,foot_center=245)
            if z and z[0]=='contact':
                face[2:]=[ATLAS,material('contact')]
                for v,(x,y) in zip(vs,z[1]):
                    assert 0<x<1024 and 0<y<512
                    v[2:]=[x/2048,y/1024]
    # Parent the long pin to the pole and the two vertical pins to the arm.
    # Copy point and polygon selections from the exact components in this LOD.
    for sx,sz,part in sorted(pieces):
        if part!='foot':continue
        post=transforms[sx,sz,'post'];bar=transforms[sx,sz,'bar']
        body=int(pieces[sx,sz,'post'][0][0]+off)
        arm=int(pieces[sx,sz,'bar'][0][0]+off)
        pin(L,np.array([244.4*sx,81.5,570.4*sz]),2,3.,50.,level,post,body,newp,newf)
        pin(L,EYE*[sx,1,sz],1,4.,25.,level,bar,arm,newp,newf)
        pin(L,np.array([9.99857*sx,64.5,611.33615*sz]),1,4.,25.,level,bar,arm,newp,newf)
    assert len(newp)==len(L['pts'])-p0 and len(newf)==len(L['faces'])-f0
    owners=set(newp)
    faces={v[0]:j for j,(vs,*_) in enumerate(L['faces'][:f0]) for v in vs if v[0] in owners}
    for tag in L['tags']:
        _,key,b=tag
        if key=='#UVSet#':
            assert b[:4]==bytes(4)
            tag[2]=b[:4]+b''.join(struct.pack('<ff',*v[2:]) for vs,*_ in L['faces'] for v in vs)
        elif not key.startswith('#'):
            assert len(b)==p0+f0
            tag[2]=b[:p0]+bytes(b[i] for i in newp)+b[p0:]+bytes(b[p0+faces[i]] for i in newf)
    print(model,level,'loops',len(pieces)//4,'reflected',len(mirrored),'new faces',len(newf),flush=True)

def axes(L):
    seen=set()
    for _,name,b in L['tags']:
        if not re.fullmatch(r'ax_sp[lr][14]_[wt]\d+',name):continue
        for i in np.flatnonzero(np.frombuffer(b[:len(L['pts'])],np.uint8)):
            if i in seen:continue
            seen.add(i)
            x,y,z,_=L['pts'][i]
            assert abs(abs(x)-.248)<1e-5 and abs(abs(z)-.6109)<1e-5
            L['pts'][i][:3]=[np.sign(x)*.245,y,np.sign(z)*.6104]
    return len(seen)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rig',type=Path)
    opt=parser.parse_args()
    paths=[ADDON/(k+'.p3d') for k in FRAMES+('talon_folded',)]+([opt.rig] if opt.rig else [])
    refs={}
    for p in paths:
        version,lods=read(p)
        for L in lods:
            if L['res'] in (1,2,3,4):
                if p.stem=='talon_open':
                    refs[L['res']]=groups(L)
                    if not any(q[:,0].mean()>210 and q[:,0].mean()<235 and q[:,1].min()<1 for ids,q in refs[L['res']].values()):
                        raise ValueError('Use the pre-repair wear-detail source')
                refit(L,p.stem,refs[L['res']] if p.stem=='talon_folded' else None)
            elif 9e14<L['res']<1.1e15:
                print(p.name,'axis points',axes(L))
        write(p,version,lods)
if __name__=='__main__':main()

