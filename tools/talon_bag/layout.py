"""The NAR Assault Litter Carrier (black 60-0009, current style) loaded with a folded Talon II 90C: every measured
position and size, in one place. Source: _review/talon-b435/spec/SPEC.md (measured from the reference photos).

Frame (metres), the same as SPEC.md section 0:
    A  across; +A is the wearer's LEFT
    D  depth; 0 at the back panel's OUTER face (the face on the wearer's back), + away from the wearer.
       Everything that lies on the wearer's side of the panel (handle ends, shoulder straps, belt stub) has D < 0.
    H  up from the carrier's bottom rim
Points are written (A, D, H).

A part module builds Geos from these numbers and from a Pose (where the loose things run: straps, belt, tails).

NOTES FOR PART MODULES (they override a task text where the two differ):
- SPEC.md was corrected by a verification pass against the photos (its section 8) AFTER the part tasks were
  written. The numbers below are the corrected ones: pocket depth 200 with corner radius 50, 14 PALS tack lines
  per row, back panel 485 high (everything hung from its top edge 15 higher), pole-cap tops at 510 and knuckle
  tops at 521, handle webbing 32 wide, the upper retention strap at H 380 across the front.
- Shoulder buckle (H2): the FEMALE housing is UP, on the buckle tab, with a plain fixed bar; the MALE latch is
  DOWN and carries the ladder adjuster the lower strap threads through. (The task texts say the opposite.) If
  parts/hardware.py's "shoulder" kind does not offer exactly that, build the chain from what it offers so that the
  tab loops round a plain bar and the lower strap threads an adjuster, and report it.
- Retention straps: the fold-back's black bar tack is 18 to 21 mm from the buckle bar.
- worn() below is the pose the game model uses; a part that takes its lines from a Pose must build cleanly with
  studio() AND with worn() when worn() is available (it returns None until the fit exists).
"""
import math
import os
import tempfile
from pathlib import Path

import numpy as np

# where the developer pictures, a refitted pose and Blender's inputs go
WORK = Path(os.environ.get("ACME_TALON_WORK") or Path(tempfile.gettempdir()) / "acme-talon-bag")
POSES = Path(__file__).resolve().parents[1] / "assets" / "talon_poses"      # the fitted worn poses, one per model
MM = 0.001

# ---- envelope -------------------------------------------------------------------------------------------------
HALF_W = 0.100            # back panel and pocket: A -100..100
PANEL_H = 0.485           # back panel top (+-10)
PANEL_T = 0.0045          # its thickness: D 0..4.5 (two layers of Cordura over thin plates)
PANEL_SOFT_TOP = 0.038    # the top this much of the panel has no plate: softer, a little wavy
POCKET_H = 0.197          # the pocket's open lip
DEPTH = 0.200             # pocket front face (185..205 seen)
FRONT_HALF = 0.050        # the pocket's front is flat for A -50..50
CORNER_R = 0.050          # then a quarter turn of this radius
SIDE_LEN = DEPTH - CORNER_R                           # the flat side: D 150..0
S_CORNER0 = FRONT_HALF                                # pocket path lengths, from the middle of the front
S_CORNER1 = FRONT_HALF + math.pi / 2 * CORNER_R       # 0.1285
S_SEAM = S_CORNER1 + SIDE_LEN                         # 0.2785: the side seam, at D 0
TOP_H = 0.510             # the tops of the litter's pole caps (25 above the panel)
KNUCKLE_TOP_H = 0.521     # the hinge knuckles stand 10 to 12 above the caps


def pocket_plan(s, off=0.0):
    """The pocket's plan: path length s from the middle of the front face (signed: + toward the wearer's left) to
    (A, D) and the outward direction (nA, nD); off moves the point outward. Arrays in, arrays out."""
    s = np.asarray(s, float)
    sg = np.where(s < 0, -1.0, 1.0)
    t = np.abs(s)
    a = np.where(t <= S_CORNER0, t, 0.0)
    d = np.full(t.shape, DEPTH)
    na = np.zeros(t.shape)
    nd = np.ones(t.shape)
    arc = (t > S_CORNER0) & (t <= S_CORNER1)
    th = (t - S_CORNER0) / CORNER_R
    a = np.where(arc, FRONT_HALF + CORNER_R * np.sin(th), a)
    d = np.where(arc, DEPTH - CORNER_R + CORNER_R * np.cos(th), d)
    na = np.where(arc, np.sin(th), na)
    nd = np.where(arc, np.cos(th), nd)
    side = t > S_CORNER1
    a = np.where(side, HALF_W, a)
    d = np.where(side, S_SEAM - t, d)
    na = np.where(side, 1.0, na)
    nd = np.where(side, 0.0, nd)
    return (a + na * off) * sg, d + nd * off, na * sg, nd


