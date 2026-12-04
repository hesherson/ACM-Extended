"""The SKED sheet's pictures (addons/acme_sked/data/sked_hdpe_co, _nohq, _smdi), B418.

2026-12-04, the user with four photographs of his own SKED: "this is the logo for the SKED that should go right under
the head. you should also clean up the SKED texture so there are minimal scratches and it looks cleaner".

The sheet is laid out once over the picture: its top face in the left half, its bottom face in the right half; the
head end is at the picture's foot (measured off sked_open.p3d: column = (0.2573 + 0.5984 x) * 2048 for the top face,
row = (0.5028 + 0.4024 y) * 4096, x across and y toward the head in metres from the sheet's middle; a metre is 1225
texels across and 1648 along, so anything drawn is made that much taller). The old pictures held nothing but wear:
dense scratches, gouges and blotches on the bottom face, a few on the top. They are painted anew:
  colour   one even olive (the old pictures' own), a single step of grain so that the picture format does not band;
           on the bottom face a couple of dozen faint hairlines from being dragged, on the top face none
  marking  the maker's badge and the line over it, printed dark on the top face under the casualty's head, its top
           toward the head end, as on the user's sheet
  surface  flat but for those hairlines; an even satin gloss, a little duller on the print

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
OLIVE = np.array((90.5, 97.1, 60.5))                  # the old pictures' colour (their median), kept
INK = np.array((27.0, 30.0, 40.0))                    # the print: nearly black, a little blue
SPEC, GLOSS = 170.0, 208.0                            # the old top face's specular and gloss, kept
# the top face: texels from metres
COL = lambda x: (0.2573 + 0.5984 * x) * W             # noqa: E731
ROW = lambda y: (0.5028 + 0.4024 * y) * H             # noqa: E731
PX_X, PX_Y = 0.5984 * W, 0.4024 * H                   # texels to a metre, across and along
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


def badge(size=1600):
    """The maker's badge as on the user's sheet, ink 255 on 0: a long six-sided frame, the maker's name in a small
    six-sided cap at its top, the town and state, the product's name across the middle over an arrowhead on a ribbed
    shaft, and where it is made. Drawn large and reduced afterwards."""
    s = size
    im = Image.new("L", (s, int(s * 0.96)), 0)
    d = ImageDraw.Draw(im)
    cx, cy = s / 2, s * 0.47
    at = lambda x, y: (cx + x * s, cy + y * s)                                             # noqa: E731
    frame = [(-0.485, -0.045), (-0.485, 0.045), (0.0, 0.455), (0.485, 0.045), (0.485, -0.045), (0.0, -0.405)]
    d.polygon([at(*p) for p in frame], fill=255)
    inner = [(-0.452, -0.036), (-0.452, 0.030), (0.0, 0.408), (0.452, 0.030), (0.452, -0.036), (0.0, -0.376)]
    d.polygon([at(*p) for p in inner], fill=0)
    # (the upper two sides are a double line, the lower two one heavy band)
    line = [(-0.425, -0.030), (-0.425, 0.022), (0.0, 0.374), (0.425, 0.022), (0.425, -0.030), (0.0, -0.350)]
    d.line([at(*p) for p in line] + [at(*line[0])], fill=255, width=max(2, int(s * 0.007)))
    # the arrowhead, hatched, on its ribbed shaft
    head = [(0.0, -0.205), (0.115, 0.075), (0.050, 0.060), (0.028, 0.105), (-0.028, 0.105), (-0.050, 0.060), (-0.115, 0.075)]
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon([at(*p) for p in head], fill=255)
    hatch = Image.new("L", im.size, 0)
    hd = ImageDraw.Draw(hatch)
    for k in range(-14, 15):
        x = cx + k * s * 0.0115
        hd.line([(x, cy - 0.21 * s), (x, cy + 0.11 * s)], fill=255, width=max(2, int(s * 0.0048)))
    im.paste(255, (0, 0), Image.composite(hatch, Image.new("L", im.size, 0), mask))
    d.line([at(*p) for p in head] + [at(*head[0])], fill=255, width=max(2, int(s * 0.006)))
    d.rectangle([at(-0.026, 0.105), at(0.026, 0.325)], outline=255, width=max(2, int(s * 0.006)))
    for k in range(1, 9):
        y = 0.105 + 0.22 * k / 9
        d.line([at(-0.026, y), at(0.026, y)], fill=255, width=max(2, int(s * 0.005)))
    d.rectangle([at(-0.040, 0.325), at(0.040, 0.343)], fill=255)
    # the product's name across the middle, on a cleared band
    name = _font("timesbd.ttf", int(s * 0.062))
    box = d.textbbox((0, 0), "TACTICAL SKED STRETCHER", font=name)
    half = (box[2] - box[0]) / 2 / s + 0.012
    d.rectangle([at(-half, -0.048), at(half, 0.030)], fill=0)
    _centred(d, at(0.0, -0.010), "TACTICAL SKED STRETCHER", name)
    small = _font("arialbd.ttf", int(s * 0.036))
    _centred(d, at(-0.190, -0.104), "PORTLAND", small)
    _centred(d, at(0.190, -0.104), "OREGON", small)
    _centred(d, at(-0.125, 0.150), "MADE", small)
    _centred(d, at(0.130, 0.150), "IN USA", small)
    # the maker's name in the cap: sheet colour on a dark six-sided field with a frame round it
    cap = [(-0.150, -0.335), (-0.092, -0.412), (0.092, -0.412), (0.150, -0.335), (0.092, -0.258), (-0.092, -0.258)]
    grown = [(x * 1.16, -0.335 + (y + 0.335) * 1.22) for x, y in cap]
    d.polygon([at(*p) for p in grown], fill=0)
    d.line([at(*p) for p in grown] + [at(*grown[0])], fill=255, width=max(2, int(s * 0.008)))
    d.polygon([at(*p) for p in cap], fill=255)
    _centred(d, at(0.0, -0.337), "SKEDCO", _font("impact.ttf", int(s * 0.080)), fill=0)
    return im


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
    # the bottom face is what is dragged over the ground: a couple of dozen hairlines along the sheet, no more
    hair = lines_mask(rng, shp, 26, (420, 0.5), lambda g: math.pi / 2 + g.normal(0, 0.10), box=(W // 2 + 40, 60, W - 40, H - 60))
    hair = blur(hair, 0.7)
    ink = np.zeros(shp, np.float32)
    stamp(ink, badge(), BADGE_AT, BADGE_WIDTH)
    stamp(ink, print_line(), LINE_AT, LINE_WIDTH)
    # (printed on a satin plastic: the ink is not quite solid, and a touch soft at its edges)
    ink = np.clip(blur(ink, 0.45) * (0.90 + 0.05 * rng.standard_normal(shp).astype(np.float32)), 0, 1)
    colour = np.broadcast_to(OLIVE.astype(np.float32), shp + (3,)).copy()
    colour += (np.array((122.0, 128.0, 98.0)) - colour) * (0.22 * hair)[..., None]
    colour += (INK - colour) * (0.92 * ink)[..., None]
    colour += rng.uniform(-1.2, 1.2, shp)[..., None]
    height = -0.30 * hair
    smdi = np.stack([np.full(shp, 255.0, np.float32), SPEC - 30 * hair - 40 * ink, GLOSS - 40 * hair - 60 * ink], -1)
    return {"co": np.clip(colour, 0, 255), "nohq": normal_map(height), "smdi": np.clip(smdi, 0, 255)}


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
