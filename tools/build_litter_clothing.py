"""Refit the two ground litters to measured, clothed patient surfaces.

Each *_clothing.npz contains top heights in millimetres from Arma depth
slices, 5 mm across and lengthwise, in that litter's own model frame.
The samples are fatigues, casual clothes, a tactical vest, a plate
carrier and a padded uniform with heavy armour. The SKED also samples the
raised CSAT collar without a vest. Zero denotes open space.
"""
import sys
import numpy as np
from scipy.ndimage import maximum_filter
import build_sked_bare_fit as sked
import build_talon_strap_arcs as talon
import litter_body

ASSETS = sked.straps.ASSETS
UPPER = ("uniform", "light", "plate", "heavy")
LOWER = ("uniform", "padded", "casual")


def profile(data, fit, upper):
    names = ["fatigue", "casual"] if upper else ["casual" if fit == "casual" else "fatigue"]
    if fit == "padded" and upper:
        names.append("padded")
    elif fit in ("padded", "heavy"):
        names.append("heavy")
    if fit in ("light", "plate"):
        names.append(fit)
    top = np.maximum.reduce([data[name] for name in names]) / 1000.
    # Cover a half-pixel registration error at the corners of pouches,
    # and the space between consecutive samples along a sloping sleeve.
    top = maximum_filter(top, size=(3, 3))
    top[top == 0] = np.nan
    return top + (.004 if upper else .002)


def make_sked():
    straps = sked.straps
    source = talon.read_lod0(straps.SOURCE, pattern=True)
    with np.load(ASSETS / "sked_clothing.npz") as data:
        for selection in sked.SPANS:
            upper = selection in ("strap_chest", "strap_belly")
            for fit in (*UPPER, "padded") if upper else LOWER:
                top = profile(data, fit, upper)
                surface = straps.Grid(-.35, -1.10, *top.shape, top=top)
                mesh = sked.build(selection, source, surface)
                path = straps.ROOT / f"sked_{selection}_{fit}.p3d"
                talon.write(path, *mesh)
                print(path.name, flush=True)


def make_talon():
    # Retain the finished buckle, UVs, rolled tails and both pole wraps.
    # Fit a smooth lift to the measured cross section. Keep the buckle
    # and the threaded centre flat and move that entire assembly together.
    from scipy.interpolate import PchipInterpolator
    with np.load(ASSETS / "talon_clothing.npz") as data:
        for band in ("legs", "chest"):
            upper = band == "chest"
            points, normals, faces, _ = talon.read_lod0(talon.ROOT / f"talon_strap_{band}_bare.p3d")
            xyz = np.array(points)[:, :3]
            x, y, z = xyz.T
            for fit in UPPER if upper else LOWER:
                surface = profile(data, fit, upper)
                along = np.arange(surface.shape[1]) * .005 - 1.10
                section = np.nan_to_num(surface[:, (along >= z.min()-.005) & (along <= z.max()+.005)]).max(1)
                # Pull a common upper hull over the full width. Preserve
                # asymmetry where only one side of a vest carries a pouch.
                radius = np.arange(len(section)) * .005 - .35
                limit = .30 if upper else .255
                line = [(r, h) for r, h in zip(radius, section) if h and abs(r)<limit]
                line += [(-limit, .205), (limit, .205)]
                hull = np.array(litter_body.hull(line))
                centre = np.max(np.interp([-.062, 0, .062], *hull.T)) - .289
                stations = np.linspace(.060, limit, 15)
                lifts = []
                for side in (-1, 1):
                    # Native web has two surfaces. Use the visible face of
                    # the taut span, leaving the return below its pole alone.
                    lift = [max(0., centre)]
                    for pos in stations[1:]:
                        roi = (abs(side*x - pos) < .011)
                        stock = y[roi].max(initial=.155) - .005
                        height = np.interp(side*pos, *hull.T)
                        lift.append(max(0., height - stock + (.020 if not upper and pos > .185 else 0.)))
                    # Ease out of the buckle and into the wrapped end.
                    lift[-1] = 0.
                    lift[1:-1] = np.convolve(lift, [.2, .6, .2], mode='valid')
                    lifts.append(lift)
                curve = PchipInterpolator(np.r_[-stations[::-1], stations],
                                          np.r_[lifts[0][::-1], lifts[1]], extrapolate=False)

                def offset(x, y):
                    a = np.clip((y - .15) / .078, 0., 1.)
                    return np.nan_to_num(curve(x)) * a*a*(3-2*a)

                deformed = np.array(points)
                deformed[:, 1] += offset(x, y)
                dx = (offset(x+.0001,y) - offset(x-.0001,y)) / .0002
                dy = (offset(x,y+.0001) - offset(x,y-.0001)) / .0002
                axes, records = [], []
                for corners, flags, tex, mat in faces:
                    out = []
                    for i, j, u, v in corners:
                        nx, ny, nz = normals[j]
                        ny /= 1+dy[i]
                        axis = np.array([nx-ny*dx[i], ny, nz])
                        out.append((i, len(axes), u, v))
                        axes.append(axis / np.linalg.norm(axis))
                    records.append((out, flags, tex, mat))
                dest = talon.ROOT / f"talon_strap_{band}_{fit}.p3d"
                talon.write(dest, [(*p[:3], src[3]) for p, src in zip(deformed, points)], axes, records)
                print(dest.name, flush=True)


if __name__ == "__main__":
    if "sked" in sys.argv or len(sys.argv) == 1:
        make_sked()
    if "talon" in sys.argv or len(sys.argv) == 1:
        make_talon()
