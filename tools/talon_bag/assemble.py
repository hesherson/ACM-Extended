"""All the parts together for one pose: counts, checks, and shape previews from the reference photos' angles.

    python tools/talon_bag/assemble.py [studio] [out dir]
"""
import importlib
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout as L                                   # noqa: E402
from tbl import geo as G                             # noqa: E402

MODULES = ("back", "pocket", "litter", "shoulder", "retention", "belt")
WORK = Path("F:/ACM-Extended/_review/talon-b435/work")


def build(pose, modules=MODULES, quiet=False):
    geos = []
    for name in modules:
        try:
            mod = importlib.import_module("parts." + name)
        except ModuleNotFoundError as e:
            if e.name != "parts." + name:
                raise
            if not quiet:
                print("  (no parts/%s.py yet)" % name)
            continue
        got = mod.build(pose)
        if not quiet:
            print("  %-10s %6d faces in %d pieces, %d stitch lines" % (
                name, sum(len(g.faces) for g in got), len(got), sum(len(g.stitches) for g in got)))
        geos += got
    return geos


def check(geos):
    """What must hold for every piece; returns a list of complaints."""
    bad = []
    names = set()
    for g in geos:
        if g.name in names:
            bad.append("two pieces are named %s" % g.name)
        names.add(g.name)
        if not g.faces:
            bad.append("%s has no faces" % g.name)
            continue
        if any(len(f) not in (3, 4) for f in g.faces):
            bad.append("%s has a face that is not 3 or 4 points" % g.name)
        if (G.uv_area_signs(g) <= 0).any():
            bad.append("%s: %d faces with a mirrored or empty uv" % (g.name, int((G.uv_area_signs(g) <= 0).sum())))
        if any(m not in L.MATERIALS for m in set(g.mats)):
            bad.append("%s uses unknown materials %s" % (g.name, sorted(set(g.mats) - set(L.MATERIALS))))
        V = np.array(g.verts)
        if not np.isfinite(V).all():
            bad.append("%s has a point that is not a number" % g.name)
        for s in g.stitches:
            if s.get("thread", "grey") not in L.THREADS:
                bad.append("%s: unknown thread %s" % (g.name, s.get("thread")))
    return bad


SHOTS = (("rear", None), ("rear34", None), ("front34r", None), ("front34l", None), ("side", None), ("top", None))


def main():
    import shape_preview as sp
    pose = L.studio()
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else WORK / "assembled"
    out.mkdir(parents=True, exist_ok=True)
    geos = build(pose)
    print("total %d faces, %d pieces" % (sum(len(g.faces) for g in geos), len(geos)))
    for b in check(geos):
        print("  CHECK:", b)
    V = np.vstack([np.array(g.verts) for g in geos])
    print("bounds A %.3f..%.3f  D %.3f..%.3f  H %.3f..%.3f" % (V[:, 0].min(), V[:, 0].max(), V[:, 1].min(),
                                                              V[:, 1].max(), V[:, 2].min(), V[:, 2].max()))
    body = (0.0, 0.10, 0.27, 0.32)                    # look at the carrier, not at the belt loop
    for view, _ in SHOTS:
        sp.render(geos, view, str(out / ("%s.png" % view)), size=1400, zoom=body)
    sp.sheet(geos, ["rear34", "front34r", "front34l"], str(out / "sheet.png"), size=1000, zoom=body)


if __name__ == "__main__":
    main()
