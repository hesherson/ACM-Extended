"""Proof of the pipeline on a small sewn sample: a Cordura panel, a webbing strap sewn down it with a box-X and
bar tacks, a wide band, a padded wing. Run through run_blender.py:

    python tools/talon_bag/run_blender.py tools/talon_bag/proof.py <out dir> [size]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.environ["TB_ROOT"])
from tbl import bl, geo as G, mats as M        # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]
size = int(args[1]) if len(args) > 1 else 2048

bl.reset()
M.cordura("cordura")
M.webbing("web")
M.webbing("web_wide", pitch=0.0016)
M.binding("binding")
M.plastic("plastic")

panel = G.Geo("panel")
sh = G.Sheet(panel, lambda u, v: np.stack([u - 0.10, 0.004 * np.sin(v * 9.0) * 0 + 0 * u, v], -1),
             np.linspace(0, 0.20, 21), np.linspace(0, 0.26, 27), "cordura", thick=0.006)
sh.box(0.006, 0.006, 0.194, 0.254)                      # the seam round its edge
sh.line(0.10, 0.006, 0.10, 0.254)                       # the centre seam

strap = G.Geo("strap")
path = G.fillet([(-0.05, -0.0003, 0.25), (-0.05, -0.0003, 0.06), (-0.05, -0.05, 0.01)], 0.02)
sw = G.Sweep(strap, path, G.transport(path, (0, -1, 0)), G.strip_section(0.025, 0.0018), "web", small=())
sw.box_x(0.006, 0.040, 0.0125)
sw.tack(0.085, 0.0125)
sw.tack(0.150, 0.0125)
sw.edge_rows(0.040, 0.150, 0.0125)

band = G.Geo("band")
p2 = G.resample(np.array([(-0.10, -0.0003, 0.20), (0.10, -0.0003, 0.20)]), 0.01)
p2[:, 1] -= 0.0022 * np.exp(-((p2[:, 0] + 0.05) / 0.016) ** 2)      # it rides over the strap
b2 = G.Sweep(band, p2, (0, -1, 0), G.strip_section(0.050, 0.0018), "web_wide")
b2.edge_rows(0.0, 0.20, 0.025)
for s in (0.0125, 0.0875, 0.1875):
    b2.tack(s, 0.025, width=0.003)

wing = G.Geo("wing")
p3 = G.fillet([(0.02, -0.0005, 0.10), (0.16, -0.0005, 0.10), (0.20, -0.06, 0.10)], 0.03)
w3 = G.Sweep(wing, p3, G.transport(p3, (0, -1, 0)), G.pad_section(0.10, 0.014), "cordura", small=())
w3.row(0.01, w3.length - 0.01, 0.040)
w3.row(0.01, w3.length - 0.01, -0.040)

ob = bl.build_object([panel, strap, band, wing])
k = bl.pack(ob)
bl.bake(ob, out, size=size, px_per_m=k)
bl.studio()
bl.render("rear", os.path.join(out, "proof_procedural_rear.png"), res=(900, 1100), zoom=(0.0, 0.0, 0.13, 1.2))
