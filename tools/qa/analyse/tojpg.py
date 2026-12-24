"""PNG stills -> 1920 px wide JPGs under 2 MB, beside them in the same folder.  python tojpg.py <folder>"""
import sys
from pathlib import Path
from PIL import Image

d = Path(sys.argv[1])
for p in sorted(d.glob("*.png")):
    im = Image.open(p).convert("RGB")
    if im.width != 1920:
        im = im.resize((1920, round(im.height * 1920 / im.width)), Image.LANCZOS)
    out = p.with_suffix(".jpg")
    for q in (92, 88, 84, 80, 75, 70, 60):
        im.save(out, "JPEG", quality=q, optimize=True, subsampling=0 if q >= 88 else 2)
        if out.stat().st_size < 2 * 1024 * 1024:
            break
    print(out.name, im.size, out.stat().st_size, "q", q)
