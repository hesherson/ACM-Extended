"""UV artwork for the moulded and printed faces of the Quantum warmer.

Shapes, proportions and wording follow NAR's own view-only model of the system.
Every mark here is drawn by this script; nothing is taken from that model.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Battery case from NAR's catalogue: H 4.5 x W 3.25 x D 1.25 inches.
CASE_W, CASE_H, CASE_D = 82.55, 114.30, 31.75
# Half outline in mm, from the middle of the hook end round the label's right
# side to the middle of the socket end: cut corners, narrower upper third,
# shallow recess for the socket.
CASE_SIDE = [(0, -CASE_H/2), (27.4, -CASE_H/2), (38.8, -39.5), (38.8, -15.5),
             (CASE_W/2, -12.5), (CASE_W/2, 45.0), (35.0, CASE_H/2),
             (12.0, CASE_H/2), (9.5, 54.15), (0, 54.15)]
TOP_INSET, UNDER_INSET = 2.6, 3.0          # bevels round the two printed faces
PANEL_W, PANEL_H, PANEL_Y = 48.9, 27.6, -18.35   # membrane label on the top face

# Controller: the printed strip wraps from the underside round the cable end
# and down the top face. STRIP_FOLD mm of it lie under the body.
CTL_T = 10.1
STRIP_W, STRIP_L, STRIP_FOLD = 32.0, 64.0, 13.0

SAND = (122, 106, 80)
INK = (52, 47, 40)
RED = (172, 58, 50)
MAROON = (122, 44, 70)
CREAM = (238, 233, 220)
RUBBER = (30, 30, 28)

FONTS = {"bold": ("segoeuib.ttf", "arialbd.ttf"), "semi": ("seguisb.ttf", "arialbd.ttf"),
         "regular": ("segoeui.ttf", "arial.ttf"), "light": ("segoeuil.ttf", "arial.ttf")}


def case_outline():
    return CASE_SIDE + [(-u, v) for u, v in reversed(CASE_SIDE[1:-1])]


def scaled(inset):
    """The outline as the case rings shrink it toward a bevelled face."""
    return [(u*(1-2*inset/CASE_W), v*(1-2*inset/CASE_H)) for u, v in case_outline()]


def font(size, weight):
    for name in FONTS[weight]:
        try:
            return ImageFont.truetype(name, max(4, int(round(size))))
        except OSError:
            continue
    return ImageFont.load_default()


def write(pen, xy, text, fill, cap=None, width=None, weight="bold", anchor="mm"):
    """Text by capital height or by line width, both in pixels."""
    size = cap/.70 if cap else 40
    face = font(size, weight)
    if width:
        face = font(size*width/pen.textlength(text, font=face), weight)
    pen.text(xy, text, fill=fill, font=face, anchor=anchor)


def emblem(draw, x, y, width, height, fill):
    # The three sloped moulded facets share the same baseline.
    for i, bottom in enumerate((.55, .35, .18)):
        left = .245 * i
        points = [(left, 0), (left+.225, 0), (left+.50, .78),
                  (left+.50-bottom*.36, 1), (left+.33, 1)]
        draw.polygon([(x+a*width, y+b*height) for a, b in points], fill=fill)


def grained(base, signal, grain, seed):
    rng = np.random.default_rng(seed)
    variation = signal + rng.normal(0, grain, signal.shape)
    return Image.fromarray(np.uint8(np.clip(np.asarray(base)+variation[:, :, None], 0, 255)))


class Plate:
    """A drawing sheet measured in millimetres."""

    def __init__(self, width, height, scale, origin=(0, 0)):
        self.scale, self.origin = scale, origin
        self.size = (int(round(width*scale)), int(round(height*scale)))

    def px(self, x, y):
        return ((x-self.origin[0])*self.scale, (y-self.origin[1])*self.scale)

    def box(self, x0, y0, x1, y1):
        return self.px(x0, y0) + self.px(x1, y1)

    def mask(self, points=None, box=None, radius=0, blur=0):
        image = Image.new("L", self.size, 0)
        pen = ImageDraw.Draw(image)
        if points is not None:
            pen.polygon([self.px(*p) for p in points], fill=255)
        else:
            pen.rounded_rectangle(self.box(*box), radius*self.scale, fill=255)
        if blur:
            image = image.filter(ImageFilter.GaussianBlur(blur*self.scale))
        return np.asarray(image, float)/255

    def grid(self):
        yy, xx = np.mgrid[:self.size[1], :self.size[0]]
        return (xx+.5)/self.scale+self.origin[0], (yy+.5)/self.scale+self.origin[1]


def quilt(x, y):
    """Raised diamonds, each cut by a fine square grid, between smooth channels."""
    first = np.abs((.65*x+y+4.1) % 8.2-4.1)/1.193
    second = np.abs((.65*x-y+4.1) % 8.2-4.1)/1.193
    raised = np.clip((np.minimum(first, second)-.6)/.4, 0, 1)
    fine = np.minimum(np.abs((x+.6) % 1.2-.6), np.abs((y+.6) % 1.2-.6))
    return raised*(.42-.10*np.clip((.22-fine)/.12, 0, 1))


def moulded(sheet, height, seed):
    """Albedo and normal map of a tan moulding from its relief in mm."""
    step = 1/sheet.scale
    gy, gx = np.gradient(height, step, step)
    normal = np.dstack((-gx, gy, np.ones_like(gx)))
    normal /= np.linalg.norm(normal, axis=2)[:, :, None]
    nohq = Image.fromarray(np.uint8(np.clip(127.5*(1+normal), 0, 255)))
    tone = 13*(height-.3)+np.clip(-8*gx-7*gy, -14, 14)
    return grained(SAND, tone, 1.8, seed), nohq


def battery_surface():
    # Physical coordinates avoid stretching the diamonds on the tall face.
    sheet = Plate(CASE_W, CASE_H, 1024/CASE_W, (-CASE_W/2, -CASE_H/2))
    x, y = sheet.grid()
    inner = sheet.mask(scaled(TOP_INSET+3.3), blur=.25)
    field = sheet.mask(scaled(TOP_INSET+4.3), blur=.3)
    seat = sheet.mask(box=(-PANEL_W/2-1.6, PANEL_Y-PANEL_H/2-1.6, PANEL_W/2+1.6, PANEL_Y+PANEL_H/2+1.6),
                      radius=2.6, blur=.3)
    # The emblem stands on a smooth pad between the label and the hook end.
    pad = sheet.mask(box=(-12.6, -CASE_H/2+8.4, 12.6, -CASE_H/2+23.6), radius=2.6, blur=.3)
    mark = Image.new("L", sheet.size, 0)
    left, top = sheet.px(-9.2, -CASE_H/2+10.2)
    emblem(ImageDraw.Draw(mark), left, top, 18.4*sheet.scale, 11.6*sheet.scale, 255)
    mark = np.asarray(mark.filter(ImageFilter.GaussianBlur(.18*sheet.scale)), float)/255
    height = .5*(1-inner)+field*(1-seat)*(1-pad)*quilt(x, y)+.45*mark-.15*seat*inner
    albedo, nohq = moulded(sheet, height, 278)
    return albedo.resize((1024, 1024), Image.LANCZOS), nohq.resize((1024, 1024), Image.BILINEAR)


def prohibited(pen, sheet, x, y, r, line, glyph):
    pen.ellipse(sheet.box(x-r, y-r, x+r, y+r), outline=INK, width=line)
    glyph()
    pen.line(sheet.px(x-.7*r, y-.7*r)+sheet.px(x+.7*r, y+.7*r), fill=INK, width=line)


def bulb(pen, sheet, x, y, colour, filled):
    pen.ellipse(sheet.box(x-.85, y-1.1, x+.85, y+.6), fill=colour if filled else None,
                outline=colour, width=max(2, int(.16*sheet.scale)))
    pen.rectangle(sheet.box(x-.4, y+.6, x+.4, y+1.15), fill=colour)


def battery_underside():
    # Drawn as it is read from below with the hook end up; the mesh mirrors U.
    sheet = Plate(CASE_W, CASE_H, 1024/CASE_W)
    x, y = sheet.grid()
    rim = lambda inset: [(u+CASE_W/2, v+CASE_H/2) for u, v in scaled(inset)]
    inner = sheet.mask(rim(UNDER_INSET+2.2), blur=.25)
    field = sheet.mask(rim(UNDER_INSET+3.0), blur=.3)
    first = [(10, 12.3), (72.5, 12.3), (72.5, 40.6), (33, 40.6), (10, 30.1)]
    second = (11.6, 50.4, 74.8, 101.5)
    plates = np.maximum(sheet.mask(first, blur=.2), sheet.mask(box=second, radius=1.2, blur=.2))
    margin = np.clip(3*np.asarray(Image.fromarray(np.uint8(plates*255)).filter(
        ImageFilter.GaussianBlur(1.3*sheet.scale)), float)/255, 0, 1)
    height = .5*(1-inner)+field*(1-margin)*quilt(x-CASE_W/2, y-CASE_H/2)
    albedo, nohq = moulded(sheet, height, 311)

    # Printing at twice the sheet so the small type keeps its edges.
    fine = Plate(CASE_W, CASE_H, 2*sheet.scale)
    s = fine.scale
    ink = Image.new("RGBA", fine.size, (0, 0, 0, 0))
    pen = ImageDraw.Draw(ink)
    line = max(2, int(.26*s))
    pen.polygon([fine.px(*p) for p in first], fill=(108, 92, 66, 255))
    pen.rounded_rectangle(fine.box(*second), 1.2*s, fill=(156, 137, 104, 255))

    write(pen, fine.px(13.4, 18.4), "QUANTUM BATTERY", CREAM, width=49.5*s, anchor="ls")
    write(pen, fine.px(62.9, 21.6), "from Life Warmer", CREAM, cap=1.75*s, weight="light", anchor="rs")
    # A plain cross and a bird in flight stand where the maker's badge is.
    for a, b in (((16.6, 22.6), (22.2, 35.4)), ((13.0, 26.2), (25.8, 31.8))):
        pen.rectangle(fine.box(*a, *b), outline=CREAM, width=line)
    pen.rectangle(fine.box(16.9, 26.5, 21.9, 31.5), fill=(108, 92, 66, 255))
    pen.polygon([fine.px(*p) for p in ((14.0, 24.4), (18.6, 26.6), (21.4, 24.6), (20.4, 28.0), (24.8, 29.0),
                                       (20.2, 30.2), (18.8, 33.6), (17.4, 30.0), (13.8, 29.6), (17.0, 28.2))],
                fill=CREAM)
    write(pen, fine.px(27.6, 26.5), "NORTH AMERICAN RESCUE", CREAM, width=41.6*s, anchor="ls")
    pen.rectangle(fine.box(27.6, 27.5, 69.4, 28.3), fill=CREAM)
    write(pen, fine.px(27.6, 31.1), "www.NARescue.com  \u2022  888.689.6277", CREAM, width=41.6*s,
          weight="regular", anchor="ls")
    pen.rectangle(fine.box(40.4, 32.7, 47.4, 36.3), outline=CREAM, width=line)
    write(pen, fine.px(43.9, 34.5), "REF", CREAM, cap=2.0*s, weight="regular")
    write(pen, fine.px(49.4, 35.7), "35-0001", CREAM, cap=2.4*s, weight="regular", anchor="ls")
    write(pen, fine.px(69.4, 39.5), "NSN: PENDING", CREAM, cap=2.2*s, weight="regular", anchor="rs")

    write(pen, fine.px(36.5, 53.3), "Rechargeable Li-Po", INK, cap=1.45*s, weight="semi")
    write(pen, fine.px(39.6, 55.8), "Battery 44.4V", INK, cap=1.45*s, weight="semi", anchor="rm")
    pen.line(fine.px(40.5, 55.5)+fine.px(43.3, 55.5), fill=INK, width=line)
    for dash in (40.5, 41.6, 42.7):
        pen.line(fine.px(dash, 56.2)+fine.px(dash+.6, 56.2), fill=INK, width=line)
    write(pen, fine.px(44.2, 55.8), "910mAh", INK, cap=1.45*s, weight="semi", anchor="lm")
    write(pen, fine.px(36.5, 58.3), "40.4Wh   12ICP6/34/58", INK, cap=1.45*s, weight="semi")
    # A square code of this script's own making: it reads as nothing.
    pen.rounded_rectangle(fine.box(58.0, 52.2, 70.4, 64.6), 1.3*s, fill=(232, 230, 222, 255))
    cells = np.random.default_rng(423).random((14, 14)) < .5
    cells[:, 0] = cells[13, :] = True
    cells[0, :] = np.arange(14) % 2 == 0
    cells[:, 13] = np.arange(14) % 2 == 1
    for row, col in zip(*np.nonzero(cells)):
        pen.rectangle(fine.box(59.3+col*.7, 53.5+row*.7, 60.0+col*.7, 54.2+row*.7), fill=(30, 28, 26, 255))
    write(pen, fine.px(64.2, 66.3), "(01)00868058000423", INK, width=12.6*s, weight="regular")

    # Read the instructions.
    pen.polygon([fine.px(*p) for p in ((15.4, 61.2), (18.6, 62.0), (21.8, 61.2), (21.8, 66.0),
                                       (18.6, 66.8), (15.4, 66.0))], outline=INK, width=line)
    pen.line(fine.px(18.6, 62.0)+fine.px(18.6, 66.8), fill=INK, width=line)
    write(pen, fine.px(20.2, 64.0), "i", INK, cap=2.0*s, weight="bold")
    # Recycle: lithium cell.
    corners = [(27.5, 61.0), (30.6, 66.2), (24.4, 66.2)]
    pen.polygon([fine.px(*p) for p in corners], outline=INK, width=line)
    for (ax, ay), (bx, by) in zip(corners, corners[1:]+corners[:1]):
        mx, my, dx, dy = (ax+bx)/2, (ay+by)/2, bx-ax, by-ay
        size = math.hypot(dx, dy)
        dx, dy = dx/size, dy/size
        pen.polygon([fine.px(mx+.8*dx, my+.8*dy), fine.px(mx-.5*dx-.6*dy, my-.5*dy+.6*dx),
                     fine.px(mx-.5*dx+.6*dy, my-.5*dy-.6*dx)], fill=INK)
    write(pen, fine.px(27.5, 68.0), "Li-ion", INK, cap=1.0*s, weight="semi")
    # Not for household waste.
    pen.polygon([fine.px(*p) for p in ((33.6, 62.2), (39.2, 62.2), (38.4, 66.4), (34.4, 66.4))],
                outline=INK, width=line)
    pen.line(fine.px(33.0, 61.5)+fine.px(39.8, 61.5), fill=INK, width=line)
    pen.ellipse(fine.box(37.6, 66.3, 38.6, 67.3), fill=INK)
    pen.line(fine.px(33.0, 60.6)+fine.px(39.8, 67.4), fill=INK, width=line)
    pen.line(fine.px(39.8, 60.6)+fine.px(33.0, 67.4), fill=INK, width=line)
    # Storage temperature.
    pen.line(fine.px(47.4, 61.0)+fine.px(47.4, 65.6), fill=INK, width=2*line)
    pen.ellipse(fine.box(46.5, 65.2, 48.3, 67.0), fill=INK)
    pen.line(fine.px(44.0, 66.2)+fine.px(46.4, 66.2)+fine.px(47.2, 64.6), fill=INK, width=line)
    pen.line(fine.px(50.8, 61.6)+fine.px(48.4, 61.6)+fine.px(47.6, 63.0), fill=INK, width=line)
    write(pen, fine.px(44.8, 65.2), "-20\u00b0C", INK, cap=.95*s, weight="semi")
    write(pen, fine.px(50.4, 60.6), "60\u00b0C", INK, cap=.95*s, weight="semi")

    def crushed():
        pen.rectangle(fine.box(17.2, 72.0, 19.8, 74.4), fill=INK)
        pen.polygon([fine.px(*p) for p in ((16.4, 71.6), (20.6, 70.2), (20.9, 71.0), (16.7, 72.4))], fill=INK)

    def flame():
        pen.polygon([fine.px(*p) for p in ((27.5, 70.2), (29.2, 73.0), (28.6, 74.8), (26.4, 74.8),
                                           (25.8, 73.0), (27.0, 72.4))], fill=INK)

    def opened():
        pen.rectangle(fine.box(34.6, 72.2, 38.4, 74.6), outline=INK, width=line)
        pen.line(fine.px(35.4, 70.4)+fine.px(36.5, 72.2)+fine.px(37.6, 70.4), fill=INK, width=line)

    for cx, glyph in ((18.5, crushed), (27.5, flame), (36.5, opened),
                      (45.5, lambda: write(pen, fine.px(45.5, 72.6), "Pb", INK, cap=1.8*s))):
        prohibited(pen, fine, cx, 72.6, 3.2, line, glyph)
    # Maker.
    pen.polygon([fine.px(*p) for p in ((51.2, 72.8), (51.2, 70.0), (52.2, 70.0), (52.2, 71.2), (53.4, 70.4),
                                       (53.4, 71.2), (54.6, 70.4), (54.6, 72.8))], fill=INK)
    for row, words in enumerate(("Life Warmer, Inc.", "4813 Keller Springs Road", "Addison, TX 75001")):
        write(pen, fine.px(56.0, 70.3+2.05*row), words, INK, cap=1.05*s, weight="regular", anchor="lm")
    for x0, x1, word in ((50.8, 53.6, "EC"), (53.6, 57.6, "REP")):
        pen.rectangle(fine.box(x0, 76.3, x1, 78.5), outline=INK, width=line)
        write(pen, fine.px((x0+x1)/2, 77.4), word, INK, cap=1.0*s)

    write(pen, fine.px(22.0, 84.0), "Power Control Unit Legend", INK, cap=1.6*s, anchor="lm")
    teal, green, amber, pale, slate = (38, 150, 140), (60, 150, 74), (206, 172, 40), (222, 214, 190), (96, 120, 140)
    for row, (words, lamps) in enumerate((("Ready, Standby/Static", ((pale, False), (slate, False))),
                                          ("Below Set Point <36\u00b0C", ((teal, True),)),
                                          ("Normothermia \u226536\u00b0C", ((green, True),)))):
        for i, (colour, filled) in enumerate(lamps):
            bulb(pen, fine, 18.6-3.0*(len(lamps)-1-i), 87.2+3.0*row, colour+(255,), filled)
        write(pen, fine.px(22.0, 87.3+3.0*row), words, INK, cap=1.4*s, anchor="lm")
    for row, (words, filled) in enumerate((("System Error", False), ("Low Battery", True))):
        bulb(pen, fine, 53.4, 88.7+3.0*row, amber+(255,), filled)
        write(pen, fine.px(56.0, 88.8+3.0*row), words, INK, cap=1.4*s, anchor="lm")
    pen.line(fine.px(13.2, 95.8)+fine.px(73.4, 95.8), fill=INK, width=line)
    write(pen, fine.px(13.4, 97.8), "B00935LFTR", INK, cap=.95*s, weight="regular", anchor="lm")
    pen.ellipse(fine.box(39.0, 96.9, 42.2, 100.1), outline=INK, width=line)
    pen.ellipse(fine.box(40.1, 98.0, 41.1, 99.0), fill=INK)
    pen.line(fine.px(37.6, 96.8)+fine.px(43.6, 96.8), fill=INK, width=line)
    write(pen, fine.px(56.0, 97.5), "Symbol Glossary", INK, cap=1.1*s, weight="semi")
    write(pen, fine.px(56.0, 99.6), "in User Manual", INK, cap=1.1*s, weight="semi")
    write(pen, fine.px(73.4, 99.0), "IP67", INK, cap=1.7*s, anchor="rm")

    albedo = albedo.convert("RGBA")
    albedo.alpha_composite(ink.resize(sheet.size, Image.LANCZOS))
    return (albedo.convert("RGB").resize((1024, 1024), Image.LANCZOS),
            nohq.resize((1024, 1024), Image.BILINEAR))


def battery_panel():
    sheet = Plate(PANEL_W, PANEL_H, 2048/PANEL_W)
    s = sheet.scale
    w, h = PANEL_W, PANEL_H
    image = grained((124, 108, 81), np.zeros(sheet.size[::-1]), 1.4, 77)
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle(sheet.box(.25, .25, w-.25, h-.25), 1.5*s, outline=(88, 76, 55), width=int(.45*s))
    pen.rounded_rectangle(sheet.box(.75, .75, w-.75, h-.75), 1.2*s, outline=(148, 131, 98), width=int(.16*s))

    # LIFEWARMER: the three bars, a light word and a heavy one.
    cap = 1.75*s
    light, heavy = font(cap/.70, "light"), font(cap/.70, "bold")
    width = 3.6*s+pen.textlength("LIFE", font=light)+pen.textlength("WARMER", font=heavy)
    left, mid = sheet.px(.51*w, .14*h)
    left -= width/2
    emblem(pen, left, mid-1.15*s, 3.0*s, 2.3*s, RED)
    pen.text((left+3.6*s, mid), "LIFE", fill=(186, 84, 76), font=light, anchor="lm")
    pen.text((left+3.6*s+pen.textlength("LIFE", font=light), mid), "WARMER", fill=RED, font=heavy, anchor="lm")

    # Domed status button.
    cx, cy, r = .22*w, .275*h, .052*w
    ink = (56, 58, 66)      # the label's lettering is a blue-grey, lighter in weight than the mouldings' print
    pen.ellipse(sheet.box(cx-r-.25, cy-r-.25, cx+r+.25, cy+r+.25), fill=(94, 81, 58))
    for step in range(12):
        t = step/11
        shade = tuple(int(a+(b-a)*t) for a, b in zip((116, 100, 72), (160, 143, 108)))
        ox, oy, rr = cx-.28*r*t, cy-.28*r*t, r*(1-.68*t)
        pen.ellipse(sheet.box(ox-rr, oy-rr, ox+rr, oy+rr), fill=shade)
    write(pen, sheet.px(cx, .43*h), "Status", ink, cap=1.5*s, weight="semi")
    for fx, word in ((.468, "Low"), (.618, "Med"), (.766, "High")):
        cx = fx*w
        # Unlit lens. The mesh puts a lit lamp over it while the warmer runs.
        pen.ellipse(sheet.box(cx-.95, .26*h-.95, cx+.95, .26*h+.95), fill=(88, 77, 57))
        pen.ellipse(sheet.box(cx-.68, .26*h-.68, cx+.68, .26*h+.68), fill=(44, 62, 42))
        pen.ellipse(sheet.box(cx-.34, .26*h-.42, cx+.02, .26*h-.08), fill=(96, 118, 92))
        write(pen, sheet.px(cx, .41*h), word, ink, cap=1.5*s, weight="semi")
    write(pen, sheet.px(.5*w, .535*h), "FLASHING RED: OVERTEMP ALERT", ink, width=.73*w*s, weight="semi")
    write(pen, sheet.px(.5*w, .645*h), "Disconnect System", ink, width=.40*w*s, weight="regular")

    # Quantum: a ringed Q with its tail struck through, the rest set light.
    cap = 3.5*s
    face = font(cap/.70, "light")
    ring = 2.45
    width = 2*ring*s+.5*s+pen.textlength("uantum", font=face)
    left, mid = sheet.px(.5*w, .82*h)
    left -= width/2
    qx, qy = left/s+ring, .82*h-.1
    pen.ellipse(sheet.box(qx-ring, qy-ring, qx+ring, qy+ring), outline=MAROON, width=int(.62*s))
    pen.line(sheet.px(qx+.5, qy+.4)+sheet.px(qx+2.4, qy+2.5), fill=RED, width=int(.7*s))
    pen.text((left+2*ring*s+.5*s, mid+.25*s), "uantum", fill=MAROON, font=face, anchor="lm")
    return image.resize((1024, 512), Image.LANCZOS)


def rubber_grain(size, seed, sigma):
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, size[::-1])
    pores = Image.fromarray(np.uint8(np.clip(130+noise*32, 0, 255))).filter(ImageFilter.GaussianBlur(sigma))
    return (np.asarray(pores, dtype=float)-130)*.27


def controller_panel():
    """Printed strip of the controller, STRIP_W wide: under the cable end, round it, down the top."""
    sheet = Plate(STRIP_W, STRIP_L, 48, (-STRIP_W/2, 0))
    s = sheet.scale
    top = STRIP_FOLD+CTL_T                     # where the top face starts on the strip
    image = grained(RUBBER, rubber_grain(sheet.size, 48, 2.6), 2.1, 70).convert("RGB")
    pen = ImageDraw.Draw(image)
    nose, tongue = (116, 99, 71), (128, 111, 82)
    # Tan moulding: a rounded patch underneath, the whole end, a tapering nose on top.
    pen.rounded_rectangle(sheet.box(-10.8, 1.0, 10.8, STRIP_FOLD+4), 3.0*s, fill=nose)
    pen.rectangle(sheet.box(-12, STRIP_FOLD-.6, 12, top+.4), fill=nose)
    pen.polygon([sheet.px(*p) for p in ((-12, top), (12, top), (9.4, top+11.6), (-9.4, top+11.6))], fill=nose)
    # Label tongue below the seam, drawn to a rounded tip.
    edge = [(9.4, 11.6), (2.7, 34.5), (2.05, 36.0), (1.1, 37.05), (0, 37.45)]
    shape = [(u, top+v) for u, v in edge]+[(-u, top+v) for u, v in reversed(edge[:-1])]
    pen.polygon([sheet.px(*p) for p in shape], fill=tongue)
    pen.line(sheet.px(-9.4, top+11.6)+sheet.px(9.4, top+11.6), fill=(80, 68, 50), width=int(.26*s))
    # Seats of the two light bars and the two fine grooves outside each.
    for side in (-1, 1):
        pen.rectangle(sheet.box(side*7.1-.95, STRIP_FOLD-5.3, side*7.1+.95, top+5.3), fill=(46, 60, 44))
        for groove in (8.55, 9.45):
            pen.line(sheet.px(side*groove, STRIP_FOLD-5.0)+sheet.px(side*groove, top+5.0),
                     fill=(100, 86, 62), width=int(.24*s))
    # Three bars pressed into the nose: a lit edge and a shaded edge.
    for shift, colour in ((.11, (94, 80, 58)), (-.09, (134, 118, 88)), (0, nose)):
        left, upper = sheet.px(-3.4+shift, top+5.7+shift)
        emblem(pen, left, upper, 6.8*s, 5.0*s, colour)
    write(pen, sheet.px(0, top+15.2), "Set Point", CREAM, width=10.6*s, weight="semi")
    write(pen, sheet.px(0, top+18.15), "38\u00b0C", CREAM, width=5.8*s, weight="semi")
    # Carer bent over a lying casualty, tan on a white disc.
    cy = top+23.4
    pen.ellipse(sheet.box(-3.45, cy-3.45, 3.45, cy+3.45), fill=CREAM)
    pen.rounded_rectangle(sheet.box(-1.3, cy+1.0, 2.5, cy+1.95), .45*s, fill=tongue)
    pen.ellipse(sheet.box(-2.45, cy+.75, -1.2, cy+2.0), fill=tongue)
    pen.ellipse(sheet.box(-.65, cy-2.5, .75, cy-1.1), fill=tongue)
    pen.polygon([sheet.px(*p) for p in ((.9, cy-1.3), (2.35, cy-.5), (1.75, cy+.55), (.35, cy+.55),
                                        (-1.55, cy+.6), (-1.55, cy+.05), (.1, cy-.25))], fill=tongue)
    return image.resize((512, 1024), Image.LANCZOS)


def rubber_surface():
    """Black rubber. The right quarter is the side wall, with the parting line of the two shells."""
    image = grained(RUBBER, rubber_grain((256, 512), 48, .85), 2.1, 70)
    ImageDraw.Draw(image).line((234, 0, 234, 511), fill=(27, 27, 25), width=2)
    return image
