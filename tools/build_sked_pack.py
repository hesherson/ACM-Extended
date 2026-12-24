"""Generate both two-pocket SKED bag meshes. Local axes in mm are right, up, front.
Use the existing SKED models for the mass, memory, collision and interaction levels.
Run after the legacy litter surface conversion. See sked_pack_fabric for the atlas.
"""
from build_talon_knuckles import read,write,ADDON
import numpy as np
import struct
from math import sin,cos,pi,copysign,exp
from collections import Counter
ROOT=ADDON.parent/'acme_sked'
MAT=(b'acme_sked\\data\\sked_cordura_co.paa',b'acme_sked\\data\\sked_cordura.rvmat')
T=2*pi
def g(x):return exp(-x*x)
def signpow(x,c):return copysign(abs(x)**c,x)
def unit(x):return x/max(np.linalg.norm(x),1e-8)
def seq(n):return np.linspace(0,1,n+1)
def vec(*q):return np.array(q,float)
def blend(a,b,t):return a+(b-a)*t
def wave(a):return sin(a)+.52*sin(2.17*a+.4)+.18*sin(3.83*a+1.4)

class Bag:
    def __init__(self,lod,slung):
        self.lod=lod
        self.slung=slung
        self.v=[];self.f=[];self.tex=[];self.local=[]
        self.join=None
        self.shadow=lod==10000
        if slung:
            # Rotate from local bag space to the same upper-spine frame as the NAR carry bag.
            import build_talon_carry_bag as carry
            a=-.052 if slung in (2,4) else -.072
            c,s=cos(a),sin(a)
            self.rot=np.array([[s,-c,0],[0,0,-1],[-c,-s,0]])
            self.origin=vec(166,-314 if slung in (1,3) else -315,-208 if slung in (1,3) else 34)-self.rot@vec(0,431,0)
            self.turn=vec(cos(carry.TURN),sin(carry.TURN),0)
    def n(self,*n):return n[3 if self.shadow else self.lod]
    def vertex(self,q):
        u,h,d=q
        p=(h-435,d+136,-u)
        if self.slung:
            x,y,z=self.rot@q+self.origin
            c,s,_=self.turn
            p=(x,(y+40)*c+(z+240)*s-40,-(y+40)*s+(z+240)*c-240)
        if self.join is not None:
            key=tuple(np.round(p,5))
            if key in self.join:return self.join[key]
            self.join[key]=len(self.v)
        self.local.append(q)
        self.v.append(p)
        return len(self.v)-1
    def face(self,ids,uv):
        self.f.append(ids);self.tex.append(uv)
    def grid(self,cols,rows,fn,uv,flip=False,wrap=False):
        ring=[]
        for j,b in enumerate(rows):
            row=[]
            for i,a in enumerate(cols):
                row.append(row[0] if wrap and i==len(cols)-1 else self.vertex(fn(a,b)))
                if i and j:
                    ids=[ring[-1][i-1],ring[-1][i],row[i],row[i-1]]
                    tex=[uv(cols[i-1],rows[j-1]),uv(a,rows[j-1]),uv(a,b),uv(cols[i-1],b)]
                    self.face(ids[::-1] if flip else ids,tex[::-1] if flip else tex)
            ring.append(row)
        return ring
    def rod(self,path,r=1.4,kind=1947,sides=5,loop=False):
        # Parallel-transported cross sections along piping, wire and handles.
        a=np.array(path,float)
        if loop:a=np.vstack([a,a[0]])
        e=None;prev=None
        for i,q in enumerate(a):
            t=unit(a[min(i+1,len(a)-1)]-a[max(0,i-1)])
            if e is None:e=np.eye(3)[abs(t).argmin()]
            e=unit(e-(e@t)*t); f=np.cross(t,e)
            row=first if loop and i==len(a)-1 else [self.vertex(q+r*(cos(T*k/sides)*e+sin(T*k/sides)*f)) for k in range(sides)]
            if i==0:first=row
            if prev is not None:
                for k in range(sides):
                    l=(k+1)%sides
                    u=kind+12*k/sides;v=60+(i%160)*10
                    self.face([prev[k],prev[l],row[l],row[k]],[(u,v),(u+2,v),(u+2,v+10),(u,v+10)])
            prev=row
        if not loop:
            for k in range(1,sides-1):
                for face in ([first[0],first[k+1],first[k]],[row[0],row[k],row[k+1]]):
                    self.face(face,[(kind,32),(kind+6,32),(kind+5,37)])
    def output(self,L):
        p=np.array(self.v)
        p3=np.array([v[:3] for v in self.f])
        q=p[p3]
        n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        lengths=np.linalg.norm(n,axis=1)
        assert lengths.min()>1e-6,(self.lod,lengths.min(),q[lengths.argmin()])
        n/=lengths[:,None]
        acc=np.zeros_like(p)
        for face,norm in zip(self.f,n):
            for v in face:acc[v]+=norm
        acc/=np.maximum(np.linalg.norm(acc,axis=1,keepdims=True),.00001)
        N=list(acc) if not self.shadow else list(n)
        faces=[]
        for j,(ids,uv) in enumerate(zip(self.f,self.tex)):
            vv=[]
            for i,(x,y) in zip(ids,uv):
                k=j if self.shadow else i
                if not self.shadow and N[k]@n[j]<.40:
                    k=len(N);N.append(n[j])
                vv.append([i,k,x/4096,y/2048])
            faces.append([vv,0,*((b'',b'') if self.shadow else MAT)])
        tags=[]
        if self.shadow:
            edges=Counter(tuple(sorted((i,k))) for ids in self.f for i,k in zip(ids,ids[1:]+ids[:1]))
            assert set(edges.values())=={2}
            tags.append([1,'#SharpEdges#',b''.join(struct.pack('<II',*edge) for edge in edges)])
        else:
            tags.append([1,'#UVSet#',bytes(4)+b''.join(struct.pack('<ff',*v[2:]) for vs,*_ in faces for v in vs)])
        if self.slung:
            # MLOD selection weights are inverse bytes, with 0 unselected.
            blend_weight=np.zeros(len(p))
            for i,w in self.crown.items():blend_weight[i]=w
            shell=np.ones(len(p))
            shell[:len(self.rock)]=self.rock
            shell*=1-blend_weight
            # Two-byte steps avoid the reserved byte 0. Assign any
            # rounding error to the strongest influence so totals stay exact.
            parts=np.array([1-blend_weight-shell,blend_weight,shell])
            counts=np.rint(128*parts).astype(int)
            counts[parts.argmax(axis=0),np.arange(len(p))]+=128-counts.sum(axis=0)
            for name,w in zip(('pack_root','pad_crown','roll'),counts):
                data=np.where(w==0,0,257-2*w).astype('u1')
                tags.append([1,name,data.tobytes()+bytes(len(faces))])
        L.update(pts=[[*a,0] for a in p/1000],nrm=N,faces=faces,tags=tags)
        print('slung' if self.slung else 'ground',self.lod,len(p),len(faces),'faces',p.min(0).round(1),p.max(0).round(1))

    def trunk(self):
        # The long roll inside holds the bag taut except at the bound ends.
        def surf(a,t):
            h=t*862
            # The bag is held out by the roll. Compression gathers are strongest
            # near the cap, above the base and along each sewn side strip.
            a=(a+pi)%T-pi
            end=g((h-803)/76)+g((h-49)/70)
            lip=g((h-825)/8)+g((h-33)/9)
            near=g((h-826)/36)+g((h-32)/25)
            r=1-.088*(g(h/19)+g((862-h)/23))
            pleats=wave(7*a+h*.009)*near*1.65+wave(13*a-h*.016)*end*.83
            wrinkle=(2.7*wave(h*.036+sin(a*5)*2)+1.2*wave(h*.078+sin(9*a+h*.017)))*(.49+end*.6)
            crease=-5*g((h-245-68*sin(3*a))/14)-4*g((h-591-60*sin(2*a+1))/16)
            for start,run,depth,sigma,angle in [(720,72,8,12,1.25),(656,-70,6,14,1.52),
                    (502,58,4,17,1.63),(364,-33,6,9,1.8),(176,91,8,12,1.54),
                    (94,40,8,9,1.17),(776,32,6,9,.24),(767,-64,8,11,-1.45),
                    (520,103,7,11,-1.73),(312,-70,6,14,-1.26),(112,-82,7,11,-1.35)]:
                dt=h-start-run*sin(a-angle)
                crease+=depth*(.66*g((dt+sigma*1.45)/(sigma*1.41))-g(dt/sigma))*g((a-angle)/.69)
            # Ease the fabric into each straight line of topstitching.
            seam=g((abs(a)-pi/2+.24)/.29)
            for level,slope in [(291,136),(521,122),(617,90),(769,-84)]:
                dart=(h-level-slope*(abs(a)-1.92))/17
                crease+=9*(.68*g((dart-1.53)/1.62)-g(dart))*g((abs(a)-1.94)/.53)
            pleats*=1-.63*seam
            wrinkle*=1-.85*seam
            crease*=1-.77*seam
            crease+=-4.8*g((h-782-22*sin(5*a))/10)*g(a/.65)
            crease+=-5.4*g((h-69+44*cos(3*a))/12)*g((abs(a)-2.55)/.46)
            # Slack cloth bunched under the top binding and across the foot.
            # Leave the strap landings on the back and the long zip undisturbed.
            for centre,height,slope,span in [(.18,789,-53,.55),(-.65,803,70,.42),
                                               (.71,777,42,.52),(-.36,53,-41,.5)]:
                z=(h-height-slope*(a-centre))/11
                crease+=7.5*(.62*g((z+1.6)/1.38)-g(z))*g((a-centre)/span)*(1-seam)
            # The packed roll pushes the loose upper panel up and forward.
            # Taper into the side binding and keep the harness side snug.
            free=max(0.,min(1.,(h-742)/84))
            free=free*free*(3-2*free)
            front=.5+.5*cos(a)
            puff=free*(.54+.46*g((h-837)/27))*(1+.10*sin(3*a+.4))
            pleats+=free*(2.1*sin(a*6+.9)+1.2*sin(11*a+.2))*(1-seam)
            width=121*r+pleats+.67*wrinkle+crease-3.8*lip
            depth=111*r+pleats+.57*wrinkle+crease-3*lip
            width+=puff*(6+8*front)
            depth+=puff*front*(18+4*cos(3*a))
            # A shallow tuck immediately under the bound top.
            depth-=free*front*5.5*g((h-819+4*sin(a*5))/6)
            h+=free*(8+4*sin(a+.6)+1.8*cos(5*a))
            u=width*signpow(sin(a),.77)
            d=depth*signpow(cos(a),.77)-3-13*g((h-47)/51)*g((abs(a)-pi)/.68)
            h+=(wave(a*4)*1.36*(near+.28)+1.1*sin(8*a+t*7)+2.25*sin(2*a+2)*end)*(1-.70*seam)
            h+=(5.1*sin(3*a+.47)+1.8*sin(7*a)+4.4*sin(a))*g((h-852)/48)
            return vec(u,h,d)
        self.cover=surf
        n=self.n(68,44,28,20)
        rows=np.unique(np.r_[seq(self.n(90,55,30,16)),np.array([33,825])/862])
        v=self.grid(seq(n)*T-pi,rows,surf,lambda a,t:(2064+1632*(a+pi)/T,2028-2008*t),wrap=True)
        self.barrel=v,rows
        for top in (0,1):
            row=v[-1 if top else 0][:-1]
            for j,r in enumerate([.95,.86,.72,.54,.36,.18,0] if top else [.91,.72,.4,0]):
                # Planar island at the same pixels/mm as the barrel. Both caps share
                # the weave, including the gathered lip, without a radial UV pole.
                def cap_uv(i):
                    dx,_,dz=self.local[i]
                    return (1294+2.32*dx,1750+2.32*(dz+3))
                centre=vec(0,862 if top else 0,-3)
                if r:
                    inner=[]
                    for a in np.arange(n)*T/n-pi:
                        q=blend(centre,surf(a,top),r)
                        if top:
                            # A stuffed cap with a broad eccentric crown, eased
                            # corners and short gathers at the seam.
                            q[1]+=34*(1-r*r)**.74
                            q[1]+=r*(1-r)*(28*sin(a+.68)+9*sin(3*a-.4))
                            q[1]+=2.6*sin(7*a+1)*g((r-.89)/.105)
                        q[1]+=(1 if top else -1)*(3.25+1.6*sin(6*a)*r+4*(1-r))
                        inner.append(self.vertex(q))
                else:inner=[self.vertex(centre+vec(0,41.25 if top else -7.25,0))]*n
                for k in range(n):
                    z=(k+1)%n
                    ids=[row[k],row[z],inner[z],inner[k]][:4 if r else 3]
                    uv=[cap_uv(i) for i in ids]
                    self.face(ids if top else ids[::-1],uv if top else uv[::-1])
                row=inner
        if self.lod<3:
            for h in (33,825):
                def seam(a,offset,r):
                    point=surf(a,h/862)
                    return point+vec(r*sin(a),offset,r*cos(a))
                ring=np.arange(n)*T/n-pi
                self.rod([seam(a,0,1) for a in ring],1.66,1954,5,True)
                self.rod([seam(a,2.25,2) for a in ring],1.52,1947,5,True)
            # Reinforcement patch at the base and a double-sewn top binding.
            for h in [33,825]:
                self.grid(seq(n)*T,seq(4),lambda a,t:seam(a-pi,1+t*6,3.8-2*t),lambda a,t:(1940+48*t,25+a*250),wrap=True)
            for s in (-1,1):
                # The gusset is sewn on the pocket side, then rolls over
                # the teeth toward the wearer's back, opening only at the pull.
                pull=.208 if s>0 else .221
                path=[surf(s*(pi/2-.185),.043+.914*t)+vec(s*1.6,0,0) for t in rows]
                self.storm(path,vec(0,0,-s),vec(s,0,0),pull,s)
    def storm(self,path,right,out,pull,hand=1,pocket=False):
        path=np.asarray(path)
        arc=np.r_[0,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
        if self.lod<2:self.ziptrack(path,right,out,pull,hand)
        # The free hem rolls over the slider without exposing the chain. Distances follow the same
        # arc as the teeth so a folded panel cannot pull the slider into the hem.
        def section(u,i):
            d=arc[i]-pull*arc[-1]
            spread=1.25*g((d+8)/24)
            x=blend(-24 if pocket else -16.8,(7.6 if pocket else 5.6)-spread,u)
            z=-1.8+6.8*(1-(1-u)**4)+.9*sin(u*pi)+.38*sin(arc[i]*.067+u)*u
            z+=5.65*g((d+6)/21)*u**2
            if pocket:
                x+=1.35*sin(arc[i]*.039+1)*u
                z+=.87*sin(arc[i]*.081+u)*sin(u*pi)
            if not pocket:
                # Bound lip lies just over the closed teeth, with a small
                # relief at the slider for the free swinging pull.
                z-=1.35*u*(1-g(d/22))
                z+=.38*sin(d*.22)*u*(1-u)
            return path[i]+right*hand*x+out*z
        ix=list(range(len(path)))
        def uv(u,i):
            return (3746+136*u,1000+1024*int(pull>.7)-975*arc[i]/arc[-1]) if pocket else (1682+124*u,2010-1980*arc[i]/arc[-1])
        self.grid(seq(self.n(6,5,3,2)),ix,section,uv,flip=hand<0)
        self.grid([0,1],ix,lambda u,i:section(1,i)-out*1.65*u,
                  lambda u,i:(1945+23*u,36+arc[i]*2.2),flip=hand<0)
        if self.lod<2:
            self.rod([section(1,i)-out*.64 for i in ix],.74,1950,6)
            self.rod([section(.12,i)+out*.24 for i in ix[::2]],.57,1954,4)
    def ziptrack(self,centres,right,out,pull,hand):
        # Sample by the distance along the sewn channel. Each half-tooth
        # keys into the opposite bank. Leave a continuous cord at distance.
        path=np.asarray(centres)
        arc=np.r_[0,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
        def at(d):
            j=np.searchsorted(arc,d).clip(1,len(path)-1)
            return blend(path[j-1],path[j],(d-arc[j-1])/(arc[j]-arc[j-1]))
        length=arc[-1]
        self.grid([-1,0,1],arc,lambda u,d:at(d)+right*(u*5.4)+out*(.25-.62*abs(u)),
                  lambda u,d:(1873+36*u,32+2.2*d))
        for s in [-1,1]:
            self.rod(path+right*(s*2.45)+out*.47,.84,1850,4)
        slider=length*pull
        if self.lod==0:
            for i,d in enumerate(np.arange(3,length-3,2.95)):
                if abs(d-slider)<8:continue
                s=1 if i%2 else -1
                root=at(d)
                # The long concealed part of the barrel zip needs only its
                # angled crown. Retain the full section in the pull opening.
                if length>500 and abs(d-slider)>102:
                    ids=[self.vertex(at(d+y)+right*x+out*h) for x,y,h in
                         [(s*3,-1.65,.98),(-s*.65,-.83,1.82),(-s*.65,.83,1.82),(s*3,1.65,.98)]]
                    self.face(ids if s<0 else ids[::-1],[(1819,40),(1832,40),(1835,46),(1822,46)])
                    continue
                # Rounded trapezoidal cross section, darker at the tape.
                ends=[]
                for side,w,h in [(s*3.1,2.38,1.32),(-s*.65,1.21,1.82)]:
                    ends.append([self.vertex(at(d+offset)+right*side+out*z) for offset,z in
                                 [(-w,.12),(-w*.69,h),(w*.69,h),(w,.12)]])
                a,b=ends
                for k in range(3):
                    ids=[a[k],b[k],b[k+1],a[k+1]]
                    self.face(ids if s<0 else ids[::-1],[(1819,40),(1832,40),(1835,46),(1822,46)])
                self.face(b if s<0 else b[::-1],[(1825,36),(1825,39),(1834,39),(1834,36)])
        # Stamped slider with two opposed plates, twin rails, top bridge,
        # pivot shaft, open pull eye and flattened end of the paddle.
        C=at(slider)
        up=unit(at(slider+6)-at(slider-6))
        n=unit(np.cross(right,up))
        def point(x,y,z):
            return C+right*x+up*y+n*z
        def plate(y,half,r,z,h):
            poly=[(-half+1,-r),(half-1,-r),(half,-r+1),(half+.8,r-1),
                  (half-.3,r),(-half+.3,r),(-half-.8,r-1),(-half,-r+1)]
            rings=[]
            for a,d in [(1,z),(1,z+h*.70),(.86,z+h)]:
                rings.append([self.vertex(point(u*a,y+v*a,d)) for u,v in poly])
            for a,b in zip(rings,rings[1:]):
                for j in range(8):
                    k=(j+1)%8
                    self.face([a[j],a[k],b[k],b[j]],[(2011,50),(2013,62),(2024,62),(2024,50)])
            for k in range(1,7):
                for row in (rings[-1],rings[0][::-1]):
                    self.face([row[0],row[k],row[k+1]],[(2014,95),(2026,108),(2017,107)])
        plate(0,5,7,-.75,1.42)
        plate(0,5,7,1.56,1.65)
        for s in [-1,1]:
            self.rod([point(s*4.6,-5,.25),point(s*5.1,5,1.89)],.87,2013,6)
        self.rod([point(0,-4,2.8),point(0,-3.1,5.9),point(0,2.8,6.1),point(0,4,2.9)],1.45,2018,7)
        loop=[(-3,0),(3,0),(3.9,-1.2),(3.9,-5),(5.6,-12),(5.4,-16),(3.6,-18),
              (-3.6,-18),(-5.4,-16),(-5.6,-12),(-3.9,-5),(-3.9,-1.2)]
        def tab(x,y):
            return point(x-(.74 if length>500 else .56)*y*hand,y+.31*x*hand,4.5-.06*y)
        self.rod([tab(x,y) for x,y in loop],1.17,2020,7,True)
        self.rod([tab(-4,-6),tab(4,-6)],1.26,2015,6)
        self.rod([tab(-4.65,-15.8),tab(4.65,-15.8)],1.85,2023,7)
        for d in (2,length-2):
            self.rod([at(d)-right*3,at(d)+right*3],1.45,2011,5)
    def pocket(self,upper):
        bottom,top=(462,742) if upper else (65,397)
        # Full, slightly skewed pocket panels. Negative valleys have rolled shoulders.
        def cloth(x,t):
            def ridge(l):
                return -g(l)*1.24+.59*g(l+1.55)+.35*g(l-1.6)
            # Pull each seam corner toward its stitch junction. The bulge
            # in the middle of each panel falls away around the end gussets.
            corner=abs(x)**5*(2*t-1)**6
            u=((111 if upper else 107)-6*corner)*x+1.2*sin(6*t+1.4*x)+1.7*sin(4*t+x)
            if not upper:u-=8*x*g((t-.10)/.21)+5*g((x-.8)/.29)*sin(7*t)
            h=bottom+t*(top-bottom)+1.12*wave(3*x+.55*t)+2*x-8*corner*(2*t-1)
            h+=4*(1-x*x)*sin(5*t+x)
            d=195-11*x*x-8*(2*t-1)**4+1.5*wave(5*x+t*4)+1.6*wave(9*t-1.8*x)
            d-=9*corner
            d+=4.8*sin(2*t+1)*(1-x*x)
            if not upper:d+=3.1*x+6*t-8*g((x+.67)/.32)*g((t-.13)/.14)
            edge=g((abs(x)-1)/.21)
            gather=g((t-.98)/.119)+g((t-.018)/.099)
            # Keep the welt softly rolled between the corner tacks.
            phase=9*x+5*t+1.15*sin(5*x+7*t)
            d+=1.35*wave(phase)*gather+.92*wave(15*t+3*x+sin(8*t))*edge
            h+=gather*(2.4*sin(5*x+4*t)+1.8*sin(10*x+t))*(1-x*x)
            d+=3.2*g((t-.945+.013*sin(6*x))/.048)*(1-x*x)
            d+=1.95*wave(11*t+5*x)*g(abs(x)/.31)
            if upper:
                d+=9*ridge((t-.86+.18*x+.046*sin(6*x))/.047)*g((x-.55)/.51)
                d+=6.3*ridge((t-.36+.21*x)/.056)*g((x+.61)/.56)
                d+=5.1*ridge((t-.14-.24*x)/.048)*g((x-.63)/.53)
                d+=6*ridge((x+.84-.68*(1-t))/.11)*g((t-.94)/.19)
            else:
                d+=18*ridge((t-.54-.48*x-.028*sin(4*x))/.072)*g((x-.38)/.68)
                d+=11*ridge((t-.57+.38*x)/.056)*g((x+.65)/.44)
                d+=5*ridge((x+.45+.57*t)/.14)*g(t/.29)
                d+=6*ridge((t-.12-.20*x)/.048)*g((x-.38)/.55)
            # Darts springing from the zipper ends and sewn corners.
            creases=([(-.70,.63,-.28,.25,4.4),(.8,.87,-.38,.29,7),(.19,.72,.18,.27,6.1),
                       (-.76,.12,.37,.23,5.4),(.56,.16,-.22,.34,5.1),(.34,.56,.16,.26,4.1),
                       (-.35,.46,-.19,.45,3.7),(-.35,.92,.27,.31,6.3)]
                     if upper else [(-.53,.89,-.27,.36,8.6),(.6,.94,-.10,.35,6),(-.65,.23,.56,.43,6.9),
                                    (-.7,.61,-.23,.25,4.2),(.51,.36,.36,.43,5.4),(.36,.09,-.15,.31,5.6)])
            for cx,ct,k,w,b in creases:
                l=(t-ct-k*(x-cx)-.018*sin(9*(x-cx)))/.028
                d+=b*.77*ridge(l)*g((x-cx)/w)
            # Broad eased folds with pinched valleys and rolled crests.
            # Follow the pull of the pocket corners. Keep the zipper under
            # tension, with a little more slack in the lower pouch.
            eased=1-g(x/.25)
            if upper:
                d=181+(d-181)*.86
                d+=eased*(7*ridge((t-.63-.25*x+.08*x*x)/.042)*g((x-.61)/.39)
                            +6*ridge((t-.81+.12*x)/.038)*g((x+.58)/.44))
            else:
                d+=eased*(9*ridge((x-.37-.54*(t-.56)+.094*sin(5*t))/.16)*g((t-.45)/.39)
                           +8*ridge((t-.13+.11*x)/.055)*g((x+.46)/.35))
            # Fan the excess out of the bound corners. On the lower pouch
            # one long trough runs up from the zip to the outside corner.
            if upper:
                d+=eased*(5.7*ridge((t-.40+.17*x-.043*sin(5*x))/.052)*g((x-.41)/.46)
                          +4.8*ridge((t-.22+.17*x)/.043)*g((x+.54)/.41))
            else:
                d+=eased*(10*ridge((x-.16-.86*t+.082*sin(4*t))/.13)*g((t-.48)/.48)
                          +7*ridge((t-.97-.14*x+.035*sin(4*x))/.047)*g((x+.51)/.5))
            relax=(1-.68*g((abs(x)-1)/.10))*(1-.6*g(min(t,1-t)/.042))
            d=184+(d-184)*relax
            d=blend(d,192-5*(2*t-1)**4+2.6*sin(8*t+int(upper)),.94*g((x/.26)**2))
            d-=1.25*g(x/.10)+2*g((abs(x)-1)/.068)+2*g((t-1)/.033)
            return vec(u,h,d)
        nx,ny=self.n(40,24,14,8),self.n(56,31,17,9)
        # Weld the cloth panels along the entire bound perimeter.
        self.join={}
        self.grid(seq(nx)*2-1,seq(ny),cloth,lambda x,t:(464+448*x,1152-t*1136 if upper else 2020-t*828))
        def wall(i,u,v):
            x,t=[(u,0),(1,.5+u/2),(-u,1),(-1,.5-u/2)][i]
            front=cloth(x,t)
            if v==0:return front
            back=vec(99*x,bottom+5+t*(top-bottom-12),23)
            q=blend(front,back,v)
            ripple=sin(pi*v)*(1.9*wave(6*u+3*v+i)+1.8*wave(2*u-4*v)+4)
            ripple+=6.2*g((v-.12)/.14)+4*g((v-.55)/.21)-5*g((v-.67)/.055)
            ripple-=7.0*g((v-.32-.43*u)/.08)*g((u-.52)/.47)
            ripple-=6.0*g((v-.29+.26*u)/.057)*g((u+.51)/.4)
            if i==2:
                # Full, soft crown just behind the front pocket seam.
                ripple+=8*g((v-.19-.028*sin(5*u))/.16)*(1+.37*sin(7*u+3*v))
            ripple-=3.0*g((v-.17+.1*sin(3*u))/.047)
            if i in (1,3):
                crease=(u-.12+(v-.31)*(1.5 if upper else -1.73))/.115
                ripple+=(-10*g(crease)+5*g(crease+1.55))*g((v-.32)/.25)
                pull=(u+.66-.92*v+.065*sin(8*v))/.095
                ripple+=(-7*g(pull)+4*g(pull+1.52))*g((v-.29)/.26)
            q+=[vec(0,-1,0),vec(1,0,0),vec(0,1,0),vec(-1,0,0)][i]*(ripple*(1-u**6)*.84*min(1,v/.08))
            # The side panels tuck into the binding around the pocket base.
            # Keep the sewing line straight where the material is under tension.
            if i in (1,3):
                q[0]=blend(q[0],(99 if i==1 else -99),min(1,max(0,(v-.51)*6))*(1-u**6))
            return q
        for i in range(4):
            if i:self.join=seams
            cols=seq(nx if i%2==0 else ny)*2-1
            self.grid(cols,seq(self.n(14,10,6,3)),lambda u,v:wall(i,u,v),lambda u,v:(960+int(upper)*350+v*320,184+361*i+u*167),True)
            seams=self.join
            self.join=None
            if self.lod<3:
                self.rod([wall(i,u,0) for u in cols],1.47,1944,5)
                if self.lod<2:
                    self.rod([wall(i,-1,v) for v in seq(14)],1.95,1950,5)
        self.join=None
        if self.lod<2:
            # Long double binding sewn all the way down the trunk at the
            # junction with the pocket. Corresponding points use the trunk
            # surface rather than a projection onto a flat backing.
            for sign in [-1,1]:
                def binding(x,t):
                    h=bottom+5+t*(top-bottom-9)
                    a=sign*(.966+.074*x)
                    return self.cover(a,h/862)+vec(sign*1.7,0,1.6)
                rows=seq(self.n(40,24,12,8))
                self.grid(seq(4)*2-1,rows,binding,lambda x,t:(1744+62*x,47+t*1564),flip=sign<0)
                self.rod([binding(1,t) for t in rows],1.32,1954,5)
        if self.lod<3:
            path=[cloth(.042,t)+vec(0,0,1.95) for t in seq(ny)]
            self.storm(path,vec(1,0,0),vec(0,0,1),.84 if upper else .50,pocket=True)
    def landing(self,a,h):
        # Interpolate the actual tessellated barrel. A procedural sample of
        # the ideal surface can sit several mm inside the triangles at folds.
        if self.shadow:
            return vec(121*signpow(sin(a),.77),h,111*signpow(cos(a),.77)-3)
        grid,rows=self.barrel
        u=((a+pi)%T)/T*(len(grid[0])-1)
        i=int(u)
        j=np.searchsorted(rows,h/862).clip(1,len(rows)-1)
        def at(r):
            return blend(self.local[grid[r][i]],self.local[grid[r][i+1]],u-i)
        return blend(at(j-1),at(j),(h/862-rows[j-1])/(rows[j]-rows[j-1]))

    def sew(self,edge,xs,ys,socket,half,start):
        # Sweep the same edge ring onto the sack, so the tape, fold and
        # stitched tongue share vertices. Socket height is the loaded end.
        angle,h,heading=socket
        up=vec(0,heading,0)
        def frame(a):
            du=unit(self.landing(a+.02,h)-self.landing(a-.02,h))
            return unit(np.cross(du,vec(0,1,0)))
        normal=frame(angle)
        if normal@vec(sin(angle),0,cos(angle))<0:normal=-normal
        sign=1 if start else -1
        tangent=unit(np.cross(up,normal))
        # Match the section's width sense before rounding the hem.
        coords=np.asarray([self.local[v] for v in edge])
        if (np.asarray(xs)@coords)@tangent<0:tangent=-tangent
        facing=unit(np.cross(sign*up,tangent))@normal
        rows=self.n(10,7,4,2)
        prev=edge
        length=48 if half>15 else 39
        for j in range(rows+1):
            t=j/rows
            level=h-heading*length*t
            row=[]
            for x,y in zip(xs,ys):
                # Find the width on the curved panel by chord length.
                a=angle
                origin=self.landing(angle,level)
                dist=half*x*(1+.09*sin(pi*t))
                for _ in range(3):
                    deriv=(self.landing(a+.004,level)-self.landing(a-.004,level))/.008
                    a+=np.clip((dist-(self.landing(a,level)-origin)@tangent)/
                               np.copysign(max(50,abs(deriv@tangent)),deriv@tangent),-.2,.2)
                # Back of the tape sinks into the shell at the seam.
                depth=1.18+1.55*y*facing+.48*(1-x*x)+1.3*(1-t)**12
                row.append(self.vertex(self.landing(a,level)+normal*depth))
            for k in range(len(row)):
                l=(k+1)%len(row)
                def uv(i,r):
                    return (4032+58*xs[i],18+224*max(0,r)/rows)
                f=[prev[k],prev[l],row[l],row[k]]
                coords=[uv(k,j-1),uv(l,j-1),uv(l,j),uv(k,j)]
                if j==0:coords=[(1744+57*xs[i],90+q) for i,q in [(k,0),(l,0),(l,15),(k,15)]]
                self.face(f[::-1] if start else f,coords[::-1] if start else coords)
            prev=row
        return row
    @staticmethod
    def pad_trim(end):
        t=np.clip((61-end)/55,0.,1.)
        return t*t*(3-2*t)

    def band(self,line,out,width,thick,pad=False,start=None,finish=None):
        line=np.array(line)
        length=np.r_[0,np.linalg.norm(np.diff(line,axis=0),axis=1).cumsum()]
        if self.shadow:
            width*=.94
            thick*=.84
        a=self.n(12 if pad else 8,8,6,4)
        for i,q in enumerate(line):
            t=unit(line[min(i+1,len(line)-1)]-line[max(0,i-1)])
            w=unit(np.cross(out[i],t));z=np.cross(t,w)
            row=[];xs=[];ys=[]
            # Taper the foam before its webbing enters the adjuster.
            end=min(length[i],length[-1]-length[i])
            trim=self.pad_trim(end) if pad else 0.
            for j in range(a):
                theta=T*(j+.5)/a
                x=signpow(cos(theta),.43);y=signpow(sin(theta),.45)
                crown=1.+(.22*(1-x*x) if pad else .08*(1-x*x))
                row.append(self.vertex(q+w*x*width*(1-.40*trim)/2+z*y*crown*thick*(1-.46*trim)/2))
                xs.append(x);ys.append(y)
            if i==0:
                first=row
                if start and not self.shadow:
                    first=self.sew(first,xs,ys,start,width*(.32 if pad else .5),True)
            else:
                for k in range(a):
                    l=(k+1)%a
                    dark=pad and ys[k]+ys[l]<-.9
                    uv=lambda j,r:((1879+37*xs[j] if dark else 1744+62*xs[j]),32+length[r]*1.69)
                    self.face([last[k],last[l],row[l],row[k]],[uv(k,i-1),uv(l,i-1),uv(l,i),uv(k,i)])
            last=row
        if finish and not self.shadow:
            row=self.sew(row,xs,ys,finish,width*(.32 if pad else .5),False)
        for j in range(1,a-1):
            for f in [[first[0],first[j+1],first[j]],[row[0],row[j],row[j+1]]]:
                self.face(f,[(1695,25),(1792,35),(1735,60)])
    def slider(self,c,t,w):
        """Tan three-slot ladder lock. The two folds wrap separate crossbars."""
        if self.lod>1:return
        t=unit(t)
        z=unit(np.cross(t,w))
        w=np.cross(z,t)
        def point(x,y,h):
            return c+w*x+t*y+z*h
        def mould(profile,half,lift=0):
            # Clockwise in the view from the front. Small bevels catch light on the rim.
            profile=np.asarray(profile,float)
            mid=profile.mean(axis=0)
            uv=[(3934+x,110+y) for x,y in profile]
            rings=[]
            for h,factor in [(-half,.90),(-half+.68,1),(half-.68,1),(half,.90)]:
                row=[self.vertex(point(x,y,h+lift)) for x,y in mid+(profile-mid)*factor]
                if rings:
                    last=rings[-1]
                    for i in range(len(row)):
                        j=(i+1)%len(row)
                        self.face([last[j],last[i],row[i],row[j]],[(3920,30),(3930,30),(3930,40),(3920,40)])
                rings.append(row)
            for i in range(1,len(row)-1):
                tri=[0,i,i+1]
                for face,ids in [(rings[0],tri),(rings[-1],tri[::-1])]:
                    self.face([face[k] for k in ids],[uv[k] for k in ids])
        for sign in [-1,1]:
            wall=[(14,-16),(17,-18),(18.5,-15),(19,-3),(18.6,10),(17,16),(14,16)]
            mould([(sign*x,y) for x,y in wall[::sign]],5)
        for y,r in [(-16,1.8),(-5.6,2.1),(5.3,2.25)]:
            mould([(-15,y-r),(15,y-r),(15,y+r),(-15,y+r)],2 if y< -10 else 2.3,6.6 if y< -10 else 0)
        mould([(-17,13),(17,13),(17,16),(13,19),(7,21),(0,22),(-7,21),(-13,19),(-17,16)],3.25)
        def fold(section):
            # Transport the normal around the return so the webbing never flips.
            path=np.array([point(0,y,h) for y,h in section])
            normals=[unit(np.cross(tan,w)) for tan in np.gradient(path,axis=0)]
            self.band(path,normals,25,2.0)
        fold([(-38,0),(-23,-2),(-15,-4.4),(-6,-3.6),(-3.4,-3),(-2,-1.6),(-2,1.6),
              (-3.4,3),(-6,3.6),(-11,3.55),(-16,3.1),(-25,4.7),(-38,3)])
        fold([(21,-5.6),(14,-5),(5,-3.5),(2.8,-2.9),(1.6,-1.5),(1.6,1.7),(3,3),
              (5.4,3.6),(8,3.7),(10,2.4),(10.4,-1),(11,-4),(14,-7.8),(23,-8.6)])
        if self.lod==0:
            for y in [-34,-32,-25,-23]:
                self.rod([point(x,y,4.9 if y<-30 else 5.9) for x in [-12,12]],.58,1690,5)
    def web(self,points,width=25,normal=(0,0,1),pad=False):
        line=[]
        for a,b in zip(points,points[1:]):
            for t in seq(self.n(4,3,2,1))[:-1]:line.append(blend(np.array(a),np.array(b),t))
        line.append(np.array(points[-1]))
        self.band(line,[np.array(normal)]*len(line),width,10 if pad else 3.2,pad)
    def harness(self):
        if self.slung:
            # Spine frame in mm: down the back, forward, out to the left.
            # Keep the return in the axilla until it has cleared the back of
            # the upper arm. Only then turn out toward the backpack variant.
            wide=self.slung in (2,4)
            vest=self.slung in (2,3)
            upper=(pi-.22,675,1) if wide else (pi+.27,683,1)
            bottom=(pi-.19 if wide else pi+.14,221,1)
            def lift(socket,dy,depth):
                a,h,_=socket
                p=self.landing(a,h)+vec(sin(a)*depth,dy,cos(a)*depth)
                return self.rot@p+self.origin
            top=lift(upper,8,12)
            foot=lift(bottom,12,10)
            # The outside of the pad faces up as it leaves the bag, then
            # rolls forward over the clavicle. Mesh stays on the concave side.
            # Control rows are centre and outward normal. With another
            # backpack, roll the outer edge down onto the shoulder while
            # the inner edge follows the existing harness. The vest also
            # adds height under the crown and depth at the chest.
            if wide:
                shoulder=[
                    [*(top+vec(-21,18,-14)),-.88,-.45,.1],
                    [-127,-149,-21,-.91,-.33,.52],
                    [-144,-114,-36,-.97,-.18,.68],
                    [-149,-79,-42,-.96,.19,.70],
                    [-136,-48,-44,-.78,.57,.63],
                    [-112,-28,-44,-.56,.8,.47]]
                if not vest:
                    for row,drop in zip(shoulder,[2,6,9,8,6,4]):
                        row[0]+=drop
            else:
                shoulder=[
                    [*(top+vec(-27,23,32)),-.88,-.45,.1],
                    [-143,-144,-101,-.96,-.24,.18],
                    [-153,-109,-81,-1,-.12,.16],
                    [-150,-75,-68,-1,.31,.1],
                    [-135,-42,-60,-.76,.65,.02],
                    [-108.4,-21 if vest else -29,-54,-.54,.84,.04]]
            controls=[
                [*top,-.64,-.77,0],
                *shoulder,
                [-80,1 if vest else -4,-37 if vest else -53,-.38,.93,.1],
                [-45,18 if vest else 13,-26 if vest else -52,-.24,.96,.17],
                [-8,27 if vest else 23,-16 if vest else -51,-.08,.97,.22],
                [25,29 if vest else 24,-12 if vest else -50,.18,.93,.33],
                [58,24 if vest else 17,-12 if vest else -49,.45,.66,.61],
                [84,6 if vest else -7,-20 if vest else -49,.38,.32,.91],
                [108,-51,-54 if vest else -65,.1,0,1],
                [132,-112,-65,0,-.15,1],
                [155,-164,-69 if wide else -92,.12,-.29,1],
                [*(foot+vec(-58,18,-42 if wide else 16)),.08,-.92,.38],
                [*(foot+vec(-18,7,-9 if wide else 3)),0,-1,.13],
                [*foot,0,-1,0]]
            raw=np.array(controls,float)
            if wide:
                raw[7:13,2]=[-39,-30,-22,-17,-7,10]
                raw[7:9,4:]=[[.92,.36],[.96,.26]]
                raw[7:13,1]+=[-13,-15,-16,-15,-8,4] if vest else [-8,-7,-8,-6,0,8]
                raw[13,:3]=[139,-34,-51]
                raw[14,0]=146
                raw[13,3:]=[.22,-.55,.80]
                raw=np.insert(raw,13,[[110,9,15,.36,.06,.93],[128,-7,3,.25,-.46,.85]],axis=0)
            if vest and not wide:
                raw[7:13,1]+=[8,11,12,14,12,11]
            if not wide and not vest:
                raw[7:12,1]-=[9,11,12,8,3]
            tang=np.gradient(raw,axis=0)
            run=[]
            for j,(a,b) in enumerate(zip(raw,raw[1:])):
                if j==10:k=len(run)
                for t in seq(max(3,round(np.linalg.norm(b[:3]-a[:3])/8)))[:-1]:
                    run.append(blend(a,b,t*t*(3-2*t))+t*(1-t)*((1-t)*tang[j]-t*tang[j+1]))
            run=np.array(run+[raw[-1]])
            run_pos=run[:,:3]
            line=(run_pos-self.origin)@self.rot
            n=np.array([unit(t) for t in run[:,3:]])@self.rot
            steps=self.n(1,2,3,4)
            foam_start=len(self.local)
            for lower in [False,True]:
                if lower:foam_end=len(self.local)
                trim=0 if self.shadow or self.lod>1 else 3
                a,b=(k+trim,len(line)-1) if lower else (0,k-trim)
                inds=list(range(a,b,steps))+[b]
                run=line[inds].copy()
                if lower and trim:
                    run[0]=line[k]+unit(line[k+1]-line[k-1])*21-n[k]*3.5
                    run[1]-=n[inds[1]]*2.0
                self.band(run,n[inds],28 if lower else 55,3.4 if lower else 11,not lower,
                          None if lower else upper,bottom if lower else None)
            web_end=len(self.local)
            t=unit(line[k+1]-line[k-1]);w=unit(np.cross(n[k],t))
            z=unit(np.cross(t,w))
            self.slider(line[k]+z*5,t,w)
            # The adjustable half doubles round the bar, runs through the
            # keeper, then breaks away from the load near the loose end.
            if self.lod<=2:
                ids=np.arange(k+(3 if self.lod<2 else 0),min(k+12,len(line)-2))
                # Feed the working length behind the adjustment bar and
                # drape the doubled end over it. Keep the facing and width
                # consistent as the lower web turns under the arm.
                tangents=np.gradient(line,axis=0)
                out=np.array([unit(np.cross(tangents[i],np.cross(n[i],tangents[i]))) for i in ids])
                turn=np.linspace(0,1,len(ids))[:,None]
                tail=line[ids]+out*(5.2+8*turn**2)
                if self.lod<2:
                    tail[:2]=[line[k]+t*21+z*5.5,line[k]+t*29+z*6]
                    out[0]=z
                self.band(tail,out,25,2.35)
                if self.lod<2:
                    # Short folded hem on the back of the loose end.
                    self.band(tail[-3:]-out[-3:]*2.35,out[-3:],24,2.25)
            piping_start=len(self.local)
            if self.lod<=1:
                for sign in [-1,1]:
                    edge=[line[j]+sign*25*unit(np.cross(n[j],line[j+1]-line[j-1]))+n[j]*1.5 for j in range(8,k-7,2)]
                    self.rod(edge,2.65,1950,5)
            # Blend into the clavicle across the crown only. Match the
            # piping to the foam and keep both sewn ends and the lock fixed.
            # The rigid roll rocks about the top seam as the wearer
            # goes prone. Fade that movement out along the two webbing
            # returns so the arm loop can stay on the torso.
            self.rock=np.zeros(len(self.local))
            self.rock[:foam_start]=1
            for i in range(foam_start,foam_end):
                self.rock[i]=np.clip(1-np.linalg.norm(self.local[i]-line[0])/85,0,1)
            for i in range(foam_end,web_end):
                self.rock[i]=np.clip(1-np.linalg.norm(self.local[i]-line[-1])/130,0,1)
            self.crown={}
            arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line[:k+1],axis=0),axis=1))]
            mid=arc[np.argmin(run_pos[:k+1,0])]
            fade=np.clip(np.minimum((arc-24)/(mid-24),(arc[-1]-arc-46)/(arc[-1]-mid-46)),0,1)
            weights=fade*fade*(3-2*fade)
            for i in [*range(foam_start,foam_end),*range(piping_start,len(self.local))]:
                j=np.argmin(np.sum((line[:k+1]-self.local[i])**2,axis=1))
                self.crown[i]=weights[j]
            if not self.shadow:
                # The second pad lies flat along the rear, its mesh against
                # the pack. The tail continues below its outward-facing lock.
                a=pi+.48 if wide else pi-.48
                outer=vec(sin(a),0,cos(a))
                down=vec(0,-1,0)
                centre=lambda h,r:self.landing(a,h)+outer*r
                stow=[centre(h,8.5+4*sin(pi*t)) for t,h in zip(seq(self.n(30,18,12,8)),684-369*seq(self.n(30,18,12,8)))]
                self.band(stow,[outer]*len(stow),46,8,True,(a,694,-1))
                lock=centre(295,13)
                self.slider(lock,down,np.cross(outer,down))
                self.band([lock+20*down-outer*5,centre(253,8),centre(230,9),centre(209,6)],
                          [outer]*4,26,2.6,False,None,(a,199,1))
        else:
            # Both straps lie splayed around the grounded pack. Their mesh
            # faces in toward the shell and the moulded thumb lips face out.
            for s in [-1,1]:
                def pt(u,h,d):return vec(u*s,h,d)
                top=(pi-s*.70,673,1)
                bottom=(pi-s*.47,143,1)
                outer=vec(0,0,-1)
                first=self.landing(*top[:2])+pt(6,8,-8)
                last=self.landing(*bottom[:2])+pt(3,12,-7)
                def curved(ctrl):
                    ctrl=np.asarray(ctrl)
                    slopes=np.gradient(ctrl,axis=0)
                    line=[]
                    for i,(a,b) in enumerate(zip(ctrl,ctrl[1:])):
                        for t in seq(self.n(4,3,2,1))[:-1]:
                            line.append(blend(a,b,t*t*(3-2*t))+t*(1-t)*((1-t)*slopes[i]-t*slopes[i+1]))
                    return np.array(line+[ctrl[-1]])
                # In the resting pose the loops fall out to either side.
                # Leave the stitched tab along the panel, then turn the
                # width across the arch so its lining faces the shoulder.
                line=curved([first,pt(101,698,-104),pt(119,713,-102),pt(143,718,-99),
                             pt(166,706,-99),pt(182,675,-100),pt(190,629,-107),
                             pt(194,558,-110),pt(194,475,-115),pt(190,411,-117),
                             pt(188,359,-120)])
                t=np.gradient(line,axis=0)
                # The pad opens from a narrow sewn root. Ease back to the
                # buckle plane along the straight run, below the shoulder.
                turn=curved([[v] for v in [.56,.76,1.19,1.57,1.57,1.52,1.38,
                                            1.03,.59,.19,0]])[:,0]
                axes=np.column_stack((-np.cos(turn),np.zeros(len(line)),-s*np.sin(turn)))
                facing=np.array([unit(n) for n in np.cross(t,axes)])
                self.band(line,facing,56,11,True,top)
                if self.lod<2:
                    # The piping follows the same taper as the foam.
                    # Bury its cut ends in the stitched neck at each end.
                    arc=np.r_[0,np.linalg.norm(np.diff(line,axis=0),axis=1).cumsum()]
                    for sign in [-1,1]:
                        edge=[]
                        for j in range(1,len(line)-1):
                            w=unit(np.cross(facing[j],t[j]))
                            end=min(arc[j],arc[-1]-arc[j])
                            trim=self.pad_trim(end)
                            rim=26.2*(1-.40*trim)-2.4*trim
                            edge.append(line[j]+w*sign*rim+facing[j]*1.5*(1-trim))
                        self.rod(edge,2.05,1954,5)
                lock=pt(188,339,-124)
                self.slider(lock,vec(0,-1,0),vec(-1,0,0))
                web=curved([pt(188,320,-119),pt(178,282,-121),pt(143,245,-123),
                            pt(94,216,-122),pt(77,183,-119),last])
                self.band(web,[outer]*len(web),26,2.8,False,None,bottom)
                self.web([pt(188,318,-115),pt(193,299,-124),pt(211,261,-126),pt(219,212,-128),
                          pt(216,165,-129),pt(212,123,-125),pt(218,72+23*s,-124)],normal=outer)
        if not self.shadow and self.lod<3:
            # The hip webbing leaves a sewn tab behind the vertical side binding.
            # A short return threads the centre bar, with the loose end below it.
            for hand in [-1,1]:
                angle=hand*2.19
                normal=vec(sin(angle),0,cos(angle))
                down=vec(0,-1,0)
                across=np.cross(normal,down)
                def anchor(h):
                    return self.cover(angle,h/862)
                link=anchor(228)+normal*11
                self.slider(link,down,across)
                strap=[anchor(h)+normal*3 for h in [298,286,271,254]]
                strap.extend([link-down*21-normal*2])
                self.band(strap[1:],[normal]*(len(strap)-1),28,2.6,False,(angle,297,-1))
                tail=[link+down*19-normal*6,link+down*24-normal*6]
                for t in seq(self.n(15,10,6,4))[1:]:
                    tail.append(link+down*(24+188*t)+normal*(-6+24*t+7*sin(6*t))+across*(7*sin(4*t)))
                self.band(tail,[normal]*len(tail),27,2.2)
                self.rod([tail[-1]+across*x for x in (-13,13)],1.65,1945,6)
        # Grab loop and anchor bands rooted beneath the upper seam.
        starts=[(pi+.176,753,1),(pi-.176,753,1)]
        handle=[vec(32*sin(a),764+38*cos(a),-121-6*cos(a)) for a in np.linspace(-pi/2,pi/2,17)]
        self.band(handle,[vec(0,0,-1)]*len(handle),22,3.2,False,*starts)
    def shadow_mesh(self):
        def volume(half,depth,lo,hi,d):
            n=32
            rows=[]
            uv=[(0,0)]*3
            for h in [lo,hi]:
                rows.append([self.vertex([half*signpow(sin(a),.60),h,d+depth*signpow(cos(a),.60)]) for a in np.arange(n)*T/n])
            for k in range(n):
                j=(k+1)%n
                a,b=rows
                self.face([a[k],a[j],b[j]],uv);self.face([b[j],b[k],a[k]],uv)
            for j in range(1,n-1):
                self.face([a[0],a[j+1],a[j]],uv);self.face([b[0],b[j],b[j+1]],uv)
        volume(105,95,13,821,-3)
        # Inset upper volume follows the new shoulder of the roll.
        volume(99,89,786,857,3)
        volume(67,58,850,881,5)
        for a,b in [(75,387),(472,732)]:volume(92,48,a,b,126)
        self.harness()
        triangles=[]
        for ids in self.f:
            for j in range(1,len(ids)-1):
                triangles.append([ids[0],ids[j],ids[j+1]])
        self.f=triangles
        self.tex=[[(0,0)]*3 for _ in triangles]

