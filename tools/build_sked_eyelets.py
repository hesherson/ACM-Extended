"""Black enamel and isolated chips on the metal rims of the SKED eyelets."""
import numpy as np
from PIL import Image
from build_sked_stitching import convert, ROOT, DATA
from build_sked_folds import lod


def finish():
    v,u=np.mgrid[:1024,:1024]/1024
    r=np.hypot(u-.625,v-.125)
    angle=np.arctan2(v-.125,u-.625)
    wear=np.zeros_like(r)
    for direction,span,radius in ((.43,.18,.119),(.76,.06,.117),(2.8,.11,.113),
                                  (-1.26,.24,.069),(-1.61,.07,.070)):
        offset=np.angle(np.exp(1j*(angle-direction)))
        edge=radius+.0011*np.sin(75*angle)+.0006*np.cos(157*angle)
        wear=np.maximum(wear,np.clip((1-(offset/span)**2-((r-edge)/.0028)**2)*2,0,1))
    grain=np.random.default_rng(56).normal(0,1.4,r.shape)
    def image(base,exposed):
        rgb=np.array(base)+(np.array(exposed)-base)*wear[:,:,None]+grain[:,:,None]
        return Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    convert(image([32,32,33],[153,152,149]),"eyes_co")
    convert(image([255,54,54],[255,174,116]),"eyes_smdi")


def assign(path):
    raw=bytearray(path.read_bytes())
    start=12
    while start<len(raw):
        pts,normals,faces,_,end=lod(raw,start)
        pos=start+28+len(pts)*16+len(normals)*12
        for vs,_,tex,mat in faces:
            t=pos+72
            if tex.endswith(b"sked_co.paa") and mat.endswith(b"sked.rvmat") and all(
                .5-1e-6<=u<=.75+1e-6 and -1e-6<=v<=.25+1e-6 for _,_,u,v in vs
            ):
                raw[t+len(tex)-11:t+len(tex)]=b"eyes_co.paa"
                m=t+len(tex)+1+len(mat)
                raw[m-10:m]=b"eyes.rvmat"
            pos=t+len(tex)+len(mat)+2
        start=end
    path.write_bytes(raw)


if __name__=="__main__":
    finish()
    for state in ("open","wrapped","rolled","hoist_shell"):
        assign(ROOT/f"sked_{state}.p3d")
