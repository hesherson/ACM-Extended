"""Build the 50 mL propofol bottle and the spike, drop former and drip chamber.

File-space Y is up. IV containers are inverted by the existing hand/pole poses.
The chamber starts at the stopper face and ends at +60 mm on this axis.
"""
from pathlib import Path
import math
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from build_pocket_bvm import OUT, PModel, R, RES_PROPS, col, memory, write
from make_hpmk_lining import TO_PAA

GLASS = col(.55, .68, .68, .17)
CLEAR = col(.63, .71, .72, .24)
FROST = col(.57, .64, .65, .68)
WHITE = col(.69, .70, .66)
EMULSION = col(.79, .765, .68)
LABEL = r"acm_extended\data\propofol_50_label_co.paa"
UP = np.array([0., 1., 0.])
FRONT = np.array([0., 0., 1.])


def turned(mesh, profile, texture, sides, origin=(0, 0, 0), axis=UP):
    mesh.revolve(np.asarray(profile) / 1000, np.asarray(origin) / 1000,
                 axis, FRONT, sides, texture)


def label():
    width, height = 2048, 640
    paper, ink, teal, navy = (237, 236, 222), (26, 28, 29), (21, 114, 110), (20, 47, 83)
    img = Image.new("RGB", (width, height), paper)
    draw = ImageDraw.Draw(img)
    fonts = Path("C:/Windows/Fonts")

    def lettering(x, y, words, size, bold=False, color=ink):
        font = ImageFont.truetype(str(fonts / ("arialbd.ttf" if bold else "arial.ttf")), size)
        draw.text((x, y), words, font=font, fill=color)

    draw.rectangle((0, 0, width, 55), fill=teal)
    draw.rectangle((0, 569, width, 619), fill=navy)
    lettering(68, 7, "ACM    |    INJECTABLES", 31, True, (245, 244, 234))
    lettering(72, 77, "Rx only", 30)
    lettering(65, 110, "Propofol", 105, True)
    draw.rectangle((68, 246, 657, 255), fill=navy)
    draw.rectangle((68, 257, 493, 262), fill=teal)
    lettering(68, 276, "Injectable Emulsion 1%", 43, True)
    lettering(68, 346, "500 mg per 50 mL", 48, True)
    lettering(68, 419, "(10 mg/mL)", 40)
    lettering(69, 511, "FOR IV ADMINISTRATION", 29, True)
    lettering(70, 573, "SINGLE PATIENT USE", 29, True, (245, 244, 234))
    lettering(798, 90, "Propofol", 46, True)
    lettering(798, 167, "Injectable emulsion", 34)
    lettering(798, 228, "50 mL  |  10 mg/mL", 38, True)
    lettering(798, 334, "Shake well before use", 31, True, (148, 48, 42))
    lettering(798, 417, "Sterile  /  Intravenous", 28)
    lettering(1450, 93, "PROPOFOL 1%", 36, True)
    lettering(1450, 168, "LOT  P50A", 28)
    # Original stock artwork, with a short printed inventory stripe.
    x = 1450
    for i in range(108):
        bar = (2, 4, 2, 6, 3, 2, 5)[(i*i + 3*i) % 7]
        if i % 2 == 0:
            draw.rectangle((x, 250, x + bar, 394), fill=ink)
        x += bar + 1
    lettering(1450, 404, "0  50050  01001", 25)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "propofol_50_label_co.png"
        # PAA mipmaps require power-of-two dimensions.
        img.resize((2048, 512), Image.Resampling.LANCZOS).save(src)
        subprocess.run([str(TO_PAA), str(src), str(OUT.parent / "data" / src.with_suffix(".paa").name)], check=True)


# Upright dimensions are in millimetres from the surface on which the glass heel rests.
# Offset the finished geometry once to the origin used by the existing IV set.
HEEL = -34
GLOSS = r"acm_extended\data\pbvm\molded_plastic.rvmat"
SILVER = col(.52, .53, .54)
BAIL = col(.72, .76, .74, .43)
RUBBER = col(.17, .18, .19)
BLUE = col(.025, .12, .48)


