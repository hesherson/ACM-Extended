"""NAR adjustable IV pole for the Talon II. Profiles in mm, Y up.
The post origin is the top of the head knuckle. The sliding mast origin
is the highest point on the hanger. Both parts have autocenter disabled.
"""
import numpy as np
from build_talon_knuckles import ADDON
from build_talon_strap_arcs import write

MAT=rb"acme_talon\data\talon_iv.rvmat"
BLACK=b"#(argb,8,8,3)color(0.032,0.024,0.021,1,co)"
GLINT=b"#(argb,8,8,3)color(0.072,0.058,0.048,1,co)"
RUBBER=b"#(argb,8,8,3)color(0.011,0.012,0.013,1,co)"


class Metal:
    def __init__(self):
        self.p,self.n,self.f=[],[],[]

    def tube(self,path,radius,paint=BLACK,sides=20):
        path=np.array(path,dtype=float)
        radius=np.broadcast_to(radius,(len(path),))
        start=len(self.p)
        travel=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        along=np.gradient(path,axis=0)
        along/=np.linalg.norm(along,axis=1)[:,None]
        for centre,t,r in zip(path,along,radius):
            for a in np.arange(sides)*2*np.pi/sides:
                normal=np.array([np.cos(a),t[2]*np.sin(a),-t[1]*np.sin(a)])
                self.p.append((*((centre+normal*r)*.001),0))
                self.n.append(-normal)
        for i in range(len(path)-1):
            for j in range(sides):
                vs=[]
                for k,l in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                    v=start+sides*k+l%sides
                    vs.append((v,v,l/sides,travel[k]/85))
                self.f.append((vs,0,paint,MAT))
        # The last ring is closed with a small crown, with no visible
        # hollow end or sharp square silhouette on the turned wire.
        for i,d in [(0,-1),(len(path)-1,1)]:
            v=len(self.p)
            self.p.append((*((path[i]+along[i]*d*radius[i]*.15)*.001),0))
            self.n.append(-d*along[i])
            for j in range(sides):
                a=start+sides*i+j
                b=start+sides*i+(j+1)%sides
                self.f.append(([(k,v,.5,.5) for k in ([a,b,v] if d<0 else [b,a,v])],0,paint,MAT))

    def turn(self,profile,paint=BLACK):
        self.tube([(0,y,0) for y,r in profile],[r for y,r in profile],paint,24)

    def save(self,part):
        write(ADDON/f'talon_iv_{part}.p3d',self.p,self.n,self.f)


def main():
    post=Metal()
    # Keep the insert inside the existing 14 mm knuckle bore. The swaged
    # shoulder seats above it, with a heavier 18 mm barrel and 14 mm slide.
    post.turn([(-43,5.75),(-42.6,6.25),(-5,6.25),(-1,6.45),(0,6.65),
               (1,7.3),(3,8.5),(5,8.94),(7,9),(415,9)])
    post.turn([(0,8.5),(.5,9.35),(1.7,9.35),(2.5,8.75)])
    post.turn([(400,8.95),(401,9.75),(403,10.25),(420,10.25),(421,10),(422,9)])
    post.turn([(404,10.23),(405,10.5),(416,10.5),(417,10.23)],RUBBER)
    for y in (405.5,407.5,409.5,411.5,413.5,415.5):
        post.turn([(y-.4,10.45),(y,10.85),(y+.4,10.45)])
    post.turn([(421.7,9.35),(422.2,9.2),(422.6,7.12)],GLINT)
    post.save("post")

    head=Metal()
    head.turn([(-429,6.7),(-428,7),(-46,7),(-42,7.3),(-30,7.3)])
    head.turn([(-44,7.2),(-43.6,8.25),(-43,8.65),(-29.5,8.65),(-29,8.3),(-28.7,7.3)])
    head.turn([(-29,7.25),(-24,7.2),(-15,7),(-9,7.75),(-6,8),(-4,6.8),(-3,4)])
    # One bent rod with an inward return and an open throat at each end.
    wire=2.55
    radius=18.
    centre=8.86*25.4/2-wire-radius
    arc=np.linspace(0,1.40*np.pi,39)
    hook=[(0,-wire-radius+radius*np.cos(a),centre+radius*np.sin(a)) for a in arc]
    hook.extend([(0,-13.8,72.45),(0,-12.6,72.08),(0,-11.6,71.76),(0,-11.1,71.6)])
    path=[(x,y,-z) for x,y,z in reversed(hook)]+hook
    radii=np.full(len(path),wire)
    radii[:3]=[1.05,2.04,2.48]
    radii[-3:]=radii[:3][::-1]
    head.tube(path,radii,sides=16)
    head.save("head")


if __name__=="__main__":
    main()
