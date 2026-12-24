"""Share Talon II enamel on the NAR carrier, including the frame in its case.
python tools/talon_carrier_finish.py remaps existing models and builds the
non-painted regions. Does not change the wheel, clamp or folding selections.
"""
from pathlib import Path
import tempfile
import numpy as np
from build_talon_knuckles import ADDON,read,write
from talon_contact_uv import material
ROOT=ADDON/'carrier'
PREFIX='acme_talon\\carrier\\data\\'
ENAMEL=(b'acme_talon\\data\\talon_enamel_co.paa',material('enamel'))

def finish(path):
    """Reproject only the original olive quadrant. Horizontal and vertical
    rails have the long axis along U. Keep clear of the separate hinge patch."""
    version,lods=read(path)
    changed=False
    for L in lods:
        if L['res']>=100:continue
        count=0
        p=np.array(L['pts'])[:,:3]*1000
        for face in L['faces']:
            vs,fl,t,m=face
            if m!=(PREFIX+'wlc.rvmat').encode() or not all(0<=u<.5 and 0<=v<.5 for _,_,u,v in vs):
                continue
            q=p[[v[0] for v in vs]]
            # Two orthogonal axes on the face. Select a stable world projection
            # to avoid stretching fine wear over the short sides of the posts.
            axis=np.abs(np.cross(q[1]-q[0],q[2]-q[0])).argmax()
            i,j=((2,1),(2,0),(0,1))[axis]
            if np.ptp(q[:,j])>np.ptp(q[:,i]):i,j=j,i
            scale=min(7.6,1432/(np.ptp(q[:,i])+.1),949/(np.ptp(q[:,j])+.1))
            uv=[]
            for k,span in ((i,1460),(j,974)):
                f=q[:,k]*scale
                f-=np.floor(f.min()/span)*span
                f-=max(0,f.max()-span)
                uv.append(f+24)
            for v,(u,w) in zip(vs,zip(*uv)):
                assert 0<u<1510 and 0<w<1024
                v[2:]=[u/2048,w/1024]
            face[2:]=ENAMEL
            count+=1
        assert not any(n=='#UVSet#' for _,n,b in L['tags'])
        print(path.name,L['res'],'painted polygons',count)
        changed|=count>0
    if changed:write(path,version,lods)

def wear(co,hgt,spec,gloss,region,blocks,rings):
    """Fine rubbed edges on clamps, rubber, tyre shoulders and webbing.
    Use an independent random stream. Keep labels, bolt shading and zinc
    intact, as the Talon hinge rivets use the metallic part of this atlas."""
    from talon_contact_materials import drags,bump,clip
    rng=np.random.default_rng(39511)
    for name,n,length in [('black',83,62),('grip',103,84),('tread',380,32),
                          ('wall',110,53),('web',176,27)]:
        ys,xs,shape=region(name)
        y,x=np.indices(shape,dtype=np.float32)
        a,b=shape
        fibre=name=='web'
        scratch=drags(shape,230+n,n,(6,length),np.pi/2 if fibre else .13,
                      .09 if fibre else .43,(.35,1.05))
        fine=rng.standard_normal(shape).astype('f')
        edge=clip(bump((x-9)/12)+bump((x-b+9)/12)+bump((y-9)/12)+bump((y-a+9)/12))
        if name=='black':
            rub=clip(.24*edge+.76*scratch)
            change=1.6*edge+scratch*(10+edge*12)
        elif name=='grip':
            rub=clip(.52*rings+.27*edge+.36*scratch)
            change=2.5*rub+scratch*12
        elif name=='tread':
            rub=clip(blocks*(.46+.09*fine+scratch))
            change=8*rub+scratch*6
        elif name=='wall':
            shoulder=bump((y-.86*a)/(.145*a))
            rub=clip(.38*shoulder+.65*scratch)
            change=4*rub+scratch*(6+7*shoulder)
        else:
            rub=clip(.36*edge+.44*scratch)
            change=rub*5+scratch*12
        co[ys,xs]+=(change+.38*fine)[...,None]
        hgt[ys,xs]+=.018*fine-.062*scratch
        spec[ys,xs]+=.062*rub+.006*fine
        gloss[ys,xs]+=.052*rub-.05*scratch
if __name__=='__main__':
    import wheeled_carrier_textures as P
    for name in ('wheel_carrier','wheel_case'):
        finish(ROOT/(name+'.p3d'))
    with tempfile.TemporaryDirectory() as tmp:
        P.build(ROOT/'data',PREFIX,png_dir=tmp,only={'wlc'})

