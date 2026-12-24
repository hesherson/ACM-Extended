"""Twin ladder locks and side-release fittings. Coordinates in millimetres."""
import numpy as np
from build_talon_buckles import loft, PLASTIC, unit
from build_sked_folds import point_ids
from build_sked_loose import distance,add_end
import sked_web_finish as seal

CLASP=(b'#(argb,8,8,3)color(0.021,0.022,0.024,1,co)',rb'acme_sked\data\sked_clasp.rvmat')
WEB=(rb'acme_sked\data\sked_web_co.paa',rb'acme_sked\data\sked_web.rvmat')
SEAM=rb'acme_sked\data\seam_ca.paa'
EXTRA=160.  # extra cinch stock at each foot, both loose and secured


def buckle(scene,a,b,z,detail,half='',keep_axles=False,up=None):
    """Bar centres define a local frame. The web emerges from under the
    outside bridge and doubles back around the recessed toothed spindle."""
    x=unit(b-a)
    y=unit(np.cross(z,x))
    if y@(np.array([0.,1.,0.]) if up is None else up)<0:y=-y
    length=np.linalg.norm(b-a)
    scale=length/76.5
    axes=scale*np.array([x,y,np.cross(x,y)])
    origin=(a+b)/2
    def block(rows,simple=False):
        step=3 if simple or detail>=3 else 2 if detail>=1 else 0
        q,faces=loft(rows,step,PLASTIC)
        scene.emit(q@axes+origin,faces,CLASP)
    # Mouth of the receiver is open all the way across between the
    # crown and the underside. A shallow waist reveals the release pads.
    if half!='l':
        arc=[(-20.4,40),(-19.6,41),(-15.8,41),(-13.4,40.3),(-10,37),
             (-7,35.9),(-2,35.5),(4,35.6),(9,36.2),(12.2,37.5),
             (15.3,40.3),(18,41),(23,41),(24.7,40.5)]
        if detail>=2:arc=arc[::2]+arc[-1:]
        roof=[(u,w,4.05,7.9 if -19.7<=u<=23 else 6.7) for u,w in arc]
        block(roof)
        if half=='r':
            block([(u,w,-6.2,-3.55) for u,w in arc])
            block([(15.9,39,-4,5),(23,40,-4,5),(24.7,39,-3,4.8)])
            for s in [-1,1]:
                block([(-20.4,2,-4,5,s*37.6),(-16,2.8,-4,5,s*37.7),(-13.5,2.6,-4,5,s*37.1)])
        else:
            block([(u,w,-5.5,5.) for u,w in arc])
    if half!='r':
        block([(-25,39,-4,5),(-24,40,-5.6,6),(-21,40,-5.6,6),(-20.7,39,-4.8,5.5)])
        for s in (-1,1):
            if half=='l':
                # Hollow spring fingers, hooked noses and paired guide fins.
                block([(u,w,-2.65,h,s*c) for u,w,c,h in [
                    (-21,3.4,18,3),(-17,2.5,17,2.8),(-10,2.1,16,2.6),
                    (0,2.1,14,2.6),(8,2.4,12.4,2.7),(13,3.3,13,3.2),(15,3,14,3)]])
                block([(u,w,-2.8,3.1,s*c) for u,w,c in [
                    (-21,2.7,32),(-14,2.45,31.3),(-7,2.2,31),(1,2.4,30),
                    (6,3.2,28.6),(10,4.2,25.7),(13,6.4,21.3),(15,6.,18),(16.4,3.8,15.6)]])
                block([(9,1.6,-3.2,3.5,s*11.3),(12.5,3.3,-3.3,3.5,s*12.9),
                       (15.6,3.4,-3.25,3.5,s*13.1),(16.6,2,-2,2.8,s*13.4)])
                block([(-21,2.35,-3,3.5,s*4.1),(-12,1.9,-3,3.3,s*4.1),
                       (6,1.65,-3,3.2,s*4.1),(9,.95,-2.4,2.9,s*4.1)])
                block([(-20.8,1.8,-1,1,s*9),(-10,1.5,-.75,.8,s*8),(8,.6,-.45,.5,s*6.2)],True)
            # Squeeze tabs are part of the male, exposed in the receiver windows.
            block([(u,w,-h,h+.2,s*c) for u,w,c,h in [
                (-12,2.7,33.4,2.1),(-10,4.4,34.8,3.1),(-6,5.,35,3.4),
                (1,5.2,35,3.5),(6,5.2,34,3.35),(10,4,32,2.8),(11.8,2.6,30.8,1.8)]])
    for side in (-1,1):
        if half and half!=('l' if side<0 else 'r'):continue
        def wing(rows,simple=False):
            block(sorted([(u*side,*section) for u,*section in rows]),simple)
        for s in (-1,1):
            wing([(u,w,lo,hi,s*(c+2.1)) for u,w,lo,hi,c in [
                (23,4.4,-4.5,7.2,36),(28,4.6,-5,7.6,36.4),(43,4.6,-4,7.4,36.4),
                (48,4.4,-1.1,8.6,36.4),(52,4.1,3.1,9.1,36.4),(55,4.1,5.2,9.0,35.5),
                (57,3.7,6.2,8.4,34.6)]])
        wing([(51,34,6.7,8.1),(52.4,37.4,6.35,9.),(55,38.5,6.1,9.4),
              (58,37.9,6.15,9.1),(60,33,6.3,8.7),(61.2,23,6.5,8.3),(62,11,7,7.7)])
        # When a woven band already wraps the axle its contact radius is
        # preserved. Form a shallow flat and fine teeth on the exposed rim.
        if not keep_axles:
            wing([(35.6,36,-1.1,1.15),(36.4,36,-2.55,2.45),(40.1,36,-2.55,2.45),(40.9,36,-1.1,1.1)])
        else:
            wing([(35.6,36,-1,1),(38.25,36,-2.1,2.2),(40.9,36,-1,1)],True)
        if detail==0:
            for tooth in np.linspace(-29,29,17):
                wing([(40.4,.95,-.6,.4,tooth),(42.3,.72,-.46,.15,tooth)],True)
                if not keep_axles:
                    wing([(35.1,.74,-.42,.11,tooth),(36.4,.96,-.56,.4,tooth)],True)


