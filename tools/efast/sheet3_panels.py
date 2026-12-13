"""Pass 3 fallback contact sheet: the panel as the run logged it, without the 3D scene.

  python -B tools/sheet3_panels.py <run folder>

Every in-game screenshot of pass 3's final run failed to save ("DX11 error : Saving of screenshot to file failed:
E_FAIL", 24 times), so collect3.py had no stills to draw the panel onto. This sheet draws, for each still the test
logged, the panel exactly as logged (picture key -> gen1/png/<key>_co.png, line 1, line 2) at the game's pixel size,
and a strip of the picture keys read during the loop test. Written to shots3/sheet.jpg (collect3's empty sheet is
kept as shots3/sheet_collect3.jpg).
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
PNG = ROOT / "gen1" / "png"
OUT = ROOT / "shots3"
PANEL = (17, 18, 20)
HEAD = (24, 25, 28)
INK = (243, 241, 237)
SECOND = (203, 208, 218)
BG = (40, 42, 46)


def font(sz, bold=False):
    for n in (["arialbd.ttf"] if bold else []) + ["arial.ttf", "segoeui.ttf"]:
        try:
            return ImageFont.truetype(n, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def panel(key, l1, l2):
    """320 x 392, as fn_efastPanel lays it out at 1080p: header 24, picture 320, two lines of 24."""
    im = Image.new("RGB", (320, 392), PANEL)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 319, 23], fill=HEAD)
    d.text((6, 4), "ULTRASOUND", font=font(15), fill=INK)
    p = PNG / (key + "_co.png")
    if key and p.exists():
        im.paste(Image.open(p).convert("RGB").resize((320, 320), Image.LANCZOS), (0, 24))
    else:
        d.rectangle([0, 24, 319, 343], fill=(0, 0, 0))
        d.text((8, 30), "no picture (scan not running)" if not key else "missing " + key, font=font(14), fill=SECOND)
    d.text((6, 348), l1, font=font(15), fill=INK)
    d.text((6, 372), l2, font=font(15), fill=SECOND)
    return im


def main(run):
    rpt = next(Path(run).glob("*.rpt"))
    shots, loop_rows, loop_pair = {}, [], ""
    for ln in rpt.read_text(encoding="utf-8", errors="replace").splitlines():
        if "EFT| shot|" in ln:
            parts = ln.split("EFT| shot|", 1)[1].split("|")
            f = {"name": parts[0]}
            for p in parts[1:]:
                k, _, v = p.partition(" ")
                f.setdefault(k, v)
            shots[parts[0]] = f
        elif "EFT| loop|six reads" in ln:
            loop_rows = re.findall(r'\[([\d.]+),"([a-z_0-9]+)",([\d.]+)', ln)
        elif "EFT| loop|key at t" in ln:
            loop_pair = ln.split("EFT| loop|", 1)[1]
    cells = [
        ("med_rib", "Rib 2, right (rib, breath loop)"),
        ("med_ics", "Intercostal space 2, right (sliding loop)"),
        ("med_sternum", "Sternum (bone, grain flicker)"),
        ("med_sub", "Below the costal margin, right (liver)"),
        ("med_flank", "Near flank, space 5, right (sliding loop)"),
        ("med_ics_mode1", "Space 2, view mode 1"),
        ("med_rel", "Rib 3, left, relative mouse mode"),
    ]
    W, CW, CH = 1920, 336, 450
    rows = 2
    strip_h = 260
    head_h = 96
    sheet = Image.new("RGB", (W, head_h + rows * CH + strip_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((16, 10), "eFAST pass 3, final hidden run: the panel as logged at each still (no 3D scene)", font=font(24, True), fill=INK)
    d.text((16, 44), "Every in-game screenshot failed to save in this run (DX11 E_FAIL, 24 of 24), so the medic's-view, "
                     "other-player and after-exit stills do not exist. Drawn offline from gen1/png for the key the run logged.",
           font=font(15), fill=SECOND)
    d.text((16, 66), "Line 2 shows the key only because the test runs with the debug setting on; in normal play it is empty.",
           font=font(15), fill=SECOND)
    for i, (name, cap) in enumerate(cells):
        s = shots.get(name)
        x = 16 + (i % 5) * (CW + 40)
        y = head_h + (i // 5) * CH
        if s:
            sheet.paste(panel(s.get("key", ""), s.get("l1", ""), s.get("l2", "")), (x, y))
            d.text((x, y + 398), cap, font=font(14, True), fill=INK)
            d.text((x, y + 418), "key %s, probe th %s" % (s.get("key", "") or "-", s.get("th", "")), font=font(13), fill=SECOND)
        else:
            d.text((x, y + 20), "%s: not logged" % name, font=font(14), fill=SECOND)
    # the two remaining cells of row 2: the live pneumothorax picture, and the other-player / exit notes
    x = 16 + 2 * (CW + 40)
    y = head_h + CH
    sheet.paste(panel("ics_ptx_0", "Intercostal space 2, right side", "ics_ptx_0"), (x, y))
    d.text((x, y + 398), "Same place, full right pneumothorax set", font=font(14, True), fill=INK)
    d.text((x, y + 418), "live picture check: ics_norm -> ics_ptx -> ics_norm, PASS", font=font(13), fill=SECOND)
    x = 16 + 3 * (CW + 40)
    notes = ["Other-player views (2) and after-exit views (2):",
             "no stills (same screenshot failure).",
             "Restore after Esc, right button, casualty moved,",
             "medic unconscious: all checks PASS except one",
             "(medic kept the kneel while knocked out).",
             "",
             "150 checks PASS, 2 FAIL (results3.txt)."]
    for k, t in enumerate(notes):
        d.text((x, y + 20 + 22 * k), t, font=font(15), fill=INK if k in (0, 6) else SECOND)
    # the loop strip
    y = head_h + rows * CH
    d.text((16, y + 4), "Picture loop on the breathing casualty (rr 21): keys read 0.2 s apart, then two reads 1 s apart: " + loop_pair.split("|rr")[0].replace("|", "  "),
           font=font(15, True), fill=INK)
    keys = [k for _, k, _ in loop_rows]
    pm = re.findall(r"key at t [\d.]+: ([a-z_0-9]+)", loop_pair)
    keys += pm
    for i, k in enumerate(keys[:9]):
        p = PNG / (k + "_co.png")
        if p.exists():
            sheet.paste(Image.open(p).convert("RGB").resize((180, 180), Image.LANCZOS), (16 + i * 208, y + 32))
        lab = k + ("  (1 s apart)" if i >= len(loop_rows) else "  t %s s" % loop_rows[i][0])
        d.text((16 + i * 208, y + 218), lab, font=font(13), fill=SECOND)
    OUT.mkdir(exist_ok=True)
    old = OUT / "sheet.jpg"
    if old.exists() and not (OUT / "sheet_collect3.jpg").exists():
        old.rename(OUT / "sheet_collect3.jpg")
    q = 90
    while True:
        sheet.save(old, quality=q)
        if old.stat().st_size < 2 * 1024 * 1024 or q <= 50:
            break
        q -= 8
    print("wrote", old, sheet.size, old.stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main(sys.argv[1])