def base_hanger(m, deployed, sides):
    # A single die-cut plastic bail. The sides broaden at the shoulders and
    # taper into a round finger loop. Stowed, the film hugs the bottle wall.
    hinge = 5.0
    half = [(21.35,0), (22.7,4), (22.4,10), (19.9,17), (15,23),
            (10.1,29), (7.8,35.2), (5.2,39.1), (0,40.5)]
    controls = np.array(half + [(-x,y) for x,y in reversed(half[:-1])])
    padded = np.vstack([controls[0], controls, controls[-1]])
    path = []
    for i in range(len(controls)-1):
        a,b,c,d = padded[i:i+4]
        for t in np.arange(4 if sides>24 else 2)/(4 if sides>24 else 2):
            path.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    path = np.array(path+[controls[-1]])
    tangent = np.gradient(path,axis=0)
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    rings = []
    def project(x, drop, depth):
        if deployed:
            return np.array([x, HEEL+hinge-drop, depth])
        angle = np.clip(x/22.9,-1,1)*math.pi/2
        radius = 21.9 + depth
        return np.array([radius*math.sin(angle), HEEL+hinge+drop, radius*math.cos(angle)])
    for (x,drop),(tx,ty) in zip(path,tangent):
        half_width = np.interp(drop,[0,7,22,29,36,40.5],[2.4,1.05,1.15,1.6,1.3,1.1])
        ring = [project(x-ty*w,drop+tx*w,z)/1000 for w,z in
                ((-half_width,-.28),(half_width,-.28),(half_width,.28),(-half_width,.28))]
        rings.append(ring)
    indices = [[m.addf(p) for p in ring] for ring in rings]
    for i in range(len(rings)-1):
        center = np.mean(rings[i], axis=0)
        for j in range(4):
            k=(j+1)%4
            m.quad([indices[i][j],indices[i][k],indices[i+1][k],indices[i+1][j]],
                   BAIL,(rings[i][j]+rings[i][k])/2-center)


def bottle(opened, sides):
    m = PModel({GLASS:GLOSS, BAIL:GLOSS, SILVER:GLOSS, BLUE:GLOSS})
    def body(profile, texture):
        turned(m,profile,texture,sides,origin=(0,HEEL,0))

    # Thick, dished glass base, heel roll, straight barrel, shoulder and beaded neck.
    body([(0,2.0),(11,1.8),(16.8,.7),(18.2,0),(19.6,.2),(20.5,1.2),(21.05,3.1),
          (21.25,5.5),(21.25,49),(21.16,51.5),(20.6,54),(19.3,56.4),
          (17.2,58.9),(14.1,61.5),(11.1,63.6),(9.4,65.3),(8.8,67),(8.8,69),
          (10,69.7),(10.35,70.5),(10.35,72.4),(9.5,73.2),(6.6,73.2)],GLASS)
    # The meniscus moves to the opposite end when the bottle is inverted.
    fill = ([(0,8),(16.7,8),(19.55,7.6)] if opened else
            [(0,4.1),(15.5,3.6),(18.1,3.5),(19.4,4.4),(19.55,5.6)])
    fill += [(19.55,49),(19.35,51.5),(18.8,53.1)]
    fill += ([(16.9,55.7),(14.8,58),(10,61.6),(7.3,64.5),(6.9,66.7),(0,66.7)]
             if opened else [(18.5,54.0),(17,53.65),(0,53.65)])
    body(fill, EMULSION)

    # Ferrule rolled under the glass finish; visible elastomer disc under the flip-off lid.
    body([(9.2,68.3),(10,68.5),(10.55,69.65),(10.55,74.8),(10.2,75.8),
          (8.4,76.35),(6.05,76.35),(5.95,75.95)], SILVER)
    body([(10.5,69.15),(10.75,69.4),(10.75,69.8),(10.5,70.0)], SILVER)
    body([(0,76),(5.95,76),(5.9,76.85),(4.3,77),(0,77)],RUBBER)
    if not opened:
        body([(0,75.9),(10.65,75.9),(11.05,76.45),(11.05,78.9),
              (10.55,79.6),(8.5,79.85),(8,79.55),(0,79.55)],BLUE)

    # UVs run rightwards and from the shoulder down while the vial stands upright.
    # The primary panel faces forward; its wrap seam is on the rear quarter.
    def uv(p, seam=False):
        u = math.atan2(p[0],p[2])/(2*math.pi) % 1
        return (.18 - (1 if seam else u), (.0155-p[1])/.038)
    m.revolve([(.02139,-.0225),(.02139,.0155)],np.zeros(3),UP,FRONT,sides,LABEL,uvf=uv)
    body([(20.98,2.6),(21.52,3),(21.62,3.65),(21.62,7.3),(21.39,7.8),(21.1,7.9)], BAIL)
    for side in (-1,1):
        turned(m,[(0,0),(2.5,0),(2.5,.8),(2.05,1.2),(0,1.2)],BAIL,12,
               origin=(side*21.35,HEEL+5,0),axis=np.array([side,0.,0.]))
    base_hanger(m,opened,sides)
    return m

