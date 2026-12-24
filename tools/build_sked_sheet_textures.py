"""The SKED sheet's pictures (addons/acme_sked/data/sked_hdpe_co, _nohq, _smdi), B418.

2026-12-04, the user with four photographs of his own SKED: "this is the logo for the SKED that should go right under
the head. you should also clean up the SKED texture so there are minimal scratches and it looks cleaner".

The sheet is laid out once over the picture: its top face in the left half, its bottom face in the right half; the
head end is at the picture's foot (measured off sked_open.p3d: column = (0.2500 + 0.6390 x) * 2048 for the top face,
row = (0.5028 + 0.4024 y) * 4096, x across and y toward the head in metres from the sheet's middle; a metre is 1309
texels across and 1648 along, so anything drawn is made that much taller). Keep the printed badge and fine satin grain. Wear follows eyelets and underside contact lanes.

    python tools/build_sked_sheet_textures.py [--png <folder>] [--png-only]
"""
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from struct import pack_into, unpack_from

sys.path.insert(0, str(Path(__file__).resolve().parent))
from o2_tank_textures import blur, lines_mask, normal_map          # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "addons/acme_sked/data"
W, H = 2048, 4096
OLIVE = np.array((73.0, 80.5, 48.0))                  # the old pictures' colour (their median), kept
INK = np.array((27.0, 30.0, 40.0))                    # the print: nearly black, a little blue
SPEC, GLOSS = 136.0, 169.0                            # the old top face's specular and gloss
# the top face: texels from metres
COL = lambda x: (0.2500 + 0.6390 * x) * W             # noqa: E731
ROW = lambda y: (0.5028 + 0.4024 * y) * H             # noqa: E731
PX_X, PX_Y = 0.6390 * W, 0.4024 * H                   # texels to a metre, across and along
# The badge's middle (metres toward the head; the sheet ends at 1.214) and width. It lies where the made-up black
# data label lay (0.85 to 0.915), in the gap between the two head straps: wide below, its cap in the narrow of the V.
BADGE_AT, BADGE_WIDTH = 0.872, 0.150
LINE_AT, LINE_WIDTH = 1.072, 0.150                    # the line of print over it
FONTS = Path("C:/Windows/Fonts")


def _font(name, size):
    for candidate in (name, "arialbd.ttf", "arial.ttf"):
        path = FONTS / candidate
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _centred(draw, at, text, font, fill=255):
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((at[0] - (box[0] + box[2]) / 2, at[1] - (box[1] + box[3]) / 2), text, font=font, fill=fill)


BADGE_ART = Path(__file__).resolve().parent / "assets/sked_low_profile_badge.png"


def badge():
    """Recover the printed ink from the approved two-colour artwork."""
    with Image.open(BADGE_ART) as source:
        red = np.asarray(source.convert("RGB"), dtype=np.float32)[:, :, 0]
    sheet, ink = red[0, 0], 23.0
    coverage = np.clip((sheet - red) / (sheet - ink), 0, 1)
    mask = Image.fromarray(np.rint(255 * coverage).astype(np.uint8))
    # Centre on the visible border. Faint antialiasing extends farther to its left.
    left, top, right, bottom = mask.point(lambda value: 255 if value >= 128 else 0).getbbox()
    return mask.crop((left - 1, top - 1, right + 1, bottom + 1))


def print_line(size=1600):
    im = Image.new("L", (size, int(size * 0.07)), 0)
    d = ImageDraw.Draw(im)
    _centred(d, (size / 2, im.height / 2), "READ INSTRUCTIONS BEFORE USING (09-11) NE", _font("arialbd.ttf", int(size * 0.040)))
    return im


def stamp(ink, art, at_y, width_m):
    """Lay a piece of print on the top face: its middle at x 0 and at_y metres toward the head, width_m wide, its top
    toward the head end. The picture's rows run toward the head, so the art goes in upside down and is not mirrored
    (seen from above with the head end up, the picture's left is the sheet's left)."""
    w = int(round(width_m * PX_X))
    h = int(round(width_m * art.height / art.width * PX_Y))
    art = art.resize((w, h), Image.LANCZOS).transpose(Image.FLIP_TOP_BOTTOM)
    x0, y0 = int(round(COL(0.0) - w / 2)), int(round(ROW(at_y) - h / 2))
    ink[y0:y0 + h, x0:x0 + w] = np.maximum(ink[y0:y0 + h, x0:x0 + w], np.asarray(art, np.float32) / 255)


