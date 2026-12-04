"""NAR 60-0041 / 60-0063. Units are metres, file axes X right, Y up, Z forward.
Deployed envelope from NAR's product listing. The open Talon rails are centred
at X +/-0.24725, Y 0.1226. Wheel diameter and hardware are photo estimates.
"""
from math import sin, cos, pi
from pathlib import Path
import numpy as np
from build_pocket_bvm import PModel, col, memory, write, RES_PROPS

OUT = Path(__file__).resolve().parents[1] / "addons/acme_talon/carrier"
HW = r"acme_talon\data\talon_hw_co.paa"
MAT = r"acme_talon\data\talon_hw.rvmat"
TIRE, RIM, STEEL, FOAM, SHELL = [col(*v) for v in
    [(0.024,.023,.022),(.045,.048,.048),(.42,.43,.41),(.085,.082,.077),(.058,.053,.048)]]
X,Y,Z = np.eye(3)
R = .254
AXLE = .4
RAIL = .24725

def rod(m, a, b, radius, tex=HW, sides=12, square=False):
    a,b=np.array(a),np.array(b)
    axis=b-a
    length=np.linalg.norm(axis)
    axis=axis/length
    up=Y if abs(axis@Y)<.85 else Z
    if square:
        m.roundbox((a+b)/2,axis,up,length/2,radius,radius,tex,8)
    else:
        m.revolve([(0,0),(radius,0),(radius,length),(0,length)],a,axis,up,sides,tex)

def box(m, c, half, tex):
    x,y,z=half
    m.roundbox(c,Z,Y,z,x,y,tex,12)

def select(m, name, start):
    m.weights.setdefault(name,{}).update(dict.fromkeys(range(start,len(m.pts)),1.))

def wheel(m, c, detail):
    c=np.asarray(c)
    def turn(profile,tex):
        m.revolve(profile,c,X,Y,48 if detail else 24,tex)
    turn([(.207,-.017),(.229,-.023),(.247,-.018),(R-.004,-.009),
          (R-.004,.009),(.247,.018),(.229,.023),(.207,.017),(.207,-.017)],TIRE)
    turn([(.189,-.013),(.195,-.018),(.209,-.017),(.214,-.011),(.214,.011),
          (.209,.017),(.195,.018),(.189,.013),(.189,-.013)],RIM)
    turn([(0,-.023),(.037,-.021),(.043,-.012),(.043,.012),(.037,.021),(0,.023)],RIM)
    # Five pairs of tapered, swept spokes leave the characteristic triangular cutouts.
    for k in range(5):
        a=2*pi*k/5
        def pt(r,angle,x=0):
            return c+[x,r*cos(angle),r*sin(angle)]
        for sign in (-1,1):
            profile=[(.032,a+sign*.04),(.061,a+sign*.20),(.144,a+sign*.29),
                     (.194,a+sign*.45),(.196,a+sign*.58),(.16,a+sign*.44),
                     (.071,a+sign*.35),(.034,a+sign*.42)]
            g=[[[*pt(r,t,x)] for r,t in profile] for x in (-.006,.006)]
            m.grid(g,RIM,lambda p:p-c,smooth=False)
            for x,d in ((-.006,-1),(.006,1)):
                ids=[m.addf(pt(r,t,x)) for r,t in profile]
                for i in range(3):
                    m.quad([ids[i],ids[i+1],ids[6-i],ids[7-i]],RIM,X*d,False)
    for i in range(52 if detail else 28):
        theta=2*pi*i/(52 if detail else 28)
        rad=np.array([0,cos(theta),sin(theta)])
        tangent=np.cross(X,rad)
        for s in (-1,1):
            m.roundbox(c+rad*(R-.005)+X*s*.009+tangent*s*.003,tangent,rad,
                       .010,.008,.005,TIRE,4)
    rod(m,c-X*.024,c+X*.024,.014,STEEL,6)

def folded_frame(m):
    # The two long rails nest alongside the wheel uprights; the handles turn in.
    for sign in (-1,1):
        x=sign*RAIL
        for z in (.40,.49):
            rod(m,[x,.022,z],[x,.895,z],.017)
            box(m,[x,.863,z],[.026,.036,.031],HW)
            rod(m,[x-.027,.845,z],[x+.027,.845,z],.009,STEEL,6)
        rod(m,[x,.07,.47],[x,.78,.395],.016)
        rod(m,[x,.27,.40],[x,.64,.51],.012)
        rod(m,[x,.63,.50],[x,.88,.52],.013)
        rod(m,[x,.775,.52],[x,.88,.52],.015,RIM)
    for y,z in ((.254,.4),(.58,.4),(.68,.49)):
        rod(m,[-RAIL,y,z],[RAIL,y,z],.014)
    for sign in (-1,1):
        rod(m,[sign*RAIL,.20,.48],[-sign*RAIL,.47,.4],.011)

