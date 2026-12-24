"""Final SKED and Talon harness pass. Supply the pre-pass source root.
Input is the tucked SKED, fitted arcs and post-knuckle Talon. Units mm.
"""
import sys
from pathlib import Path
from struct import pack
import numpy as np
from build_talon_knuckles import read,write
from build_talon_buckles import unit
from sked_clasps import aim_foot_clasp,tuck_edge,cut_band,buckle,thread,stopper,toe_bare,CLASP,WEB
from build_sked_folds import components,point_ids
from build_sked_loose import distance,stock


ROOT=Path(__file__).resolve().parents[1]
SKED=['open']+['strap_'+k+'_'+fit for fit in ('hpmk','bare') for k in ('chest','knee','belly','feet','pelvis')]
TALON=['open','fold_2','fold_3']+['strap_'+k+'_'+fit for fit in ('hpmk','bare') for k in ('chest','legs')]


class Scene:
    def __init__(self,L):
        self.L=L
        self.p=np.asarray(L['pts'])[:,:3]*1000
        self.g=components(L['faces'])
        self.omit=set()
        self.insert={}
        self.nv,self.nf=len(L['pts']),len(L['faces'])
        self.vertices=[]
        self.parents=[]
        self.refresh=set()

    def cloud(self,i):
        return self.p[point_ids(self.g[i])]

    def move(self,i,q):
        ids=point_ids(self.g[i])
        self.p[ids]=q
        self.refresh.update(id(f) for f in self.g[i])

    def delete(self,i):
        self.omit.update(id(f) for f in self.g[i])

    def emit(self,q,polys,mat,uv=None,owner=None,face_owner=None):
        L=self.L
        base=len(L['pts'])
        L['pts'].extend([[*(x*.001),0] for x in q])
        self.vertices.extend([owner]*len(q) if not isinstance(owner,list) else owner)
        self.parents.extend([face_owner]*len(polys))
        normals=[]
        around=[[] for _ in q]
        for poly in polys:
            a,b,c=q[poly[:3]]
            n=unit(np.cross(b-a,c-a))
            normals.append(n)
            for j in poly:around[j].append(n)
        for poly,n in zip(polys,normals):
            vs=[]
            for j in poly:
                smooth=unit(sum(k for k in around[j] if k@n>.62))
                vs.append([base+j,len(L['nrm']),*(uv[j] if uv is not None else (.5,.5))])
                L['nrm'].append(smooth)
            L['faces'].append([vs,0,*mat])

    def finish(self,ends=0):
        L=self.L
        for i,(p,t) in enumerate(zip(self.p,L['pts'])):t[:3]=p*.001
        for f in L['faces']:
            if id(f) in self.refresh:
                a,b,c=self.p[[v[0] for v in f[0][:3]]]
                n=unit(np.cross(b-a,c-a))
                for v in f[0]:v[1]=len(L['nrm'])
                L['nrm'].append(n)
        ix=[]
        for i,f in enumerate(L['faces'][:self.nf]):
            if id(f) in self.insert:ix.extend(self.insert[id(f)])
            elif id(f) not in self.omit:ix.append(i)
        used=set(ix)
        extra=[j for j in range(self.nf,len(L['faces'])) if j not in used]
        if ends:
            split=ix.index(self.insert.get(id(L['faces'][ends]),[ends])[0])
            ix=ix[:split]+extra+ix[split:]
        else:ix+=extra
        L['faces']=[L['faces'][i] for i in ix]
        for tag in L['tags']:
            _,key,d=tag
            if key=='#UVSet#':
                tag[2]=d[:4]+b''.join(pack('<ff',*v[2:]) for f in L['faces'] for v in f[0])
            elif not key.startswith('#'):
                assert len(d)==self.nv+self.nf
                vv=bytes(d[j] if j is not None else 0 for j in self.vertices)
                ff=d[self.nv:]+bytes(d[self.nv+j] if j is not None else 0 for j in self.parents)
                tag[2]=d[:self.nv]+vv+bytes(ff[j] for j in ix)
        assert np.isfinite(L['nrm']).all()

def bars(scene):
    axles=[]
    for i,part in enumerate(scene.g):
        if len(part)!=20 or not part[0][3].endswith(b'sked.rvmat'):continue
        q=scene.cloud(i)
        length=np.linalg.norm(q-q.mean(0),axis=1).max()*2
        if 31<length<54:axles.append(i)
    assert len(axles)%2==0
    return list(zip(axles[::2],axles[1::2]))

