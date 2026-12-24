"""Generate the two webbing lanes and thread decals from the SKED's authored UVs.

The tangential coordinate repeats every 300 mm. Keep the thread pitch and the
distance from the selvage consistent on the empty deck and on the fitted arcs.
"""
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "addons/acme_sked"
DATA = ROOT / "data"


def convert(image, name):
    with tempfile.TemporaryDirectory() as temp:
        png = Path(temp) / (name+".png")
        image.save(png)
        out = png.with_suffix(".paa")
        subprocess.run(["hemtt","utils","paa","convert",str(png),str(out)],check=True)
        (DATA/out.name).write_bytes(out.read_bytes())


def textures():
    y,x = np.mgrid[:2048,:512]
    u, v = x/512, y/2048
    from o2_tank_textures import normal_map
    rng=np.random.default_rng(240)
    grain=rng.standard_normal(u.shape)
    warp=np.cos(2*np.pi*(x*82/256+.035*np.sin(v*36*np.pi)))
    weft=np.cos(2*np.pi*(v*380+.16*warp))
    pick=warp*np.cos(2*np.pi*v*190)
    lane=u%.5
    rim=np.minimum(lane,.5-lane)
    rib=np.cos(2*np.pi*(x*29/256))
    edge=np.exp(-((rim-.036)/.012)**2)
    thread=np.exp(-((rim-.054)/.004)**2)*np.clip((.38-abs((v*96)%1-.5))*16,0,1)
    burnish=(.5+.5*np.cos(v*6*np.pi+.8*np.sin(32*lane))**3)*edge
    fleck=(grain>1.5)*edge
    relief=.052*warp+.079*weft+.044*pick+.022*rib+.019*grain
    colour=np.where((u<.5)[:,:,None],[9,9,10],[85,79,69])*(1+relief[:,:,None])
    colour+=(thread*13+edge*3+burnish*5+fleck*12-6*np.exp(-((rim-.054)/.008)**2))[...,None]
    height=relief*.79+.13*thread+.05*edge+.04*fleck
    spec=79+22*weft+5*grain+25*burnish+18*thread
    gloss=102+14*warp+6*grain+28*burnish
    smdi=np.stack([np.full_like(u,255.),spec,gloss],axis=-1)
    for suffix,arr in [('co',colour),('nohq',normal_map(height)),('smdi',smdi)]:
        convert(Image.fromarray(np.uint8(arr.clip(0,255))), 'sked_web_'+suffix)
    # Each existing rectangular patch at a folded tab represents a whole bar tack.
    # Transparent gaps between the needle passes reveal the actual web underneath.
    size = 2048
    im = Image.new("RGBA",(size,size))
    d = ImageDraw.Draw(im)
    for u0,v0,shade in [(.375,.5,(94,87,76)),(.75,0,(26,26,27))]:
        x0,y0 = int(size*u0),int(size*v0)
        for i in range(36):
            left=x0+8+i*6.7
            d.line([(left,y0+31),(left+4,y0+219)],fill=(*shade,245),width=4)
            d.line([(left+4,y0+219),(left+7,y0+34)],fill=(*shade,228),width=3)
            d.line([(left+1,y0+45),(left+3,y0+190)],fill=(*(c+12 for c in shade),205),width=1)
    convert(im,"seam_ca")


def replace_tabs(path):
    data=bytearray(path.read_bytes())
    cursor=12
    for _ in range(struct.unpack_from("<I",data,8)[0]):
        points,normals,faces=struct.unpack_from("<3I",data,cursor+12)
        cursor+=28+points*16+normals*12
        for _ in range(faces):
            n=struct.unpack_from("<I",data,cursor)[0]
            uv=[struct.unpack_from("<ff",data,cursor+12+16*j) for j in range(n)]
            start=cursor+72
            end=data.index(0,start)
            if data[start:end].endswith(b"sked_co.paa") and n==4:
                box=tuple(round(f(a),4) for a in zip(*uv) for f in (min,max))
                if box in ((.375,.5,.5,.625),(.75,.875,0,.125)):
                    data[end-11:end]=b"seam_ca.paa"
            cursor=data.index(0,end+1)+1
        assert data[cursor:cursor+4]==b"TAGG"
        cursor+=4
        while True:
            end=data.index(0,cursor+1)
            name=data[cursor+1:end]
            cursor=end+5+struct.unpack_from("<I",data,end+1)[0]
            if name==b"#EndOfFile#":
                break
        cursor+=4
    assert cursor==len(data)
    path.write_bytes(data)


if __name__=="__main__":
    textures()
    for path in sorted(ROOT.glob("sked*.p3d")):
        replace_tabs(path)