def ribbon(scene,idx,rings,fused=False,template=None):
    """Rebuild whole four-corner strips, retaining face order for LOD tags."""
    L=scene.L
    faces=[]
    add_end(L['pts'],L['nrm'],faces,rings*.001,template or scene.g[idx][0])
    first=len(L['faces'])
    for v,flag,tex,mat in faces:
        L['faces'].append([[list(c) for c in v],flag,tex,mat] if fused else
                          [[list(c) for c in v],flag,*(template or scene.g[idx][0])[2:]])
    scene.vertices.extend([None]*(4*len(rings)))
    scene.parents.extend([None]*len(faces))
    if idx is not None:
        scene.delete(idx)
        scene.insert[id(scene.g[idx][0])]=range(first,first+len(faces))


def section(p,w,n,width,h=.89):
    return p+np.outer([-1,1,1,-1],w*width*.5)+np.outer([-1,-1,1,1],n*h)


def resample(q,d):
    path=distance(q)
    return np.array([np.interp(d,path,q[:,k]) for k in range(3)]).T


def fit_length(q,length):
    # Keep the bend where it leaves the spindle. Trim by measured arc,
    # extending along the last tangent only when necessary.
    d=distance(q)
    if d[-1]<length+1:q=np.vstack([q,q[-1]+unit(q[-1]-q[-2])*(length+2-d[-1])])
    start=q[distance(q)<length-3.6]
    return np.vstack([start,start[-1]+unit(resample(q,length)-start[-1])*(length-distance(start)[-1])])