def roller_clamp(m,sides,blue,inlet):
    # Tapered blue U-channel with an open wheel slot and a ribbed thumbwheel.
    start = len(m.pts)
    def rail(x0,x1,profile):
        rows = [np.array([[x,h-86+inlet,z] for h,z in profile])/1000 for x in (x0,x1)]
        center = np.mean(rows,axis=(0,1))
        ends = [[m.addf(v) for v in row] for row in rows]
        for j in range(len(profile)):
            k=(j+1)%len(profile)
            m.quad([ends[0][j],ends[0][k],ends[1][k],ends[1][j]],blue,
                   (rows[0][j]+rows[1][k])/2-center,False)
        for ids,x in zip(ends,(-1,1)):
            for j in range(1,len(ids)-1):
                m.quad([ids[0],ids[j],ids[j+1]],blue,[x,0,0],False)
    profile = [(86,-3.5),(128,-3.5),(128,1.8),(103,3.6),(96,6.8),(86,6.8)]
    start = len(m.pts)
    rail(-5.3,-3.9,profile); rail(3.9,5.3,profile)
    rail(-3.9,3.9,[(86,-3.5),(128,-3.5),(128,-2),(86,-2)])
    # Moulded bridge across the inlet, in front of the tube and above the wheel.
    rail(-5.7,5.7,[(86,5.3),(87.6,5.3),(88,5.7),(88,6.8),(87.6,7.2),(86,7.2)])
    m.weights["clampBody"]={i:1.0 for i in range(start,len(m.pts))}
    axis=np.array([1.,0.,0.])
    m.revolve(np.array([(0,-3.85),(4.4,-3.85),(4.6,-3.3),(4.6,3.3),(4.4,3.85),(0,3.85)])/1000,
              np.array([0,(inlet+11)/1000,.0036]),axis,FRONT,64 if sides>12 else 24,WHITE,
              rmod=lambda r,h,t:r*(.95+.05*math.cos(16*t)))


def chamber(sides, bag_pin=False):
    m = PModel({BLUE: GLOSS})
    # The flared shoulder seats against the mouth of the port at zero.
    turned(m, [(0,-18),(.7,-16.8),(1.65,-14),(2.1,-9),(2.2,-1),
               (3.4,-.5),(3.8,.3),(3.8,6.2),(4.8,8.3),(7.2,9.4),
               (8.6,9.7),(8.7,10.6),(7.1,11),(7,14),(6.6,15),(0,15)], WHITE,sides)
    if bag_pin:
        # File Y runs down the chamber. Pivot the piercing rings around the
        # seat origin, retaining the shared faces joining the pin to its flare.
        angle = math.radians(5)
        c, s = math.cos(angle), math.sin(angle)
        for i in range(len(m.pts)):
            x, y, z = m.filept(i)
            if y <= -.001:
                m.pts[i] = R([c*x + s*y, c*y - s*x, z])
    # Lateral vent, blue hinged cap, and projecting thumb tab.
    side = np.array([1.,0.,0.])
    turned(m, [(3,0),(3,2.4),(2.6,3)],WHITE,sides,(3,4.5,0),side)
    turned(m, [(0,0),(3.3,0),(3.55,.4),(3.55,1.45),(3,1.8),(0,1.8)],
           BLUE,sides,(5.3,4.5,0),side)
    turned(m, [(1.1,0),(1.15,2.4),(.8,3),(0,3)],BLUE,10,(6.3,6.8,0))
    m.weights["singleHead"] = dict.fromkeys(range(len(m.pts)), 1.0)
    turned(m, [(2,14),(1.7,17.5),(1.1,18),(1.1,20.5),(.65,21)],FROST,sides)
    start = len(m.pts)
    turned(m, [(0,33.6),(5.8,33.6),(6.15,33),(6.08,47.5),(0,47.5)],CLEAR,sides)
    m.weights["fluid"]={i:1.0 for i in range(start,len(m.pts))}
    # Clear moulded barrel, recessed porous filter disc and rolled base.
    turned(m, [(6.8,14),(6.95,15.2),(6.6,17),(6.55,47),(6.85,48),
               (6.85,50),(6.35,51.4),(2.6,52),(2.2,54)],CLEAR,sides)
    turned(m, [(0,47.5),(5.95,47.5),(5.9,48.6),(0,48.6)],FROST,sides)
    turned(m, [(2.7,51),(2.7,53),(2,54.5),(2,60),(0,60)],FROST,sides)
    # Strain relief: the proximal tube and clamp are part of the chamber mesh.
    # The simulated tubing starts inside the moulded end at 136 mm.
    start = len(m.pts)
    turned(m, [(1.38,57),(1.38,136)], CLEAR,sides)
    m.weights["fluid"].update({i:1.0 for i in range(start,len(m.pts))})
    turned(m, [(2,57),(2,137)], CLEAR,sides)
    roller_clamp(m,sides,col(.028,.13,.42),86)
    # Droplet starts partly inside the former; it falls into the meniscus.
    for name,profile in (("drop",[(0,18),(.65,19.1),(1.4,20.2),(1.45,21),(1.0,21.8),(0,22.2)]),
                         ("jet",[(.68,20),(.6,25),(.55,33.8)])):
        start=len(m.pts)
        turned(m,profile,CLEAR,sides)
        m.weights[name]={i:1.0 for i in range(start,len(m.pts))}
    return m


