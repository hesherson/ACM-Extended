"""Place the wear atlas on the Talon II. Run once on the buckle-refitted meshes.
python tools/talon_contact_uv.py [--rig PATH]  (optional original authoring rig)
No changes to vertices, bones, face order or shadow, collision and memory levels.
"""
from pathlib import Path
import argparse
import struct
from math import atan2,pi
import numpy as np
from build_talon_knuckles import read,write,ADDON
from build_talon_buckles import FILES
DATA=b"acme_talon\\data\\talon_"
ATLAS=DATA+b"contact_co.paa"
def material(name):
    return DATA+name.encode()+b".rvmat"

def tube(q,collar):
    # Local distance on the shaft, azimuth around the handle. Unwrap the seam per face.
    angles=[atan2(y-118.6,abs(x)-256.75)/(2*pi)+.5 for x,y,z in q]
    if max(angles)-min(angles)>.5:
        angles=[a-1 if a>.5 else a for a in angles]
    for (x,y,z),a in zip(q,angles):
        r=np.hypot(abs(x)-256.75,y-118.6)
        if collar:
            yield 1060+7.2*(abs(z)-909)+.32*(r-23), 716+240*a
        else:
            yield 187+4.65*(abs(z)-974) + .14*(r-17) if abs(z)>974 else 187+(abs(z)-974), 606+324*a

def zone(q,level,foot_center=None):
    # ACIS P-0004 has a 20 x 32 mm contact flat and 9 mm corner radii.
    # The wear-detail input contains two reflected ground loops. After the
    # joint repair all four use 245 mm. The top return remains painted.
    x,y,z=q.mean(0)
    if 210<=abs(x)<=259 and 542<abs(z)<598 and q[:,1].min()<8 and y<13:
        n=(2 if x>0 else 0)+(1 if z>0 else 0)
        uv=[]
        side=np.ptp(q[:,0])<1.0
        if level<=2 and q[:,1].min()>3 and abs(abs(z)-570.4)<19 and not side:
            return
        for a,b,c in q:
            d=abs(a)-(foot_center if foot_center is not None else (225 if abs(x)<235 else 245))
            # A narrow continuation around the rolled edges. Side wear fades up the outside.
            if side:d+=np.sign(d)*min(3.7,max(0,b)*1.15)
            v=abs(c)-570.4
            if abs(v)>22:v+=np.sign(v)*min(4,max(0,b-5)*.38)
            uv.append((128+256*n+8.4*d,256+8*v))
        return 'contact',uv
    if 907<abs(z)<981 and np.min(np.abs(q[:,2]))>906 and abs(x)>227 and y>90:
        # The little green button and its brass seat occupy a separate patch.
        if 915<abs(z)<934 and np.max(np.abs(q[:,0]))<238 and q[:,1].min()>109 and q[:,1].max()<129:
            return
        return 'contact',list(tube(q,True))
    # Friction polish on the end plates of the spreaders, where the two leaves meet.
    if 595<abs(z)<627 and 49<y<80 and max(abs(q[:,0]))<56:
        return 'contact',[(1830+3.4*a,825+8.3*(b-64)+2.4*(abs(c)-611)) for a,b,c in q]

def enamel(q):
    # Exclude editor anchors. Fit coherent projection planes to the steelwork
    # instead of magnifying a postage-stamp area of the old hardware sheet.
    if np.ptp(q,axis=0).max()<.38:return
    x,y,z=q.mean(0)
    axis=np.abs(np.cross(q[1]-q[0],q[2]-q[0])).argmax()
    if axis==1 and abs(y-119)>21 and abs(x)>205:
        px,pz=(237.1,0) if abs(z)<80 else (276,495.1)
        if max(abs(abs(q[:,0])-px))<27 and max(abs(abs(q[:,2])-pz))<27:
            return 'enamel',[(1792+8.5*(abs(a)-px),256+8.5*(abs(c)-pz)) for a,b,c in q]
    # Faces on the same side of a moving part share phase. Never tile through the rivet patch.
    i,j=((2,1),(2,0),(0,1))[axis]
    if abs(x)>232 and np.ptp(q[:,2])>150:
        du,dv=2.72,7.
    else:
        du=min(7.6,1440/(np.ptp(q[:,i])+.1))
        dv=min(7.6,954/(np.ptp(q[:,j])+.1))
    uv=[]
    for k,scale,span in ((i,du,1480),(j,dv,996)):
        t=q[:,k]*scale
        origin=np.floor(t.min()/span)*span
        t=t-origin
        if t.max()>span:t-=t.max()-span
        uv.append(t+24)
    return 'enamel',list(zip(*uv))