def cobra(scene,axle):
    # The tan harness uses 52 and 49.7 mm metal spindles. Keep the complete
    # assembly and its threaded web, including the original release tabs.
    q=scene.cloud(axle)
    return np.linalg.norm(q-q.mean(0),axis=1).max()*2>49


def paired(scene,indices,level,empty,name):
    for position,(ai,bi) in enumerate(indices):
        if cobra(scene,ai):continue
        a,b=scene.cloud(ai).mean(0),scene.cloud(bi).mean(0)
        z=np.linalg.svd(scene.cloud(ai)-a,full_matrices=False)[2][0]
        for j,part in enumerate(scene.g):
            if j in (ai,bi) or part[0][2]!=rb'acme_sked\data\sked_co.paa':continue
            if len(part) not in (128,32,120,30,6,8,20):continue
            if np.linalg.norm(scene.cloud(j).mean(0)-(a+b)*.5)<38:scene.delete(j)
        if empty and np.linalg.norm(a-b)<40:continue
        # Keep the actual threaded spindles. The caps are moulded in the
        # same dark material as the housing.
        for j in (ai,bi):
            for face in scene.g[j]:face[2:]=CLASP
        up=lay=None
        if not empty and np.linalg.norm(a-b)<40:up=unit([np.sign(a[0]),.7,1])
        if name=='strap_feet_hpmk' and position==0:
            # Seat the foot crossing on the curved boot crown. The boots rise
            # toward the toes there, so the clasp leans back with the strap.
            # Level, one corner of it went 5 mm into the blanket. Leaning
            # further (24 degrees), its free end left the pin askew.
            a=a+np.array([0.,-8.,0.])
            b=b+np.array([0.,9.,3.])
            z=unit(np.array([0.,-.25,1.]))
            lay=46.
        buckle(scene,a,b,z,level,keep_axles=True,up=up)
        if 'bare' in name:continue
        joints=[None,None] if empty else cut_band(scene,name,position,a,b)
        first=unit(b-a)
        normal=unit(np.cross(z,first))
        if normal@(up if up is not None else [0,1,0])<0:normal=-normal
        for idx,bar,d in [(ai,a,first),(bi,b,-first)]:
            wrap=min((j for j,g in enumerate(scene.g) if len(point_ids(g))==20 and g[0][2]==WEB[0]),
                     key=lambda j:np.linalg.norm(scene.cloud(j).mean(0)-bar))
            assert np.linalg.norm(scene.cloud(wrap).mean(0)-bar)<14
            tail=next((j for j,g in enumerate(scene.g) if g[-1][3].endswith(b'seal.rvmat')
                      and np.linalg.norm(scene.cloud(j)[:4].mean(0)-scene.cloud(idx).mean(0))<10),None)
            foot=None
            if not empty and np.linalg.norm(a-b)<40:
                sign=np.sign(bar[0])
                tail=None
                if idx==ai:
                    tail=74 if sign<0 else 75
                    band=scene.cloud(32 if sign<0 else 49).reshape(2,5,-1,3).mean((0,1))
                    foot=(band if sign<0 else band[::-1],sign,False)
            width=28 if np.linalg.norm(a-b)<40 else 45 if np.linalg.norm(a-b)>52 else 38
            # Fit both pins square to the moulding, including the insulated
            # feet where the two old pins were skewed on the curved surface.
            w=unit(np.cross(d,normal))
            pin=scene.cloud(idx)-scene.cloud(idx).mean(0)
            axis=np.linalg.svd(pin,full_matrices=False)[2][0]
            if axis@w<0:axis=-axis
            from build_litter_poses import turn
            scene.move(idx,pin@turn(axis,w).T+bar)
            thread(scene,bar,d,w,normal,width,wrap,tail,foot,joints[int(idx==bi)],lay)


def socket_path(sign):
    # Stations in the eye follow its measured normal. A 28 mm band fits
    # through the 15.2 mm opening as a curled section, then flattens.
    eye=np.array([sign*220.035,4.011,-690.137])
    axis=unit(np.array([-sign*.170,.985,.003]))
    root=[eye+d*axis for d in (-8,-5,0,5,8,11)]
    lead=np.array([[215,19,-691],[210,21,-692],[202,21,-694],[192,18,-697],
                   [179,13,-701],[165,9,-705],[151,7,-709],[137,7,-713],[125,8,-718],
                   [114,10,-724],[104,11,-731],[96,10,-739],[89,9,-748],[83,8,-757],[77,8,-766]],float)
    if sign>0:
        lead[:,2]+=np.linspace(0,9,len(lead))
        lead[:,1]+=3*np.sin(np.linspace(0,np.pi,len(lead)))**2
    lead[:,0]*=sign
    return np.vstack([root,lead])