def feed_tip(scene,idx,path,length,w,n,width,previous=None,level_tip=False,across=None):
    """Round the free end, and pay the bead out of the same stock.
    across: the way the web's width lies at each point of the path."""
    path=fit_length(np.array(path),length)
    rings=[]
    for j,p in enumerate(path):
        tangent=unit(path[min(j+1,len(path)-1)]-path[max(j-1,0)])
        if j:
            if across is not None:w=across[min(j,len(across)-1)]
            w=unit(w-tangent*(tangent@w))
            if level_tip:
                ref=unit(np.cross(tangent,[0,1,0]))
                w=ref if ref@w>0 else -ref
            face=unit(np.cross(w,tangent))
            n=face if face@n>0 else -face
        rings.append(section(p,w,n,width))
    if previous is not None:
        # Match the winding where the old arc meets the new return.
        q=previous[-1]-previous[-1].mean(0)
        r=rings[0]-rings[0].mean(0)
        order=np.linalg.norm(q[:,None]-r,axis=2).argmin(1)
        assert len(set(order))==4
        rings=np.concatenate([previous[:-1],np.asarray(rings)[:,order]])
    rings=seal.sealed(np.asarray(rings)*.001)*1000
    ribbon(scene,idx,rings,True)
    return rings


def cut_band(scene,name,index,a,b):
    # The insulated authoring surface is continuous for the fitting solve.
    # Open it at both keepers, leaving the anchor coordinates untouched.
    import json
    from build_sked_strap_hpmk import PROFILES
    strap=json.loads(PROFILES.read_text())['straps'][f"sked_{name}.p3d"]
    bands=strap['bands']
    index=min(index,len(bands)-1)
    lo,hi=bands[index]['points']
    strips=scene.p[lo:hi].reshape(2,5,-1,3)
    count=strips.shape[2]
    line=strips.mean((0,1))
    direction=unit(b-a)
    joints=[np.linalg.norm(line-target,axis=1).argmin()
            for target in (a-direction*24,b+direction*24)]
    low,high=sorted(joints)
    assert low+4<high
    for f in scene.L['faces'][:scene.nf]:
        ids=[v[0] for v in f[0]]
        if min(ids)<lo or max(ids)>=hi:continue
        stations=[(j-lo)%count for j in ids]
        if low<=min(stations) and max(stations)<=high:scene.omit.add(id(f))
    # A stitch mark sewn on the web between the two keepers goes with it.
    # The mouldings reach 62 mm from the middle where the pins are 76.5 apart.
    own={i for piece in strap['pieces'] if piece['band']==index for i in piece['points']}
    reach=np.linalg.norm(b-a)*62/76.5
    for f in scene.L['faces'][:scene.nf]:
        ids=[v[0] for v in f[0]]
        if f[2]!=SEAM or not own.issuperset(ids):continue
        if abs((scene.p[ids].mean(0)-(a+b)/2)@direction)<reach:scene.omit.add(id(f))
    return [strips[:,[0,-1],j,:].reshape(4,3) for j in joints]


