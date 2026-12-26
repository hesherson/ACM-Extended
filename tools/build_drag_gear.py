"""Build the rifle grip and the packed and deployed webbing for ACME behind-drag."""
from pathlib import Path
import math
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw
import build_litter_poses as L
from build_pocket_bvm import PModel, RES_PROPS, col, memory, write

OUT = L.OUTPUT
OLIVE = col(.078, .083, .048)
EDGE = col(.043, .047, .03)


NYLON = r"acme_sked_ace\anim\drag_nylon_co.paa"


def nylon_texture():
    # Tile along the web. Alternating warp floats span the ribs, with a dark
    # tracer along the centre and a denser selvage on both folded edges.
    from make_hpmk_lining import TO_PAA
    converter = shutil.which("ImageToPAA") or TO_PAA
    y, x = np.mgrid[:256, :256] / 256
    warp = np.cos(2 * math.pi * 36*x)
    pick = np.cos(2 * math.pi * (20*y + .18*warp))
    relief = .075*warp + .14*pick + .055*warp*np.cos(2*math.pi*10*y)
    selvage = np.minimum(x, 1-x) < .065
    relief += selvage * (.11*np.cos(2*math.pi*(32*y + x*4)) - .075)
    tracer = (np.abs(x-.5)<.015) & ((y*5 % 1)<.58)
    relief -= .52*tracer
    rgb = (1 + relief[:,:,None])*np.array([78,77,48])
    with tempfile.TemporaryDirectory() as temp:
        png = Path(temp)/"drag_nylon_co.png"
        Image.fromarray(np.uint8(rgb.clip(0,255))).save(png)
        paa = png.with_suffix(".paa")
        subprocess.run([converter,str(png),str(paa)],check=True)
        (OUT/paa.name).write_bytes(paa.read_bytes())
        dx = np.roll(relief,-1,axis=1) - np.roll(relief,1,axis=1)
        dy = np.roll(relief,-1,axis=0) - np.roll(relief,1,axis=0)
        normals = np.stack([-dx*1.6,dy*1.6,np.ones_like(dx)],axis=-1)
        normals /= np.linalg.norm(normals,axis=-1,keepdims=True)
        png = Path(temp)/"drag_nylon_nohq.png"
        Image.fromarray(np.uint8(127.5*(1+normals))).save(png)
        paa = png.with_suffix(".paa")
        subprocess.run([converter,str(png),str(paa)],check=True)
        (OUT/paa.name).write_bytes(paa.read_bytes())


# A short fabric link belongs to a metre-long strap at ordinary viewing distances.
TOW_PROPS = dict(RES_PROPS, drawimportance="160", canbeoccluded="0")


def write_tow_piece(name, mesh, sockets=None):
    # Arma culls sub-decimetre simple objects as separate props. Give each
    # link a strap-sized render envelope without extending its contact surface.
    transparent = "#(argb,8,8,3)color(0,0,0,0,ca)"
    for tip in (-.6, .6):
        ids = [mesh.addf((x, 0, tip+z)) for x,z in ((-.001,0),(.001,0),(0,.001))]
        mesh.quad(ids, transparent, (0,1,0), False)
    levels = [mesh.level(1,TOW_PROPS)]
    if sockets:
        levels.append(memory(sockets))
    write(OUT/name, levels)


