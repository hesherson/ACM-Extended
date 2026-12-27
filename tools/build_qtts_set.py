"""Local fitting meshes in mm, with the primary spike seat as the common origin.

The warmer (controller, cartridge, battery, lead and its plug) follows NAR's own
view-only model of the Quantum system for shape, proportions and labels. The
battery keeps the catalogue size; everything here is this script's own mesh.
"""
import math
from pathlib import Path
import subprocess
import tempfile
import shutil
from PIL import Image
import numpy as np
from qtts_surface_art import (battery_surface, battery_underside, battery_panel, controller_panel, rubber_surface,
                              CASE_W, CASE_H, CASE_D, CASE_SIDE, TOP_INSET, UNDER_INSET, PANEL_W, PANEL_H, PANEL_Y,
                              CTL_T, STRIP_W, STRIP_L, STRIP_FOLD, SAND)
from build_iv_administration_set import OUT, PModel, RES_PROPS, CLEAR, WHITE, BLUE, FROST, TO_PAA, col, turned, write, memory, roller_clamp

TAN = col(*(c/255 for c in SAND))   # tan mouldings, the colour of their printed faces
MOULD = col(.418,.359,.267)            # the same plastic inside joints and recesses
RIB = col(.57,.43,.24)              # gold contacts of the edge card
CORD = col(.25,.18,.09)
CABLE = col(.434,.376,.284)            # tan jacket of the power lead
RED = col(.67,.035,.014)
BLACK = col(.032,.032,.029)
PLASTIC = col(.06,.06,.058)         # black mouldings: plug, socket, caps, clip
METAL = col(.50,.51,.52)
AMBER = col(.40,.25,.11,.82)        # clear amber cartridge of the tubing set
CARD = col(.23,.045,.065)
TUBE = col(.71,.77,.76,.52)
# Green lamps of the controller and the battery: self-lit while the warmer
# runs on a patient's line, dark on a set that is only staged.
LENS = r"acm_extended\data\qtts_indicator.rvmat"
GLOW = r"acm_extended\data\qtts_glow.rvmat"
GLOW_MAP = r"acm_extended\data\qtts_glow_ca.paa"
GLOW_RADIUS = 3.4  # mm, less than half the spacing between charge LEDs
GREEN = col(.035,.45,.115)
UNLIT = col(.03,.085,.04)

# Controller body: 63.3 long, 31.1 wide at the cable end and 27.2 at the far
# end, CTL_T thick. It lies along the line in front of it, cable end up.
CTL_L = 63.3
CTL_Y, CTL_Z = 455.0, 13.6          # cable end down the set; underside in front of the fluid line
CARD_V = 33.2                       # the socket boss, from the cable end
CARD_Y = CTL_Y+CARD_V
CARD_REACH = CTL_Z-3.2              # floor of the pocket: the cartridge's flange stops here
# Battery: mouth of the power socket from the middle of the case, and where
# the raised clip bears (above the hook end, below the top face).
SOCKET = (0, CASE_H/2+3.0, 3.5)
CLIP_REACH, CLIP_DEPTH = 26.1, 2.6
CLIP_CASE = (0, CASE_H/2+CLIP_REACH, -(CASE_D/2-CLIP_DEPTH))


def rrect(width, height, radius, n=3):
    """Rounded rectangle about the origin as one loop of 4(n+1) points."""
    loop = []
    for sx,sy,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
        for a in np.radians(np.linspace(start,start+90,n+1)):
            loop.append((sx*(width/2-radius)+radius*math.cos(a),sy*(height/2-radius)+radius*math.sin(a)))
    return loop

def loft(m, rings, texture, caps=(True,True), smooth=False):
    """Convex skin through loops of equal length (mm), closed at either end."""
    rings = np.asarray(rings,float)/1000
    centre = rings.reshape(-1,3).mean(axis=0)
    m.grid(rings,texture,lambda p:p-centre,smooth=smooth)
    axis = rings[-1].mean(axis=0)-rings[0].mean(axis=0)
    for ring,sign,closed in ((rings[0],-1,caps[0]),(rings[-1],1,caps[1])):
        if closed:
            hub = m.addf(ring.mean(axis=0))
            ids = [m.addf(p) for p in ring]
            for j,i in enumerate(ids):
                m.quad([hub,i,ids[(j+1)%len(ids)]],texture,axis*sign,False)

def box(m, low, high, texture, skip=()):
    low,high = np.minimum(low,high),np.maximum(low,high)
    for axis,name in enumerate("xyz"):
        for sign,bound in ((-1,low),(1,high)):
            if name+"-+"[sign > 0] in skip:
                continue
            a,b = [k for k in range(3) if k != axis]
            corners = []
            for da,db in ((0,0),(1,0),(1,1),(0,1)):
                p = np.array(bound,float)
                p[a] = (high if da else low)[a]
                p[b] = (high if db else low)[b]
                corners.append(m.addf(p/1000))
            m.quad(corners,texture,np.eye(3)[axis]*sign,False)

def spun(m, profile, texture, sides, origin, axis, rmod=None, mat=""):
    """Turned part about any axis: profile (radius, height) in mm, its outside on the right."""
    axis = np.asarray(axis,float)
    up = np.array([0.,1.,0.]) if abs(axis[2]) > .9 else np.array([0.,0.,1.])
    m.revolve(np.asarray(profile,float)/1000,np.asarray(origin,float)/1000,axis,up,sides,texture,rmod=rmod,mat=mat)

