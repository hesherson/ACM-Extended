"""Render inventory thumbnails from the same bag mesh and printed Cordura."""
from pathlib import Path
from PIL import Image
import numpy as np
import tempfile,math
from build_talon_carry_bag import paa_convert,unit
from build_talon_knuckles import read,ADDON

def picture(shoulder=False,size=768):
    sked=ADDON.parent/'acme_sked'
    L=read(sked/'sked_pack.p3d')[1][0]
    level=dict(faces=[(vs,t,m) for vs,_,t,m in L['faces']])
    out_paa=sked/'data/ui'/('sked_bag_x_ca.paa' if shoulder else 'sked_packed_ca.paa')
    with tempfile.TemporaryDirectory() as tmp:
        png=Path(tmp)/'sked_cordura_co.png'
        paa_convert(sked/'data/sked_cordura_co.paa',png)
        texture=np.asarray(Image.open(png).convert('RGB'))
    x,y,z=np.asarray(L['pts'])[:,:3].T
    P=np.stack([-z,x,y],axis=-1)
    angle=.46 if shoulder else -.43
    pitch=.19 if shoulder else .41
    roll=-math.pi/2 if shoulder else -1.30
    c=math.cos;s=math.sin
    def turn(i,j,t):
        P[:,[i,j]]=P[:,[i,j]]@np.array([[c(t),s(t)],[-s(t),c(t)]])
    turn(0,2,angle)
    turn(1,2,pitch)
    turn(0,1,roll)
    V=P
    light=unit([-.5,.7,.56])
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    # ACE Arsenal keeps the texture aspect ratio. Frame launchers in
    # a 2:1 viewport and keep the separate packed item in a square.
    height = size//2 if shoulder else size
    span = max((hi-lo)[0], (hi-lo)[1]*size/height)*1.08
    c = (hi + lo) / 2
    sx = (V[:, 0] - c[0]) / span * size + size / 2
    sy = height / 2 - (V[:, 1] - c[1]) / span * size
    img = np.zeros((height, size, 4))
    zb = np.full((height, size), -1e9)

    for corners, tex, mat in level["faces"]:
        idx = [cc[0] for cc in corners]
        uv = [(cc[2], cc[3]) for cc in corners]
        tx = texture
        for a, b in ((1, 2), (2, 3))[: len(idx) - 2]:
            tri = [0, a, b]
            x = sx[[idx[k] for k in tri]]
            y = sy[[idx[k] for k in tri]]
            z = V[[idx[k] for k in tri], 2]
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9:
                continue
            x0, x1 = int(max(0, x.min())), int(min(size - 1, x.max() + 1))
            y0, y1 = int(max(0, y.min())), int(min(height - 1, y.max() + 1))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            inside &= zz > sub
            if not inside.any():
                continue
            q = V[[idx[k] for k in tri]]
            nn = np.cross(q[1] - q[0], q[2] - q[0])
            nn = nn / (np.linalg.norm(nn) or 1)
            shade = 0.60 + 0.66 * abs(nn @ light)
            u = w0 * uv[tri[0]][0] + w1 * uv[tri[1]][0] + w2 * uv[tri[2]][0]
            v = w0 * uv[tri[0]][1] + w1 * uv[tri[1]][1] + w2 * uv[tri[2]][1]
            h, w = tx.shape[:2]
            col = tx[(np.mod(v, 1) * h).astype(int).clip(0, h - 1), (np.mod(u, 1) * w).astype(int).clip(0, w - 1)]
            sub[inside] = zz[inside]
            img[y0:y1 + 1, x0:x1 + 1][inside] = np.c_[np.clip(col[inside] * shade * 1.66, 0, 255), np.full(inside.sum(), 255)]
    pic = Image.fromarray(img.astype(np.uint8), "RGBA").resize((512 if shoulder else 256, 256), Image.Resampling.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / out_paa.with_suffix(".png").name
        pic.save(png)
        paa = Path(tmp) / out_paa.name
        paa_convert(png, paa)
        out_paa.write_bytes(paa.read_bytes())
    print("wrote", out_paa.name)


if __name__=='__main__':
    picture(False)
    picture(True)