def socket_mesh(scene,path,sign,level):
    n=[15,11,9,7,5][level]
    s=np.linspace(-1,1,n)
    rows=[];uv=[]
    for j,(p,dist) in enumerate(zip(path,distance(path))):
        d=unit(path[min(j+1,len(path)-1)]-path[max(0,j-1)])
        w=unit(np.cross(d,[0,1,0])) if j>7 else np.array([0.,0.,-sign])
        normal=unit(np.cross(w,d))
        w=unit(np.cross(d,normal))
        angle=[2.03,2.30,2.30,2.30,2.3,2.28,2.15,1.86,1.36,.89,.47,.19,.055][j] if j<13 else 0.
        radius=14./max(angle,1.e-6)
        a=max(angle,1.e-6)*s
        for h in (-.83,.83):
            coord=(radius-h)*np.sin(a)
            height=radius*(1-np.cos(a))+h*np.cos(a)-radius*min(1.,angle/2.28)**2
            rows.extend(p+np.outer(coord,w)+np.outer(height,normal))
            uv.extend(zip(.25+.22*s,[dist/300.]*n))
    polys=[]
    for j in range(len(path)-1):
        k=j*2*n
        for i in range(n-1):
            a=k+i;b=a+2*n
            polys.extend([[a,b,b+1,a+1],[a+n,a+n+1,b+n+1,b+n]])
        polys.extend([[k,k+n,k+3*n,k+2*n],[k+n-1,k+3*n-1,k+4*n-1,k+2*n-1]])
    for i in range(n-1):
        a=len(rows)-2*n+i
        polys.extend([[i,i+1,i+1+n,i+n],[a,a+n,a+n+1,a+1]])
    scene.emit(np.asarray(rows),[face[::-1] for face in polys],WEB,uv)

def toe_plan(scene,sign,feed,tail):
    i=28 if sign<0 else 32
    socket=socket_path(sign)
    # Count the loose return and both runs against the same fitted band.
    total=1000*(feed+tail-tail/3)
    new=scene.cloud(i)[:184].reshape(-1,4,3).copy()
    path=new.mean(1)
    low,high=-980.,-760.
    # Keep the original folded eye. Sweep the loose run inboard of the
    # unused eye and leave a small lazy fold ahead of the adjuster.
    for _ in range(35):
        end=.5*(low+high)
        for j,t in enumerate(np.linspace(0,1,38)[1:],9):
            z=-1171+(end+1171)*t
            h=np.interp(z,[-1171,-1145,-1110,-1080,-1050,-1015,-980],
                        [74,59,34,22,13,8,5.6])
            h+=(14 if sign<0 else 20)*np.sin(np.pi*np.clip((t-.48)/.34,0,1))**2
            x=94.1-(37 if sign<0 else 31)*t*t*(3-2*t)+8*np.sin(2*np.pi*t)**3
            path[j]=(sign*x,h,z)
        if distance(path)[-1]+distance(socket)[-1]<total:low=end
        else:high=end
    assert abs(distance(path)[-1]+distance(socket)[-1]-total)<.001
    for j in range(9,46):
        d=unit(path[min(j+1,45)]-path[j-1])
        w=unit(np.cross(d,[0,1,0]))
        normal=np.cross(w,d)
        new[j]=path[j]+np.outer([-14,14,14,-14],w)+np.outer([-.9,-.9,.9,.9],normal)
    print('toe',sign,'mm',distance(new.mean(1))[-1],distance(socket)[-1],tail*1000/3,'total',1000*(feed+tail))
    return new,socket