def thread(scene,bar,d,w,n,width,slot,tip=None,foot=None,anchor=None,lay=None):
    """Feed from below through the inboard slot, contact the bar through
    180 degrees, then back out below the bowed keeper. d points inboard.
    lay: a free end that lies across its pin at an angle comes down over
    this length and turns with it until it lies as its strap does."""
    rad={28:1.55,38:2.10,45:2.42}[width]+1.02
    start=bar-n*rad
    # Bottom tangent meets the underlying feed. The whole arc belongs
    # to the loaded ply. The free end shares its exact last cross section.
    if anchor is None:
        rings=[section(start-d*12-n*(.35 if width==28 else 1.8),w,-n,width)]
    else:
        start_ring=section(start,w,-n,width)
        # Pair each edge by its position across the strap, then by layer.
        order=np.argsort(anchor@w).reshape(2,2)
        left,right=[r[np.argsort(anchor[r]@n)] for r in order]
        base=anchor[[left[1],right[1],right[0],left[0]]]
        delta=base.mean(0)-start
        bend=section(start-d*min(8.,abs(delta@d)*.55)-n*.6,w,-n,width)
        rings=[base,.25*base+.5*bend+.25*start_ring]
    for theta in np.linspace(0,np.pi,11):
        face=d*np.sin(theta)-n*np.cos(theta)
        rings.append(section(bar+rad*face,w,face,width))
    if tip is None:
        for u,h in [(4,rad-.6),(7,rad-1.9),(12,-.6),(20,-2.7),(24,-3.1)]:
            rings.append(section(bar-d*u+n*h,w,n,width))
    ribbon(scene,slot,np.array(rings),False,[[[0,0,0,0]],0,*WEB] if slot is None else None)
    if tip is None:return
    old=scene.cloud(tip).reshape(-1,4,3).mean(1)
    length=distance(old)[-1]
    path=[bar+n*rad,bar-d*3+n*(rad-.25),bar-d*5.5+n*(rad-.94),bar-d*8+n*(rad-2.25)]
    across=None
    if foot is not None:
        # The tail rides the folded apron back toward the toe. Move it off
        # the feed slightly as it descends over the last shallow wrinkle.
        run,sign,loose=foot
        length+=EXTRA
        run=np.vstack([run,run[-1]+unit(run[-1]-run[-3])*60])
        arc=distance(run)
        near=np.argmin(np.linalg.norm(run-bar,axis=1))
        for u in np.arange(11.,length+14,5.):
            t=u/length
            base=resample(run,arc[near]+u)
            forward=unit(resample(run,arc[near]+u+3)-resample(run,arc[near]+u-3))
            normal=unit(np.cross(w,forward))
            if normal@n<0:normal=-normal
            drift=sign*(14 if loose else 8)*np.sin(t*3.9)**2
            target=base+normal*(3.7+2.25*np.sin(7*t+.4*sign)**2)+w*drift
            if loose:
                target[1]+=2.5*np.clip((u-108)/44,0,1)+2*np.clip((u-166)/23,0,1)**2
            if not loose:
                # Turn across the top of the boot, clear of the folded
                # toe wall and the knot that bears against its far side.
                travel=np.clip((u-103)/123,0,1)
                target[0]-=sign*72*travel**2
                target[1]+=5*travel**2
                target[2]+=44*travel**3
            blend=np.clip((u-8)/22,0,1)
            path.append((1-blend)*(bar-d*u+n*(rad-2.5)) + blend*target)
    else:
        if lay:
            rings=scene.cloud(tip).reshape(-1,4,3)
            sides=rings[:,2]-rings[:,1]
            sides*=np.sign(sides@w)[:,None]
            at,across=distance(old),[w]*len(path)
        for u in np.linspace(11,length, max(4,len(old)-4)):
            t=np.clip((u-8)/(lay or 20),0,1)
            if lay:
                t=t*t*(3-2*t)
                side=unit([np.interp(u,at,sides[:,k]) for k in range(3)])
                across.append(unit((1-t)*w+t*side))
            dest=resample(old,u)
            path.append((1-t)*(bar-d*u+n*(rad-2.8))+t*dest)
    feed_tip(scene,tip,path,length,w,n,width,level_tip=foot is not None and foot[2],across=across)


def aim_foot_clasp(scene,index,sign):
    # The bare toes splay differently. Pivot each clasp, stitching and
    # threaded web as a unit about the outside turn of the short strap.
    from build_litter_poses import turn
    short=scene.cloud(index+1).reshape(-1,4,3)
    rim=short[6].mean(0)
    axis=scene.cloud(index+6).mean(0)-rim
    crown=np.array([-133,337,-903] if sign<0 else [148,330,-934])
    R=turn(axis,crown-rim)
    for j in range(index,index+16):
        q=scene.cloud(j)
        start=7*4 if j==index+1 else 0
        q[start:]=(q[start:]-rim)@R.T+rim
        scene.move(j,q)


