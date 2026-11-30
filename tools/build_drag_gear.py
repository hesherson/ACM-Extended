"""Build the rifle grip and the packed and deployed webbing for ACME behind-drag."""
from pathlib import Path
import math
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw
import build_litter_poses as L
from build_pocket_bvm import PModel, RES_PROPS, col, write

OUT = L.OUTPUT
OLIVE = col(.078, .083, .048)
EDGE = col(.043, .047, .03)


def ribbon(name, length, width):
    mesh = PModel()
    # The web has two woven faces, a 4 mm edge and closed ends.
    x, y = width / 2, .002
    corners = [(-x,-y),(x,-y),(x,y),(-x,y)]
    rings = [[mesh.addf((px,py,z)) for px,py in corners] for z in (-length/2,length/2)]
    near, far = rings
    for i, normal in enumerate([(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)]):
        j = (i + 1) % 4
        mesh.quad([near[i],near[j],far[j],far[i]], [OLIVE,EDGE][i%2], normal, False)
    mesh.quad(near, EDGE, (0,0,-1), False)
    mesh.quad(far, EDGE, (0,0,1), False)
    write(OUT / name, [mesh.level(1, RES_PROPS)])


def tow_handle():
    mesh = PModel()
    # A padded crossbar with a retaining lip at either end. The webbing
    # enters the two recessed bands 55 mm either side of the palm centre.
    half = [(0,.066),(.015,.066),(.018,.063),(.018,.060),
            (.012,.058),(.012,.052),(.017,.050),(.017,.045)]
    profile = [(radius,-z) for radius,z in half]
    for z in np.linspace(-.038,.038,7):
        profile.extend([(.016,z-.0015),(.0175,z),(.016,z+.0015)])
    profile.extend(reversed(half))
    mesh.revolve(profile, np.zeros(3), [0,0,1], [0,1,0], 16, col(.045,.047,.039))
    write(OUT / "drag_tow_handle.p3d", [mesh.level(1, RES_PROPS)])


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


if __name__ == "__main__":
    rifle()
    ribbon("drag_web_long.p3d",1.0,.035)
    ribbon("drag_web_short.p3d",.22,.035)
    tow_handle()
    packed()