def install_toe(scene,sign,level,plan):
    web,socket=plan
    i=28 if sign<0 else 32
    sample=[range(46),range(46),[0,1,2,3,4,5,6,7,9,12,15,18,21,24,26,28,30,33,36,38,41,45],
            [0,1,2,3,4,6,8,12,17,21,24,27,30,34,38,41,45],[0,1,2,4,7,16,24,30,45]][level]
    index=[i,i,177,54,10][level]+(2 if sign>0 and level>=2 else 0)
    q=scene.cloud(index)
    q[:4*len(sample)]=web[list(sample)].reshape(-1,3)
    if level==0:
        # Keep both layers inside the lower bore until past its rolled lip.
        eye=np.array([sign*92.,37.5644,-1152.7052])
        axis=unit(np.array([0.,.91967,.39269]))
        for j in [*range(8,12),*range(204,214)]:
            delta=q[j]-eye
            along=delta@axis
            cross=delta-along*axis
            q[j]=eye+axis*(along+1.3)+.76*cross
    scene.move(index,q)
    verts=point_ids(scene.g[index])
    vmap={v:1.-d/300 for d,row in zip(distance(web.mean(1))[list(sample)],np.array(verts[:4*len(sample)]).reshape(-1,4)) for v in row}
    for f in scene.g[index]:
        for v in f[0]:v[3]=vmap.get(v[0],v[3])
    socket_mesh(scene,socket,sign,level)
    for male in (True,False):
        d=unit(web[-1].mean(0)-web[-3].mean(0) if male else socket[-1]-socket[-2])
        d=unit(d*[1,0,1])
        z=np.cross(d,[0,1,0])
        bar=(web[-1].mean(0) if male else socket[-1])+[0,2.75,0]
        if male:bar-=d*4
        if male:buckle(scene,bar,bar+36*d,z,level,'l')
        else:buckle(scene,bar+36*d,bar,z,level,'r')
        if level<2:
            k=i+(1 if male else 2)
            tip=len(scene.g)-(2 if sign<0 else 1) if male else None
            thread(scene,bar,d,z,np.array([0.,1.,0.]),28,k,tip,
                   (web.mean(1)[::-1],sign,True) if male else None)
        elif male and level<4:
            # Preserve the same payout in the simplified mesh.
            tip=len(scene.g)-(2 if sign<0 else 1)
            thread(scene,bar,d,z,np.array([0.,1.,0.]),28,None,tip,(web.mean(1)[::-1],sign,True))
        else:
            thread(scene,bar,d,z,np.array([0.,1.,0.]),28,None)

def sked(name,src):
    file=Path('addons/acme_sked/sked_'+name+'.p3d')
    version,levels=read(src/file)
    for level,L in enumerate(levels):
        if L['res']>4:continue
        scene=Scene(L)
        if name=='strap_feet_bare':
            for sign in (-1,1):aim_foot_clasp(scene,30 if sign<0 else 46,sign)
        empty=name=='open'
        ends=0
        if level<2:
            pairs=bars(scene)
            assert len(pairs)==(11 if empty else 4 if 'feet' in name else 3 if 'chest' in name else 2 if 'pelvis' in name else 1),(name,pairs)
            paired(scene,pairs,level,empty,name)
        if empty:
            if level==0:
                budget=dict(stock(src/"addons/acme_sked"))
                plans={sign:toe_plan(scene,sign,*budget['feet',idx,0]) for sign,idx in [(-1,2),(1,3)]}
                frames=[(scene.cloud(a).mean(0),scene.cloud(b).mean(0)) for a,b in pairs[:9] if not cobra(scene,a)]
            if level<4:
                first=id(scene.g[-11][0])
                ends=next(i for i,f in enumerate(L['faces']) if id(f)==first)
            for j,g in enumerate(scene.g):
                if g[0][2] not in (rb'acme_sked\data\sked_co.paa',rb'acme_sked\data\seam_ca.paa'):continue
                c=scene.cloud(j).mean(0)
                if c[2]<-820 and abs(c[0])<105:scene.delete(j)
                if level>=2 and g[0][2].endswith(b'sked_co.paa') and any(np.linalg.norm(c-(a+b)/2)<42 for a,b in frames):scene.delete(j)
            if level>=2:
                for a,b in frames:buckle(scene,a,b,np.cross(b-a,[0,1,0]),level)
            for side in (-1,1):install_toe(scene,side,level,plans[side])
        if 'feet' in name:
            for sign in (-1,1):
                if 'bare' in name:toe_bare(scene,30 if sign<0 else 46,sign)
                else:tuck_edge(scene,32 if sign<0 else 49,sign)
                stopper(scene,sign)
        scene.finish(ends)
        print(name,level,len(L["pts"]),len(L["faces"]))
    write(ROOT/file,version,levels)