POCKET_SHEAR = 0.0        # how far the pocket's front hangs below its side seams (parts/pocket.py sets it per pose)


def pocket_shear(d):
    """The pocket is a soft sack sewn to the panel only along its side seams and its base's back edge: worn, the
    litter's weight shears it, so its lip and every PALS row slope down toward the front (about 10 degrees in
    ref/maker/coyote_60-0011_worn_side_fullres.jpg). The drop at depth d from the panel."""
    return POCKET_SHEAR * np.clip(np.asarray(d, float) / DEPTH, 0.0, 1.2)


def pocket_point(s, h, off=0.0):
    """(A, D, H) on the pocket's plan at path length s and height h, off outward."""
    a, d, _, _ = pocket_plan(s, off)
    return np.stack(np.broadcast_arrays(a, d, np.asarray(h, float) - pocket_shear(d)), -1)


# ---- back panel (B1) and its stitch rows ----------------------------------------------------------------------
ROW_TOP_HEM = 0.470       # grey single row, full width
ROW_DOUBLE = (0.451, 0.443)
ROW_SINGLE = 0.397
ROW_BOTTOM = 0.0055
CENTRE_TOPSTITCH = 0.003  # a row this far each side of the centre seam, H 0 .. ROW_DOUBLE[0] + 0.004 (it overruns)
PANEL_RIM = 0.005         # the turned side edge above the pocket

# ---- grab handle (B2) -----------------------------------------------------------------------------------------
HANDLE_W = 0.032           # 1-1/4 in
HANDLE_T = 0.0015
HANDLE_END_A = 0.051      # middle of each sewn end; ends are flat on the panel's outer face (D < 0)
HANDLE_END_H = (0.397, 0.485)
HANDLE_BOXX = (0.399, 0.443)   # box-X 20 x 44 between the single row and the lower of the double rows
HANDLE_ARCH = 0.170       # free length between the two points where it leaves the top edge
HANDLE_TOP_H = 0.540      # standing; 0.513 when flopped over the caps toward +D

# ---- shoulder straps (S1..S7, H1..H3): the +A one; mirror for -A. Heights are for the CINCHED studio state ----
STRAP_A = 0.078           # the 1 in chain's middle (adjuster, ladder-lock, tab)
ADJ_W = 0.025             # 1 in webbing
ADJ_T = 0.0015
BODY_W = 0.050            # 2 in strap body
BODY_T = 0.0025
BODY_LEN = 0.297          # H 143..440
BODY_A_TOP = 0.077        # its middle at the top (edges 52..102)
BODY_A_BOTTOM = 0.072     # and at the bottom (47..97)
BODY_H = (0.143, 0.440)
DOUBLER_LEN = 0.145       # the lower part of the body is doubled: H 143..288, 53 wide, 2 mm more
DOUBLER_W = 0.053
LADDER_H = 0.453          # ladder-lock centre (H1): 41 long x 33 wide x 8
LADDER_TAB = (0.378, 0.435)    # S2: 25 x 57 on the body's outer face, box-X 19 x 43 starting 8 mm below the bar
BUCKLE_TAB = (0.135, 0.230)    # S5: 25 wide, box 19 x 82 with cross rows at H 227, 204, 171, 147
BUCKLE_TAB_ROWS = (0.227, 0.204, 0.171, 0.147)
BUCKLE_TAB_A = 0.072
SHOULDER_BUCKLE_H = 0.105      # H2 centre; 68 long x 32 x 12; FEMALE half UP on the tab, MALE DOWN with the adjuster
LOWER_STRAP_W = 0.025          # S6
CORNER_LOOP_A = 0.072          # H3: 34 x 22 x 5 at H 0..12

# ---- pocket (P1), PALS (P2), base (P3) ------------------------------------------------------------------------
LIP_ROW = 0.189           # hem row under the lip
LIP_ROW2 = 0.146          # second row, between PALS rows 1 and 2
PALS_ROWS = ((0.158, 0.183), (0.108, 0.133), (0.058, 0.083), (0.008, 0.033))
PALS_W = 0.025
PALS_T = 0.0018
PALS_TACKS = (0.019, 0.057, 0.095, 0.133, 0.171, 0.209, 0.247)   # path lengths each side of the middle: 16 lines a row
PALS_END_TACK = 0.2655
PALS_END = 0.2675         # the strip's folded end, 11 short of the seam (S_SEAM): black front-right shows 10 to 17 of
#                           bare fabric there and the end tack on the fold; the coyote carrier has 16 tack lines a row
SEAM_TOPSTITCH = 0.005    # a vertical row this far from each side seam, on the pocket
CORNER_TACK = (0.170, 0.197)   # a dense vertical bar tack at each top corner of the pocket, on the seam
POCKET_BULGE = 0.004      # the sides bow out this much, the front 0.007