def frame(m,detail):
    for sign in (-1,1):
        x=sign*RAIL
        for z,base in ((AXLE,R),(-.50,.012)):
            rod(m,[x,base,z],[x,.872,z],.017)
            box(m,[x,.821,z],[.023,.048,.030],HW)
            # Saddle and an over-centre bail. The bail rotates outboard to release.
            box(m,[x,.866,z],[.025,.008,.031],RIM)
            for edge in (-1,1):
                box(m,[x+edge*.025,.885,z],[.004,.023,.031],HW)
            start=len(m.pts)
            for dz in (-.021,.021):
                rod(m,[x+sign*.025,.892,z+dz],[x+sign*.021,.9155,z+dz],.004,RIM)
                rod(m,[x+sign*.021,.9155,z+dz],[x-sign*.023,.9155,z+dz],.004,RIM)
            rod(m,[x-sign*.023,.9155,z-.021],[x-sign*.023,.9155,z+.021],.004,RIM)
            name=('l' if sign<0 else 'r')+('f' if z>0 else 'b')
            select(m,'jaw_'+name,start)
            rod(m,[x-.029,.837,z],[x+.029,.837,z],.009,STEEL,6)
        rod(m,[x,.798,-.50],[x,.21,AXLE],.017)
        rod(m,[x,.14,-.50],[x,.59,AXLE],.014)
        rod(m,[x,.64,-.50],[x,.64,-.77577],.013)
        rod(m,[x,.64,-.69],[x,.64,-.77577],.015,RIM)
        # External cam brake, pivot pin and lever beside the tire.
        box(m,[sign*.287,.512,.40],[.018,.016,.038],RIM)
        start=len(m.pts)
        rod(m,[sign*.277,.51,.37],[sign*.277,.56,.29],.008,RIM)
        rod(m,[sign*.277,.56,.29],[sign*.32,.56,.29],.008,RIM)
        select(m,'brake_'+('l' if sign<0 else 'r'),start)
        # Grab loop welded to the sloping brace. Its feet lie on the rail centreline.
        loop=[(x,.596,-.19),(x,.63,-.185),(x,.633,-.176),
              (x,.546,-.043),(x,.536,-.036),(x,.495,-.036)]
        for a,b in zip(loop,loop[1:]):
            rod(m,a,b,.004,HW,8)
        rod(m,[x-.024,.425,.071],[x+.024,.425,.071],.009,STEEL,6)
        start=len(m.pts)
        wheel(m,[sign*.32525,R,AXLE],detail)
        select(m,'wheel_'+('l' if sign<0 else 'r'),start)
    for y,z in ((R,AXLE),(.577,AXLE),(.68,-.50)):
        rod(m,[-RAIL,y,z],[RAIL,y,z],.014)
    # Retaining loop on the axle crossmember, visible from either end.
    loop=[(.12,.59,.4),(.12,.575,.38),(.12,.48,.365),(.12,.457,.386),
          (.12,.46,.406),(.12,.497,.423),(.12,.581,.422),(.12,.59,.4)]
    for a,b in zip(loop,loop[1:]):
        m.roundbox((np.array(a)+b)/2,np.subtract(b,a),X,np.linalg.norm(np.subtract(b,a))/2,.002,.008,RIM,8)
    for s in (-1,1):
        rod(m,[s*RAIL,.15,-.50],[-s*RAIL,.31,AXLE],.010)
        rod(m,[s*.03,.68,-.50],[s*.135,.68,-.50],.021,STEEL)
        if detail:
            for t in np.linspace(.035,.132,18):
                rod(m,[s*t,.68,-.50],[s*(t+.002),.68,-.50],.022,RIM,10)

    moving = set().union(*(set(w) for w in m.weights.values()))
    m.weights['working_frame'] = dict.fromkeys(set(range(len(m.pts))) - moving,1.)
    start=len(m.pts);folded_frame(m);select(m,'folded_frame',start)