def talon(name,src):
    file=Path('addons/acme_talon/talon_'+name+'.p3d')
    version,levels=read(src/file)
    for L in levels:
        if L['res']>4:continue
        scene=Scene(L)
        for part in scene.g:
            if not part[0][3].endswith(b'web.rvmat') or len(part)<95:continue
            end=part[-1]
            ids=[v[0] for v in end[0]]
            start=scene.p[ids]
            c=start.mean(0)
            sign=np.sign(c[0])
            assert np.ptp(start[:,2])>49 and abs(c[0])>180
            scene.omit.add(id(end))
            owner=next(j for j,f in enumerate(L['faces']) if f is end)
            # Keep the return tangent to the existing web, round off the
            # rail turn, then let it twist and drift away from the feed.
            chest=c[2]>0
            if 'strap_' in name:
                covered=name.endswith('hpmk')
                if chest:
                    stations=([(315,201),(316,190),(315,182)] if covered else
                              [(306,201),(309,192),(311,178),(310,163),(307,151)])
                    if sign<0:stations.insert(0,(abs(c[0])+9,c[1]-9))
                elif covered:
                    stations=[(257,222),(268,202),(280,183),(294,167),(304,151),
                              (308,133),(307,111),(305,90),(309,68)]
                else:
                    stations=[(235,196),(245,183),(258,172),(276,163),
                              (293,156),(303,145),(309,132),(310,112),
                              (308,93),(309,72),(314,56)]
            else:
                stations=[(216,141),(238,145),(253,147),(271,147),
                          (285,144),(295,136),(300,124),(300,110),
                          (297,91),(299,76),(303,67 if sign<0 else 62)]
            path=np.array([c]+[[sign*x,y,c[2]] for x,y in stations])
            for _ in range(2):
                path=np.vstack([path[0],np.stack([.75*path[:-1]+.25*path[1:],
                                                  .25*path[:-1]+.75*path[1:]],axis=1).reshape(-1,3),path[-1]])
            loose=distance(path)/distance(path)[-1]
            curve=loose**1.4*sign*np.sign(c[2])
            path[:,2]+=curve*(10 if chest else 17+5*np.sin(5*loose+sign))
            path[:,0]+=sign*(loose**2*5+1.85*np.sin(8.2*loose)**2*(.28 if chest else 1))
            path[:,1]+=curve*6
            d=unit(path[-1]-path[-2])
            p=path[-1].copy()
            path=np.vstack([path[:-1],p-2.5*d,p-1.3*d,p-.55*d,p])
            dist=distance(path)
            q=list(start)
            polys=[]
            uv=[(.0,.25),(.0,.5),(.0,.5),(.0,.25)]
            for j in range(1,len(path)):
                d=unit(path[min(j+1,len(path)-1)]-path[j-1])
                w=unit(np.array([0.,0.,sign])-sign*d[2]*d)
                n=np.cross(w,d)
                twist=.16*curve[min(j,len(curve)-1)]
                w,n=w*np.cos(twist)+n*np.sin(twist),n*np.cos(twist)-w*np.sin(twist)
                h=.84 if j<len(path)-3 else [1.03,1.11,.72][j-len(path)+3]
                for k in range(4):
                    offset=[-25,25,25,-25][k]
                    v=path[j]+offset*w+(-h if k<2 else h)*n
                    if j>=len(path)-3:v+=d*offset*.015
                    q.append(v)
                    uv.append((dist[j]/200,.25 if k in (0,3) else .5))
                    a=4*j+k;b=4*j+(k+1)%4
                    polys.append([a,b,b-4,a-4])
            polys.append(list(range(len(q)-4,len(q))))
            base=len(L['pts'])
            scene.emit(np.array(q),polys,end[2:],uv,ids*(len(q)//4),owner)
            for f in L['faces'][-len(polys):]:
                for v in f[0]:
                    if base<=v[0]<base+4:v[0]=ids[v[0]-base]
                    elif v[0]>=base+4:v[0]-=4
            del L['pts'][base:base+4]
            del scene.vertices[base-scene.nv:base-scene.nv+4]
            for f in L['faces'][-13:]:
                f[2]=b'#(argb,8,8,3)color(0.016,0.014,0.013,1,co)'
        if name=='open':
            # Preserve the spreader pin block at the end of each LOD. The
            # pin and folded-bore checks use those corresponding vertices.
            j=int(L['res'])-1
            at=scene.nv-12*(140,100,42,36)[j]
            scene.finish(scene.nf-12*(150,106,45,38)[j])
            order=[*range(at),*range(scene.nv,len(L['pts'])),*range(at,scene.nv)]
            L['pts']=[L['pts'][i] for i in order]
            remap=np.argsort(order)
            for f in L['faces']:
                for v in f[0]:v[0]=int(remap[v[0]])
            for tag in L['tags']:
                if not tag[1].startswith('#'):
                    tag[2]=bytes(tag[2][i] for i in order)+tag[2][len(order):]
                elif tag[1]=='#SharpEdges#':
                    tag[2]=remap[np.frombuffer(tag[2],'<u4')].astype('<u4').tobytes()
        else:scene.finish()
    write(ROOT/file,version,levels)

if __name__=='__main__':
    src=Path(sys.argv[1])
    for name in SKED:sked(name,src)
    for name in TALON:talon(name,src)