def build():
    version,original=read(ROOT/'sked_pack.p3d')
    import copy
    for role,name in enumerate(('sked_pack','sked_slung','sked_slung_pack','sked_slung_vest','sked_slung_light_pack')):
        lods=copy.deepcopy(original)
        if role:lods=[L for L in lods if L['res']<=10000]
        for L in lods:
            if L['res']>10000:continue
            b=Bag(int(L['res']),role)
            if b.shadow:b.shadow_mesh()
            else:
                b.trunk()
                for u in [True,False]:b.pocket(u)
                b.harness()
            b.output(L)
            if role:
                prop=b'autocenter\0'.ljust(64,b'\0')+b'0\0'.ljust(64,b'\0')
                L['tags'].append([1,'#Property#',prop])
        if role:
            axes=['pad_origin','pad_x','pad_y','pad_z','roll_a','roll_b']
            tags=[[1,name,bytes(int(i==j) for j in range(len(axes)))] for i,name in enumerate(axes)]
            # Axis across the top anchor, in MLOD X,Z,Y order.
            pivot=(b.rot@vec(0,685,-111)+b.origin)/1000
            c,s,_=b.turn
            x,y,z=pivot
            p=vec(x,(y+.04)*c+(z+.24)*s-.04,-(y+.04)*s+(z+.24)*c-.24)
            across=vec(0,.51,.86)
            pts=[[0,0,0,0],[.1,0,0,0],[0,0,.1,0],[0,.1,0,0],[*p,0],[*(p+across*.1),0]]
            lods.append(dict(hdr=lods[0]['hdr'],res=1e15,pts=pts,
                             nrm=[],faces=[],tags=tags+[[1,'#Property#',prop]]))
        write(ROOT/(name+'.p3d'),version,lods)
if __name__=='__main__':build()

