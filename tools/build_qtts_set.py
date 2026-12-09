"""Local fitting meshes in mm, with the primary spike seat as the common origin."""
import math
from pathlib import Path
import subprocess
import tempfile
import shutil
from PIL import Image
import numpy as np
from qtts_surface_art import battery_surface, battery_panel, controller_panel, rubber_surface
from build_iv_administration_set import OUT, PModel, RES_PROPS, CLEAR, WHITE, BLUE, FROST, col, turned, write, memory, roller_clamp

TAN = col(.37,.28,.16)
RIB = col(.57,.43,.24)
CORD = col(.25,.18,.09)
RED = col(.67,.035,.014)
BLACK = col(.032,.032,.029)
TUBE = col(.71,.77,.76,.52)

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
    # The controller jacket sits forward of the fluid spine on its mating blade.
    return {'fluid_out': np.array([x,503.,z])/1000,
            'power_in': np.array([x-4.5,434.,z+24])/1000}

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

def controller_shell(m,cx):
    # Section silhouettes have radiused shoulders, a slightly flared boot and a
    # bevel that rolls into the printed face. The spine enters behind this face.
    side = [(0,457.4),(5.8,456.7),(9.6,450),(10.6,450),(12.4,451.1),(14.4,453.3),(15.1,457),
            (15.875,519.5),(15.45,523.3),(13.8,525.2),(10.6,526.1),(0,526.1)]
    rim = np.array(side+[(-x,y) for x,y in reversed(side[1:-1])])
    rings = []
    for depth,scale in [(14.475,.90),(15.35,.97),(17,1),(30.8,1),(32.6,.98),(33.525,.93)]:
        rings.append(np.column_stack((cx+rim[:,0]*scale,488+(rim[:,1]-488)*scale,
                                      np.full(len(rim),depth)))/1000)
    centre=np.array([cx,488,24])/1000
    m.grid(np.array(rings),BLACK,lambda pt:pt-centre,smooth=True)
    for ring,sign in ((rings[0],-1),(rings[-1],1)):
        face=np.mean(ring,axis=0)
        center_id=m.addf(face)
        indices=[m.addf(p) for p in ring]
        coords=lambda pt:((pt[0]*1000-cx)/31.75+.5,(pt[1]*1000-450)/76.1)
        for j,idx in enumerate(indices):
            k=(j+1)%len(ring)
            m.quad([center_id,idx,indices[k]],r"acm_extended\data\qtts_rubber_co.paa",
                   [0,0,sign],False,[coords(pt) for pt in (face,ring[j],ring[k])])
    controller_insert(m, cx)


def controller_insert(m, cx):
    # One continuous moulding from the back of the strain relief over the
    # shoulders and down the printed face. The two lens windows share its edges.
    # File-space mm: distance down the set, half-width, depth, lens width factor.
    profile = np.array([
        (453.0, 8.4, 17.35, 0), (450.4, 9.2, 18.0, 0),
        (450.1, 9.4, 18.35, .76), (449.85, 9.45, 18.7, 1),
        (449.1, 9.6, 21.5, 1), (448.9, 9.6, 26.5, 1),
        (449.3, 9.6, 29.4, 1), (450.1, 9.7, 31.5, 1),
        (451.35, 9.9, 32.9, 1), (453, 10.0, 33.8, 1),
        (456, 10.4, 34.3, 1), (457.8, 10.14, 34.33, 1),
        (458.15, 10.1, 34.34, .76), (458.5, 10.05, 34.35, 0),
        (463, 9.4, 34.4, 0), (481, 6.8, 34.2, 0), (493.6, 4.8, 34, 0),
        (496.7, 3.7, 33.95, 0), (498.2, 2, 33.85, 0), (498.7, .65, 33.6, 0),
    ])
    dy, dz = np.gradient(profile[:, [0, 2]], axis=0).T
    normals = np.column_stack((np.zeros_like(dy), -dz, dy))
    normals /= np.linalg.norm(normals, axis=1)[:, None]

    insert = r"acm_extended\data\qtts_controller_co.paa"
    lens_mat = r"acm_extended\data\qtts_indicator.rvmat"
    gasket = col(.066, .085, .057)
    green = col(.035, .45, .115)
    surfaces = (insert, gasket, green, green, gasket, insert, insert)
    for side in (-1, 1):
        rows = []
        for (y, width, depth, factor), normal in zip(profile, normals):
            # The diffuser has rounded ends, a shallow crown and a narrow reveal.
            # Its position inclines inward slightly where it comes down the face.
            centre = width * (.81 - .065 * np.clip((y - 452) / 6, 0, 1))
            outer = .77 * factor
            inner = .60 * factor
            offsets = [0, centre-outer, centre-inner, centre, centre+inner, centre+outer, .92*width, width]
            heights = [0, 0, -.065*factor, .095*factor, -.065*factor, 0, 0, -1.2]
            rows.append((np.column_stack((cx+side*np.array(offsets), np.full(8,y), np.full(8,depth)))
                         + np.outer(heights, normal)) / 1000)
        rows = np.array(rows)
        ids = [[m.addf(pt) for pt in row] for row in rows]
        for i in range(len(rows)-1):
            for j, tex in enumerate(surfaces):
                corners = [(i,j), (i,j+1), (i+1,j+1), (i+1,j)]
                uv = [((rows[a,b,0]*1000-cx)/21+.5, max(.003,(rows[a,b,1]*1000-448.4)/50.3))
                      for a,b in corners]
                m.quad([ids[a][b] for a,b in corners], tex, normals[i]+normals[i+1],
                       True, uv, mat=lens_mat if tex == green else "")


