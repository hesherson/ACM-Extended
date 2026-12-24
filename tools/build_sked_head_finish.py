"""Finish the existing SKED head hardware after strap fitting and stitching.

Run once on the stock fitted MLODs. Each shell has its own local head angle.
Keep the moving tow web, fold bones and their original indices intact.
"""
import struct

import numpy as np
from PIL import Image
from build_sked_folds import components, point_ids
from build_sked_stitching import convert, DATA, ROOT
from build_talon_knuckles import read, write

FINISH = rb"acme_sked\data\head_eyes_co.paa"
MAT = rb"acme_sked\data\head_eyes.rvmat"
SHELLS = {"open":1031, "wrapped":864, "hoist_shell":858}


def textures():
    # Retain the authored UV islands for the rolled brass rim, zinc link and cord.
    y,x = np.mgrid[:1024,:1024]/1024
    r = np.hypot(x-.625,y-.125)
    grain = np.random.default_rng(55).normal(0,1.8,r.shape)
    polish = 30*np.exp(-((r-.108)/.013)**2) - 22*np.exp(-((r-.07)/.01)**2)
    braid = 3*np.cos(650*(x+y)) + 3*np.cos(580*(y-x))
    brass = y < .25
    metal = y < .50
    colour = np.where(brass[...,None], [107,78,35], [98,99,96])
    colour = np.where(metal[...,None], colour, [12,12,13])
    colour = colour + (grain+np.where(brass,polish,np.where(metal,0,braid)))[...,None]
    gloss = np.where(metal[...,None],[255,135,104],[255,32,52])
    for suffix,a in [('co',colour),('smdi',gloss)]:
        convert(Image.fromarray(a.clip(0,255).astype('uint8')),'head_eyes_'+suffix)
    base=(DATA/'eyes.rvmat').read_text()
    (DATA/'head_eyes.rvmat').write_text(base.replace('eyes_smdi','head_eyes_smdi'))


def unit(v):
    return v/np.linalg.norm(v)


def whipping(level,start,end):
    # Three turns snug against the little centre knot, tucked into the cord.
    axis=unit(end-start)
    left=np.array([1.,0,0])
    out=unit(np.cross(axis,left))
    a=np.linspace(0,6*np.pi,40)
    radius=np.minimum(1,np.minimum(a,a[-1]-a)/1.8)*4.4
    path=(start+end)/2+(a[:,None]-3*np.pi)*.57*axis
    path+=radius[:,None]*(np.cos(a[:,None])*left+np.sin(a[:,None])*out)
    for j,(p,t) in enumerate(zip(path,np.gradient(path,axis=0))):
        s=unit(np.cross(t,axis))
        v=unit(np.cross(t,s))
        ring=[]
        for k in range(6):
            normal=np.cos(k*np.pi/3)*s+np.sin(k*np.pi/3)*v
            ring.append([len(level['pts']),len(level['nrm']),.39+.001*j,.65+.006*k])
            level['pts'].append([*((p+1.78*normal)*.001),0])
            level['nrm'].append(normal)
        if j:
            for k in range(6):
                l=(k+1)%6
                level['faces'].append([[prev[l],prev[k],ring[k],ring[l]],0,FINISH,MAT])
        prev=ring


def fit(level,base):
    pts,faces=level['pts'],level['faces']
    if any(f[2]==FINISH for f in faces):return
    old_p,old_f=len(pts),len(faces)
    p=np.asarray(pts)[:,:3]*1000
    parts=list(components(faces))
    link=next(i for i,c in enumerate(parts) if len(c) in (448,168)
              and abs(p[point_ids(c),2].mean()-base-35)<12)
    eyes=[c for c in parts if c[0][2].endswith(b'eyes_co.paa') and
          abs(p[point_ids(c),0].mean())<110 and p[point_ids(c),2].mean()>base+75]
    assert len(eyes)==3
    for part in eyes+parts[link:link+6]:
        for f in part:
            f[2:]=[FINISH,MAT]
    # The two narrowing folds already turn around the bottom of the link.
    # Gather them just below the return. Move the box-X decals with the cloth.
    web=set()
    for vs,_,tex,_ in faces:
        if tex.endswith((b'sked_web_co.paa',b'head_stitch_ca.paa')):
            web.update(q[0] for q in vs if abs(p[q[0],0])<125 and base-120<p[q[0],2]<base+12)
    # Preserve the 0.75 authoring cage used for webbing lengths and fitting.
    for i in (web if level['res']==0 else ()):
        x,y,z=p[i]
        d=base-z
        side=np.sign(x)
        f=np.exp(-((d-26)/14)**2-((abs(x)-33)/29)**2)
        pts[i][0]-=.0048*side*f
        pts[i][1]+=.001*f*(5.8+2.8*np.sin((abs(x)-d)*.19))
    if level['res']==0:
        cord=p[point_ids(parts[link+3])]
        whipping(level,cord[cord[:,2].argsort()[:16]].mean(0),cord[cord[:,2].argsort()[-16:]].mean(0))
    for tag in level['tags']:
        _,name,data=tag
        if name=='#UVSet#':
            tag[2]=data[:4]+b''.join(struct.pack('<ff',*v[2:]) for vs,*_ in faces for v in vs)
        elif not name.startswith('#'):
            assert len(data)==old_p+old_f
            tag[2]=data[:old_p]+bytes(len(pts)-old_p)+data[old_p:]+bytes(len(faces)-old_f)


if __name__=='__main__':
    textures()
    for name,base in SHELLS.items():
        path=ROOT/('sked_'+name+'.p3d')
        ver,levels=read(path)
        for level in levels:
            if level['res']<=1:fit(level,base)
        write(path,ver,levels)
