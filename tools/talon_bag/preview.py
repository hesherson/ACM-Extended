"""Review renders of the finished game mesh with its painted textures (what the game will show), the folded Talon
standing in it. Through run_blender.py:

    python tools/talon_bag/run_blender.py tools/talon_bag/preview.py <bake dir> <texture dir> <out dir> [views] [--no-talon] [--zoom A,D,H,dist]
"""
import os
import sys
import tempfile

sys.path.insert(0, os.environ["TB_ROOT"])
from tbl import bl        # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
bake_dir, tex_dir, out = args[:3]
views = args[3].split(",") if len(args) > 3 and not args[3].startswith("--") else ["rear34", "front34r", "front34l", "side"]
zoom = None
for a in args:
    if a.startswith("--zoom="):
        zoom = tuple(float(x) for x in a.split("=", 1)[1].split(","))
os.makedirs(out, exist_ok=True)
bl.reset()
bl.load_game_mesh(os.path.join(bake_dir, "bag_mesh.npz"), tex_dir)
work = os.environ.get("ACME_TALON_WORK") or os.path.join(tempfile.gettempdir(), "acme-talon-bag")   # layout.WORK
inputs = os.environ.get("TB_INPUTS", os.path.join(work, "inputs.npz"))      # (export_inputs.py <work> writes it)
if "--no-talon" not in args and os.path.exists(inputs):
    bl.load_talon(inputs, os.path.dirname(inputs))
bl.studio()
for v in views:
    name = "game_%s%s.png" % (v, "_zoom" if zoom else "")
    bl.render(v, os.path.join(out, name), zoom=zoom)
