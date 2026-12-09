#!/usr/bin/env python3
"""Move the Talon II's four handle release buttons to the inboard side of their collars (round 6, mavis
2026-12-06: "the buttons you depress to close the handles are on the inside, not the top of the handles").

Each telescoping handle (hfl, hfr, hhl, hhr) has a spring button where it goes into the olive pole: the button
itself (selection bfl, bfr, bhl, bhr: its own bone, pressed along ax_b.._in / ax_b.._out) and its bezel (the
small ring round it, in "handle" and the pole's bone). They sat on top of the collar. Here both are turned 90
degrees about the pole's middle line so they face the opposite pole across the litter (+x on the left poles, -x on
the right), and so are the button's press axes in the memory level. Nothing else moves; selections, bones and
UVs stay as they were.

  talon_open.p3d     levels 1-4 and the memory level
  talon_folded.p3d   levels 1-3: talon_open without its marker, each part moved by its own rigid move from open
                     to folded (found from its points, as build_talon_knuckles.py does)
  talon_fold_1..4    cut again from talon_open (build_talon_fold_parts.py)

Run it once: it refuses to turn a button that is no longer on top.

  python tools/talon_handle_buttons.py
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from build_talon_knuckles import ADDON, kabsch, read, selection, write  # noqa: E402

AXIS_Y = 0.1226          # the pole's middle line (height) at the collars
AXIS_X = 0.2473          # its distance from the litter's middle
BUTTON_Z = 0.921
BUTTONS = {  # button bone: (pole bone, side of the litter (x sign), end (z sign))
    "bfl": ("pl1", -1, -1), "bfr": ("pr1", 1, -1), "bhl": ("pl4", -1, 1), "bhr": ("pr4", 1, 1),
}


def turn(side):
    """The turn about the pole's line (z) that takes up (+y) to inboard (-side * x)."""
    # left pole (side -1): (x, y) -> (y, -x); right pole (side 1): (x, y) -> (-y, x)
    s = -side
    return np.array([[0.0, s * 1.0, 0.0], [-s * 1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])


def parts(L, bone, pole, side, end):
    """Faces of the button and of its bezel in one level."""
    P = np.array([p[:3] for p in L["pts"]])
    handle = selection(L, "handle")[1]
    bf, pf = selection(L, bone)[1], selection(L, pole)[1]
    c = np.array([side * AXIS_X, AXIS_Y + 0.024, end * BUTTON_Z])
    button = [i for i, x in enumerate(bf) if x]
    bezel = [i for i, f in enumerate(L["faces"]) if handle[i] and pf[i] and not bf[i]
             and all(np.linalg.norm(P[v[0]] - c) < 0.0125 and P[v[0]][1] - AXIS_Y > 0.0185 for v in f[0])]
    return button, bezel


def turned_points(L, faces, R, centre):
    """New positions of the faces' points and new normals for their corners (appended)."""
    pts = sorted({v[0] for i in faces for v in L["faces"][i][0]})
    P = np.array([L["pts"][i][:3] for i in pts])
    return pts, (P - centre) @ R.T + centre


def apply(L, faces, pts, newP, R):
    for i, p in zip(pts, newP):
        L["pts"][i][:3] = [float(x) for x in p]
    for i in faces:
        for v in L["faces"][i][0]:
            n = np.array(L["nrm"][v[1]]) @ R.T
            L["nrm"].append(tuple(float(x) for x in n))
            v[1] = len(L["nrm"]) - 1


def check_shared(L, faces):
    mine = set(faces)
    own = {v[0] for i in mine for v in L["faces"][i][0]}
    other = {v[0] for i, f in enumerate(L["faces"]) if i not in mine for v in f[0]}
    if own & other:
        raise SystemExit("button points are shared with other faces")


def main():
    ver, OPEN = read(ADDON / "talon_open.p3d")
    fver, FOLD = read(ADDON / "talon_folded.p3d")
    for li in range(4):
        L = OPEN[li]
        assert L["res"] == li + 1
        F = FOLD[li] if FOLD[li]["res"] == li + 1 else None
        if F is not None:
            marker = selection(L, "marker")
            m_faces = {i for i, x in enumerate(marker[1]) if x} if marker else set()
            m_pts = {i for i, x in enumerate(marker[0]) if x} if marker else set()
            assert len(L["faces"]) - len(m_faces) == len(F["faces"]) and len(L["pts"]) - len(m_pts) == len(F["pts"])
            p_at = np.cumsum([0] + [1 if i in m_pts else 0 for i in range(len(L["pts"]))])
            f_at = np.cumsum([0] + [1 if i in m_faces else 0 for i in range(len(L["faces"]))])
        for bone, (pole, side, end) in BUTTONS.items():
            button, bezel = parts(L, bone, pole, side, end)
            if not button or not bezel:
                raise SystemExit("res %d %s: button not found on top of its collar (already turned?)" % (li + 1, bone))
            R = turn(side)
            centre = np.array([side * AXIS_X, AXIS_Y, 0.0])
            for group in (button, bezel):
                check_shared(L, group)
                pts, newP = turned_points(L, group, R, centre)
                if F is not None:
                    jdx = [i - int(p_at[i]) for i in pts]
                    Po = np.array([L["pts"][i][:3] for i in pts])
                    Pf = np.array([F["pts"][j][:3] for j in jdx])
                    Rf, t = kabsch(Po, Pf)
                    err = np.abs(Po @ Rf.T + t - Pf).max()
                    if err > 1e-4:
                        raise SystemExit("res %d %s: not rigid open -> folded (%.2e)" % (li + 1, bone, err))
                    apply(F, [i - int(f_at[i]) for i in group], jdx, newP @ Rf.T + t, Rf @ R)
                apply(L, group, pts, newP, R)
            print("res %d %s: button %d faces, bezel %d faces turned inboard%s" % (
                li + 1, bone, len(button), len(bezel), "" if F is None else " (and folded)"))
    # the press axes in the memory level
    mem = next(L for L in OPEN if L["res"] > 9e14 and not L["faces"] and selection(L, "ax_bfl_in"))
    for bone, (pole, side, end) in BUTTONS.items():
        R = turn(side)
        centre = np.array([side * AXIS_X, AXIS_Y, 0.0])
        for ax in ("ax_%s_in" % bone, "ax_%s_out" % bone):
            sel = selection(mem, ax)[0]
            for i, x in enumerate(sel):
                if x:
                    p = (np.array(mem["pts"][i][:3]) - centre) @ R.T + centre
                    mem["pts"][i][:3] = [float(v) for v in p]
    write(ADDON / "talon_open.p3d", ver, OPEN)
    write(ADDON / "talon_folded.p3d", fver, FOLD)
    subprocess.run([sys.executable, str(TOOLS / "build_talon_fold_parts.py")], check=True)


if __name__ == "__main__":
    main()