def tail(m,detail,warm=False,paired=False):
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
    # The fluid runs through the disposable spine even with the controller off.
    turned(m,[(2.5,473),(4,478),(4,496),(2.5,502)],TAN,detail,(spine_x,0,0))
    housing(m,spine_x,488,3,13,13,10,2,TAN)
    housing(m,spine_x,488,12.5,12,2.6,10,1,col(.29,.10,.065))
    for pin in range(8):
        x = spine_x - 4.55 + pin*1.3
        # Printed contacts sit on the upstream face of the projecting blade.
        points = [[x-.36,486.65,10.5],[x+.36,486.65,10.5],
                  [x+.36,486.65,16.7],[x-.36,486.65,16.7]]
        m.quad([m.addf(np.array(p)/1000) for p in points],RIB,[0,-1,0],False)
    if not warm:
        return
    # NAR production controller body W 1.25 x H 3 x D .75 inches.
    cx = spine_x - 4.5
    controller_shell(m,cx)
    # A shrouded rear socket surrounds the insert. Keep the mouth open between
    # the two lips so the disconnected and seated parts share the insertion axis.
    for y in (484,492):
        housing(m,spine_x,y,11.6,16,4,8,1.5,BLACK)
    for dx in (-7.25,7.25):
        housing(m,spine_x+dx,488,11.6,1.5,5,8,.65,BLACK)
    turned(m,[(4,0),(5.4,1.4),(8.4,3.5),(9,5.8)],TAN,detail,(cx,449,24))
    turned(m,[(3.4,0),(4,2),(3.6,10),(2,16)],CORD,detail,(cx,450,24),np.array([0.,-1.,0.]))
    for ring in range(4):
        turned(m,[(3.7,0),(4,.4),(3.7,1)],CORD,detail,(cx,448-ring*2,24),np.array([0.,-1.,0.]))


def held_battery(m, detail, hanger):
    x,y,z=105,-hanger+76,26
    battery_case(m,x,y,z,detail)
    battery_hook(m,x,y-74,z-14)
    pipe(m,bez([x,y-74,z-14],[x+20,y-97,z],[0,-hanger+10,0],[0,-hanger,0]),1.8,CORD)

def battery_case(m,x,y,z,detail):
    # NAR battery body H 4.5 x W 3.25 x D 1.25 inches. Split-shell joint.
    w,h,d = 82.55,114.30,31.75
    # One side traced from hook to jack: sloping shoulder, inset waist,
    # broad lower corners and a central recess for the power plug.
    side = [(0,-h/2),(24,-h/2),(29,-56),(34,-50),(38,-43),(39.5,-39),
            (39.5,-20),(w/2,-16),(w/2,45),(40,50),(36,55),(30,h/2),
            (14,h/2),(11,55),(9,52),(6,51),(0,51)]
    outline = np.array(side + [(-u,v) for u,v in reversed(side[1:-1])])
    def ring(depth, inset):
        xy = outline * [1-2*inset/w,1-2*inset/h]
        return np.column_stack((xy[:,0]+x,xy[:,1]+y,np.full(len(xy),z+depth)))/1000
    layers = [(-d/2,3),(-14.3,.9),(-12.6,0),(1.1,0),(1.5,.7),
              (2.2,.7),(2.6,0),(12.1,0),(14.6,1.1),(d/2,3)]
    rings = [ring(depth,inset) for depth,inset in layers]
    center = np.array([x,y,z])/1000
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        m.grid(np.array([a,b]),CORD if i==4 else TAN,lambda p:p-center,smooth=False)
    for rim,normal in ((rings[0],[0,0,-1]),(rings[-1],[0,0,1])):
        midpoint=np.mean(rim,axis=0)
        hub=m.addf(midpoint)
        ids=[m.addf(pt) for pt in rim]
        front=normal[2]>0
        for j,k in enumerate(ids):
            n=(j+1)%len(ids)
            pts=(midpoint,rim[j],rim[n])
            uv=[((p[0]*1000-x)/w+.5,(p[1]*1000-y)/h+.5) for p in pts]
            m.quad([hub,k,ids[n]],r"acm_extended\data\qtts_shell_co.paa" if front else TAN,
                   normal,False,uv,mat=r"acm_extended\data\qtts_shell.rvmat" if front else "")
    # A shallow moulded bezel surrounds the membrane panel. The manufacturer
    # groups the three charge lenses to the right of the larger status button.
    housing(m,x,y-13,z+15.9,53.6,26.5,2.3,2,TAN)
    verts=[[x-25.8,y-25.4,z+17.1],[x+25.8,y-25.4,z+17.1],
           [x+25.8,y-.6,z+17.1],[x-25.8,y-.6,z+17.1]]
    m.quad([m.addf(np.array(pt)/1000) for pt in verts],r"acm_extended\data\qtts_panel_co.paa",
           [0,0,1],False,[(0,0),(1,0),(1,1),(0,1)])
    turned(m,[(5.8,0),(6.1,2),(5.1,4),(5.1,10),(4.5,12),
              (4,13),(3.4,17),(2.2,20)],BLACK,detail,(x,y+51,z))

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
    battery_case(m,0,74,14,detail)
    battery_hook(m,0,0,0)