# ---- retention straps (R1..R4, H4) ----------------------------------------------------------------------------
RET_W = 0.025
RET_T = 0.0012
RET_UPPER_H = 0.400       # middle of the anchor at the side seam (H 387..413); drops a little to H 380 at the front
RET_UPPER_FRONT_H = 0.380
RET_LOWER_H = 0.228       # middle of the anchor (H 215..241)
RET_LOWER_FRONT_H = 0.267 # it climbs along the side face and is level across the front
RET_BUCKLE_A = (-0.002, -0.006)   # buckle centres: upper, lower (toward the wearer's right)
RET_BAR_A = 0.035         # the female half's end bar at A +35, the male ladder frame at A -35
RET_FOLD = 0.025          # female piece folded back this far, black bar tack through both 18..21 from the bar
RET_TAIL = 0.165          # the male piece's loose tail

# ---- waist belt (W1..W5, H5..H7); per side ---------------------------------------------------------------------
BELT_W = 0.050
BELT_T = 0.0014
BELT_H = 0.028            # the belt's middle line
STUB_A = (0.055, 0.100)   # the anchor stub on the panel's outer face, H 3..53
STUB_ROWS = (0.003, 0.011, 0.021)   # vertical rows, in from the panel's side edge
SLIDER_A = 0.125          # H5: 2 in tri-glide, 58 across the webbing x 31 along x 7, long axis vertical
BELT_LEN = 0.700
BELT_TAIL = 0.110         # loose tail at the slider
WING = (0.200, 0.078, 0.010)        # padded wing: length, height, thickness (ends pinched to 4.5)
WING_ROWS = 0.047         # its two lengthwise rows are this far apart
WING_FROM_EDGE = 0.070    # its rear end: this much strap from the panel's side edge
KEEPER_W = 0.025
BELT_BUCKLE = (0.094, 0.059, 0.0165)   # H6: 2 in side-release, dual adjust

# ---- the folded litter as it shows (L1..L9) -------------------------------------------------------------------
POLE_A = 0.072            # the two rows of poles
POLE_D = (0.026, 0.076, 0.126, 0.176)   # cap, knuckle, knuckle, cap
CAP_FLANGE = (0.047, 0.012)   # diameter, height
CAP_NECK = (0.038, 0.007)
CAP_COLLAR = (0.040, 0.048)
BUTTON_DOWN = 0.053       # olive button, 10 across, 3 proud, this far below the cap top
TUBE_D = 0.036
KNUCKLE = (0.100, 0.055)  # head: along D, along A; centred D KNUCKLE_D, top at KNUCKLE_TOP_H
KNUCKLE_D = 0.101
MESH_TOP = (0.395, 0.440) # the rolled top edge of the wrapped mesh
TONGUE = (0.125, 0.500)   # the mesh tongue between the front poles: width, top
SLEEVE_W = 0.048          # pole sleeves on the side faces, red stitch row 11 mm in
WRAP_STRAP_H = (0.200, 0.250)   # the litter's own 2 in strap in the pocket mouth, gloss buckle 60 x 92 at A +10
WRAP_BUCKLE_A = 0.010
LITTER_BAND_H = (0.290, 0.345)  # a 50 mm patient strap wrapped round the pack
LITTER_GAP = 0.004        # the wrapped litter's skin is this far inside the pocket's plan

# ---- hardware sizes (length along the webbing, width across it, thickness); ITW tables in ref/parts/notes.md ----
HW_LADDER_1 = (0.0407, 0.0324, 0.0077)
HW_SR_1 = (0.0680, 0.0320, 0.0117)       # 1 in side-release, closed
HW_SR_2 = (0.0940, 0.0587, 0.0165)       # 2 in dual adjust
HW_TRIGLIDE_2 = (0.0300, 0.0565, 0.0070)
HW_LOOP_1 = (0.0220, 0.0340, 0.0050)

# ---- materials: names used on faces; the baker gives each its weave, colour and gloss --------------------------
MATERIALS = ("cordura",        # 500D body fabric, outside
             "cordura_in",     # the same on faces nobody sees closely (inside, under)
             "web_strap",      # ribbed strap webbing, 1 in and 2 in (u = along the strap)
             "web_pals",       # coarse PALS webbing
             "web_ret",        # thin smooth retention webbing
             "plastic",        # satin black hardware
             "plastic_gloss",  # the litter's own gloss buckle
             "mesh",           # the litter's vinyl-coated deck mesh
             "litter_web",     # the litter's dense black weave: sleeves, bands, straps
             "cap",            # matt black rubbery pole caps
             "olive",          # olive-drab paint: knuckles, tubes
             "olive_btn",      # the lighter olive push buttons
             "rivet",          # bright steel
             "cordura_taut")   # the body fabric over the back panel's stiff plates: no creases
