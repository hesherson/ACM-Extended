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
    warp = np.cos(2*np.pi*x/3.2)
    weft = np.cos(2*np.pi*(v*410+.19*warp))
    relief = .055*warp + .10*weft
    colour = np.where((u<.5)[:,:,None], [33,32,33], [137,113,76])*(1+relief[:,:,None])
    # Narrow lockstitch just inside each edge. A single tile covers 100 stitches.
    lane = u % .5
    edge = np.minimum(abs(lane-.046), abs(lane-.454))
    thread = np.exp(-(edge/.0027)**2) * np.clip((.36-abs((v*100)%1-.5))*14,0,1)
    colour *= 1-.34*thread[:,:,None]
    colour += 8*np.exp(-((edge-.002)/.0015)**2)[:,:,None]*thread[:,:,None]
    convert(Image.fromarray(np.uint8(colour.clip(0,255))), "sked_web_co")
    # Each existing rectangular patch at a folded tab represents a whole bar tack.
    # Transparent gaps between the needle passes reveal the actual web underneath.
    size = 2048
    im = Image.new("RGBA",(size,size))
    d = ImageDraw.Draw(im)
    for u0,v0,shade in [(.375,.5,(92,75,53)),(.75,0,(42,42,44))]:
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

