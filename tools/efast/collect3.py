"""EF3, after the hidden run: the RPT's EFT lines and the stills of one run folder to
  efast-dev/shots3/<name>.jpg   every still, 1920 wide; on the medic's-view stills the panel is drawn in
  efast-dev/shots3/sheet.jpg    contact sheet, at most 1920 px wide and under 2 MB
  efast-dev/results3.txt        the checks in plain words, steps that timed out or stopped, script errors, fps, fit ms

  python -B tools/collect3.py <run folder> [--out <folder>]

<run folder> is the folder run_ws.ps1 made: the RPT lies in it (*.rpt), the stills under Users/<profile>/Screenshots.
--out writes shots3/ and results3.txt into another folder (for trying this script on a made-up run).

Why the panel is drawn here: a still taken by script in the hidden run holds the 3D scene only, no dialog. The test
logs what the panel showed at each still (picture key, rectangle in px, the two lines, the controls' rectangles and
colors read back from the game), and this script draws that onto the still. Every such still is marked
"panel drawn in offline". A still or a log line that is missing is reported, never fatal.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
# generator draft 1 frames first (gen1/png, unpacked by tools/tiles_gen1.py), the old placeholders after
TILE_DIRS = [ROOT / "gen1" / "png", ROOT / "tools" / "out" / "img"]
TILES = TILE_DIRS[-1]
OUT_W = 1920
SHEET_MAX_BYTES = 2 * 1024 * 1024
MARK = "panel drawn in offline"

# the contact sheet: four medic's views, two other-player views, one after the exit. Each slot takes the first
# still of its list that the run made.
SHEET = [
    ("med", ["med_rib", "med_sub", "med_rel"]),
    ("med", ["med_ics", "med_ics_mode1", "med_rel"]),
    ("med", ["med_sternum", "med_sternum_rot", "med_rel"]),
    ("med", ["med_flank", "med_sub", "med_ics_mode1"]),
    ("other", ["other_feet_left", "no_scan_outside"]),
    ("other", ["other_head_right"]),
    ("exit", ["exit_own", "exit_outside"]),
]

# the dialog's colors as the dev config and fn_efastPanel set them (used when the run did not log a control)
COL_PANEL = (0.067, 0.071, 0.078, 0.92)
COL_HEADER = (0.094, 0.098, 0.110, 1.0)
COL_INK = (0.953, 0.945, 0.929, 1.0)
COL_SECOND = (0.796, 0.816, 0.855, 1.0)
COL_HINT = (0.067, 0.071, 0.078, 0.78)
HINT_TEXT = "Move mouse: probe   Wheel: rotate   Right mouse button or Esc: finish"

NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
SHOT_KEYS = ["key", "path", "rect", "l1", "l2", "th", "view", "pose", "gesture", "cam err", "kind", "saved", "note"]
SHOTX_KEYS = ["header", "hint", "picture rect px", "line 1 rect", "line 2 rect", "hand to its hold on the probe cm",
              "medic", "casualty", "view mode", "mouse mode", "cameraView", "scan on"]
CTL_KEYS = ["there", "shown", "rect px", "text", "background", "text color", "font px"]
ERR_WORDS = ("acme_efast", "ef3", "eft_", "acme_fnc_efast", "acme_scanchestultrasound", "acme_handheldultrasound")


def nums(text):
    return [float(x) for x in NUM.findall(text or "")]


def fields(parts, keys):
    """['key rib_norm_0', 'rect [1,2,3,4]', ...] -> {'key': 'rib_norm_0', ...}; the longest matching name wins."""
    out = {}
    order = sorted(keys, key=len, reverse=True)
    for part in parts:
        for k in order:
            if part == k or part.startswith(k + " "):
                out.setdefault(k, part[len(k):].strip())
                break
    return out


def rect4(text):
    n = nums(text)
    return n[:4] if len(n) >= 4 and n[2] > 0 and n[3] > 0 else None


def color4(text, default):
    n = nums(text)
    if len(n) >= 3 and all(0 <= c <= 1.0001 for c in n[:3]):
        return (n[0], n[1], n[2], n[3] if len(n) > 3 else 1.0)
    return default


_fonts = {}


def font(size, bold=False):
    size = max(8, int(round(size)))
    if (size, bold) not in _fonts:
        names = (["RobotoCondensed-Bold.ttf", "arialbd.ttf", "segoeuib.ttf"] if bold else []) + [
            "RobotoCondensed-Regular.ttf", "arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"]
        f = None
        for name in names:
            try:
                f = ImageFont.truetype(name, size)
                break
            except OSError:
                continue
        if f is None:
            try:
                f = ImageFont.load_default(size)
            except TypeError:
                f = ImageFont.load_default()
        _fonts[(size, bold)] = f
    return _fonts[(size, bold)]


def text_w(draw, text, f):
    try:
        return draw.textlength(text, font=f)
    except Exception:
        return len(text) * 7


def rgb(c):
    return tuple(int(round(max(0.0, min(1.0, v)) * 255)) for v in c[:3])


def fill(im, box, color):
    """A flat rectangle with the color's own alpha over the still."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(im.width, x1), min(im.height, y1)
    if x1 <= x0 or y1 <= y0:
        return
    a = max(0.0, min(1.0, color[3] if len(color) > 3 else 1.0))
    if a <= 0:
        return
    patch = Image.new("RGB", (x1 - x0, y1 - y0), rgb(color))
    if a < 0.999:
        patch = Image.blend(im.crop((x0, y0, x1, y1)), patch, a)
    im.paste(patch, (x0, y0))