def ribbon(name, length, width):
    mesh = PModel({NYLON: r"acme_sked_ace\anim\drag_nylon.rvmat"})
    # Flattened tube with rolled sides; both broad faces carry the same tracer.
    x, h = width/2, .002
    edge = [(-x,0),(-x+.001,-h*.8),(-x+.003,-h),(x-.003,-h),
            (x-.001,-h*.8),(x,0),(x-.001,h*.8),(x-.003,h),
            (-x+.003,h),(-x+.001,h*.8)]
    # On the free span each link pivots about the centre of its rounded end.
    # Overlapping semicircles fill both sides of a bend as the strap unloads.
    reach = length/2
    tip = [(reach+x*math.sin(t),math.cos(t)) for t in np.linspace(0,1.50,9)]
    sections = [(-z,scale) for z,scale in reversed(tip)] + tip
    rings = [[mesh.addf((a*scale,b,z)) for a,b in edge] for z,scale in sections]
    for k,(lo,hi) in enumerate(zip(rings,rings[1:])):
        z0,w0 = sections[k]
        z1,w1 = sections[k+1]
        for i,(a,b) in enumerate(edge):
            j = (i+1)%len(edge)
            c,d = edge[j]
            uv = [(v*w/width+.5,(z+reach)/.035) for v,w,z in
                  [(a,w0,z0),(c,w0,z0),(c,w1,z1),(a,w1,z1)]]
            mesh.quad([lo[i],lo[j],hi[j],hi[i]], NYLON, (d-b,a-c,0), False, uv)
    for ring,z,sign in [(rings[0],sections[0][0],-1),(rings[-1],sections[-1][0],1)]:
        centre = mesh.addf((0,0,z))
        for i in range(len(ring)):
            mesh.quad([centre,ring[i-1],ring[i]], EDGE, (0,0,sign), False)
    write_tow_piece(name,mesh)


def flexible_span(tail=False, sked=False):
    """A single closed cloth surface. Both selvages have movable control points."""
    directory = OUT / "webbing"
    directory.mkdir(exist_ok=True)
    mesh = PModel()
    profile = [(-.016,0),(-.015,-.0016),(-.013,-.002),(.013,-.002),
               (.015,-.0016),(.016,0),(.015,.0016),(.013,.002),
               (-.013,.002),(-.015,.0016)]
    texture = r"acme_sked_ace\anim\sked_tow_co.paa" if sked else NYLON
    if tail:
        # The visible corner is part of the same skin as the shoulder span.
        # Extra vertices across each face carry the shallow cup at the mouth.
        profile = [(-.016, 0)] + [(x, -.002) for x in np.linspace(-.0145,.0145,9)]
        profile += [(.016, 0)] + [(x, .002) for x in np.linspace(.0145,-.0145,9)]
    rings = []
    bones = []
    controls = []
    markers = {"origin": (0,0,0), "axis_x": (1,0,0),
               "axis_y": (0,0,1), "axis_z": (0,1,0)}
    marker_bones = {}
    for i in range(17):
        z = (i/16 - .5)*1.9 if sked else i/16
        # On the tail, the last rings turn into the sleeve. In the socket
        # frame +Y points back into the grip and +Z points out of its end.
        turn = max(0, (i-12)/3) if tail else 0
        angle = min(1, turn)*math.radians(80)
        ring = []
        for x, h in profile:
            if sked:
                # Bend the full width into a U at each bore. Arc length is constant.
                curl = 2.35 * max(0, 1-i/2, (i-12)/4)
                if curl > 0:
                    radius = .016/curl
                    h += radius*(1-math.cos(curl*x/.016))
                    x = radius*math.sin(curl*x/.016)
            relief = h + .0035*min(1, turn)**2*(x/.016)**2
            ring.append(mesh.addf((x, relief*math.cos(angle), z+relief*math.sin(angle))))
        rings.append(ring)
        for side,sign in (("l",-1),("r",1)):
            bone = f"{side}{i}"
            bones.append(f'"{bone}",""')
            markers["edge_"+bone] = (sign*.016,0,z)
            marker_bones["edge_"+bone] = bone
            mesh.weights[bone] = {point: (1+sign*x/.016)/2 for point,(x,_) in zip(ring,profile)
                                  if (1+sign*x/.016)>0}
            for axis in "xyz":
                controls.append(f'            class {bone}{axis}: shift {{ selection="{bone}"; end="axis_{axis}"; }};')
    cloth_length = ([i/12 for i in range(13)] + [1.018,1.031,1.040,1.048]
                    if tail else [i/16 for i in range(17)])
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j,(x,h) in enumerate(profile):
            k = (j+1)%len(profile)
            xx,hh = profile[k]
            uv = [(v/.032+.5,cloth_length[s]/.035) for v,s in ((x,i),(xx,i),(xx,i+1),(x,i+1))]
            mesh.quad([a[j],a[k],b[k],b[j]], texture,(hh-h,x-xx,0),False,uv,
                      r"acme_sked_ace\anim\drag_nylon.rvmat")
    for ring,sign in ((rings[0],-1),(rings[-1],1)):
        for j in range(1,len(profile)-1):
            mesh.quad([ring[0],ring[j],ring[j+1]],EDGE,(0,0,sign),False)
    name = "drag_tail" if tail else "drag_span"
    if sked:
        name = "sked_tow_tail"
    write(directory/(name+".p3d"),[mesh.level(1,TOW_PROPS),memory(markers,marker_bones)])
    if tail:
        return
    # Coordinates are metre offsets. A centred phase represents zero shift.
    config = """class CfgSkeletons {
    class drag_span_rig {
        isDiscrete=0; skeletonInherit="";
        skeletonBones[]={BONES};
    };
};
class CfgModels {
    class drag_span {
        sectionsInherit=""; sections[]={}; skeletonName="drag_span_rig";
        class Animations {
            class shift {
                type="translation"; source="user"; selection=""; begin="origin"; end="axis_x";
                minValue=0; maxValue=4; offset0=-2; offset1=2;
            };
CONTROLS
        };
    };
    class drag_tail: drag_span {};
    class sked_tow_tail: drag_span {};
};
"""
    (directory/"model.cfg").write_text(config.replace("BONES",", ".join(bones))
                                       .replace("CONTROLS","\n".join(controls)))


