"""Render ACE action textures from equipment meshes and high-contrast pictograms."""
from functools import lru_cache
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw
from build_ventway_o2 import read

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "addons/acm_extended/ui/actions"
SIZE = 256


def bare_quantum_pack():
    """The hanging battery as its generator builds it, without the dust cap on its lanyard.
    Hanging under the case, the cap halves the case in the picture and reads as a drip."""
    from build_qtts_set import PModel, RES_PROPS, hanging_pack
    mesh = PModel()
    hanging_pack(mesh, 24, cap=False)
    level = mesh.level(1, RES_PROPS)
    return {"pts": level["points"], "faces": [[len(corners), corners, 0, tex, mat] for corners, tex, mat in level["faces"]]}


# A model file under addons, or a function that returns one level of a model, and the
# orthographic camera position in the native model's coordinate system.
MODELS = {
    "fold": ("acme_talon/talon_folded", (.56,.55,1.1)),
    "unfold": ("acme_talon/talon_fold_2", (.85,1.35,.78)),
    "box": ("acme_bloodcooler/bloodcooler4u_closed", (.52,.42,1)),
    "blanket": ("acme_hpmk/hpmk_rolled", (.6,.52,1)),
    "hook": ("acm_extended/models/iv_carabiner", (.95,.18,.34)),
    "quantum": (bare_quantum_pack, (.33,.05,1)),
    "bag": ("acm_extended/models/IVBag_500ml", (.3,.02,1)),
}
# Flat marks on the side the camera sees, drawn over the shaded model in one tone each: a word of
# the face's texture or material, and the tone. The Quantum battery shows its status panel and lamps.
MARKS = {"quantum": (("qtts_panel",99), ("qtts_indicator",255))}


def unit(vector):
    return vector / np.linalg.norm(vector)


def projection(name):
    source, eye = MODELS[name]
    lod = source() if callable(source) else read(ROOT / "addons" / (source+".p3d"))[0]
    xyz = np.array(lod["pts"])[:, :3]
    eye = unit(np.array(eye))
    right = unit(np.cross([0,1,0], eye))
    up = np.cross(eye, right)
    xy = xyz @ np.array([right, -up]).T
    faces = [[c[0] for c in corners[:count]] for count,corners,*_ in lod["faces"]]
    text = lambda value: value if isinstance(value,str) else value.decode("latin1")
    skins = [text(tex)+"|"+text(mat) for _,_,_,tex,mat in lod["faces"]]
    marks = MARKS.get(name,())
    # 0 for a shaded face, else the place of its mark: marks go on last, in their listed order.
    layer = [next((k+1 for k,(word,_) in enumerate(marks) if word in skin),0) for skin in skins]
    visible = xy[np.unique(np.concatenate(faces))]
    scale = (SIZE*.88) / np.ptp(visible,axis=0).max()
    points = ((xy-(visible.max(0)+visible.min(0))/2)*scale+SIZE/2).astype(int).tolist()
    mask = Image.new("L",(SIZE,SIZE))
    pen = ImageDraw.Draw(mask)
    depth = xyz @ eye
    light = unit(eye + .65*up - .5*right)
    for i in sorted(range(len(faces)),key=lambda i:(layer[i],depth[faces[i]].mean())):
        indices = faces[i]
        a,b,c = xyz[indices[:3]]
        normal = np.cross(b-a,c-a)
        luminance = abs(normal @ light) / max(np.linalg.norm(normal),1e-12)
        ink = 153 if luminance < .35 else (209 if luminance < .70 else 255)
        if layer[i]:
            ink = marks[layer[i]-1][1]
        pen.polygon([tuple(points[j]) for j in indices], fill=ink)
    if name == "bag":  # Native container is authored with its outlets uppermost.
        mask = mask.rotate(180)
    return mask


