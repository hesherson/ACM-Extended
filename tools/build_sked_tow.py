"""Hardware and stitched black webbing specific to the Low Profile SKED."""
from pathlib import Path
from tempfile import TemporaryDirectory
import math
import subprocess

import numpy as np
from PIL import Image

from build_drag_gear import OUT, write_tow_piece
from build_pocket_bvm import PModel, col, unit

NYLON = r"acme_sked_ace\anim\sked_tow_co.paa"
WEAVE = r"acme_sked_ace\anim\drag_nylon.rvmat"


def tube(mesh, stations, texture):
    rings = []
    for radius, z in stations:
        rings.append([mesh.addf((radius*math.cos(a), radius*math.sin(a), z))
                      for a in np.arange(32)*math.tau/32])
    for i, (lo, hi) in enumerate(zip(rings, rings[1:] + rings[:1])):
        r, z = stations[i]
        rr, zz = stations[(i+1) % len(stations)]
        for j in range(32):
            k = (j+1) % 32
            a = (j+.5)*math.tau/32
            normal = ((zz-z)*math.cos(a), (zz-z)*math.sin(a), r-rr)
            mesh.quad([lo[j],lo[k],hi[k],hi[j]], texture, normal, False)


def stopper(mesh, side):
    # A gathered ribbon following a single overhand turn. Offset the exit
    # from the entry so the cut end can be seen beside the standing part.
    t = np.linspace(-1.20, 4.20, 42)
    path = np.column_stack((.010*np.sin(t)+.012*np.sin(2*t),
                            .009+.006*np.sin(3*t), .004+.009*np.cos(t)-.011*np.cos(2*t)))
    path[0] = [0,-.003,0]
    path[-1] += [.003,.000,-.016]
    path[:,0] = side*(.08+path[:,0])
    rings = []
    for i, centre in enumerate(path):
        tangent = unit(path[min(i+1,len(path)-1)]-path[max(i-1,0)])
        cross = np.cross(tangent,[0,1,0])
        if np.linalg.norm(cross) < .05:
            cross = np.cross(tangent,[1,0,0])
        cross = unit(cross)
        normal = unit(np.cross(cross,tangent))
        rings.append([mesh.addf(centre+cross*x+normal*y) for x,y in
                      [(-.006,0),(-.003,.003),(.003,.003),(.006,0),(.003,-.003),(-.003,-.003)]])
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for k in range(6):
            j=(k+1)%6
            ids=[a[k],a[j],b[j],b[k]]
            coords=np.array([mesh.filept(p) for p in ids])
            outward=coords.mean(0)-(path[i]+path[i+1])/2
            mesh.quad(ids,NYLON,outward,True,[(k/6,i/12),(j/6,i/12),(j/6,(i+1)/12),(k/6,(i+1)/12)],WEAVE)
    for ring, sign, i in [(rings[0],-1,0),(rings[-1],1,len(path)-1)]:
        for j in range(1,5):
            mesh.quad([ring[0],ring[j],ring[j+1]],NYLON,sign*(path[min(i+1,len(path)-1)]-path[max(i-1,0)]),False)


def build():
    mesh=PModel()
    half=.093
    tube(mesh,[(.010,-half),(.011,-half+.001),(.011,half-.001),(.010,half),
               (.0085,half),(.008,half-.001),(.008,-half+.001),(.0085,-half)],col(.48,.50,.51))
    write_tow_piece("sked_tow_tube.p3d",mesh,{"web_left":(0,0,-half+.007),"web_right":(0,0,half-.007)})
    knots=PModel()
    for side in (-1,1):
        stopper(knots,side)
    write_tow_piece("sked_tow_stoppers.p3d",knots)
    y,x=np.mgrid[:256,:256]/256
    warp=np.cos(math.tau*56*x)
    weft=np.cos(math.tau*(28*y+.20*warp))
    shade=1+.10*warp+.15*weft
    shade-=.16*(np.minimum(x,1-x)<.04)
    with TemporaryDirectory() as work:
        p=Path(work)/"sked_tow_co.png"
        Image.fromarray(np.uint8(shade[:,:,None]*[34,34,35])).save(p)
        subprocess.run(["hemtt","utils","paa","convert",str(p),str(OUT/"sked_tow_co.paa")],check=True)


if __name__=="__main__":
    build()

