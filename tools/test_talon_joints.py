"""Talon joint tolerances in mm, carrier clearance and shared paint."""
from pathlib import Path
import sys, re
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).parent))
from talon_skid_joints import read,ADDON,FRAMES,STEEL
from talon_carrier_finish import ENAMEL

def xyz(L):
    return np.array(L['pts'])[:,:3]*1000

def mask(L,name):
    return np.frombuffer(next(b for _,n,b in L['tags'] if n==name),np.uint8,count=len(L['pts']))!=0

@pytest.mark.parametrize('name',FRAMES+('talon_folded',))
def test_joints(name):
    num=12 if name in ('talon_open','talon_folded') else 6 if name in ('talon_fold_1','talon_fold_4') else 0
    axes=0
    for L in read(ADDON/(name+'.p3d'))[1]:
        p=xyz(L)
        if 9e14<L['res']<1.1e15:
            for _,k,_ in L['tags']:
                if re.fullmatch(r'ax_sp[lr][14]_[wt]\d+',k):
                    q=p[mask(L,k)]
                    assert len(q)==2 and np.allclose(abs(q[:,[0,2]]),[245,610.4],atol=.001)
                    axes+=1
        if not num or L['res']>4:continue
        j=int(L['res'])-1
        nv=(140,100,42,36)[j]
        nf=(150,106,45,38)[j]
        assert all((t,m)==STEEL for vs,_,t,m in L['faces'][-num*nf:])
        pins=p[-num*nv:].reshape(num,nv,3)
        if name=='talon_folded':continue
        assert mask(L,'spreader')[-num*nv:].all()
        bones=np.array([mask(L,k)[-num*nv:] for _,k,_ in L['tags'] if re.fullmatch(r's?p[lr][14]',k)])
        assert (bones.sum(0)==1).all()
        assert (np.ptp(bones.astype(int).reshape(len(bones),num,nv),axis=2)==0).all()
        groups=set()
        for hinge,eye,link in pins.mean(1).reshape(-1,3,3):
            sx,sz=np.sign(eye[[0,2]])
            groups.add((sx,sz))
            assert np.allclose(hinge,[244.4*sx,81.5,570.4*sz],atol=.001)
            assert np.allclose(eye,[245*sx,64.5,610.4*sz],atol=.001)
            assert np.allclose(link,[9.99857*sx,64.5,611.33615*sz],atol=.001)
            if j:continue
            q=p[:-num*nv]*[sx,1,sz]
            q=q[(q[:,0]>0)&(q[:,2]>530)&(q[:,2]<625)]
            for axis,x,y,r,count in [(2,244.4,81.5,3,120),(1,245,610.4,4,120),(1,9.99857,611.33615,4,96)]:
                radius=np.linalg.norm(q[:,[0,3-axis]]-[x,y],axis=1)
                assert sum(abs(radius-r)<.02)==count
        assert len(groups)==num//3
    if name!='talon_folded':assert axes==52

def test_carrier_fit():
    deck=read(ADDON/'talon_open.p3d')[1][0]
    levels=read(ADDON/'carrier/wheel_carrier.p3d')[1]
    carrier=levels[0]
    memory=next(l for l in levels if 9e14 < l['res'] < 1.1e15)
    seat=xyz(memory)[mask(memory,'rail_seat')].mean(axis=0)
    # fn_cartSeat lowers the deck origin 119 mm from the rail centre.
    origin=seat-[0,119,0]
    # Separating axes in the YZ plane include the diagonal chassis braces.
    # Maximum gap over unit projections bounds the true distance from below.
    angles=np.arange(0,180,10)*np.pi/180
    dirs=np.vstack([[1,0,0],np.stack([angles*0,np.cos(angles),np.sin(angles)],axis=1)])
    def intervals(L,p,selected):
        faces=np.array([[v[0] for v in vs]+[vs[0][0]]*(4-len(vs)) for vs,*_ in L['faces']])
        q=(p@dirs.T)[faces[selected[faces].any(axis=1)]]
        return q.min(1),q.max(1)
    a,b=intervals(deck,xyz(deck)*[-1,1,-1]+origin,mask(deck,'spreader'))
    c,d=intervals(carrier,xyz(carrier),~mask(carrier,'folded_frame'))
    # Limit the search to a 30 mm envelope around the deployed hardware.
    keep=np.all((d>=a.min(0)-30)&(c<=b.max(0)+30),axis=1)
    c,d=c[keep],d[keep]
    gaps=[30.]
    for lo,hi in zip(a,b):
        gaps.append(np.maximum(lo-d,c-hi).max(axis=1).min())
    print('Mounted spreader clearance >= %.3f mm'%min(gaps))
    assert min(gaps)>15

@pytest.mark.parametrize('name',['wheel_case','wheel_carrier'])
def test_matching_paint(name):
    for L in read(ADDON/('carrier/'+name+'.p3d'))[1]:
        if L['res']>=100:continue
        painted=[vs for vs,_,t,m in L['faces'] if (t,m)==ENAMEL]
        assert painted and all(0<u<.74 and 0<v<1 for vs in painted for _,_,u,v in vs)
        assert not any(m.endswith(b'wlc.rvmat') and all(u<.5 and v<.5 for _,_,u,v in vs) for vs,_,_,m in L['faces'])

def test_folded_bores():
    from talon_skid_joints import kabsch,FOLDED_SHIFT
    opened=xyz(read(ADDON/'talon_open.p3d')[1][0])
    folded=xyz(read(ADDON/'talon_folded.p3d')[1][0])
    # Use the original bore vertices as witnesses. A folded part may rotate
    # about the pin, but its bore should stay concentric along the full shaft.
    for i,(a,b) in enumerate(zip(opened[-1680:].reshape(-1,140,3),folded[-1680:].reshape(-1,140,3))):
        R,_=kabsch(a,b)
        axis,radius,half,count=((2,3,25,120),(1,4,12.5,120),(1,4,12.5,96))[i%3]
        d=opened[:-1680]-a.mean(0)
        distance=np.linalg.norm(np.delete(d,axis,1),axis=1)
        ids=np.flatnonzero((abs(d[:,axis])<half+.1)&(abs(distance-radius)<.02))
        assert len(ids)==count
        q=(folded[ids+FOLDED_SHIFT[1]]-b.mean(0))@R
        assert np.max(abs(q[:,axis]))<half+.01
        assert np.max(abs(np.linalg.norm(np.delete(q,axis,1),axis=1)-radius))<.02