def maps(seed=418):
    rng = np.random.default_rng(seed)
    shp = (H, W)
    # Narrow, pressure-polished tracks on the two underside contact lanes.
    # Draw long broken scuffs and shorter cross-cuts with independent gloss.
    raw = Image.new('F', (W,H))
    pen = ImageDraw.Draw(raw)
    for _ in range(87):
        u = int(rng.normal(.75+rng.choice([-1,1])*.096,.051)*W)
        v = int(rng.uniform(100,H-100))
        run = int(rng.uniform(27,520))
        slope = rng.normal(0,.061)
        for j in range(0,run,8):
            if rng.random()<.12:continue
            at = u+slope*j+1.4*math.sin(j*.015)
            pen.line((at,v+j,at+8*slope,v+j+8),fill=float(rng.uniform(.24,.95)*math.sin(math.pi*j/run)**.5),width=1+int(rng.random()<.22))
    hair = blur(np.asarray(raw),.46)
    # Transfer the actual ferrule centres to the flat layout. Seat the rim
    # with a short shadow and a thinner, irregular polished contact ring.
    from build_sked_strap_hpmk import components,talon
    pts,_,faces,_ = talon.read_lod0(OUT.parent/'sked_open.p3d')
    seat, rub = np.zeros(shp,'f'), np.zeros(shp,'f')
    for comp in components([f for f in faces if f[-1].endswith(b'eyes.rvmat')]):
        if len(comp)!=144:continue
        q = np.array([pts[i][:3] for i in {v[0] for f in comp for v in f[0]}])
        ux,_,z = q.mean(0)
        r = np.ptp(q[:,0])*.5
        for half in (0,W//2):
            cx,cy = round(COL(ux))+half,round(ROW(z))
            a,b = max(0,cy-69),min(H,cy+69)
            c,d = cx-62,cx+62
            y,x = np.mgrid[a:b,c:d]
            dist = np.hypot((x-cx)/PX_X,(y-cy)/PX_Y)-r
            seat[a:b,c:d] = np.maximum(seat[a:b,c:d],np.exp(-(np.maximum(dist,0)/.0038)**2))
            rub[a:b,c:d] = np.maximum(rub[a:b,c:d],np.exp(-((dist-.0048)/.0029)**2)*(.58+.42*np.sin(3*np.arctan2(x-cx,y-cy)+cy)))
    grain=rng.standard_normal(shp,dtype=np.float32)
    stria = blur(grain,.84)
    ink = np.zeros(shp, np.float32)
    stamp(ink, badge(), BADGE_AT, BADGE_WIDTH)
    stamp(ink, print_line(), LINE_AT, LINE_WIDTH)
    # (printed on a satin plastic: the ink is not quite solid, and a touch soft at its edges)
    ink = np.clip(blur(ink, 0.45) * (0.90 + 0.05 * rng.standard_normal(shp).astype(np.float32)), 0, 1)
    colour = np.broadcast_to(OLIVE.astype(np.float32), shp + (3,)).copy()
    colour += (np.clip(.46*grain+.58*stria,-1.19,1.19)+9.8*hair)[...,None]
    colour += (INK-colour)*(.92*ink)[...,None]
    # Satin plastic has a smooth top skin. Keep rubbed zones in the
    # roughness response and dirt-free contact shadows in the AS map.
    height = np.clip(.0012*grain+.002*stria,-.0035,.0035)-.23*hair
    shade = 1-.37*seat+.023*rub
    ambient = np.stack([np.ones_like(seat),shade.clip(0,1),np.ones_like(seat)],-1)
    smdi = np.stack([np.full(shp,255.,'f'), SPEC+grain*4+stria*12-41*hair-43*ink+33*rub-57*seat,
                     GLOSS+6*stria-48*hair-56*ink+24*rub-27*seat],-1)
    return {"as": 255*ambient, "co": np.clip(colour, 0, 255), "nohq": normal_map(height), "smdi": np.clip(smdi, 0, 255)}


OLD_LABEL = (0.0, 0.25, 0.5, 0.5)                     # the old label's art in sked_co: u0, v0, u1, v1, v from the top
LABEL_MODELS = ("sked_open.p3d", "sked_wrapped.p3d")


def old_label(model):
    """The four faces of the black "RESCUE STRETCHER" label in each visual level of a SKED model: [(level, [offsets
    of its points' positions in the file], [those positions])]. Told by its art's corners in sked_co."""
    assert model[:4] == b"MLOD"
    cursor, out = 12, []
    corners_of_art = {(0.0, 0.25), (0.25, 0.25), (0.5, 0.25), (0.0, 0.375), (0.25, 0.375), (0.5, 0.375), (0.0, 0.5), (0.25, 0.5), (0.5, 0.5)}
    for _ in range(unpack_from("<I", model, 8)[0]):
        points, normals, nfaces = unpack_from("<3I", model, cursor + 12)
        first = cursor + 28
        cursor = first + points * 16 + normals * 12
        used = set()
        for _ in range(nfaces):
            n = unpack_from("<I", model, cursor)[0]
            corners = [unpack_from("<IIff", model, cursor + 4 + 16 * j) for j in range(n)]
            end = model.index(0, cursor + 72)
            if b"sked_co" in bytes(model[cursor + 72:end]).lower() and all((round(c[2], 4), round(c[3], 4)) in corners_of_art for c in corners):
                used |= {c[0] for c in corners}
            cursor = model.index(0, end + 1) + 1
        assert model[cursor:cursor + 4] == b"TAGG"
        cursor += 4
        while True:
            end = model.index(0, cursor + 1)
            name = bytes(model[cursor + 1:end])
            cursor = end + 5 + unpack_from("<I", model, end + 1)[0]
            if name == b"#EndOfFile#":
                break
        level = unpack_from("<f", model, cursor)[0]
        cursor += 4
        if used and level < 1000:
            out.append((level, [first + 16 * i for i in sorted(used)], [unpack_from("<3f", model, first + 16 * i) for i in sorted(used)]))
    assert cursor == len(model)
    return out


def drop_old_label(write=True):
    """The badge is printed where a made-up black data label lay on the sheet (a flat plate of four faces, in the
    open and the wrapped model). Its points, which nothing else uses, are drawn together into one under the sheet,
    so that it has no area and nothing else in the file moves. Running it again changes nothing."""
    done = []
    for name in LABEL_MODELS:
        path = OUT.parent / name
        model = bytearray(path.read_bytes())
        for level, offsets, places in old_label(model):
            assert len(offsets) == 9, (name, level, len(offsets))          # a plate of four faces: nine points
            if len(set(places)) == 1:                                      # done before
                done.append((name, level, 0.0))
                continue
            mid = [sum(p[k] for p in places) / len(places) for k in range(3)]
            mid[1] = min(p[1] for p in places) - 0.004                     # (a file's y is up)
            for at in offsets:
                pack_into("<3f", model, at, *mid)
            done.append((name, level, max(max(abs(p[k] - mid[k]) for k in range(3)) for p in places)))
        if write:
            path.write_bytes(model)
    return done


def build(png_dir=None, png_only=False):
    png_dir = Path(png_dir) if png_dir else OUT / "_png"
    png_dir.mkdir(parents=True, exist_ok=True)
    hemtt = shutil.which("hemtt")
    for kind, arr in maps().items():
        png = png_dir / ("sked_hdpe_%s.png" % kind)
        Image.fromarray(arr.astype(np.uint8)).save(png)
        if png_only or hemtt is None:
            continue
        paa = OUT / ("sked_hdpe_%s.paa" % kind)
        paa.unlink(missing_ok=True)
        subprocess.run([hemtt, "utils", "paa", "convert", str(png), str(paa)], check=True, stdout=subprocess.DEVNULL)
        print("painted", paa.name)
    if not png_only and png_dir == OUT / "_png":
        shutil.rmtree(png_dir, ignore_errors=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--png-only" not in args:
        for name, level, moved in drop_old_label():
            print("old label drawn together in", name, "level", level, "(was %.3f m across)" % (2 * moved))
    build(args[args.index("--png") + 1] if "--png" in args else None, "--png-only" in args)