RUBBER = r"acme_sked_ace\anim\drag_grip_rubber_co.paa"


def grip_texture():
    """Seamless fine rubber grain with a shallow diamond tread around the sleeve."""

    y, x = np.mgrid[:128, :128] / 128
    grooves = np.maximum(np.cos(2*math.pi*(8*x+6*y)), np.cos(2*math.pi*(8*x-6*y)))
    grain = np.random.default_rng(17).normal(0, 2.0, x.shape)
    shade = 1 - .22*np.maximum(0, (grooves-.70)/.30)
    rgb = shade[:,:,None]*[56,57,50] + grain[:,:,None]
    with tempfile.TemporaryDirectory() as temp:
        png = Path(temp)/"drag_grip_rubber_co.png"
        Image.fromarray(np.uint8(rgb.clip(0,255))).save(png)
        paa = png.with_suffix(".paa")
        subprocess.run(["hemtt","utils","paa","convert",str(png),str(paa)],check=True)
        (OUT/paa.name).write_bytes(paa.read_bytes())


def tow_handle():
    mesh=PModel({NYLON: r"acme_sked_ace\anim\drag_nylon.rvmat"})
    # Concave palm saddle with six moulded thumb/finger recesses at the ends.
    radius=.014
    rows=np.linspace(-.066,.066,67)
    rings=[]
    for z in rows:
        t=z/.066
        cy=.005*t*t
        ring=[]
        for k in range(40):
            a=math.tau*k/40
            slots=sum(math.exp(-((abs(z)-c)/.0020)**4) for c in (.036,.044,.052))
            inset=.0035*slots*max(0,abs(math.cos(a))-.38)
            r=radius+.0025*t*t-inset
            if abs(t)>.95: r*=1-.18*(abs(t)-.95)/.05
            ring.append(mesh.addf((r*math.cos(a),cy+.85*r*math.sin(a),z)))
        rings.append(ring)
    for row,(r1,r2) in enumerate(zip(rings,rings[1:])):
        for k in range(40):
            j=(k+1)%40
            a=math.tau*(k+.5)/40
            uv = [(side/40,along/33) for side,along in
                  ((k,row),(k+1,row),(k+1,row+1),(k,row+1))]
            mesh.quad([r1[k],r1[j],r2[j],r2[k]],RUBBER,(math.cos(a),math.sin(a),0),uv=uv)
    for ring,sign in [(rings[0],-1),(rings[-1],1)]:
        centre=mesh.addf((0,.005,sign*.066))
        for k in range(40):
            uv = [(.5,.5)] + [(.5+.48*math.cos(math.tau*i/40),.5+.48*math.sin(math.tau*i/40))
                               for i in (k-1,k)]
            mesh.quad([centre,ring[k-1],ring[k]],RUBBER,(0,0,sign),False,uv)
    # Each continuous nylon tail begins 4 mm inside the rubber.
    sockets = {name: (0, .005, sign*.062) for name,sign in (("web_left",-1),("web_right",1))}
    write_tow_piece("drag_tow_handle.p3d", mesh, sockets)