class Drawing:
    """Draw in a 64-unit square and filter once at export."""
    def __init__(self, mask):
        self.pen = ImageDraw.Draw(mask)

    def points(self, xy):
        return [tuple(round(c*SIZE/64) for c in p) for p in xy]

    def poly(self, xy, ink=255):
        self.pen.polygon(self.points(xy),fill=ink)

    def line(self, xy, width=4, ink=255):
        self.pen.line(self.points(xy),fill=ink,width=round(width*SIZE/64),joint="curve")

    def box(self, bounds, radius=0, ink=255):
        self.pen.rounded_rectangle([round(x*SIZE/64) for x in bounds],round(radius*SIZE/64),fill=ink)

    def oval(self,bounds,ink=255):
        self.pen.ellipse([round(x*SIZE/64) for x in bounds],fill=ink)

    def arc(self,bounds,start,end,width=4):
        self.pen.arc([round(x*SIZE/64) for x in bounds],start,end,fill=255,width=width*SIZE//64)


@lru_cache(None)
def silhouette(name):
    if name == "litter":
        # Three-quarter outline of the Talon, with both pole grips and folding feet.
        mask = Image.new("L",(SIZE,SIZE))
        d = Drawing(mask)
        d.poly([(8,28),(43,14),(56,23),(20,40)])
        for a,b in [((2,30),(49,11)),((15,42),(62,21))]:
            d.line([a,b],3)
        d.line([(12,29),(12,40),(20,44),(23,38)],3)
        d.line([(43,18),(44,29),(51,32),(53,26)],3)
        d.line([(19,26),(28,33)],2.6,99)
        d.line([(34,20),(43,27)],2.6,99)
        return mask
    if name == "hanging_bag":
        mask = silhouette("bag").resize((191,191),Image.Resampling.LANCZOS)
        result = Image.new("L",(SIZE,SIZE))
        result.paste(mask,(20,57))
        d = Drawing(result)
        d.line([(4,7),(49,7)],3)
        d.arc((24,4,36,21),-70,245,3)
        return result
    if name in MODELS:
        return projection(name)
    mask = Image.new("L",(SIZE,SIZE))
    d = Drawing(mask)
    if name == "patient":
        d.oval((23,4,41,24)); d.poly([(24,29),(40,29),(50,34),(55,46),(55,55),(9,55),(9,46),(14,35)])
    elif name == "sled":
        d.poly([(5,42),(14,46),(44,35),(54,20),(60,18),(57,36),(49,43),(16,55),(7,53)])
        d.line([(8,40),(34,29),(48,29)],4); d.line([(25,35),(32,43)],4); d.line([(36,31),(43,39)],4)
    elif name in ("handle","drag"):
        d.box((10,12,53,32),9);d.box((17,18,46,30),5,0)
        d.line([(13,25),(5,49)],4);d.line([(50,25),(58,49)],4)
        if name == "drag": d.poly([(21,44),(31,34),(42,44),(35,44),(35,56),(27,56),(27,44)])
    elif name == "buckle":
        d.box((4,24,18,40));d.box((15,18,34,46),3);d.box((20,23,25,41),1,0)
        d.box((39,18,53,46),3);d.box((52,24,61,40));d.box((31,22,44,27),2);d.box((31,36,44,41),2)
    elif name == "truck":
        d.poly([(3,14),(38,14),(38,24),(49,24),(60,37),(60,48),(4,48)])
        d.poly([(42,27),(48,27),(55,36),(42,36)],0)
        for x in (15,49):
            d.oval((x-8,39,x+8,55),0);d.oval((x-6,41,x+6,53));d.oval((x-2,45,x+2,49),0)
    elif name == "screen":
        d.box((17,6,45,18),4);d.box((22,10,40,17),2,0);d.box((4,14,59,52),5)
        d.box((9,20,45,43),2,0);d.line([(11,32),(18,32),(22,24),(27,38),(32,30),(42,30)],2.8)
        d.oval((49,22,55,28),0);d.box((49,32,55,35),1,0)
    elif name == "plug":
        d.line([(6,54),(20,40)],5)
        d.poly([(15,35),(33,17),(46,30),(28,48)]);d.poly([(36,17),(45,8),(55,18),(46,27)])
        d.line([(25,33),(35,23)],2,0);d.line([(30,38),(40,28)],2,0)
    elif name in ("cord","coil"):
        for j in range(3):d.arc((9+j*4,10+j*3,46+j*4,46+j*3),0,350,3)
        d.line([(52,32),(55,40),(53,49),(57,55),(61,54)],3)
    elif name == "power":
        d.arc((9,10,54,56),-60,240,6);d.box((29,3,35,32),3)
    elif name == "transfer":
        d.poly([(4,19),(43,19),(43,11),(59,23),(43,35),(43,27),(4,27)])
        d.poly([(60,38),(21,38),(21,30),(5,42),(21,54),(21,46),(60,46)])
    elif name == "drop":
        d.oval((15,26,49,58));d.poly([(32,4),(47,32),(17,32)]);d.arc((20,31,38,51),90,170,3)
        d.line([(22,38),(23,44),(27,48)],3,0)
    elif name == "heart":
        d.oval((4,11,33,39));d.oval((30,11,59,39));d.poly([(5,29),(58,29),(32,56)])
    elif name == "report":
        d.box((11,9,52,58),4);d.box((22,5,42,16),3,0);d.box((25,5,39,12),2)
        for y,end in [(23,44),(32,44),(41,36)]:d.box((18,y,end,y+3),1,0)
    elif name == "rotate":
        d.arc((8,9,54,55),45,345,6);d.poly([(43,25),(60,20),(54,37)])
    elif name == "syringe":
        d.poly([(15,38),(36,17),(47,28),(26,49)]);d.line([(8,56),(23,41)],2.8)
        d.line([(31,16),(49,34)],4);d.line([(41,21),(51,11)],4);d.line([(46,6),(58,18)],4)
        for x,y in [(22,36),(27,31),(32,26)]: d.line([(x,y),(x+4,y+4)],2,0)
    elif name == "scope":
        d.line([(4,33),(17,33),(23,20),(30,49),(37,10),(43,40),(47,32),(60,32)],4)
    else: raise KeyError(name)
    return mask

VARIANTS = {
    "rig_setup":("cord","plus"), "rig_remove":("coil","minus"), "iv_prepare":("bag","plus"),
    "iv_stage":("hanging_bag","plus"), "iv_unstage":("hanging_bag","down"), "iv_hang":("bag","up"),
    "iv_lower":("bag","down"), "connect":("plug",None), "disconnect":("plug","minus"),
    "select_patient":("patient","right"), "load_patient":("litter","plus"), "unstrap":("buckle","minus"),
    "lift":("litter","up"), "lower":("litter","down"), "pickup":("box","up"), "set_down":("box","down"),
    "vehicle_load":("truck","right"), "vehicle_unload":("truck","down"), "release":("handle","minus"),
    "power_off":("power","off"), "monitor_mount":("screen","plus"), "monitor_remove":("screen","minus"),
    "stage_blanket":("blanket","plus"), "take_blanket":("blanket","down"), "reset":("report","minus"),
}

def glyph(name):
    base,mark = VARIANTS.get(name,(name,None))
    if name in ("load_patient","litter"):
        mark = "plus"
    mask = silhouette(base).copy()
    if mark:
        # Reserve a corner for the action. The badge never cuts into the object.
        if base != "litter":
            small = mask.resize((211,211),Image.Resampling.LANCZOS)
            mask = Image.new("L",(SIZE,SIZE))
            mask.paste(small,(0,4))
        d = Drawing(mask)
        x,y = (49,43) if base == "litter" else (52,51)
        d.oval((x-9,y-9,x+9,y+9),0)
        if mark in ("plus","minus"):
            d.box((x-7,y-2,x+7,y+2),1)
            if mark == "plus": d.box((x-2,y-7,x+2,y+7),1)
        elif mark == "off":
            d.line([(x-6,y+6),(x+6,y-6)],4)
        else:
            arrow = [(0,-8),(8,0),(3,0),(3,7),(-3,7),(-3,0),(-8,0)]
            if mark == "down": arrow=[(a,-b) for a,b in arrow]
            if mark == "right": arrow=[(-b,a) for a,b in arrow]
            d.poly([(x+a,y+b) for a,b in arrow])
    image = Image.new("RGBA",(64,64),"white")
    image.putalpha(mask.resize(image.size,Image.Resampling.LANCZOS))
    return image


NAMES = sorted(set(VARIANTS) | {"box","drag","drop","fold","handle","heart","hook","litter","patient",
    "plug","power","quantum","report","rotate","scope","screen","sled","syringe","transfer","unfold"})

if __name__ == "__main__":
    # All textures, or only those named: python build_interaction_icons.py quantum
    wanted = sys.argv[1:] or NAMES
    assert set(wanted) <= set(NAMES), sorted(set(wanted)-set(NAMES))
    with TemporaryDirectory() as tmp:
        for name in wanted:
            png = Path(tmp)/(name+"_ca.png")
            glyph(name).save(png)
            paa = png.with_suffix(".paa")
            subprocess.run(["hemtt","utils","paa","convert",str(png),str(paa)],check=True)
            (DEST / paa.name).write_bytes(paa.read_bytes())