THREADS = ("grey", "black", "red")


# ---- poses ----------------------------------------------------------------------------------------------------
class Pose:
    """Where the loose things run. Each line is (points (M, 3), out directions (M, 3)): the path is the piece's
    UNDERSIDE, out is the side that shows.

    shoulder[side]   from the panel's top edge (H 470) down the wearer side to the corner loop (H 6); side +1 = +A
    belt[side]       from the slider outward along the belt to the buckle half
    belt_tail[side]  from the slider along the loose tail
    """

    def __init__(self, name):
        self.name = name
        self.shoulder, self.belt, self.belt_tail = {}, {}, {}
        self.adjuster_out = {}      # visible adjuster strap, panel top to ladder-lock bar (m)
        self.lower_out = {}         # lower strap, buckle to corner loop (m)
        self.handle_flop = 0.0      # 0 standing, 1 flopped over the caps
        self.belt_closed = True     # the two belt lines meet at the closed buckle (male half on +A, female on -A)


def studio():
    """NAR's rear studio shot: straps cinched short and lying on the panel, the belt laid out behind on the floor
    closed in a loop on the wearer's side (the photo has it lying on the floor; here it stays at belt height)."""
    p = Pose("studio")
    for side in (1, -1):
        hs = np.linspace(PANEL_H, 0.006, 60)
        a = np.interp(hs, [BODY_H[0], BODY_H[1]], [BODY_A_BOTTOM, BODY_A_TOP])
        pts = np.stack([side * a, np.full(hs.shape, -0.0015), hs], 1)
        p.shoulder[side] = (pts, np.repeat([[0.0, -1.0, 0.0]], len(hs), 0))
        p.adjuster_out[side] = PANEL_H - (LADDER_H + 0.012)
        p.lower_out[side] = 0.065
        # belt: closed round an absent waist on the wearer's side, as in NAR's rear shot: an ellipse through the
        # slider, widest at A 190, meeting at the buckle on the centre line at D -350
        ca, cb, cd = 0.190, 0.200, -0.150
        ph0 = math.asin(-cd / cb)
        ph = np.linspace(ph0, -math.pi / 2, 90)
        pts = np.stack([side * ca * np.cos(ph), cd + cb * np.sin(ph), np.full(ph.shape, BELT_H)], 1)
        out = np.stack([side * cb * np.cos(ph), ca * np.sin(ph), np.zeros(ph.shape)], 1)
        out /= np.linalg.norm(out, axis=1)[:, None]
        p.belt[side] = (pts, out)
        t = np.linspace(0.0, BELT_TAIL, 24)
        tail = np.stack([side * (HALF_W + 0.010 + 0.004 * np.sin(t / BELT_TAIL * math.pi)), 0.012 + t,
                         BELT_H + 0.004 - 0.02 * (t / BELT_TAIL) ** 2], 1)
        p.belt_tail[side] = (tail, np.repeat([[side * 1.0, 0.0, 0.0]], len(t), 0))
    return p


def worn_file(variant="talon_carry_bag"):
    return POSES / (variant + ".npz")


def worn(variant="talon_carry_bag"):
    """The pose the game model uses: the carrier slung on its LEFT shoulder strap (fitted over the wearer's left
    shoulder, down the chest and back under the arm), the right strap hanging spare on the panel, the two belt
    halves hanging free from the bottom corners, the handle flopped. Read from tools/assets/talon_poses, fitted by
    tools/talon_bag/worn_fit.py to the game's body scan (one per model: the carrier alone, and on a backpack);
    None while that file does not exist."""
    f = worn_file(variant)
    if not f.exists():
        return None
    z = np.load(f)
    p = Pose("worn")
    for side, key in ((1, "l"), (-1, "r")):
        p.shoulder[side] = (z["shoulder_%s_pts" % key], z["shoulder_%s_out" % key])
        p.belt[side] = (z["belt_%s_pts" % key], z["belt_%s_out" % key])
        p.belt_tail[side] = (z["tail_%s_pts" % key], z["tail_%s_out" % key])
        p.adjuster_out[side] = float(z["adjuster_%s" % key])
        p.lower_out[side] = float(z["lower_%s" % key])
    p.belt_closed = False
    p.pocket_shear = 0.026                # worn: the litter's weight pulls the pocket's front down
    p.handle_flop = 0.25                  # leaning back a little over the caps, still an arch (0.6 lay it flat and square)
    return p