def packed():
    mesh = PModel()
    for row in range(4):
        ring = []
        for i in range(48):
            a = math.tau*i/48
            ring.append([mesh.addf(((.067+row*.002)*math.cos(a),
                                    .019 + (.012+row*.002)*math.sin(a), z)) for z in (-.025,.025)])
        for i, (a,b) in enumerate(ring):
            c,d = ring[(i+1)%len(ring)]
            angle = math.tau*(i+.5)/48
            mesh.quad([a,b,d,c], (OLIVE,EDGE)[row%2], (math.cos(angle),math.sin(angle),0),False)
    write(OUT / "drag_straps_packed.p3d",[mesh.level(1, RES_PROPS)])
    icon = Image.new("RGBA",(512,512))
    d = ImageDraw.Draw(icon)
    for y in range(185,255,9):
        d.rounded_rectangle((77,y,433,y+120),radius=48,fill=(107,112,73),outline=(47,52,33),width=6)
    d.rounded_rectangle((205,191,266,364),radius=9,fill=(64,69,46),outline=(40,43,30),width=5)
    d.rounded_rectangle((195,235,276,285),radius=8,outline=(162,163,148),width=10)
    with tempfile.TemporaryDirectory() as temp:
        png = Path(temp)/"drag_straps_ca.png"
        icon.resize((256,256),Image.Resampling.LANCZOS).save(png)
        paa = Path(temp)/"drag_straps_ca.paa"
        subprocess.run(["hemtt","utils","paa","convert",str(png),str(paa)],check=True)
        (OUT/paa.name).write_bytes(paa.read_bytes())


def rifle():
    names, frames = L.read_rtm(OUT/"acme_drag_grip.rtm")
    bones = {b.lower():i for i,b in enumerate(names)}
    # Weapon relative to Spine1 in the standing rifle pose from BI's Test_Anims
    # sample. Gestures blend in parent space. Keeping the native orientation
    # keeps the rendered muzzle aligned with the game's normal aim direction.
    ready = np.array([
        [.874246, -.483353, -.045424, .957417],
        [.435341,  .739100,  .514016, .068086],
        [-.214883, -.469149, .856582, .504823],
        [0, 0, 0, 1],
    ])
    # Six and a half cm toward the torso and ten cm down in standing model space.
    ready[:3, 3] += [-.026876, -.003359, -.116152]
    frames[:, bones["weapon"]] = frames[:, bones["spine1"]] @ ready
    L.write_rtm(OUT/"acme_drag_rifle_grip.rtm",names,frames)


def oxygen_carry():
    """Keep the SKED rifle tuck and bend the free elbow around the cylinder."""
    names, frames = L.read_rtm(OUT / "acme_drag_rifle_grip.rtm")
    for frame in frames:
        pose = dict(zip(map(str.lower, names), frame))
        wrist = L.joint(pose, "leftarm") + np.array([-.05, -.17, -.25])
        L.limb(pose, "leftarm", "leftforearm", "lefthand", wrist, np.array([.4, .65, -1]))
        frame[:] = [pose[b.lower()] for b in names]
    L.write_rtm(OUT / "acme_o2_carry.rtm", names, frames)


if __name__ == "__main__":
    rifle()
    oxygen_carry()
    nylon_texture()
    grip_texture()
    ribbon("drag_web_long.p3d",.10,.032)
    ribbon("drag_web_short.p3d",.065,.032)
    tow_handle()
    flexible_span()
    flexible_span(tail=True)
    flexible_span(tail=True, sked=True)
    from build_sked_tow import build as build_sked_tow
    build_sked_tow()
    packed()
