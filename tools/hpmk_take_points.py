"""(B452) Bring a change of tools/fit_hpmk_worn.py into a worn HPMK shell point by point, leaving the rest of the
model as it is.

Why: addons/acme_hpmk/hpmk_worn_sked.p3d and hpmk_worn_open_sked.p3d, as they are in the mod, are not what
tools/fit_hpmk_worn.py makes today. Built again from the same drawing they come out with the bag's leg end up to
31 cm elsewhere (9392 of the finest level's 17186 points moved, 2 cm on the average; the opened one with other
point counts): what the fit reads of the SKED has changed since they were built. Which of the two is right has
to be seen in the game; until then a change that concerns a few points is not the place to swap the whole bag.
(hpmk_worn.p3d and hpmk_worn_open.p3d do come out byte for byte: they are built whole.)

So: build the shell twice, before the change and after it, each followed by tools/hpmk_tccc_card.py and
tools/hpmk_tape_selection.py as usual, and give both to this tool with the model in the mod:

  python tools/hpmk_take_points.py <built before> <built after> <the model in the mod>

In every level of detail, each point the change moved or bound otherwise gets its place and its bone weights as
built after the change, and each normal the change turned is taken over. Everything else of the model is kept
byte for byte. It stops, writing nothing, if a level the change touches is not laid out in the mod's model as in
the two builds (points, faces, normals, selections), or if a point to take over is not, in the mod's model,
where the build before the change has it.

The same for what the fit writes beside the model of the shell as laid, tools/assets/<name>_preview.obj (its
points) and hpmk_shell_outline_sked.npy (its rows): give the three files of that kind.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fit_hpmk_worn as F  # noqa: E402


def bound(lv):
    """The selections of a level that hold a byte for every point and every face (bones and named parts)."""
    size = len(lv["pts"]) + len(lv["faces"])
    return {name: data for name, data in lv["tags"] if not name.startswith("#") and len(data) == size}


def taken(before, after, mine, name=""):
    """One level: mine with the points the change moved taken over. Returns (the level, points taken, normals taken)."""
    if len(before["pts"]) != len(after["pts"]) or len(before["nrm"]) != len(after["nrm"]) or before["faces"] != after["faces"]:
        raise SystemExit("%s: the two builds are not laid out alike" % name)
    a, b = bound(before), bound(after)
    n = len(before["pts"])
    moved = (before["pts"] != after["pts"]).any(axis=1)
    for sel in set(a) | set(b):
        one = np.frombuffer(a.get(sel, bytes(n)), "u1", n)
        other = np.frombuffer(b.get(sel, bytes(n)), "u1", n)
        moved |= one != other
    turned = (before["nrm"] != after["nrm"]).any(axis=1)
    if not moved.any() and not turned.any():
        return mine, 0, 0
    if len(mine["pts"]) != n or len(mine["nrm"]) != len(before["nrm"]) or mine["faces"] != before["faces"]:
        raise SystemExit("%s: the change touches this level, and the mod's model is not laid out as the builds are" % name)
    if (mine["pts"][moved] != before["pts"][moved]).any():
        raise SystemExit("%s: %d of the points to take over are not where the build before the change has them" % (
            name, int((mine["pts"][moved] != before["pts"][moved]).any(axis=1).sum())))
    m = bound(mine)
    if set(b) - set(m):
        raise SystemExit("%s: the mod's model has no selection %s" % (name, sorted(set(b) - set(m))))
    pts, nrm = mine["pts"].copy(), mine["nrm"].copy()
    pts[moved] = after["pts"][moved]
    nrm[turned] = after["nrm"][turned]
    touched = [f for f, (vs, fl, tex, mat) in enumerate(mine["faces"]) if any(moved[v[0]] for v in vs)]
    tags = []
    for sel, data in mine["tags"]:
        if sel in m and sel in b:
            blob = bytearray(data)
            new = np.frombuffer(b[sel], "u1", n)
            for i in np.nonzero(moved)[0]:
                blob[i] = new[i]
            for f in touched:                # (a face is of a selection when all its points are)
                blob[n + f] = 1 if all(blob[v[0]] for v in mine["faces"][f][0]) else 0
            data = bytes(blob)
        tags.append((sel, data))
    return dict(mine, pts=pts, nrm=nrm, tags=tags), int(moved.sum()), int(turned.sum())


def rows_taken(before, after, mine, name):
    """Three lists of rows: mine with the rows that differ between the first two taken from the second."""
    if len(before) != len(after) or len(mine) != len(before):
        raise SystemExit("%s: the three files have not the same count of rows" % name)
    differ = [k for k in range(len(before)) if before[k] != after[k]]
    if any(mine[k] != before[k] for k in differ):
        raise SystemExit("%s: %d of the rows to take over are not as the build before the change has them" % (
            name, sum(mine[k] != before[k] for k in differ)))
    out = list(mine)
    for k in differ:
        out[k] = after[k]
    return out, len(differ)


def main():
    path = sys.argv[3]
    if path.endswith(".obj"):
        files = [Path(p).read_text().splitlines() for p in sys.argv[1:4]]
        points = [[k for k, line in enumerate(lines) if line.startswith("v ")] for lines in files]
        rows, count = rows_taken(*[[lines[k] for k in at] for lines, at in zip(files, points)], Path(path).name)
        for k, row in zip(points[2], rows):
            files[2][k] = row
        Path(path).write_text("\n".join(files[2]) + "\n")
        print("%s: %d points taken over" % (Path(path).name, count))
        return
    if path.endswith(".npy"):
        before, after, mine = (np.load(p) for p in sys.argv[1:4])
        rows, count = rows_taken([r.tobytes() for r in before], [r.tobytes() for r in after], [r.tobytes() for r in mine], Path(path).name)
        differ = [k for k in range(len(before)) if before[k].tobytes() != after[k].tobytes()]
        mine[differ] = after[differ]
        np.save(path, mine)
        print("%s: %d rows taken over" % (Path(path).name, count))
        return
    before, after = (F.read(p) for p in sys.argv[1:3])
    mine = F.read(path)
    if not (len(before) == len(after) == len(mine)) or any(x["res"] != y["res"] or x["res"] != z["res"] for x, y, z in zip(before, after, mine)):
        raise SystemExit("the three models have not the same levels of detail")
    out = []
    for x, y, z in zip(before, after, mine):
        lv, points, normals = taken(x, y, z, "%s, level %g" % (Path(path).name, z["res"]))
        out.append(lv)
        if points or normals:
            print("%s, level %g: %d points and %d normals taken over" % (Path(path).name, z["res"], points, normals))
    F.write(path, out)
    print("wrote", path)


if __name__ == "__main__":
    main()