def layout(L):
    pts=np.asarray(L['pts'])[:,:3]*1000
    table={'hw':[],'grip':[]}
    for vs,_,_,m in L['faces']:
        if m not in (material('hw'),material('grip')):continue
        tag='hw' if m==material('hw') else 'grip'
        q=pts[[v[0] for v in vs]]
        change=zone(q,L['res']) if tag=='hw' else ('grip',list(tube(q,False)))
        if change is None and tag=='hw' and not (905<abs(q[:,2].mean())<985):
            change=enamel(q)
        table[tag].append((tuple(tuple(v[2:]) for v in vs),change))
    return table

def apply(L,table,folded=False):
    # The folded static export lacks 17 dummy hw faces in LOD 1. Match by
    # ordered corner UVs so paint stays attached as the parts rotate.
    import collections
    slots={}
    for tag in ('hw','grip'):
        slots[tag]=collections.defaultdict(collections.deque)
        for key,change in table[tag]:
            slots[tag][key].append(change)
    touched=collections.Counter()
    for face in L['faces']:
        vs,_,tex,m=face
        if m==material('buckle'):
            change=('buckle',[(1536+(u-.636)*14800,320+(v-.826)*13750) for _,_,u,v in vs])
        elif m in (material('hw'),material('grip')):
            tag='hw' if m==material('hw') else 'grip'
            change=slots[tag][tuple(tuple(v[2:]) for v in vs)].popleft()
        elif m.endswith(b'\\wlc.rvmat') and (folded or max(abs(L['pts'][v[0]][2]) for v in vs)<.8):
            face[3]=material('rivet')
            touched['rivet']+=1
            continue
        else:continue
        if change is None:continue
        name,uv=change
        face[2:]=[DATA+b"enamel_co.paa" if name=="enamel" else ATLAS,material(name)]
        touched[name]+=1
        for v,(x,y) in zip(vs,uv):
            if name=='grip':y=min(1013,max(528,y))
            if name=='contact' and x>1024:y=min(1014,max(654,y))
            if not (0<x<2048 and 0<y<1024):raise ValueError((name,x,y,vs))
            v[2:]=[x/2048,y/1024]
    assert not any(item for g in slots.values() for dq in g.values() for item in dq)
    for tag in L['tags']:
        if tag[1]=='#UVSet#':
            assert tag[2][:4]==bytes(4)
            tag[2]=tag[2][:4]+b''.join(struct.pack('<ff',*v[2:]) for vs,*_ in L['faces'] for v in vs)
    return dict(touched)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rig',type=Path)
    rig=parser.parse_args().rig
    paths=[ADDON/(f+'.p3d') for f in FILES+['talon_fold_1','talon_fold_4']]+([rig] if rig else [])
    if any(ATLAS in p.read_bytes() for p in paths):
        raise SystemExit('Use the meshes before the contact UV pass.')
    reference={}
    for path in paths:
        version,lods=read(path)
        for L in lods:
            level=L['res']
            if level not in (1,2,3,4):continue
            folded=path.stem=='talon_folded'
            tab=reference[level] if folded else layout(L)
            if path.stem=='talon_open':reference[level]=tab
            print(path.name,level,apply(L,tab,folded),flush=True)
        write(path,version,lods)
if __name__=='__main__':main()