def toe_bare(scene,index,sign):
    old=scene.cloud(index).reshape(-1,4,3)
    p=old.mean(1)
    # Keep the eye, spindle wrap and webbing budget fixed. Fit each
    # contact arc to the measured bare toes and lead into a straight span.
    j=39
    stock=distance(p)[-1]+EXTRA
    join=overhand(sign)[0]
    old[0]=join if sign>0 else join[[1,0,3,2]]
    p[0]=old[0].mean(0)
    control=([[92,324,-981],[94,324,-971],[101,326,-957],[111,330,-940],
              [122,333,-923],[130,335,-911],[135,338,-903],[138,337,-897],[141,332,-891]]
             if sign<0 else
             [[92,324,-982],[96,323,-974],[105,324,-965],[117,325,-955],
              [131,326,-947],[142,327,-940],[148,329,-934],[152,325,-927],[155,320,-920]])
    p[1:10]=np.array(control)*[sign,1,1]
    p[10:21]=np.linspace(p[9],p[21],13)[1:-1]
    for _ in range(2):
        p[2:14]=.22*p[1:13]+.56*p[2:14]+.22*p[3:15]
    for i in range(1,21):
        d=unit(p[i+1]-p[i-1])
        w=unit([-1.,0.,(p[i+1,0]-p[i-1,0])/(p[i+1,2]-p[i-1,2])])
        blend=np.clip((i-12)/8,0,1)
        w=unit((1-blend)*w+blend*unit(old[21,1]-old[21,0]))
        w=unit(w-d*(w@d))
        old[i]=section(p[i],w,unit(np.cross(w,d)),min(28,10+3*i))
    length=stock-distance(p[:j+1])[-1]
    # Follow the working layer out of the adjuster, then peel the free
    # end off the inside of the foot and let it hang under gravity.
    path=list(p[j:44])
    w=unit(old[j,1]-old[j,0])
    n=unit(old[j,2]-old[j,1])
    for i in range(19,8,-1):
        face=unit(old[i,2]-old[i,1])
        path.append(p[i]+face*(4.4+.9*np.sin(i*.7)))
    fall=([[133,344,-895],[121,343,-899],[106,340,-899],[92,328,-898],
           [83,299,-893],[76,273,-890],[66,245,-890],[51,195,-897],[66,128,-912]]
          if sign<0 else
          [[148,334,-927],[136,333,-930],[117,330,-930],[100,316,-928],
           [92,288,-929],[85,265,-930],[70,239,-933],[47,194,-941],[81,120,-935]])
    path.extend(np.array(fall)*[sign,1,1])
    path=np.asarray(path)
    path=resample(path,np.arange(0.,distance(path)[-1],5.))
    for _ in range(5):path[2:-1]=.25*path[1:-2]+.5*path[2:-1]+.25*path[3:]
    feed_tip(scene,index,path,length,w,n,np.linalg.norm(old[j,1]-old[j,0]),old[:j+1])



def tuck_edge(scene,index,sign):
    # Lead the insulated band into the inside of the curved grommet.
    # Keep the measured payout to the next undisturbed station, and
    # between any two stations as much web as the picture has there.
    q=scene.cloud(index).reshape(2,5,-1,3)
    r=q[:,:,::-1] if sign<0 else q
    line=r.mean((0,1))
    steps=distance(line[:4])
    p=np.array([sign*92.,330.,-987.])
    def lead(sag):
        # What is left over hangs from the eye. Raised instead, its outer
        # edge went into the flap and the rim of the eye. Shift the
        # stations along this curve until each has its share.
        t=np.linspace(0,1,4)
        for _ in range(60):
            pts=p+np.outer(t,line[3]-p)
            pts[:,1]-=sag*np.sin(np.pi*t)
            d=distance(pts)
            t=np.interp(steps/steps[-1],d/d[-1],t)
        return pts
    low,high=0.,14.
    for _ in range(40):
        sag=.5*(low+high)
        pts=lead(sag)
        if distance(pts)[-1]>steps[-1]:high=sag
        else:low=sag
    assert np.abs(distance(pts)-steps).max()<.0001
    w=unit(r[0,-1,3]-r[0,0,3])
    for j in range(3):
        side=unit((1-j/3)*np.array([np.sign(w[0]),0.,0.])+(j/3)*w)
        for h in (0,1):
            r[h,:,j]=pts[j]+np.outer(np.linspace(-1,1,5),side)*(5+3*j)
            r[h,:,j,1]+=(2*h-1)*.9
    scene.move(index,q.reshape(-1,3))