def carrying_case(m,detail):
    # Coordinates from the manufacturer's 48 x 29.5 x 12.5 inch case.
    box(m,[0,.018,0],[.60,.018,.366],SHELL)
    for s in (-1,1):
        box(m,[s*.597,.108,0],[.012,.105,.369],SHELL)
        box(m,[0,.108,s*.361],[.596,.105,.012],SHELL)
        box(m,[s*.58,.203,0],[.009,.010,.353],FOAM)
    box(m,[0,.058,0],[.578,.018,.344],FOAM)
    start=len(m.pts)
    folded_frame(m)
    for i in range(start,len(m.pts)):
        x,y,z=m.filept(i)
        m.pts[i]=np.array([y-.455,x,.083+(z-.4)*.38])
    select(m,'packed_frame',start)
    for s in (-1,1):
        start=len(m.pts);wheel(m,[0,0,0],detail)
        for i in range(start,len(m.pts)):
            x,y,z=m.filept(i);m.pts[i]=np.array([s*.28+y,z,.158+x])
        select(m,'packed_'+('l' if s<0 else 'r'),start)
    start=len(m.pts)
    box(m,[0,.270,0],[.6096,.035,.37465],SHELL)
    # Molded foam faces inward. A recessed circular well receives each tire.
    angles = np.arange(64)*2*pi/64
    uv = np.column_stack((np.cos(angles),np.sin(angles)))
    for side in (-1,1):
        cx=.289*side
        outside=uv*np.minimum(.289/np.maximum(abs(uv[:,0]),1e-8),
                              .351/np.maximum(abs(uv[:,1]),1e-8))[:,None]
        rings=[]
        for outline,height in ((outside,.213),(.259*uv,.213),(.25*uv,.219),
                               (.244*uv,.236),(.001*uv,.236)):
            rings.append(np.column_stack((cx+outline[:,0],np.full(len(uv),height),outline[:,1])))
        m.grid(rings,FOAM,lambda p:-Y)
    for s in (-1,1):
        box(m,[s*.595,.222,0],[.009,.012,.362],RIM)
        box(m,[0,.222,s*.358],[.59,.012,.008],RIM)
    for x in np.linspace(-.54,.54,10):
        box(m,[x,.306,0],[.018,.0115,.292],SHELL)
    select(m,'lid',start)
    for i,x in enumerate((-.49,0,.49)):
        start=len(m.pts)
        box(m,[x,.215,-.374],[.024,.037,.006],RIM)
        box(m,[x,.213,-.381],[.011,.020,.003],STEEL)
        select(m,'latch_'+str(i+1),start)
    for x in (-.30,.30):
        for edge in (-.063,.063):
            rod(m,[x+edge,.16,-.36],[x+edge,.12,-.39],.007,RIM)
        rod(m,[x-.063,.12,-.39],[x+.063,.12,-.39],.011,RIM)

def build(name,draw):
    levels=[]
    for res in (1,3):
        m=PModel({HW:MAT});draw(m,res==1)
        lod=m.level(res,RES_PROPS)
        # Sample the long painted pole strip in the Talon's own hardware atlas.
        for corners,tex,_ in lod['faces']:
            if tex==HW:
                for i,(v,n,_,_) in enumerate(corners):
                    x,y,z=lod['points'][v];corners[i]=(v,n,.625+.13*z,.104+.075*y)
        levels.append(lod)
    geom=PModel()
    if name=='wheel_carrier':
        blocks=[([s*.247,.44,z],[.02,.43,.029]) for s in (-1,1) for z in (-.50,.40)]
        blocks += [([s*.325,.254,.40],[.024,.253,.18]) for s in (-1,1)]
        blocks += [([0,.55,.40],[.24,.02,.02])]
        mem={'chest_actions':[0,.56,0],'frame_point':[0,.56,0],'rail_seat':[0,.894,0]}
        for s,k in ((-1,'l'),(1,'r')):
            mem['axle_'+k+'0']=[s*.30,R,AXLE];mem['axle_'+k+'1']=[s*.35,R,AXLE]
            mem['brake_axis_'+k+'0']=[-.01,.51,.37]; mem['brake_axis_'+k+'1']=[.01,.51,.37]
            for z,j in ((AXLE,'f'),(-.50,'b')):
                for dz,h in ((-.03,'0'),(.03,'1')):
                    mem['pivot_'+k+j+h]=[s*(RAIL+.025),.892,z+dz]
        mass=19.05
    else:
        blocks=[([0,.157,0],[.605,.157,.37])]
        mem={'chest_actions':[0,.23,-.36],'frame_point':[0,.15,-.10],'wheel_l_point':[-.28,.18,0],'wheel_r_point':[.28,.18,0],
             'hinge0':[-.52,.22,.36],'hinge1':[.52,.22,.36]}
        for i,x in enumerate((-.49,0,.49)):
            mem['latch'+str(i+1)+'a']=[x-.02,.182,-.374];mem['latch'+str(i+1)+'b']=[x+.02,.182,-.374]
        mass=25.4
    for i,(c,h) in enumerate(blocks):
        start=len(geom.pts);box(geom,c,h,'');select(geom,'Component%02d'%(i+1),start)
    levels.append(geom.level(1e13,{'autocenter':'0'},[mass/len(geom.pts)]*len(geom.pts)))
    points = memory(mem)
    for key in mem:
        if key.endswith(("0","a")):
            end = key[:-1] + ("1" if key.endswith("0") else "b")
            if end in mem:
                points["weights"][key[:-1]] = points["weights"][key] | points["weights"][end]
    levels.append(points)
    write(OUT/(name+'.p3d'),levels)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    build('wheel_carrier',frame)
    build('wheel_case',carrying_case)
