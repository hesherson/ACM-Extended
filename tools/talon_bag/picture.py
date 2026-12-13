"""The inventory picture of the carrier: the studio pose (standing, both straps on the panel, the belt's loop left
out), baked and painted on its own small atlas and rendered as a cut-out from the maker's front-right angle.

    python tools/talon_bag/picture.py <work dir> <out .paa> [size=512]
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assemble                                       # noqa: E402
import bake_np                                        # noqa: E402
import game as G                                      # noqa: E402
import layout as L                                    # noqa: E402
import render_np as R                                 # noqa: E402

LOOP = ("_strap", "_wing", "_front", "_keeper", "_buckle")       # the belt past its sliders: not in the picture


def main():
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    geos = [g for g in assemble.build(L.studio(), quiet=True)
            if not (g.name.startswith("belt_") and g.name.endswith(LOOP))]
    bake = work / "bake"
    bake_np.bake(geos, bake, 2048)
    subprocess.run([sys.executable, str(HERE / "paint.py"), str(bake), str(work / "tex"), "talon_bag"], check=True)
    sc = R.Scene(bake, work / "tex")
    png = work / "talon_carry_bag_x_ca.png"
    sc.render("front34r", str(png), size=size, zoom=(0.0, 0.10, 0.265, 0.292), ss=4, exposure=1.9, rgba=True,
              bg=(0.08, 0.08, 0.08))                  # (a dark surround: no pale fringe on the cut edge)
    G.paa(png, out)
    print("wrote", out, "%.0f KB" % (out.stat().st_size / 1e3))


if __name__ == "__main__":
    main()