def write_chamber():
    anchors = memory({"spike":[0,0,0],"outlet":[0,.136,0],"drop_begin":[0,.020,0],"drop_end":[0,.034,0]})
    for name, bag_pin in (("iv_drip_chamber",False),("iv_drip_chamber_bag",True)):
        levels = [chamber(n,bag_pin).level(lod,RES_PROPS) for lod,n in ((1,24),(3,10))]
        write(OUT/(name+".p3d"),levels+[anchors])


def luer_lock(mesh, origin, axis, detail):
    """Patient end, in millimetres from the tube socket towards the catheter."""
    # The annular recess separates the male taper from the locking collar.
    # Both the collar and the central bore remain open at the mating end.
    sides = 32 if detail else 16
    turned(mesh, [(1.85,-1),(2.8,0),(3.3,1.4),(3.3,5),(4.5,6.5)],
           WHITE, sides, origin, axis)
    profile = [(4.5,6.5),(4.8,7.3),(4.8,14.7),(4.45,15.4),
               (3.52,15.4),(3.52,8.5),(2.3,8.5)]
    mesh.revolve(np.asarray(profile)/1000, np.asarray(origin)/1000, axis, FRONT,
                 sides, WHITE, rmod=lambda r,h,t: r + (0.00055*max(0,math.cos(8*t))
                                                        if r >= .0045 else 0))
    turned(mesh, [(2.3,8.5),(2.03,17.7),(1.87,18),(1.05,18),(1.05,9)],
           col(.83,.81,.74), sides, origin, axis)


def write_luer():
    levels = []
    for lod in (1,3):
        mesh = PModel()
        luer_lock(mesh, [0,0,0], UP, lod == 1)
        levels.append(mesh.level(lod,RES_PROPS))
    write(OUT/'iv_luer_lock.p3d', levels+[memory({"tube_in":[0,0,0],"catheter_tip":[0,.018,0]})])