def overhand(sign):
    eye=np.array([92.*sign,332.332,-992.916])
    basis=np.array([[sign,0,0],[0,-.711085,-.703107],[0,.703107,-.711085]])
    # Local millimetres along the eye, down the flap and out of the shell.
    # Interleave the two legs with three half turns, returning across
    # their outside faces. Gather at the eye and open to 28 mm at the cut.
    a=np.linspace(0,np.pi*3,55)
    helix=np.stack([12*np.sin(a),np.linspace(0,34,len(a)),-6.5*np.cos(a)],axis=1)
    left=helix+[0,14,17]
    right=helix*[-1,1,-1]+[0,14,17]
    start=[[0,2.15,-6.55],[0,.3,-1],[0,0,5],[0,0,9],[-3,3,10],[-6,8,10],[-5,13,10]]
    wrap=[[-3,49,24.5],[-14,48,25],[-16,42,29],[-12,38,30],[0,31,30],
          [12,24,30],[16,20,29],[14,14,25],[3,13,24.5]]
    end=[[5,51,10],[10,56,11],[14,63,10],[19,73,8],[24,85+sign*2,8]]
    p=np.vstack([start,left,wrap,right,end])
    # Carry a transverse axis through the turns so the broad face of
    # the webbing can roll without flipping the edge at a crossing.
    axes=np.stack([-2.8*np.cos(a),np.full_like(a,8),-2.8*np.sin(a)],axis=1)
    across=[[-2,8,0],[-6,6,-2],[-6,0,-5],[-6,-7,0],[-5,-7,0],
            [-6,-7,0],[-6,0,5],[-6,6,2],[-2,8,0]]
    w=np.vstack([[[-8,0,0]]*len(start),axes,across,axes*[-1,1,-1],[[-8,0,0]]*len(end)])
    width=np.interp(np.arange(len(p)),[0,3,7,12,57,62,64,65,66,67,68,70,76,119,125,128,130],
                    [10,11,8,9.1,9.1,7,9,28,28,28,9,7,9.1,9.1,9,24,28])
    q=np.column_stack((p,w,width))
    for _ in range(2):
        q=np.vstack([q[0],np.stack([.75*q[:-1]+.25*q[1:],.25*q[:-1]+.75*q[1:]],axis=1).reshape(-1,7),q[-1]])
    q=np.vstack([q[:-1:3],q[-1]])
    rings=[]
    for i,row in enumerate(q):
        c=row[:3]
        f=unit(q[min(i+1,len(q)-1),:3]-q[max(i-1,0),:3])
        side=unit(row[3:6]-f*(f@row[3:6]))
        # Map the subdivided samples back to the control strip. Shear
        # the webbing along the two turns so their edges run parallel
        # at just under the 34/3 mm pitch. Ease out over four stations.
        t=i*3/4-.375
        helix_t=min(abs(t-34),abs(t-98))
        k=np.clip((25-helix_t)/4,0,1)
        side=(1-k)*side+k*np.array([0.,11.12/row[6],0.])
        n=unit(np.cross(f,side))
        r=section(c,side,n,row[6],1.10)
        r[:,1]-=.25*np.clip(r[:,1]-5,0,48)
        r[:,2]=np.where(r[:,2]>6,6+.53*(r[:,2]-6),r[:,2])
        rings.append(eye+r@basis)
    rings=np.array(rings)
    # Ease the edges over the two bends of the wide crossing.
    rings[80:96]=.2*rings[79:95]+.6*rings[80:96]+.2*rings[81:97]
    return rings


def stopper(scene,sign):
    rings=overhand(sign)
    ribbon(scene,None,rings,False,[[[0,0,0,0]],0,*WEB])
    # Smooth only lengthwise neighbours on the same web face. Leave the
    # narrow selvages, sharp reversals and the two cut ends independent.
    normals=scene.L['nrm']
    panels=scene.L['faces'][-(4*(len(rings)-1)+2):-2]
    for before,after in zip(panels,panels[4:]):
        a,c=before[0],after[0]
        shared={v[0] for v in a}&{v[0] for v in c}
        corners=[v for v in a+c if v[0] in shared]
        n,m=(np.asarray(normals[next(v[1] for v in face if v[0] in shared)]) for face in (a,c))
        if n@m>.52:
            for v in corners:v[1]=len(normals)
            normals.append(unit(n+m))
    # The same heat-sealed edge as the other loose ends.
    for f in scene.L["faces"][-6:-2]+scene.L["faces"][-1:]:
        f[2]=seal.DARK