def label(im, box, text, color, size, align="left", pad=6):
    """One line of text inside a box, clipped to it, centered in height."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    if not text or x1 - x0 < 4 or y1 - y0 < 4:
        return
    f = font(size)
    layer = im.crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))
    d = ImageDraw.Draw(layer)
    w = text_w(d, text, f)
    tx = pad if align == "left" else max(pad, (layer.width - w) / 2)
    try:
        bb = d.textbbox((0, 0), "Ag", font=f)
        ty = (layer.height - (bb[3] - bb[1])) / 2 - bb[1]
    except Exception:
        ty = max(0, (layer.height - size) / 2)
    d.text((tx, ty), text, font=f, fill=rgb(color))
    im.paste(layer, (max(0, x0), max(0, y0)))


# ---- the run ---------------------------------------------------------------------------------------------------
class Run:
    def __init__(self, folder):
        self.folder = folder
        self.rpt = None
        self.rpt_lines = []
        self.eft = []
        self.res = None
        self.shots = {}         # name -> fields of its shot| line
        self.shot_order = []
        self.shotx = {}
        self.ctl_at = {}        # still name -> {idc: fields} as logged before that still
        self.ctl_last = {}
        self.checks = []        # (group, item, result, detail)
        self.phases = []        # [name, state, detail]
        self.missing = []
        self.other = {}         # first word -> lines
        self.done = False
        self.notes = []
        self.read()

    def read(self):
        rpts = []
        try:
            rpts = sorted(self.folder.glob("*.rpt"), key=lambda p: p.stat().st_size)
            if not rpts:
                rpts = sorted(self.folder.rglob("*.rpt"), key=lambda p: p.stat().st_size)
        except OSError as e:
            self.notes.append("run folder could not be read: %s" % e)
        if not rpts:
            self.notes.append("no RPT (*.rpt) in %s" % self.folder)
            return
        self.rpt = rpts[-1]
        if len(rpts) > 1:
            self.notes.append("%d RPT files in the run folder, the largest is read: %s" % (len(rpts), self.rpt.name))
        try:
            self.rpt_lines = [ln.rstrip("\r") for ln in self.rpt.read_text(encoding="utf-8", errors="replace").split("\n")]
        except OSError as e:
            self.notes.append("RPT could not be read: %s" % e)
            return
        for ln in self.rpt_lines:
            m = re.search(r"EFT\| ?(.*)$", ln)
            if not m:
                continue
            body = m.group(1).rstrip().rstrip('"')
            self.eft.append(body)
            try:
                self.take(body)
            except Exception as e:          # one odd line must not cost the report
                self.notes.append("line not understood (%s): %s" % (e, body[:120]))

    def take(self, body):
        parts = body.split("|")
        head = parts[0].strip()
        if head == "DONE":
            self.done = True
        elif head == "shot" and len(parts) > 1:
            name = parts[1].strip()
            self.shots[name] = fields(parts[2:], SHOT_KEYS)
            if name not in self.shot_order:
                self.shot_order.append(name)
            self.ctl_at[name] = dict(self.ctl_last)
        elif head == "shotx" and len(parts) > 1:
            self.shotx[parts[1].strip()] = fields(parts[2:], SHOTX_KEYS)
        elif head == "ctl" and len(parts) > 2:
            n = nums(parts[1])
            if n:
                self.ctl_last[int(n[0])] = fields(parts[3:], CTL_KEYS)
        elif head == "check" and len(parts) >= 4:
            self.checks.append((parts[1].strip(), parts[2].strip(), parts[3].strip(), "|".join(parts[4:]).strip()))
        elif head == "phase" and len(parts) >= 3:
            name, what = parts[1].strip(), parts[2].strip()
            if what == "start":
                self.phases.append([name, "running", ""])
            else:
                state = "ended"
                if "ERROR" in what.upper():
                    state = "stopped on an error"
                elif "TIMED OUT" in what.upper():
                    state = "timed out"
                detail = "|".join(parts[2:]).strip()
                for ph in reversed(self.phases):
                    if ph[0] == name and ph[1] == "running":
                        ph[1], ph[2] = state, detail
                        break
                else:
                    self.phases.append([name, state, detail])
        elif head == "missing" and len(parts) > 1:
            self.missing.append("|".join(parts[1:]).strip())
        else:
            if head == "start" and len(parts) > 1 and parts[1].startswith("res ") and self.res is None:
                n = nums(parts[1])
                if len(n) >= 2 and n[0] > 0 and n[1] > 0:
                    self.res = (n[0], n[1])
            self.other.setdefault(head, []).append(body)

    def stills(self):
        found = {}
        try:
            base = self.folder / "Users"
            files = sorted(base.rglob("ef3_*.png")) if base.is_dir() else []
            if not files:
                files = sorted(self.folder.rglob("ef3_*.png"))
        except OSError:
            files = []
        for p in files:
            found.setdefault(p.stem[len("ef3_"):], p)
        return found

    def script_errors(self):
        """RPT script error blocks; [relevant blocks, number of the others, other lines that name the addon]."""
        blocks, cur = [], None
        for ln in self.rpt_lines:
            if "EFT|" in ln:
                cur = None
                continue
            body = re.sub(r"^\s*\d{1,2}:\d{2}:\d{2}(\.\d+)?\s?", "", ln)
            if "Error in expression" in body:
                cur = [body.strip()]
                blocks.append(cur)
            elif cur is not None and (body.lstrip().startswith(("Error ", "File ", "...")) or "Error position" in body):
                cur.append(body.strip())
                if body.lstrip().startswith("File "):
                    cur = None
            else:
                cur = None
        relevant, others = [], 0
        for b in blocks:
            low = " ".join(b).lower()
            if any(w in low for w in ERR_WORDS):
                relevant.append(b)
            else:
                others += 1
        named = {}
        for ln in self.rpt_lines:
            if "EFT|" in ln or "Error in expression" in ln:
                continue
            low = ln.lower()
            if any(w in low for w in ("acme_efast", "acme_scanchestultrasound", "acme_handheldultrasound")) and any(
                    w in low for w in ("error", "warning", "cannot", "not found", "no entry", "missing", "failed", "unable")):
                body = re.sub(r"^\s*\d{1,2}:\d{2}:\d{2}(\.\d+)?\s?", "", ln).strip()
                named[body] = named.get(body, 0) + 1
        return relevant, others, named


# ---- the panel on a medic's-view still -------------------------------------------------------------------------
def panel_layout(run, name):
    """Rectangles in the game's px: from the controls read back in the run, else worked out from the logged
    rectangle (a square one is the picture, a taller one the whole panel: header 3, picture 40, two lines of 3
    parts of 40 of its width). None when the run logged nothing to place it by."""
    shot = run.shots.get(name, {})
    sx = run.shotx.get(name, {})
    ctl = run.ctl_at.get(name) or run.ctl_last

    def crect(idc):
        c = ctl.get(idc, {})
        return rect4(c.get("rect px", "")) if c.get("there", "true") != "false" else None

    pic = rect4(sx.get("picture rect px", "")) or crect(86712)
    whole = crect(86710)
    logged = rect4(shot.get("rect", ""))
    if logged and not pic:
        if abs(logged[2] - logged[3]) <= 2:
            pic = logged
        elif not whole:
            whole = logged
    if not pic and whole:
        g = whole[2] / 40.0
        pic = [whole[0], whole[1] + 3 * g, whole[2], whole[2]]
    if not pic:
        return None
    g = pic[2] / 40.0
    head = crect(86711) or [pic[0], pic[1] - 3 * g, pic[2], 3 * g]
    l1 = rect4(sx.get("line 1 rect", "")) or crect(86713) or [pic[0], pic[1] + pic[3], pic[2], 3 * g]
    l2 = rect4(sx.get("line 2 rect", "")) or crect(86714) or [pic[0], l1[1] + l1[3], pic[2], 3 * g]
    if not whole:
        whole = [head[0], head[1], pic[2], (l2[1] + l2[3]) - head[1]]
    out = {"whole": whole, "head": head, "pic": pic, "l1": l1, "l2": l2, "hint": crect(86720), "g": g}
    out["colors"] = {
        "whole": color4(ctl.get(86710, {}).get("background", ""), COL_PANEL),
        "head": color4(ctl.get(86711, {}).get("background", ""), COL_HEADER),
        "head_text": color4(ctl.get(86711, {}).get("text color", ""), COL_INK),
        "l1_text": color4(ctl.get(86713, {}).get("text color", ""), COL_INK),
        "l2_text": color4(ctl.get(86714, {}).get("text color", ""), COL_SECOND),
        "hint": color4(ctl.get(86720, {}).get("background", ""), COL_HINT),
        "hint_text": color4(ctl.get(86720, {}).get("text color", ""), COL_SECOND),
    }
    fpx = nums(ctl.get(86713, {}).get("font px", ""))
    out["font"] = fpx[0] if fpx and 6 <= fpx[0] <= 80 else 2 * g
    out["hint_text"] = sx.get("hint", "") or ctl.get(86720, {}).get("text", "") or HINT_TEXT
    return out


def draw_panel(im, run, name, k):
    """Draws the panel as logged for this still. k = px of the output per px of the game. Gives a note for the
    report ("" when everything was there)."""
    shot = run.shots.get(name, {})
    sx = run.shotx.get(name, {})
    lay = panel_layout(run, name)
    if lay is None:
        return "panel not drawn: no rectangle logged for this still"

    def box(r):
        return [r[0] * k, r[1] * k, (r[0] + r[2]) * k, (r[1] + r[3]) * k]

    col = lay["colors"]
    notes = []
    fill(im, box(lay["whole"]), col["whole"])
    fill(im, box(lay["head"]), col["head"])
    label(im, box(lay["head"]), sx.get("header", "") or "ULTRASOUND", col["head_text"], lay["font"] * k, pad=6 * k)
    key = shot.get("key", "").strip()
    pb = [int(round(v)) for v in box(lay["pic"])]
    pw, ph = max(1, pb[2] - pb[0]), max(1, pb[3] - pb[1])
    tile = None
    if key:
        p = next((d / (key + "_co.png") for d in TILE_DIRS if (d / (key + "_co.png")).exists()), TILES / (key + "_co.png"))
        try:
            tile = Image.open(p).convert("RGB").resize((pw, ph), Image.LANCZOS)
        except Exception:
            notes.append("picture file missing for key '%s' (%s): gray placeholder drawn" % (key, p.name))
    else:
        notes.append("no picture key logged: gray placeholder drawn")
    if tile is None:
        tile = Image.new("RGB", (pw, ph), (58, 60, 64))
        d = ImageDraw.Draw(tile)
        d.text((8, 8), key or "no picture key", font=font(14 * k), fill=(200, 200, 200))
    im.paste(tile, (pb[0], pb[1]))
    label(im, box(lay["l1"]), shot.get("l1", ""), col["l1_text"], lay["font"] * k, pad=6 * k)
    label(im, box(lay["l2"]), shot.get("l2", ""), col["l2_text"], lay["font"] * k, pad=6 * k)
    if lay["hint"]:
        fill(im, box(lay["hint"]), col["hint"])
        label(im, box(lay["hint"]), lay["hint_text"], col["hint_text"], lay["font"] * k, align="center")
    # the mark, right above the panel (below it when the panel starts at the top of the screen)
    wb = box(lay["whole"])
    f = font(13 * k, bold=True)
    d = ImageDraw.Draw(im)
    tw = text_w(d, MARK, f) + 12
    th = int(18 * k)
    mx = max(0, min(im.width - tw, wb[2] - tw))
    my = wb[1] - th - 2 if wb[1] - th - 2 >= 0 else min(im.height - th, wb[3] + 2)
    fill(im, [mx, my, mx + tw, my + th], (0.75, 0.55, 0.10, 1.0))
    label(im, [mx, my, mx + tw, my + th], MARK, (0.05, 0.05, 0.05, 1.0), 13 * k, pad=6)
    return "; ".join(notes)


def load_still(path):
    im = Image.open(path).convert("RGB")
    native = im.width
    if im.width != OUT_W:
        im = im.resize((OUT_W, max(1, round(im.height * OUT_W / im.width))), Image.LANCZOS)
    return im, native


def is_med(run, name):
    kind = run.shots.get(name, {}).get("kind", "").strip()
    return kind == "med" if kind else name.startswith("med_")


# ---- the contact sheet ------------------------------------------------------------------------------------------
def wrap(draw, text, f, width, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(draw, t, f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and text_w(draw, lines[-1] + " ...", f) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] += " ..."
    return lines


def caption(run, kind, name, have):
    shot = run.shots.get(name, {})
    bits = [name]
    if not have:
        bits.append("STILL MISSING")
    note = shot.get("note", "").strip()
    if note:
        bits.append(note)
    place = shot.get("th", "").strip()
    if place and kind != "exit":
        bits.append("th " + place)
    if kind == "med":
        if shot.get("key"):
            bits.append("picture " + shot["key"])
        if shot.get("pose"):
            bits.append("reach pose " + shot["pose"])
        bits.append(MARK)
    return " | ".join(bits)


def make_sheet(run, made, out_dir, summary_lines):
    cols, tw = 2, OUT_W // 2
    th, cap_h = tw * 9 // 16, 46
    cells = []
    for kind, names in SHEET:
        pick = next((n for n in names if n in made), None)
        cells.append((kind, pick or names[0], pick is not None))
    rows = (len(cells) + 1 + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + cap_h)), (24, 25, 28))
    d = ImageDraw.Draw(sheet)
    fcap = font(15)
    for i, (kind, name, have) in enumerate(cells):
        x, y = (i % cols) * tw, (i // cols) * (th + cap_h)
        if have:
            try:
                im = Image.open(made[name]).convert("RGB")
                im = im.resize((tw, max(1, round(im.height * tw / im.width))), Image.LANCZOS).crop((0, 0, tw, th))
                sheet.paste(im, (x, y))
                if kind == "exit" and name != "exit_outside" and "exit_outside" in made:
                    ins = Image.open(made["exit_outside"]).convert("RGB")
                    iw = tw // 3
                    ins = ins.resize((iw, max(1, round(ins.height * iw / ins.width))), Image.LANCZOS)
                    ix, iy = x + tw - iw - 8, y + th - ins.height - 8
                    d.rectangle([ix - 2, iy - 2, ix + iw + 1, iy + ins.height + 1], fill=(240, 240, 235))
                    sheet.paste(ins, (ix, iy))
                    d.rectangle([ix, iy, ix + 172, iy + 20], fill=(24, 25, 28))
                    d.text((ix + 5, iy + 2), "exit_outside: from 3 m", font=font(13), fill=(235, 232, 225))
            except Exception as e:
                have = False
                run.notes.append("sheet: %s could not be placed (%s)" % (name, e))
        if not have:
            d.rectangle([x + 1, y + 1, x + tw - 2, y + th - 2], outline=(120, 60, 60), width=2)
            d.text((x + 24, y + th // 2 - 12), "still missing: " + name, font=font(22), fill=(220, 150, 150))
        for j, ln in enumerate(wrap(d, caption(run, kind, name, have), fcap, tw - 16, 2)):
            d.text((x + 8, y + th + 4 + j * 19), ln, font=fcap, fill=(235, 232, 225))
    # the last cell: the run in a few lines
    i = len(cells)
    x, y = (i % cols) * tw, (i // cols) * (th + cap_h)
    fs = font(18)
    yy = y + 20
    for ln in summary_lines:
        for part in wrap(d, ln, fs, tw - 48, 3):
            if yy > y + th + cap_h - 26:
                break
            color = (230, 140, 140) if ln.startswith("FAIL") else (235, 232, 225)
            d.text((x + 24, yy), part, font=fs, fill=color)
            yy += 24
        yy += 4
    out = out_dir / "sheet.jpg"
    q = 88
    while True:
        sheet.save(out, quality=q, optimize=True)
        if out.stat().st_size < SHEET_MAX_BYTES or q <= 30:
            break
        q -= 6
    while out.stat().st_size >= SHEET_MAX_BYTES and sheet.width > 640:      # only if quality 30 was not enough
        sheet = sheet.resize((sheet.width * 4 // 5, sheet.height * 4 // 5), Image.LANCZOS)
        sheet.save(out, quality=q, optimize=True)
    return out, q, sheet.size


# ---- the report ---------------------------------------------------------------------------------------------------
def report(run, found, made, shot_notes, sheet_info, out_file):
    passed = [c for c in run.checks if c[2] == "PASS"]
    failed = [c for c in run.checks if c[2] == "FAIL"]
    info = [c for c in run.checks if c[2] not in ("PASS", "FAIL")]
    bad_phases = [p for p in run.phases if p[1] != "ended"]
    relevant, others, named = run.script_errors()
    L = []
    add = L.append
    add("eFAST dev addon, test run 3 (EF3)")
    add("run folder: %s" % run.folder)
    add("RPT: %s (%d lines, %d lines of the test)" % (run.rpt if run.rpt else "none found", len(run.rpt_lines), len(run.eft)))
    add("the test reached its end line (EFT| DONE): %s" % ("yes" if run.done else "NO"))
    for ln in run.other.get("end", []) + run.other.get("ABORT", []) + run.other.get("TIMEOUT", []):
        add("  " + ln)
    add("checks: %d PASS, %d FAIL, %d for information" % (len(passed), len(failed), len(info)))
    add("steps: %d, of them not ended normally: %d" % (len(run.phases), len(bad_phases)))
    add("script errors in the RPT that mention acme_efast or EF3: %d (other script errors in the RPT: %d)" % (len(relevant), others))
    add("stills: %d found, %d logged by the test" % (len(found), len(run.shot_order)))
    n_warn = sum(1 for ln in run.rpt_lines if "Warning Message:" in ln and "EFT|" not in ln)
    if n_warn:
        add("WARNING MESSAGE BOXES in the RPT: %d (a box stalls a hidden run; listed below)" % n_warn)
    for n in run.notes:
        add("note: " + n)

    add("")
    add("== FAILED CHECKS (%d)" % len(failed))
    for g, item, _, detail in failed:
        add("FAIL  [%s] %s" % (g, item))
        if detail:
            add("        " + detail)
    if not failed:
        add("none" if run.checks else "no check lines in the RPT")

    add("")
    add("== STEPS THAT TIMED OUT, STOPPED ON AN ERROR OR NEVER ENDED (%d)" % len(bad_phases))
    for name, state, detail in bad_phases:
        add("%-22s %s%s" % (name, "started, no end line (the run was cut or the game stopped)" if state == "running" else state,
                            ("  (" + detail + ")") if detail else ""))
    if not bad_phases:
        add("none" if run.phases else "no step lines in the RPT")

    add("")
    add("== CONTRACT NAMES THE TEST FOUND MISSING (%d)" % len(run.missing))
    for m in run.missing:
        add(m)
    if not run.missing:
        add("none")

    add("")
    add("== SCRIPT ERRORS IN THE RPT THAT MENTION acme_efast OR EF3 (%d)" % len(relevant))
    seen = {}
    for b in relevant:
        seen.setdefault("\n".join(b), [0])[0] += 1
    for text, cnt in seen.items():
        add("--- %d time%s" % (cnt[0], "" if cnt[0] == 1 else "s"))
        for ln in text.split("\n"):
            add("  " + ln[:400])
    if not relevant:
        add("none")
    if named:
        add("-- other RPT lines that name the addon with an error or warning word")
        for text, cnt in named.items():
            add("  %dx %s" % (cnt, text[:300]))

    # a "Warning Message:" line is a message box on the screen. In a hidden run nobody clicks it away, so the test
    # lines simply stop: every box is listed, whether it names the addon or not.
    warn = [re.sub(r"^\s*\d{1,2}:\d{2}:\d{2}(\.\d+)?\s?", "", ln).strip() for ln in run.rpt_lines
            if "Warning Message:" in ln and "EFT|" not in ln]
    add("")
    add("== WARNING MESSAGE BOXES IN THE RPT (%d)" % len(warn))
    for w in dict.fromkeys(warn):
        add("  %dx %s" % (warn.count(w), w[:300]))
    if not warn:
        add("none")

    add("")
    add("== FRAME RATE AND FIT TIME")
    fits = []
    for body in run.eft:
        for m in re.finditer(r"fit ms (-?\d+(?:\.\d+)?)", body):
            if m.group(1) not in fits:
                fits.append(m.group(1))
    for ln in run.other.get("fps", []):
        add(ln)
    if not run.other.get("fps"):
        add("no fps line in the RPT")
    add("fit ms (chest surface fit at a start): %s" % (", ".join(fits) if fits else "not logged"))

    add("")
    add("== WAYS OUT OF THE SCAN (stop reasons)")
    for ln in run.other.get("exit", []):
        add(ln)
    if not run.other.get("exit"):
        add("no exit line in the RPT")

    add("")
    add("== STILLS")
    names = list(run.shot_order) + [n for n in sorted(found) if n not in run.shot_order]
    for n in names:
        s = run.shots.get(n, {})
        state = "saved as shots3/%s.jpg" % n if n in made else ("FILE MISSING (logged by the test, no ef3_%s.png in the run folder)" % n)
        if n not in run.shots:
            state += "; no shot line in the RPT"
        add("%-18s %s" % (n, state))
        if s:
            add("    %s | picture %s | rect %s | line 1 '%s' | line 2 '%s'" % (s.get("note", ""), s.get("key", "") or "-", s.get("rect", "") or "-", s.get("l1", ""), s.get("l2", "")))
            add("    th %s | view %s | reach pose %s | gesture %s | camera error %s" % (s.get("th", "") or "-", s.get("view", "") or "-", s.get("pose", "") or "-", s.get("gesture", "") or "-", s.get("cam err", "") or "-"))
        if shot_notes.get(n):
            add("    " + shot_notes[n])
    if not names:
        add("none")
    if sheet_info:
        add("contact sheet: %s, %d x %d px, %d kB, JPEG quality %d" % sheet_info)

    add("")
    add("== ALL CHECKS (%d)" % len(run.checks))
    group = None
    for g, item, res, detail in run.checks:
        if g != group:
            add("-- " + g)
            group = g
        add("%-5s %s" % (res if res in ("PASS", "FAIL") else "info", item))
        if detail:
            add("        " + detail)
    if not run.checks:
        add("no check lines in the RPT")

    add("")
    add("== STEPS")
    for name, state, detail in run.phases:
        add("%-22s %-20s %s" % (name, state, detail))

    for title, heads in (("DRIVING THE PROBE", ["drive"]), ("PLACES ON THE CHEST", ["targets", "target"]),
                         ("STATE AND PICTURE (patient variables -> state -> picture key)", ["states", "state"])):
        add("")
        add("== " + title)
        rows = [b for b in run.eft if b.split("|")[0].strip() in heads]
        for b in rows:
            add(b)
        if not rows:
            add("no lines in the RPT")

    add("")
    add("== EVERY LINE OF THE TEST, IN ORDER (%d)" % len(run.eft))
    L.extend(run.eft)
    out_file.write_text("\n".join(L) + "\n", encoding="utf-8")
    return len(passed), len(failed), len(info), len(bad_phases), len(relevant)


def main(argv):
    args = [a for a in argv[1:]]
    out_root = ROOT
    if "--out" in args:
        i = args.index("--out")
        if i + 1 >= len(args):
            print("--out needs a folder")
            return 2
        out_root = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 1:
        print(__doc__)
        return 2
    run = Run(Path(args[0]))
    shots_dir = out_root / "shots3"
    shots_dir.mkdir(parents=True, exist_ok=True)

    found = run.stills()
    made, shot_notes = {}, {}
    for name, path in found.items():
        try:
            im, native = load_still(path)
            res_w = run.res[0] if run.res else native
            if is_med(run, name):
                sx = run.shotx.get(name, {})
                if name not in run.shots:
                    shot_notes[name] = "panel not drawn: no shot line for this still in the RPT"
                elif sx.get("scan on", "true").strip() == "false":
                    shot_notes[name] = "panel not drawn: the scan was not running at this still"
                else:
                    note = draw_panel(im, run, name, OUT_W / float(res_w))
                    shot_notes[name] = (MARK + ("; " + note if note else "")) if not note.startswith("panel not drawn") else note
            dst = shots_dir / (name + ".jpg")
            im.save(dst, quality=90)
            made[name] = dst
        except Exception as e:
            shot_notes[name] = "could not be read or written: %s" % e
    for name in run.shot_order:
        if name not in found:
            shot_notes.setdefault(name, "")

    n_pass = sum(1 for c in run.checks if c[2] == "PASS")
    fails = [c for c in run.checks if c[2] == "FAIL"]
    bad = [p for p in run.phases if p[1] != "ended"]
    summary = ["EF3: eFAST dev addon, hidden test run",
               "reached EFT| DONE: %s" % ("yes" if run.done else "NO"),
               "checks: %d PASS, %d FAIL" % (n_pass, len(fails)),
               "steps not ended normally: %d of %d" % (len(bad), len(run.phases)),
               "stills: %d of %d logged" % (len(made), len(run.shot_order))]
    summary += ["frame rate: " + ln.split("|", 1)[-1].replace("|", ", ") for ln in run.other.get("fps", [])[-1:]]
    # the cell is small and a check's name wraps to two lines: the note first, then the first FAIL lines and how
    # many more there are (results3.txt lists them all)
    summary.append("The four medic's views: " + MARK + " (a scripted still of the hidden run holds no dialog).")
    shown = fails[:5]
    summary += ["FAIL [%s] %s" % (g, item) for g, item, _, _ in shown]
    if len(fails) > len(shown):
        summary.append("FAIL ... %d more in results3.txt" % (len(fails) - len(shown)))

    sheet_info = None
    try:
        out, q, size = make_sheet(run, made, shots_dir, summary)
        sheet_info = (out, size[0], size[1], round(out.stat().st_size / 1024), q)
    except Exception as e:
        run.notes.append("contact sheet not written: %s" % e)

    res_file = out_root / "results3.txt"
    p, f, i, b, e = report(run, found, made, shot_notes, sheet_info, res_file)
    print("RPT: %s, %d test lines, DONE %s" % (run.rpt.name if run.rpt else "none", len(run.eft), "yes" if run.done else "NO"))
    print("checks: %d PASS, %d FAIL, %d info; steps not ended normally: %d; script errors naming the addon or EF3: %d" % (p, f, i, b, e))
    print("stills: %d -> %s" % (len(made), shots_dir))
    if sheet_info:
        print("sheet: %s, %d x %d, %d kB, quality %d" % sheet_info)
    print("report: %s" % res_file)
    for n in run.notes:
        print("note:", n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
