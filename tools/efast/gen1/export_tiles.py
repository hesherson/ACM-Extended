"""Write generator draft 1 pictures under the eFAST panel's keys: <view>_<state>_<frame>_co.png (512 px, RGB).
Usage: python3 export_tiles.py OUT_DIR
  ics_norm 16   intercostal space, lung sliding, one breath per loop
  rib_norm 16   probe over a rib, sliding at the edges
  ics_pulse 8   no breathing, lung against the wall: one heartbeat per loop (lung pulse)
  ics_ptx 4     no sliding at all (pneumothorax, or no breath and no heartbeat): only the grain flickers
  rib_ptx 4     the same over a rib
  bone_norm 4   sternum or clavicle: one bone line, shadow under all of it
  sub_norm 16   lung base through the liver, one breath per loop (curtain, mirror image)
  sub_fluidlow 16   about 0.3 L above the diaphragm
  sub_fluid 16      about 1.2 L above the diaphragm (spine sign)
"""
import os, sys
from PIL import Image
import gen_efast as g

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
n = 0
def save(key, frames, place):
    global n
    for i, fr in enumerate(frames):
        place(fr, 512, True).convert("RGB").save(os.path.join(out, "%s_%d_co.png" % (key, i)))
        n += 1
save("ics_norm", g.linear_loop("normal", 16), g.place_linear)
save("rib_norm", g.linear_loop("on_rib", 16), g.place_linear)
save("ics_pulse", g.linear_loop("pulse1", 8), g.place_linear)
save("ics_ptx", g.linear_loop("ptx", 4), g.place_linear)
save("rib_ptx", g.linear_loop("on_rib_ptx", 4), g.place_linear)
save("bone_norm", g.linear_loop("bone", 4), g.place_linear)
save("sub_norm", g.curved_loop(0.0, 16), g.place_curved)
save("sub_fluidlow", g.curved_loop(0.3, 16), g.place_curved)
save("sub_fluid", g.curved_loop(1.2, 16), g.place_curved)
print(n, "files")