def staged_tubes(thermal=False, warmed_single=False):
    from build_qtts_set import wound_jacket
    # File-space millimetres. The first point overlaps the chamber outlet.
    # The top turn bears against the clip and the lower turns sit ahead of the bag.
    sizes = {
        "250": ((16.127,97.935,0),83.342,54),
        "500": ((24.243,147.501,0),122.698,77),
        "1000": ((32.359,197.066,0),162.054,102),
        "bottle": ((0,43,0),68.4,34),
    }
    def bezier(control, samples):
        a,b,c,d = np.array(control)
        return [(1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d
                for t in np.linspace(0,1,samples,endpoint=False)]
    for name, (port, hanger, width) in sizes.items():
        levels = []
        for lod, steps, sides in ((1,32,8),(3,16,5)):
            # Start at the bottom of the bundle and wrap towards the free tip.
            phase = np.linspace(math.pi,10*math.pi,steps*9//2 + 1)
            turns = (phase-math.pi)/(2*math.pi)
            drop = 1-np.cos(phase)
            coil = np.column_stack(((29+3*turns)*np.sin(phase)+(1.4*turns-2.4)*drop,
                                    -hanger-12+(43+3*turns)*drop,
                                    4+turns*2.3+38*(1-np.exp(-5*drop))))
            shoulder = [width+15,20,47]
            # A paired set has a moving return attached to this shoulder.
            lead = []
            if not thermal or warmed_single:
                outlet = np.array(port) + [0,503 if warmed_single else 136,0]
                bend = outlet + [28,21,8]
                lead = bezier([outlet,outlet+[0,20,0],bend-[12,0,0],bend],10)
                lead += bezier([bend,bend+[35,0,8],[width+22,90,47],shoulder],12)
            lead += bezier([shoulder,[width+8,-22,47],coil[0]+[35,0,0],coil[0]],12)
            tail = bezier([coil[-1],coil[-1]+[22,0,0],[48,-hanger+32,49],[46,-hanger+56,49]],12)
            points = np.array(lead+list(coil[:-1])+tail+[[46,-hanger+56,49]])
            tangents = np.gradient(points,axis=0)
            tangents /= np.linalg.norm(tangents,axis=1)[:,None]
            u = np.cross(tangents,FRONT)
            u /= np.linalg.norm(u,axis=1)[:,None]
            v = np.cross(tangents,u)
            angles = np.linspace(0,2*math.pi,sides,endpoint=False)
            normals = u[:,None,:]*np.cos(angles)[None,:,None]+v[:,None,:]*np.sin(angles)[None,:,None]
            mesh = PModel()
            mesh.grid((points[:,None,:]+1.9*normals)/1000,col(.7,.77,.78,.56),normals)
            if thermal:
                wound_jacket(mesh,points,sides)
            luer_lock(mesh, points[-1], tangents[-1], lod == 1)
            levels.append(mesh.level(lod,RES_PROPS))
        prefix = "qtts_coil_single_" if warmed_single else ("qtts_coil_" if thermal else "iv_staged_tube_")
        write(OUT/(prefix+name+".p3d"), levels+[memory({"bag_origin":[0,0,0],"return_in":np.array(shoulder)/1000} if thermal else {"bag_origin":[0,0,0]})])


def iv_tubing():
    # The engine uses 36 mm rope segments. Cord rigs use 150 mm pinned links.
    # Both have the same 4 mm clear jacket and a narrower column of fluid.
    for suffix, fluid in (("",col(.58,.68,.70,.39)), ("_blood",col(.32,.016,.022)),
                          ("_plasma",col(.73,.51,.15,.78)), ("_propofol",EMULSION)):
        for name, length in (("iv_line_segment",36), ("acme_iv_link",50), ("qtts_link",50)):
            levels = []
            for lod, sides in ((1,10),(3,6)):
                m = PModel()
                turned(m, [(1.38,0),(1.38,length)], fluid, sides)
                turned(m, [(2,0),(2,length)], CLEAR, sides)
                if name == "qtts_link":
                    from build_qtts_set import wound_jacket
                    wound_jacket(m,[[0,0,0],[0,length,0]],sides)
                levels.append(m.level(lod,RES_PROPS))
            levels.append(memory({"seg_start":[0,0,0],"seg_end":[0,length/1000,0]}))
            write(OUT/(name+suffix+".p3d"),levels)


if __name__ == "__main__":
    label()
    for opened, name in ((False,"propofol_sealed"),(True,"propofol_hanging")):
        levels = [bottle(opened,n).level(lod, RES_PROPS) for lod,n in ((1,40),(3,16))]
        levels.append(memory({"stopper":[0,.043,0],"hanger":[0,-.0684,0]} if opened else {"stopper":[0,.043,0]}))
        write(OUT/(name+".p3d"),levels)
    write_chamber()
    staged_tubes()
    staged_tubes(True)
    staged_tubes(True, warmed_single=True)
    write_luer()
    iv_tubing()