def hanging_pack(m, detail):
    # Put the back shell beyond the thickest filled bag. The curved mounting
    # bracket spans the clearance from the lower carabiner rail to the shell.
    battery_hook(m,0,0,0)
    pipe(m,bez([0,16,5.8],[0,17,19],[0,17,40],[0,24,45]),3.5,BLACK,12)
    battery_case(m,0,78,49,detail)
    # Bake gravity into this slot-mounted mesh. Its local +up is world up.
    m.pts = [p * [-1,1,-1] for p in m.pts]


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
        rings = pipe(m,points,1.95,CORD,12 if lod == 1 else 8)
        # Vary the endpoint correction gently along the long legs, leaving
        # several centimetres of strain relief rigid at each end.
        travel = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        weights = np.clip((travel-85)/(travel[len(fall)+len(rise)-3]-85),0,1)
        weights = 1-weights**2*(3-2*weights)
        for ring,w in zip(rings,weights):
            for bone,weight in [('socket',1-w),('battery',w)]:
                if weight > 0:
                    m.weights.setdefault(bone,{}).update(dict.fromkeys(ring,float(weight)))
        levels.append(m.level(lod,RES_PROPS))
    levels.append(memory({'axis0':[0,0,0],'axis_x':[1,0,0],'axis_y':[0,0,1],
                          'axis_z':[0,1,0],'battery_end':[-.1,-.55,0],
                          'socket_end':[0,0,0]}, {'battery_end':'battery','socket_end':'socket'}))
    write(OUT/'qtts_power_cable.p3d',levels)


def rig_models():
    power_cable()
    emit("qtts_hanging_pack",hanging_pack,{"bearing":[0,0,0],"power_out":[0,-.149,.049]})
    emit('qtts_clip_battery',rig_battery,{'bearing':[0,0,0],'power_out':[0,.145,.014]})
    emit('qtts_clip_power_link',lambda m,d:pipe(m,[[0,0,0],[0,35,0]],2,CORD))
    emit('qtts_clip_power_bend',lambda m,d:pipe(m,[[0,0,0],[0,14,0]],2,CORD))
    for name,paired in [('qtts_clip_warmed',False),('qtts_clip_pair_warmed',True)]:
        emit(name,lambda m,d:tail(m,d,warm=True,paired=paired),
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
    with tempfile.TemporaryDirectory() as temp:
        def convert(image, name):
            src=Path(temp)/(name+".png")
            image.save(src)
            dest=src.with_suffix(".paa")
            subprocess.run(["hemtt","utils","paa","convert",str(src),str(dest)],check=True)
            shutil.copyfile(dest,OUT.parent/"data"/dest.name)
        for name,image in [("qtts_shell_co",shell),("qtts_shell_nohq",normal),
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
             {"power_out":[.105,(147-height)/1000,.026]})

        # Retain the complete held-set assets for missions that place them directly.
        for paired,prefix in [(False,"qtts_warmed_"),(True,"qtts_pair_warmed_")]:
            def assembled(m,d):
                tail(m,d,True,paired)
                held_battery(m,d,height)
            sockets=thermal_sockets(paired)
            sockets["power_out"]=[.105,(147-height)/1000,.026]
            emit(prefix+size,assembled,sockets)