def pipe(m, points, radius, texture, n=8):
    points = np.asarray(points, dtype=float)
    tangent = np.gradient(points,axis=0)
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    seed = np.eye(3)[np.argmin(np.abs(tangent[0]))]
    frames = []
    for t in tangent:
        seed = seed-t*np.dot(t,seed)
        seed /= np.linalg.norm(seed)
        frames.append((seed,np.cross(t,seed)))
    frames = np.array(frames)
    theta = np.linspace(0,2*math.pi,n,endpoint=False)
    norms = frames[:,0,None]*np.cos(theta)[None,:,None]+frames[:,1,None]*np.sin(theta)[None,:,None]
    return m.grid((points[:,None]+radius*norms)/1000,texture,norms)

def bez(a,b,c,d,n=16):
    a,b,c,d=np.array([a,b,c,d])
    return [(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for t in np.linspace(0,1,n)]

def housing(m,x,y,z,w,h,depth,r,texture):
    rings=[]
    for dz,inset in [(-depth/2,1.4),(-depth/2+1.4,0),(depth/2-1.4,0),(depth/2,1.4)]:
        ring=[]
        for sx,sy,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
            for a in np.radians(np.linspace(start,start+90,4)):
                ring.append([x+sx*(w/2-r)+(r-inset)*math.cos(a),y+sy*(h/2-r)+(r-inset)*math.sin(a),z+dz])
        rings.append(ring)
    rings=np.array(rings)/1000
    center=np.array([x,y,z])/1000
    m.grid(rings,texture,lambda p:p-center,smooth=False)
    for ring,sign in [(rings[0],-1),(rings[-1],1)]:
        hub=m.addf(np.mean(ring,axis=0))
        ids=[m.addf(p) for p in ring]
        for j,i in enumerate(ids):m.quad([hub,i,ids[(j+1)%len(ids)]],texture,[0,0,sign],False)

# Full-length winding follows the arc length of the fluid lumen. Explicit UVs
# keep the pitch constant around bends and cost no extra strand geometry.
def wound_jacket(mesh, path, sides=10, radius=2.15):
    path = np.asarray(path, float)
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    u = np.eye(3)[np.argmin(abs(tangent[0]))]
    distance = 0.
    for i, (point, direction) in enumerate(zip(path,tangent)):
        u = u - direction*np.dot(u,direction)
        u /= np.linalg.norm(u)
        v = np.cross(direction,u)
        angles = np.arange(sides)*2*math.pi/sides
        normals = np.outer(np.cos(angles),u)+np.outer(np.sin(angles),v)
        ring = [mesh.addf(p/1000) for p in point+radius*normals]
        if i:
            new_distance = distance + np.linalg.norm(point-path[i-1])
            for j in range(sides):
                k = (j+1)%sides
                mesh.quad([prev[j],prev[k],ring[k],ring[j]],r"acm_extended\data\qtts_winding_ca.paa",
                          normals[j]+normals[k],True,[(j/sides,distance/10),((j+1)/sides,distance/10),
                          ((j+1)/sides,new_distance/10),(j/sides,new_distance/10)])
            distance = new_distance
        prev = ring

def spike(m,detail):
    # Seat at Y=0. The 28 mm piercing section enters the port up to its shoulder.
    turned(m,[(0,-28),(1.2,-25),(2.6,-18),(2.8,-4),(2.8,0),
              (5.5,0),(6,2),(5.5,13),(4,15),(3,16),(2.3,22)],WHITE,detail)
    # Flat opposed finger wings of the transfusion spike.
    housing(m,0,4,0,23,3.4,12,1.6,WHITE)

def clamp(m,detail):
    roller_clamp(m,detail,RED,0)

# In the fitted front view +X is the label's right, +Y runs down the hanging set.
def chamber_outlet(paired):
    return np.array([50.,335.,0.] if paired else [0.,135.,0.])

def thermal_sockets(paired):
    x, _, z = chamber_outlet(paired)
    # The lead enters the outer end of the controller's strain relief.
    return {'fluid_out': np.array([x,503.,z])/1000,
            'power_in': np.array([x,CTL_Y-19.,z+CTL_Z+CTL_T/2])/1000}

def thermal_paths(paired,detail):
    outlet = chamber_outlet(paired)
    x, _, z = outlet
    return [[outlet,[x,477,z]], [[x,497,z],[x,503,z]]]

def lumen_models():
    fluids = {"clear":col(.58,.68,.70,.39),"blood":col(.32,.016,.022),
              "plasma":col(.73,.51,.15,.78),"propofol":col(.79,.765,.68)}
    for layout,paired in (("single",False),("pair",True)):
        for kind,tint in fluids.items():
            def core(m,detail):
                for path in thermal_paths(paired,detail):
                    pipe(m,path,1.44,tint)
            emit("qtts_lumen_"+layout+"_"+kind,core)

def controller_section(v, inset):
    """One loop round the body at v mm from the cable end: flat faces, rounded edges."""
    a,b = 15.55-1.95*v/CTL_L-inset, CTL_T/2-inset
    r = max(1.8-.55*inset,.5)
    e = a-r
    arc = lambda cx,cy,start:[(cx+r*math.cos(t),cy+r*math.sin(t)) for t in np.radians(start+np.array([22.5,45,67.5]))]
    loop = ([(-e,-b),(-e+.7,-b),(e-.7,-b),(e,-b)]+arc(e,-b+r,-90)+[(a,-b+r),(a,b-r)]+arc(e,b-r,0)
            +[(e,b),(e-.7,b),(-e+.7,b),(-e,b)]+arc(-e,b-r,90)+[(-a,b-r),(-a,-b+r)]+arc(-e,-b+r,180))
    return np.array(loop)+[0,CTL_T/2]

def controller(m, detail, cx, lit=True):
    # Local mm: u across, v from the cable end down the set, w from the
    # underside to the printed face. The printed strip wraps under the cable
    # end, round it and down the top; the rest is black rubber.
    rubber = r"acm_extended\data\qtts_rubber_co.paa"
    label = r"acm_extended\data\qtts_controller_co.paa"
    mm = lambda u,v,w:(cx+u,CTL_Y+v,CTL_Z+w)
    mid = CTL_T/2
    printed = STRIP_L-STRIP_FOLD-CTL_T
    stations = [(0,2.2),(.3,1.25),(.9,.5),(2.2,0),(STRIP_FOLD,0),(printed,0),
                (CTL_L-2.2,0),(CTL_L-.9,.5),(CTL_L-.3,1.25),(CTL_L,2.2)]
    local = np.array([[(u,v,w) for u,w in controller_section(v,inset)] for v,inset in stations])
    ids = [[m.addf(np.array(mm(*p))/1000) for p in row] for row in local]
    centre = np.array([0,CTL_L/2,mid])
    strip = lambda p,top:(p[0]/STRIP_W+.5,(STRIP_FOLD+p[2]+(p[1] if top else -p[1]))/STRIP_L)
    for i in range(len(stations)-1):
        for j in range(24):
            corners = [(i,j),(i,(j+1)%24),(i+1,(j+1)%24),(i+1,j)]
            pts = [local[a][b] for a,b in corners]
            if 12 <= j < 15 and stations[i+1][0] <= printed+1e-6:
                tex,uv = label,[strip(p,True) for p in pts]
            elif j < 3 and stations[i+1][0] <= STRIP_FOLD+1e-6:
                tex,uv = label,[strip(p,False) for p in pts]
            elif j < 3 or 12 <= j < 15:
                tex,uv = rubber,[(.75*(p[0]/STRIP_W+.5),p[1]/STRIP_L) for p in pts]
            else:
                # side walls carry the parting line of the two shells
                tex,uv = rubber,[(.75+.25*p[2]/CTL_T,p[1]/STRIP_L) for p in pts]
            m.quad([ids[a][b] for a,b in corners],tex,np.mean(pts,axis=0)-centre,True,uv)
    for row,pts,sign in ((ids[0],local[0],-1),(ids[-1],local[-1],1)):
        middle = pts.mean(axis=0)
        hub = m.addf(np.array(mm(*middle))/1000)
        for j in range(24):
            face = [middle,pts[j],pts[(j+1)%24]]
            if sign < 0:
                tex,uv = label,[(p[0]/STRIP_W+.5,(STRIP_FOLD+p[2])/STRIP_L) for p in face]
            else:
                tex,uv = rubber,[(.75*(p[0]/STRIP_W+.5),p[2]/STRIP_L) for p in face]
            m.quad([hub,row[j],row[(j+1)%24]],tex,[0,sign,0],False,uv)

    # Hipped tan nose on the cable end, then the ribbed strain relief. Each
    # groove of the relief is cut half way round, turn about from the last.
    loft(m,[[mm(u,.4,mid+w) for u,w in rrect(24,7.4,1.6)],
            [mm(u,-2.0,mid+w) for u,w in rrect(8.2,6.2,1.6)]],TAN,caps=(False,True))
    girth = lambda h:3.3+.55*(h-3.2)/13
    grooves = [4.2+2.4*k for k in range(5)]
    profile = [(2.75,0),(2.75,1.6),(3.2,2.0),(3.3,3.2)]
    for h in grooves:
        profile += [(girth(h),h),(girth(h)-.5,h+.15),(girth(h)-.5,h+.9),(girth(h),h+1.05)]
    profile += [(3.85,16.2),(3.7,17.0),(2.0,17.0)]
    def staggered(r,h,angle):
        for k,start in enumerate(grooves):
            if start+.1 < h*1000 < start+.95 and math.cos(angle+k*math.pi) < -.2:
                return r+.0005
        return r
    spun(m,profile,TAN,detail,mm(0,-2.0,mid),(0,-1,0),staggered)

    # Two light bars wrap the cable end from the printed face to the underside.
    # They are lit while the warmer runs on a patient's line, by day and by night.
    lens = LENS if lit else ""
    green = GREEN if lit else UNLIT
    near = np.array(mm(0,8,mid))/1000
    for side in (-1,1):
        def bar_column(offset, height, extension=0):
            u = 7.1+offset
            hip = .4-2.4*(12-u)/(12-4.1)      # the sloping face of the nose under the bar
            path = np.array([(5.0+extension,0),(2.2,0),(.9,.5),(.3,1.25),(hip,1.72),(hip,CTL_T-1.72),
                             (.3,CTL_T-1.25),(.9,CTL_T-.5),(2.2,CTL_T),(5.0+extension,CTL_T)])
            along = np.gradient(path,axis=0)
            out = np.column_stack((-along[:,1],along[:,0]))
            out /= np.linalg.norm(out,axis=1)[:,None]
            return np.array([mm(side*u,v,w) for v,w in path+height*out])/1000
        columns = [bar_column(offset,.14+crown) for offset,crown in ((-.72,0),(0,.08),(.72,0))]
        bar = [[m.addf(p) for p in column] for column in columns]
        for c in range(2):
            for i in range(len(columns[0])-1):
                corners = [(c,i),(c+1,i),(c+1,i+1),(c,i+1)]
                m.quad([bar[a][b] for a,b in corners],green,
                       np.mean([columns[a][b] for a,b in corners],axis=0)-near,True,mat=lens)
        if lit:
            # Follow the lens round both bends. Stretch the centre of the
            # optical falloff along the bar, leaving a round fade at each end.
            r = GLOW_RADIUS
            glow = []
            for offset in (-r, r):
                curve = bar_column(offset, .32)
                ends = bar_column(offset, .32, r)
                glow.append(np.vstack([ends[0], curve, ends[-1]]))
            v = [0, *np.linspace(.48,.52,len(curve)), 1]
            ids = [[m.addf(p) for p in edge] for edge in glow]
            for i in range(len(v)-1):
                corners = [(0,i),(1,i),(1,i+1),(0,i+1)]
                m.quad([ids[a][b] for a,b in corners], GLOW_MAP,
                       np.mean([glow[a][b] for a,b in corners],axis=0)-near,
                       True, [(a,v[b]) for a,b in corners], mat=GLOW)

    # Wedge-shaped boss under the body. Its pocket takes the flange of the
    # cartridge and passes the edge card through the slot in its floor.
    ring = lambda width,length,radius,w:[mm(u,CARD_V+v,w) for u,v in rrect(width,length,radius)]
    tip,mouth,floor = ring(18.3,7.2,1.6,-6.2),ring(17.3,6.2,1.1,-6.2),ring(16.9,5.8,1.0,-3.2)
    loft(m,[ring(21.5,14.5,2.4,.3),tip],PLASTIC,caps=(False,False))
    m.grid(np.array([tip,mouth])/1000,PLASTIC,lambda p:[0,0,-1],smooth=False)
    axis = np.array(mm(0,CARD_V,0))/1000
    m.grid(np.array([mouth,floor])/1000,PLASTIC,lambda p:[axis[0]-p[0],axis[1]-p[1],0],smooth=False)
    hub = m.addf(np.mean(floor,axis=0)/1000)
    rim = [m.addf(np.array(p)/1000) for p in floor]
    for j,i in enumerate(rim):
        m.quad([hub,i,rim[(j+1)%len(rim)]],col(.02,.02,.02),[0,0,-1],False)

    # Slotted tab on the far end, level with the parting line.
    box(m,mm(-8.25,CTL_L-.4,5.6),mm(8.25,CTL_L+4.9,7.6),PLASTIC)
    for w,sign in ((7.63,1),(5.57,-1)):
        slot = [mm(u,CTL_L+v,w) for u,v in ((-4.6,1.7),(4.6,1.7),(4.6,3.2),(-4.6,3.2))]
        m.quad([m.addf(np.array(p)/1000) for p in slot],col(.012,.012,.012),[0,0,sign],False)


def cartridge(m, detail, x):
    # Amber in-line T of the tubing set. Stepped sleeves take the wound line
    # at both ends; a plate and flange carry the edge card out to the controller.
    turned(m,[(2.5,473),(2.9,473.5),(2.9,478),(3.4,478.3),(3.4,483.4),(3.9,483.7),(3.9,485.6),
              (4.7,485.9),(4.7,490.5),(3.9,490.8),(3.9,492.5),(3.4,492.8),(3.4,497.7),(2.9,498),
              (2.9,501.5),(2.5,502)],AMBER,detail,(x,0,0))
    loft(m,[[(x+u,y,z) for u,z in ((-4.7,2.0),(4.7,2.0),(8.3,7.4),(-8.3,7.4))]
            for y in (CARD_Y-1.8,CARD_Y+1.8)],AMBER)
    loft(m,[[(x+u,CARD_Y+v,z) for u,v in rrect(16.6,5.6,1.0)] for z in (7.4,CARD_REACH)],AMBER)
    loft(m,[[(x+u,CARD_Y+v,z) for u,v in rrect(15.0,1.6,.3,1)] for z in (CARD_REACH,CARD_REACH+6.7)],CARD)
    # Gold fingers of two lengths on both faces of the card.
    tip = CARD_REACH+6.35
    for face in (-1,1):
        for i,length in enumerate((4.6,4.6,3.2,4.6,3.2,3.2,4.6,3.2,4.6,4.6)):
            u = x-5.85+1.3*i
            finger = [[u-.225,CARD_Y+.82*face,tip-length],[u+.225,CARD_Y+.82*face,tip-length],
                      [u+.225,CARD_Y+.82*face,tip],[u-.225,CARD_Y+.82*face,tip]]
            m.quad([m.addf(np.array(p)/1000) for p in finger],RIB,[0,face,0],False)


def tail(m,detail,warm=False,paired=False,lit=True):
    if paired:
        # Two barbs feed the clear neck of the shared transfusion chamber.
        for side in (-1,1):
            pipe(m,[[50+6*side,182,0],[50+4*side,187,0],[50,193,0]],2.7,FROST)
        turned(m,[(3.5,188),(4.3,190),(4,193),(6.4,194),(7.05,195.4),
                  (7.05,197),(6.6,197.8),(6.6,213.8),(6.8,214.5)],CLEAR,detail,(50,0,0))
        turned(m,[(1.65,193),(1.75,212),(2,214.5)],FROST,detail,(50,0,0))
    origin=chamber_outlet(paired)
    spine_x = origin[0]
    if not warm and not paired:
        pipe(m,[origin,[0,137,0]],2,TUBE)
        return
    for path in thermal_paths(paired,detail):
        wound_jacket(m,path)
    # The fluid runs through the disposable cartridge even with the controller off.
    cartridge(m,detail,spine_x)
    if warm:
        controller(m,detail,spine_x,lit)

def held_battery(m, detail, hanger):
    x,y,z=105,-hanger+90,26
    battery_case(m,x,y,z,detail,raised=True)
    # Hanging cord from the bag's eyelet to the foot of the raised clip.
    foot = [x,y-CASE_H/2-CLIP_REACH-2.2,z+CASE_D/2-CLIP_DEPTH]
    pipe(m,bez(foot,[x+20,foot[1]-23,foot[2]+8],[0,-hanger+10,0],[0,-hanger,0]),1.8,CORD)

def held_socket(hanger):
    return [(105+SOCKET[0])/1000,(-hanger+90+SOCKET[1])/1000,(26+SOCKET[2])/1000]

def battery_case(m,x,y,z,detail,raised=False,lit=True,cap=True):
    # NAR battery body H 4.5 x W 3.25 x D 1.25 inches. The lid joins a
    # quarter of the way down; the label face is +Z, the hook end is -Y.
    w,h,d = CASE_W,CASE_H,CASE_D
    top = z+d/2
    sides = max(8,detail//2)
    # The ribbed lengths of the long walls stand .4 inside the envelope.
    side = (CASE_SIDE[:3]+[(38.8,-34.4),(38.4,-34.0),(38.4,-27.0),(38.8,-26.6)]+CASE_SIDE[3:5]
            +[(w/2,-9.4),(w/2-.4,-9.0),(w/2-.4,44.6)]+CASE_SIDE[5:])
    outline = np.array(side + [(-u,v) for u,v in reversed(side[1:-1])])
    step = np.roll(outline,-1,axis=0)-outline
    edge = np.column_stack((step[:,1],-step[:,0]))
    edge /= np.linalg.norm(edge,axis=1)[:,None]
    away = edge+np.roll(edge,1,axis=0)          # outward at each corner of the outline
    away = np.column_stack((away,np.zeros(len(away))))
    def ring(depth, inset):
        xy = outline * [1-2*inset/w,1-2*inset/h]
        return np.column_stack((xy[:,0]+x,xy[:,1]+y,np.full(len(xy),z+depth)))/1000
    layers = [(-d/2,UNDER_INSET),(-14.3,.9),(-12.6,0),(7.3,0),(7.5,.6),
              (8.3,.6),(8.5,0),(12.3,0),(14.6,.9),(d/2-.4,TOP_INSET)]
    rings = [ring(depth,inset) for depth,inset in layers]
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        m.grid(np.array([a,b]),MOULD if i==4 else TAN,np.array([away,away]),smooth=False)
    for rim,normal in ((rings[0],[0,0,-1]),(rings[-1],[0,0,1])):
        midpoint=np.mean(rim,axis=0)
        hub=m.addf(midpoint)
        ids=[m.addf(pt) for pt in rim]
        front=normal[2]>0
        for j,k in enumerate(ids):
            n=(j+1)%len(ids)
            pts=(midpoint,rim[j],rim[n])
            # the underside is read from below, so its artwork runs the other way across
            uv=[((1 if front else -1)*(p[0]*1000-x)/w+.5,(p[1]*1000-y)/h+.5) for p in pts]
            m.quad([hub,k,ids[n]],r"acm_extended\data\qtts_shell_co.paa" if front else r"acm_extended\data\qtts_under_co.paa",
                   normal,False,uv,mat=r"acm_extended\data\qtts_shell.rvmat" if front else r"acm_extended\data\qtts_under.rvmat")
    if detail >= 24:
        for sx in (-1,1):
            for start,end,wall in ((-34.0,-27.0,38.4),(-9.0,44.6,w/2-.4)):
                count = int((end-start-1.4)//2.8)+1
                first = start+(end-start-2.8*(count-1)-1.4)/2
                for k in range(count):
                    for low,high in ((-12.6,7.3),(8.5,12.3)):
                        box(m,(x+sx*wall,y+first+2.8*k,z+low),(x+sx*(wall+.4),y+first+2.8*k+1.4,z+high),
                            TAN,skip=("x-" if sx > 0 else "x+",))
    # Membrane label, .4 proud of the lid and level with the catalogue depth, with a sloping edge.
    left,right,upper,lower = x-PANEL_W/2,x+PANEL_W/2,y+PANEL_Y-PANEL_H/2,y+PANEL_Y+PANEL_H/2
    corners = [(left,upper),(right,upper),(right,lower),(left,lower)]
    m.quad([m.addf(np.array([a,b,top])/1000) for a,b in corners],r"acm_extended\data\qtts_panel_co.paa",
           [0,0,1],False,[(0,0),(1,0),(1,1),(0,1)])
    spread = lambda a,b:(a+.5*np.sign(a-x),b+.5*np.sign(b-y-PANEL_Y))
    for (a,b),(c,e) in zip(corners,corners[1:]+corners[:1]):
        skirt = [(a,b,top),(c,e,top),spread(c,e)+(top-.4,),spread(a,b)+(top-.4,)]
        m.quad([m.addf(np.array(p)/1000) for p in skirt],TAN,[(a+c)/2-x,(b+e)/2-y-PANEL_Y,1],False)
    if lit:
        # Charge lamps: Low, Med, High. Lit while the warmer runs, by day and by night.
        for across in (.468,.618,.766):
            cx,cy = x+(across-.5)*PANEL_W,y+PANEL_Y-.24*PANEL_H
            spun(m,[(.95,0),(.7,.09),(0,.09)],GREEN,8,(cx,cy,top+.02),(0,0,1),mat=LENS)
            uv = [(0,0),(1,0),(1,1),(0,1)]
            plane = [[cx+(2*u-1)*GLOW_RADIUS,cy+(2*v-1)*GLOW_RADIUS,top+.22] for u,v in uv]
            m.quad([m.addf(p) for p in np.array(plane)/1000],GLOW_MAP,[0,0,1],False,uv,mat=GLOW)
    # Round button in the label's left wall, vent in the socket end.
    turned(m,[(3.3,-.2),(3.3,.5),(2.3,.7)],TAN,sides,(x-38.8,y-22.3,z+.6),np.array([-1.,0.,0.]))
    turned(m,[(2.3,.7),(2.0,.9),(0,.9)],METAL,sides,(x-38.8,y-22.3,z+.6),np.array([-1.,0.,0.]))
    turned(m,[(1.6,0),(1.6,.3),(0,.3)],METAL,8,(x+23,y+h/2,z+.5))

    # Flanged power socket in the recess of the socket end, with the ring
    # and lanyard of its paddle-shaped dust cap hanging beside the plug.
    at = np.array([x,y,z])+SOCKET
    spun(m,[(7.3,-6.0),(7.3,-5.4),(6.25,-5.3),(6.25,-4.6),(5.2,-4.3),(5.0,-.3),(4.6,0),
            (3.5,0),(3.5,-5.3),(0,-5.3)],PLASTIC,sides+4,at,(0,1,0))
    spun(m,[(2.7,-5.3),(2.7,-1.6),(2.1,-1.6),(2.1,-5.3)],METAL,sides,at,(0,1,0))
    spun(m,[(.8,-5.3),(.8,-1.0),(0,-1.0)],METAL,6,at,(0,1,0))
    floor = at[1]-6.0
    box(m,(at[0]-2.6,floor+.05,at[2]+5.2),(at[0]+2.6,floor+.85,at[2]+10.8),PLASTIC)
    if cap:     # (left out of the item's picture, where the battery stands on this end)
        pipe(m,bez([at[0],floor+.6,at[2]+9.6],[at[0]-3,floor+7,at[2]+13.5],
                   [at[0]-5.5,floor+31,at[2]+11.5],[at[0]-5,floor+50,at[2]+10],10),.45,PLASTIC,5)
        box(m,(at[0]-7.6,floor+50,at[2]+8.9),(at[0]-2.4,floor+56,at[2]+11.1),PLASTIC)
        spun(m,[(0,-1.5),(7,-1.5),(7,1.5),(0,1.5)],PLASTIC,sides+4,(at[0]-5,floor+62.5,at[2]+10),(0,0,1))
        spun(m,[(3.3,1.5),(3.3,3.9),(0,3.9)],PLASTIC,sides,(at[0]-5,floor+62.5,at[2]+10),(0,0,1))

    # Hook end: two ribs behind the folding clip.
    for across in (-2.0,.8):
        box(m,(x+across,y-h/2-.6,top-27.5),(x+across+1.2,y-h/2,top-10),MOULD,skip=("y+",))
    frame_clip(m,x,y-h/2,top,raised)

def frame_clip(m,x,wall,top,raised=False):
    # Black hanging clip hinged under the lid at the hook end. Folded it lies
    # down the end wall; raised it stands above the case in the plane of the label.
    # Local mm: across, along the clip from its hinge, thickness.
    def place(u,a,t):
        if raised:
            return (x+u,wall-1.8-(a-2.0),top-2.6+(t-1.4))
        return (x+u,wall-.4-t,top-.6-a)
    def bar(shape,thick=2.8):
        loft(m,[[place(u,a,t) for u,a in shape] for t in (0,thick)],PLASTIC)
    bar([(-11.5,0),(11.5,0),(11.5,4.0),(-11.5,4.0)],4.2)
    bar([(-13.5,10.1),(-13.5,4.4),(-11.5,2.4),(11.5,2.4),(13.5,4.4),(13.5,10.1)])
    bar([(-13.5,10.1),(-7.85,10.1),(-7.85,26.3),(-13.5,26.3)])
    bar([(-13.5,26.3),(13.5,26.3),(13.5,28.6),(11.5,30.6),(-11.5,30.6),(-13.5,28.6)])
    # The label's right side is open: the gate of the hook.
    bar([(7.85,10.1),(13.5,10.1),(13.5,11.6),(7.85,13.6)])
    bar([(7.85,17.1),(13.5,15.1),(13.5,26.3),(7.85,26.3)])
    for corner in ([(-7.85,10.1),(-5.65,10.1),(-7.85,12.3)],[(-7.85,26.3),(-7.85,24.1),(-5.65,26.3)],
                   [(7.85,26.3),(5.65,26.3),(7.85,24.1)]):
        bar(corner)


def battery_hook(m,x,y,z):
    # Broad moulded C in the plane of the front label. Trace the outside and
    # the inner opening from the upper jaw to the raised nose of the lower jaw.
    outer=np.array([(10.3,4.1),(10.3,-3.7),(9.4,-4.5),(-9.5,-4.5),
                    (-10.3,-3.7),(-10.3,13.9),(-9.6,14.7),(9.3,14.7),
                    (10.1,13.8),(10.1,8.0),(9.6,7.3)])
    inner=np.array([(6.6,5.0),(6.2,1.3),(5.0,0),(-3.6,0),
                    (-5.2,1.5),(-5.2,8.6),(-3.7,10.2),(5.0,10.2),
                    (6.3,9.7),(7.8,8.0),(8.5,7.6)])
    # Offset the broad foot toward the front of the case, clear of the IV bag.
    def point(p,depth):
        u,v=p
        return np.array([x+u,y+v,z+max(v,0)*.35+depth])/1000

    for i in range(len(outer)-1):
        a,b=outer[i:i+2]
        c,d=inner[i:i+2]
        for depth,normal in ((-2.7,[0,0,-1]),(2.7,[0,0,1])):
            m.quad([m.addf(point(p,depth)) for p in (a,b,d,c)],BLACK,normal,False)
        for p,q,away in ((a,b,(a+b-c-d)/2),(c,d,(c+d-a-b)/2)):
            wall=[point(p,-2.7),point(q,-2.7),point(q,2.7),point(p,2.7)]
            m.quad([m.addf(v) for v in wall],BLACK,[away[0],away[1],0],False)
    for i,sign in ((0,1),(-1,-1)):
        a,b=outer[i],inner[i]
        m.quad([m.addf(point(p,h)) for p,h in ((a,-2.7),(b,-2.7),(b,2.7),(a,2.7))],
               BLACK,[0,sign,0],False)
    housing(m,x,y+16,z+5.8,18.3,6,7.4,1.6,BLACK)

def rig_battery(m,detail):
    # The raised clip bears on the rail at the origin.
    battery_case(m,*CLIP_CASE,detail,raised=True)

def hanging_pack(m, detail, lit=True, cap=True):
    # Put the back shell beyond the thickest filled bag. The curved mounting
    # bracket spans the clearance from the lower carabiner rail to the shell
    # and passes through the window of the folded clip.
    battery_hook(m,0,0,0)
    pipe(m,bez([0,16,5.8],[0,17,19],[0,17,40],[0,24,45]),3.5,BLACK,12)
    battery_case(m,0,78,49,detail,lit=lit,cap=cap)
    # Bake gravity into this slot-mounted mesh. Its local +up is world up.
    m.pts = [p * [-1,1,-1] for p in m.pts]


def plug(m, at, sides):
    # Black push-pull plug on the battery end of the lead, pointing up into
    # the socket: metal tip and nose inside it, body, silver ring, boot and
    # ribbed relief below. Its paddle-shaped dust cap hangs on a lanyard.
    x,y,z = at
    down = (0,1,0)
    spun(m,[(0,-13.5),(2.3,-13.5),(2.5,-13),(2.5,-8)],METAL,sides,at,down)
    spun(m,[(2.5,-8),(3.2,-8),(3.2,0),(4.3,0),(4.3,7.5),(4.7,8),(4.7,13.6),(4.5,14)],PLASTIC,sides,at,down)
    spun(m,[(4.5,14),(4.85,14.1),(4.85,15.4),(4.5,15.5)],METAL,sides,at,down)
    spun(m,[(4.5,15.5),(5.0,16),(5.0,20),(3.7,35.5),(3.0,35.7),(3.0,36.9),(3.75,37.1),(3.75,39.3),
            (2.9,39.5),(2.9,40.6),(3.5,40.8),(3.5,43.0),(2.7,43.2),(2.7,44.2),(3.1,44.4),(3.1,46.2),
            (2.0,46.5)],PLASTIC,sides,at,down)
    pipe(m,bez([x-3.0,y+40,z],[x-9,y+44,z],[x-9.5,y+70,z],[x-8,y+86,z],10),.45,PLASTIC,5)
    box(m,(x-10.6,y+86,z-1.1),(x-5.4,y+92,z+1.1),PLASTIC)
    spun(m,[(0,-1.5),(6.5,-1.5),(6.5,1.5),(0,1.5)],PLASTIC,sides,(x-8,y+98,z),(0,0,1))
    spun(m,[(3.4,1.5),(3.4,3.6),(2.6,3.6),(2.6,1.5)],PLASTIC,max(6,sides//2),(x-8,y+98,z),(0,0,1))


def power_cable():
    # File Y runs down the set. The last two curves and the entire socket
    # return have full controller weight, preserving the bend at every reach.
    levels = []
    for lod, detail in [(1,36),(3,20)]:
        start = [-100,-550,0]
        low = [-28,229,0]
        crown = [42,-17,0]
        fall = bez(start,[-100,-250,0],[-108,229,0],low,detail)
        rise = bez(low,[43,229,0],[42,115,0],crown,detail)
        angle = np.linspace(0,math.pi,detail)
        loop = np.column_stack((21*(1+np.cos(angle)),-17-21*np.sin(angle),np.zeros(detail)))
        points = np.vstack((fall[:-1],rise[:-1],loop,[0,1,0]))
        m = PModel()
        rings = pipe(m,points,1.85,CABLE,12 if lod == 1 else 8)
        # Vary the endpoint correction gently along the long legs, leaving
        # several centimetres of strain relief rigid at each end.
        travel = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        weights = np.clip((travel-85)/(travel[len(fall)+len(rise)-3]-85),0,1)
        weights = 1-weights**2*(3-2*weights)
        for ring,w in zip(rings,weights):
            for bone,weight in [('socket',1-w),('battery',w)]:
                if weight > 0:
                    m.weights.setdefault(bone,{}).update(dict.fromkeys(ring,float(weight)))
        # The plug is rigid with the battery end. The lead starts in its shoulder.
        first = len(m.pts)
        plug(m,start,16 if lod == 1 else 8)
        m.weights.setdefault('battery',{}).update(dict.fromkeys(range(first,len(m.pts)),1.0))
        levels.append(m.level(lod,RES_PROPS))
    levels.append(memory({'axis0':[0,0,0],'axis_x':[1,0,0],'axis_y':[0,0,1],
                          'axis_z':[0,1,0],'battery_end':[-.1,-.55,0],
                          'socket_end':[0,0,0]}, {'battery_end':'battery','socket_end':'socket'}))
    write(OUT/'qtts_power_cable.p3d',levels)


def rig_models():
    power_cable()
    pack_socket = [SOCKET[0]/1000,-(78+SOCKET[1])/1000,(49+SOCKET[2])/1000]
    emit("qtts_hanging_pack",hanging_pack,{"bearing":[0,0,0],"power_out":pack_socket})
    # The same with its lamps dark: staged on a stand, not yet on a patient's line.
    emit("qtts_hanging_pack_idle",lambda m,d:hanging_pack(m,d,lit=False),{"bearing":[0,0,0],"power_out":pack_socket})
    emit('qtts_clip_battery',rig_battery,{'bearing':[0,0,0],'power_out':list((np.array(CLIP_CASE)+SOCKET)/1000)})
    emit('qtts_clip_power_link',lambda m,d:pipe(m,[[0,0,0],[0,35,0]],2,CABLE))
    emit('qtts_clip_power_bend',lambda m,d:pipe(m,[[0,0,0],[0,14,0]],2,CABLE))
    for name,paired in [('qtts_clip_warmed',False),('qtts_clip_pair_warmed',True)]:
        emit(name,lambda m,d:tail(m,d,warm=True,paired=paired),
             thermal_sockets(paired))
        emit(name+'_idle',lambda m,d:tail(m,d,warm=True,paired=paired,lit=False),
             thermal_sockets(paired))

def emit(name,make,sockets=None):
    levels=[]
    for lod,detail in [(1,24),(3,12)]:
        m=PModel()
        make(m,detail)
        levels.append(m.level(lod,RES_PROPS))
    write(OUT/(name+'.p3d'),levels+[memory(sockets or {'datum':[0,0,0]})])

def label():
    shell,normal=battery_surface()
    under,under_normal=battery_underside()
    with tempfile.TemporaryDirectory() as temp:
        def convert(image, name):
            src=Path(temp)/(name+".png")
            image.save(src)
            dest=src.with_suffix(".paa")
            # Arma 3 Tools' converter: the suffix picks the format (_co, _ca, _nohq).
            subprocess.run([str(TO_PAA),str(src),str(dest)],check=True,capture_output=True)
            shutil.copyfile(dest,OUT.parent/"data"/dest.name)
        for name,image in [("qtts_shell_co",shell),("qtts_shell_nohq",normal),
                           ("qtts_under_co",under),("qtts_under_nohq",under_normal),
                           ("qtts_panel_co",battery_panel()),("qtts_controller_co",controller_panel()),
                           ("qtts_rubber_co",rubber_surface())]:
            convert(image,name)
        y,x = np.mgrid[0:128,0:128]
        # Counterwound conductors visible through the clear jacket, with a
        # small light edge on each strand so the braid remains legible at scale.
        first=abs(((x+y+64)%128)-64)
        second=abs(((x-y+64)%128)-64)
        wire=np.minimum(first,second)
        rgba=np.empty((128,128,4),dtype=np.uint8)
        rgba[:]=[177,194,191,39]
        rgba[wire<9]=[125,90,62,204]
        rgba[wire<6]=[194,152,113,231]
        rgba[(wire<3) & (first<second)]=[231,206,173,248]
        rgba[(wire<3) & (second<=first)]=[213,186,153,244]
        convert(Image.fromarray(rgba),"qtts_winding_ca")
        # Small, soft shoulder around the bright lens. Zero at the texture
        # border to keep the edge invisible even with texture filtering.
        y,x = np.mgrid[0:128,0:128]
        radius2 = ((x-63.5)**2+(y-63.5)**2)/64**2
        glow = np.empty((128,128,4),dtype=np.uint8)
        glow[:,:,:3] = [64,255,108]
        glow[:,:,3] = np.rint(220*np.exp(-6*radius2)*np.clip(4*(1-radius2),0,1))
        convert(Image.fromarray(glow),"qtts_glow_ca")



if __name__=='__main__':
    label()
    rig_models()
    lumen_models()
    # Flexible double hanger from the shared clip/grip to the second bag's eyelet.
    emit('iv_double_hanger',lambda m,d:pipe(m,bez([0,0,0],[0,9,62],[0,9,135],[0,0,190],d),2.1,CORD))
    emit('qtts_spike',spike)
    emit('qtts_flex',lambda m,d:pipe(m,[[0,0,0],[0,25,0]],1.9,TUBE))
    emit('qtts_clamp',clamp)
    emit('qtts_cold_tail',lambda m,d:tail(m,d,paired=True),thermal_sockets(True))
    emit('iv_clear_tail',tail)
    for size,height in [('250',193.142),('500',271.394),('1000',360.315),('bottle',111.4)]:
        emit("qtts_held_battery_"+size,lambda m,d:held_battery(m,d,height),
             {"power_out":held_socket(height)})

        # Retain the complete held-set assets for missions that place them directly.
        for paired,prefix in [(False,"qtts_warmed_"),(True,"qtts_pair_warmed_")]:
            def assembled(m,d):
                tail(m,d,True,paired)
                held_battery(m,d,height)
            sockets=thermal_sockets(paired)
            sockets["power_out"]=held_socket(height)
            emit(prefix+size,assembled,sockets)
