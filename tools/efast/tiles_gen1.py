"""Generator draft 1 tiles -> the addon's pictures.

  python -B tools/tiles_gen1.py

gen1/tiles_v1.zip (100 PNG, 512 x 512, named <view>_<state>_<frame>_co.png, the key scheme of fn_efastImage.sqf)
is unpacked into gen1/png/ and each file converted with ImageToPAA into source/acme_efast/data/img/<same key>_co.paa,
as tools/tiles.py does for the placeholders. The six frame-0 placeholders of the same names are overwritten (they are
generated outputs of this addon); nothing is deleted. Prints the keys and frame counts per loop.
"""
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ZIP = ROOT / "gen1" / "tiles_v1.zip"
PNG = ROOT / "gen1" / "png"
IMG = ROOT / "source" / "acme_efast" / "data" / "img"
IMG2PAA = Path("F:/Program Files (x86)/Steam/steamapps/common/Arma 3 Tools/ImageToPAA/ImageToPAA.exe")


def main():
    PNG.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    loops = defaultdict(list)
    with zipfile.ZipFile(ZIP) as z:
        for n in z.namelist():
            # flat names only, the key scheme only
            if "/" in n or "\\" in n or ".." in n or not n.endswith("_co.png"):
                print("skipped", n)
                continue
            key = n[:-len("_co.png")]
            parts = key.split("_")
            if len(parts) != 3 or not parts[2].isdigit():
                print("skipped (not view_state_frame)", n)
                continue
            dst = PNG / n
            dst.write_bytes(z.read(n))
            with Image.open(dst) as im:
                assert im.size == (512, 512), (n, im.size)
            loops[parts[0] + "_" + parts[1]].append(int(parts[2]))
    jobs = sorted(PNG.glob("*_co.png"))
    for png in jobs:
        paa = IMG / (png.stem + ".paa")
        subprocess.run([str(IMG2PAA), str(png), str(paa)], check=True, capture_output=True)
        assert paa.exists() and paa.stat().st_size > 1000, paa
    for k in sorted(loops):
        fr = sorted(loops[k])
        assert fr == list(range(len(fr))), (k, fr)
        print("%-14s %2d frames" % (k, len(fr)))
    print("converted", len(jobs), "tiles into", IMG)


if __name__ == "__main__":
    sys.exit(main())
