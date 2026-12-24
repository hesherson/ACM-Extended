"""Fit the exposed SKED restraints to the measured litter pose, keeping buckle assemblies rigid."""
import json

import numpy as np

import build_sked_strap_hpmk as straps
import litter_body


def patient_surface(*, separate_thighs=False):
    scan = json.loads(litter_body.SCAN.read_text())
    grid = straps.Grid(-0.35, -1.10, 141, 421)
    xs = grid.x0 + np.arange(grid.nx) * straps.CELL
    zs = grid.z0 + np.arange(grid.nz) * straps.CELL
    stations = scan["stations"]
    along = [station["along"] + straps.PELVIS for station in stations]
    rows = np.full((len(along), len(xs)), np.nan)
    for row, station in zip(rows, stations):
        heights = np.asarray(station["up"])
        valid = np.flatnonzero(heights >= 0)
        if len(valid) < 2:
            continue
        cross = scan["across_first"] + valid * scan["across_step"]
        # A tensioned belt bridges the space between the legs and beside the arms.
        # The shins and insteps reach the fire-geometry surface in this pose.
        # The thigh skin correction would pull the bands through the tops of
        # the lower legs. Include half a scan cell on either side of each hit.
        lower_leg = np.clip((-.23 - station["along"]) / .15, 0, 1)
        contour = []
        for x,h in zip(cross, heights[valid]):
            upper = litter_body.skin(x,h)
            top = (straps.FLOOR + straps.sked_rise_at(station["along"] + straps.PELVIS)
                   + (1-lower_leg)*upper + lower_leg*(h+.004))
            contour.extend([(x-.005,top),(x+.005,top)])
        if separate_thighs:
            # A strap descending between the thighs must see the open crotch.
            top = np.array([h for _, h in contour[::2]])
            row[:] = np.interp(xs, cross, top, left=np.nan, right=np.nan)
            for i in np.flatnonzero(np.diff(valid) > 1):
                row[(xs > cross[i] + .004) & (xs < cross[i + 1] - .004)] = np.nan
            continue
        hull = litter_body.hull(contour)
        left, top = zip(*hull)
        row[:] = np.interp(xs, left, top, left=np.nan, right=np.nan)
    for j, z in enumerate(zs):
        i = np.searchsorted(along, z) - 1
        if 0 <= i < len(rows) - 1:
            t = (z - along[i]) / (along[i + 1] - along[i])
            a, b = rows[i:i + 2]
            grid.top[:, j] = np.where(np.isfinite(a + b), a * (1 - t) + b * t, np.fmax(a, b))
    return grid


def secured_surface():
    """Top of the visible casualty in the loaded pose, sampled in Arma.

    The 5 mm deck grid stores the upper bound of each 4 mm depth slice.
    Zero means open space, including between the thighs.
    """
    with np.load(straps.ASSETS / "sked_secured_profile.npz") as profile:
        height = profile["top_mm"] / 1000.
    height[height == 0] = np.nan
    return straps.Grid(-.35, -1.10, *height.shape, top=height)


class ArmSurface:
    """Visible skin of the secured character, measured from both sides in Arma.

    Each cell records the last 2 mm slice that still exposed the character.
    Coordinates are relative to the SKED. Rows run headward, columns upward.
    """
    def __init__(self):
        profile = json.loads((straps.ASSETS / "sked_arm_profile.json").read_text())
        self.skin = np.array(profile["outer_mm"]) / 1000
        self.step = profile["slice_step"]
        self.z0, self.dz = profile["first_station"], profile["station_step"]
        self.y0, self.dy = profile["first_height"], profile["height_step"]

    def outside(self, side, y, z):
        j = int(round((z - self.z0) / self.dz))
        i = int(round((y - self.y0) / self.dy))
        rows = self.skin[int(side > 0)]
        if 0 <= j < len(rows) and 0 <= i < rows.shape[1]:
            return rows[j, i] + self.step
        return 0.

    def at(self, x, z):
        if abs(x) < .20:
            return None
        j = int(round((z - self.z0) / self.dz))
        rows = self.skin[int(x > 0)]
        if not 0 <= j < len(rows):
            return None
        hits = np.flatnonzero(rows[j] + self.step >= abs(x))
        return self.y0 + (hits[-1] + .5) * self.dy if len(hits) else None

    def fit_outer_run(self, rings):
        # A top-down fit cannot see the outer edge of an elbow on a nearly
        # vertical length of web. Sample both faces across the entire ribbon.
        centres = rings.mean(1)
        side = np.sign(centres[0, 0])
        if side == 0 or abs(centres[0, 0]) < .20:
            return
        shift = np.zeros(len(rings))
        for i, (centre, ring) in enumerate(zip(centres, rings)):
            if side * centre[0] < .20:
                continue
            for a,b in ((ring[0],ring[1]), (ring[3],ring[2])):
                for x,y,z in np.linspace(a,b,7):
                    shift[i] = max(shift[i], self.outside(side,y,z) + .003 - side*x)
        # Bridge local hollows, keeping the sewn end seated at the shell.
        arc = lengths(centres)
        required = shift.copy()
        for i in np.flatnonzero(required):
            spread = np.maximum(0., 1. - abs(arc - arc[i])/.030)
            shift = np.maximum(shift, required[i]*spread*spread)
        rings[:, :, 0] += (side * shift)[:, None]


# Native ribbon rings where the webbing leaves each shell slot (inclusive).
# The U runs all the way around the shell. Only its crosspiece over the shins moves.
# Ordering follows the original layers, from the patient outwards at crossings.
SPANS = {
    "strap_pelvis": [("strap_pelvis", 0, 6, -7)],
    "strap_belly": [("strap_belly", 0, 9, -10)],
    "strap_chest": [("strap_chest", 0, 28, -7), ("strap_chest", 3, 28, -7),
                    ("strap_chest", 6, 9, -10)],
    "strap_knee": [("strap_knee", 0, 9, -10)],
    "strap_feet": [("strap_feet", 2, 9, -10), ("strap_u", 0, 175, 224),
                   ("strap_footcover", 0, 6, 38), ("strap_footcover", 1, 6, 38)],
}


def point_ids(piece):
    return np.array(sorted({v[0] for face in piece for v in face[0]}))


def unit(vector):
    return vector / np.linalg.norm(vector)


def lengths(line):
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]


def frame(tangent, width):
    tangent = unit(tangent)
    normal = unit(np.cross(tangent, width))
    return np.column_stack((tangent, np.cross(normal, tangent), normal))


def taut_span(start, end, width, fractions, surface):
    # A tensioned strap follows the upper hull between the two load-bearing ends.
    # Sample across the whole width so a toe or shoulder under one edge counts.
    horizontal = end - start
    horizontal[1] = 0
    distance = np.linalg.norm(horizontal)
    along = unit(horizontal)
    across = np.cross(along, [0, 1, 0])
    samples = [(0., start[1]), (distance, end[1])]
    for d in np.arange(.0025, distance - .001, .0025):
        centre = start + d * along
        heights = [surface(*p[[0, 2]]) for p in
                   (centre + w * across for w in np.linspace(-width / 2, width / 2, 9))]
        hits = [h for h in heights if h is not None]
        if hits:
            samples.append((d, max(hits) + .0025))
    hull = np.array(litter_body.hull(samples))
    path = start + hull[:, :1] * along
    path[:, 1] = hull[:, 1]
    arc = lengths(path)
    return np.column_stack([np.interp(fractions * arc[-1], arc, axis) for axis in path.T])


class Ribbon:
    def __init__(self, piece, source, first, last):
        self.piece = piece
        self.ids = point_ids(piece).reshape(-1, 4)
        self.original = source[self.ids]
        self.rings = self.original.copy()
        self.centre = self.original.mean(1)
        self.first = first
        self.last = last % len(self.rings)
        self.width = np.linalg.norm(self.original[first, 1] - self.original[first, 0])
        self.attached = []
        self.turns = np.tile(np.eye(3), (len(self.rings), 1, 1))

    def nearest(self, point):
        dist = np.linalg.norm(self.centre - point, axis=1)
        index = dist.argmin()
        return dist[index], index

    def fit_span(self, a, b, surface):
        old = self.centre[a:b + 1]
        dist = lengths(old)
        start, end = self.rings[[a, b]].mean(1)
        new = taut_span(start, end, self.width, dist / dist[-1], surface)
        # Retain the twist into the native slots and bars. Away from those fittings
        # the wide face lies across the load and the narrow edge follows the pull.
        across = unit(np.cross(new[-1] - new[0], [0, 1, 0]))
        native_width = self.original[:, 1] - self.original[:, 0]
        if across @ native_width[(a + b) // 2] < 0:
            across = -across
        for j in range(1, b - a):
            k = a + j
            before = frame(old[j + 1] - old[j - 1], native_width[k])
            after = frame(new[j + 1] - new[j - 1], across)
            turn = after @ before.T
            near = a if dist[j] < dist[-1] / 2 else b
            blend = max(0., 1. - abs(dist[j] - dist[near - a]) / .04)
            if blend:
                # Ease both width and thickness into the fixed ring. Projecting
                # just its width onto the diagonal can fold the edge at the slot.
                left, _, right = np.linalg.svd((1. - blend) * turn + blend * self.turns[near])
                turn = left @ right
            self.turns[k] = turn
            self.rings[k] = new[j] + (self.original[k] - old[j]) @ self.turns[k].T

    def fit(self, source, surface):
        halves = [c for c in self.attached if len(c) in (120, 128)]
        if sorted(map(len, halves)) != [120, 128]:
            raise ValueError("Expected the two native buckle bodies on each ribbon")
        bodies = source[np.concatenate([point_ids(c) for c in halves])]
        seats = [self.nearest(p)[1] for p in bodies]
        self.lo, self.hi = lo, hi = min(seats), max(seats)
        self.fit_span(self.first, self.last, surface)
        # Keep both halves, the webbing threaded through them, their bars and face
        # plates in one rigid frame. Only the spans outside these bars can take up slack.
        mid = (lo + hi) // 2
        width = self.original[mid, 1] - self.original[mid, 0]
        new = self.rings.mean(1)
        rotation = frame(new[hi] - new[lo], self.rings[mid, 1] - self.rings[mid, 0]) @ frame(
            self.centre[hi] - self.centre[lo], width).T
        self.turns[lo:hi + 1] = rotation
        seat = new[mid] + (self.original[lo:hi + 1] - self.centre[mid]) @ rotation.T
        hardware = new[mid] + (bodies - self.centre[mid]) @ rotation.T
        clearance = [p[1] - h for p in np.vstack((seat.reshape(-1, 3), hardware))
                     if (h := surface(p[0], p[2])) is not None]
        seat[:, :, 1] += max(0., .003 - min(clearance, default=1.))
        self.rings[lo:hi + 1] = seat
        self.fit_span(self.first, lo, surface)
        self.fit_span(hi, self.last, surface)

    def fit_shoulder(self, surface):
        # The standing end comes from behind the shoulder blade, turns over
        # the deltoid and runs diagonally into the opposite chest buckle.
        a, b = 4, self.lo
        start, buckle = self.rings[[a,b]].mean(1)
        side = np.sign(start[0])
        shoulder_x, station = side * .137, .562
        heights = [surface(x, station) for x in np.linspace(
            shoulder_x - self.width / 2, shoulder_x + self.width / 2, 11)]
        shoulder = np.array([shoulder_x, max(h for h in heights if h is not None) + .0025, station])
        top = taut_span(shoulder,buckle,self.width,np.linspace(0,1,90),surface)
        shoulder = top[0]
        tangent = unit(top[1]-shoulder)
        def curve(a,b,c,d):
            t = np.linspace(0,1,32)[:,None]
            return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
        edge = np.array([side*.171,.068,.615])
        along = np.array([0.,1.,.10])
        lower = curve(start, start+[side*.057,0,.004], edge-.067*along, edge)
        turn = curve(edge,edge+.062*along,shoulder-.043*tangent,shoulder)
        line = np.vstack((lower,turn[1:],top[1:]))
        arc = lengths(line)
        t = np.linspace(0,arc[-1],b-a+1)
        centres = np.column_stack([np.interp(t,arc,col) for col in line.T])
        # Transport the native cross section around the bend. Twist gradually
        # towards the actual web direction at the rigid buckle.
        widths = [unit(self.rings[a,1]-self.rings[a,0])]
        tangents = np.array([unit(v) for v in np.gradient(centres,axis=0)])
        for direction in tangents[1:]:
            widths.append(unit(widths[-1] - direction*(widths[-1] @ direction)))
        dest = unit(self.rings[b,1]-self.rings[b,0])
        target = unit(dest-tangents[-1]*(dest@tangents[-1]))
        twist = np.arctan2(tangents[-1] @ np.cross(widths[-1],target), widths[-1] @ target)
        for j in range(1,b-a):
            k = a+j
            tangent, width = tangents[j], widths[j]
            u = j/(b-a)
            angle = twist*u*u*(3-2*u)
            across = width*np.cos(angle)+np.cross(tangent,width)*np.sin(angle)
            before = frame(self.centre[k+1]-self.centre[k-1],self.original[k,1]-self.original[k,0])
            rotation = frame(tangent,across) @ before.T
            self.turns[k] = rotation
            self.rings[k] = centres[j]+(self.original[k]-self.centre[k]) @ rotation.T

    def attached_geometry(self, piece, coords):
        new = self.rings.mean(1)
        ids = point_ids(piece)
        _, k = self.nearest(coords[ids].mean(0))
        # Native stitch patches sit on the strap beyond the metalwork.
        # Every other part of the clasp moves with its two axles.
        if len(piece) != 1 and (len(piece) != 6 or self.lo - 2 <= k <= self.hi + 2):
            k = (self.lo + self.hi) // 2
        turn = self.turns[k]
        return ids, new[k] + (coords[ids] - self.centre[k]) @ turn.T, turn


def shell_surfaces(xyz, records):
    # The lip curls back over the sidewall. Only the lower panel can carry
    # the under-thigh return. The full panel is used to seat the outer tabs.
    triangles = [[v[0][0], v[j][0], v[j+1][0]] for v, _, tex, _ in records if b"hdpe" in tex
                 for j in range(1, len(v)-1)]
    panel = xyz[triangles]
    lower = np.array(triangles)[panel[:, :, 1].max(1) < .062]
    floor = straps.Grid.of_mesh(xyz, lower, -.30, .30, -.32, .02)
    return panel, floor


def tab_contact(point, panel):
    # Closest point on the local HDPE faces, including their boundary edges.
    near = panel[(panel.min(1) < point+.025).all(1) & (panel.max(1) > point-.025).all(1)]
    a, b, c = near.transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    projected = point - np.sum((point-a)*normal, axis=1)[:, None]*normal
    inside = np.ones(len(a), bool)
    candidates = []
    for start, end in ((a,b), (b,c), (c,a)):
        edge = end-start
        t = np.sum((point-start)*edge, axis=1)/np.maximum(np.sum(edge*edge, axis=1), 1e-14)
        candidates.extend(start + np.clip(t, 0., 1.)[:, None]*edge)
        inside &= np.sum(np.cross(edge, projected-start)*normal, axis=1) >= 0.
    candidates.extend(projected[inside])
    return min(candidates, key=lambda p: np.linalg.norm(p-point))


def under_thigh(rings, tab, floor):
    """Continue the inner leg of a thigh loop over the deck back to its sewn tab."""
    tip = rings[0].mean(0)
    side = np.sign(tip[0])
    # Turn beneath the inner thigh with a quarter circle, then follow the
    # deck outwards. Broad faces stay parallel to the shell under load.
    radius = .016
    deck_y = floor.at(tip[0], tip[2]) + .0015
    path = [tip]
    for angle in np.linspace(0., np.pi/2, 9):
        path.append(tip + [side*radius*(1-np.cos(angle)),
                           deck_y+radius*(1-np.sin(angle))-tip[1], 0.])
    start = path[-1]
    seat = tab[0].mean(0)
    for t in np.linspace(0., 1., 33)[1:-1]:
        x = start[0] + t*(seat[0]-start[0])
        z = start[2] + (t*t*(3.-2.*t))*(seat[2]-start[2])
        y = floor.at(x, z)
        if y is None:
            raise ValueError("Thigh return missed the lower shell")
        path.append(np.array([x, y+.0015, z]))
    # The return overlaps the running end through both native stitch rows.
    # Place it one web thickness behind the stitched face.
    for ring in tab:
        path.append(ring.mean(0) + side*np.array([.0018, 0., 0.]))
    path = np.array(path)
    width = unit(rings[0, 1]-rings[0, 0])
    def axes(tangent):
        return frame(tangent, width)
    first = axes(path[1]-path[0])
    offsets = rings[0]-tip
    added = []
    for j in range(1, len(path)):
        orientation = axes(path[min(j+1, len(path)-1)]-path[j-1])
        added.append(path[j] + offsets @ (orientation @ first.T).T)
    return np.concatenate((added[::-1], rings))


def thigh_ribbons(piece, xyz, patient, side_rail):
    # Split the native tan belt into the two thigh loops. Keep the shell slots
    # at their true height, and turn the two inner ends down into the scanned gap.
    ids = point_ids(piece).reshape(-1, 4)
    middle = len(ids) // 2
    ribbons = []
    for side, section in ((-1, slice(0, middle)), (1, slice(middle, None))):
        stations = ids[section]
        start, stop = section.indices(len(ids))[:2]
        faces = piece[4*start:4*(stop-1)]
        ribbon = Ribbon(faces, xyz, 6 if side < 0 else 5, -6 if side < 0 else -7)
        outer = 0 if side < 0 else -1
        seat = ribbon.rings[outer].mean(0)
        # The load-bearing joint is sewn to the longitudinal harness inside the shell.
        # Seat the whole overlap against its inward face, staying within the selvages.
        rail = side_rail[np.sign(side_rail.mean(1)[:,0]) == side]
        station = rail[np.argmin(abs(rail.mean(1)[:,2]-seat[2]))]
        inside = sorted(station, key=lambda p: side*p[0])[:2]
        lower, upper = sorted(inside, key=lambda p: p[1])
        for j, fraction in enumerate((.12,.40,.70,.90)):
            k = j if side < 0 else len(stations)-1-j
            contact = lower + fraction*(upper-lower)
            contact[0] -= side*.0010
            contact[2] = seat[2]
            ribbon.rings[k] += contact-ribbon.rings[k].mean(0)
        widths = [.034, .022, .014, .008, .003, .0025]
        heights = []
        for x in widths[:-1]:
            values = [patient.at(side*x, z) for z in np.linspace(-.285, -.239, 11)]
            heights.append(max((v for v in values if v is not None), default=.09) + .005)
        heights[-1] = min(heights[-1], .085)
        centres = np.array([[side*x, y, -.262] for x, y in zip(widths, heights + [.032])])
        inner = np.arange(len(stations)-6, len(stations)) if side < 0 else np.arange(5, -1, -1)
        for j, k in enumerate(inner):
            native = ribbon.original[k]
            tangent = centres[min(5, j+1)] - centres[max(0, j-1)]
            before = frame(ribbon.centre[min(k+1, len(stations)-1)] - ribbon.centre[max(0, k-1)],
                           native[1] - native[0])
            after = frame(-side*tangent, [0., 0., 1.])
            ribbon.turns[k] = after @ before.T
            ribbon.rings[k] = centres[j] + (native - ribbon.centre[k]) @ ribbon.turns[k].T
        ribbons.append(ribbon)
    return ribbons


def unfold_stock(rings):
    # The source folds some rings in place while turning into a slot. A wide
    # edge then doubles back through the previous face. Span that turn from the
    # adjacent rings; keep the ends of the fixing and of the feed exactly seated.
    def folded(a, d):
        b, c = np.roll(a, -1, axis=-2), np.roll(d, -1, axis=-2)
        first = np.cross(b-a, c-a)
        second = np.cross(c-a, d-a)
        return (np.sum(first*second, axis=-1) < -1e-18).sum(axis=-1)

    stock = list(rings)
    while len(stock) > 2:
        q = np.array(stock)
        bad = np.flatnonzero(folded(q[:-1], q[1:]))
        if not len(bad):
            break
        i = bad[0]
        candidates = [j for j in (i, i+1) if 0 < j < len(stock)-1]

        def cost(j):
            previous, current, following = q[j-1:j+2].mean(1)
            chord = following-previous
            t = np.clip((current-previous) @ chord / (chord @ chord), 0., 1.)
            error = np.linalg.norm(current-previous-t*chord)
            return folded(q[j-1], q[j+1]), np.linalg.norm(chord), error

        remove = min(candidates, key=cost)
        if cost(remove)[1] > .04:
            raise ValueError(f"Excessive change at native shell fixing {q[i].mean(0)}")
        del stock[remove]
    return np.array(stock)


def threaded_halves(ribbon, xyz, take_up):
    """A continuous closed strip from each fixing, round its bar, back onto itself."""
    centre = ribbon.rings.mean(1)
    distance = lengths(centre)
    wraps = [c for c in ribbon.attached if b"web" in c[0][2] and len(c) == 18]
    bars = [c for c in ribbon.attached if len(c) == 20]
    tail = [c for c in ribbon.attached if b"web" in c[0][2] and len(c) > 18]
    if len(wraps) != 2 or len(bars) != 2 or len(tail) > 1:
        raise ValueError("Expected one native wrap and axle per buckle half")
    bars.sort(key=lambda c: ribbon.nearest(xyz[point_ids(c)].mean(0))[1])
    mid = (ribbon.lo + ribbon.hi) // 2
    rotation = ribbon.turns[mid]
    tail_bar = None
    if tail:
        stock = xyz[point_ids(tail[0])].reshape(-1, 4, 3).mean(1)
        tail_bar = min(bars, key=lambda c: np.linalg.norm(stock - xyz[point_ids(c)].mean(0), axis=1).min())

    for right, bar in enumerate(bars):
        bar_points = xyz[point_ids(bar)]
        axis_centre = bar_points.mean(0)
        wrap = min(wraps, key=lambda c: np.linalg.norm(xyz[point_ids(c)].mean(0) - axis_centre))
        wrap_rings = xyz[point_ids(wrap)].reshape(-1, 4, 3)
        offsets = bar_points - axis_centre
        width_dir = np.linalg.svd(offsets, full_matrices=False)[2][0]
        axle_radius = np.linalg.norm(offsets - np.outer(offsets @ width_dir, width_dir), axis=1).max()
        bar_centre = centre[mid] + rotation @ (axis_centre - ribbon.centre[mid])
        k = ribbon.nearest(axis_centre)[1]
        # Orient both runs from their shell fixing toward the hardware.
        sign = -1 if right else 1
        order = [1, 0, 3, 2] if right else [0, 1, 2, 3]
        width = rotation @ width_dir
        if width @ (ribbon.rings[k, order[1]] - ribbon.rings[k, order[0]]) < 0:
            width = -width
        along = sign * (centre[k + 1] - centre[k - 1])
        tangent = unit(along - (along @ width) * width)
        up = unit(np.cross(width, tangent))
        if up[1] < 0:
            up = -up
        thickness = np.linalg.norm(wrap_rings[2, 2] - wrap_rings[2, 1])
        breadth = np.linalg.norm(wrap_rings[2, 1] - wrap_rings[2, 0])
        radius = axle_radius + thickness/2 + .0001

        def ring(at, across, normal):
            edge = across * breadth / 2
            skin = normal * thickness / 2
            return np.array([at-edge-skin, at+edge-skin, at+edge+skin, at-edge+skin])

        # Select a station outside the frame, then lead smoothly into the underside of the bar.
        bar_s = distance[k] + (bar_centre - centre[k]) @ (sign*tangent)
        feed = np.argmin(abs(distance - (bar_s - sign*.035)))
        prefix = ribbon.rings[feed:, order, :][::-1] if right else ribbon.rings[:feed+1, order, :]
        # The long shin strap turns through two eyelets before continuing
        # along the sides. Keep the actual stock ring in each eyelet.
        if len(ribbon.centre) == 400:
            # Keep the finished side rails, including their sewn ends and all
            # four eyelets. Only the span from the sidewall to the shin refits.
            with np.load(straps.ASSETS / "sked_sewn_rails.npz") as rails:
                rail = rails["right" if right else "left"]
            station = np.linalg.norm(prefix.mean(1)-rail[-1].mean(0), axis=1).argmin()
            if np.linalg.norm(prefix[station].mean(0)-rail[-1].mean(0)) > .001:
                raise ValueError("Shin strap missed the end of the sewn rail")
            join = np.concatenate((rail[-1:], prefix[station+1:]))
            prefix = np.concatenate((rail[:-1], unfold_stock(join)))
        else:
            prefix = unfold_stock(prefix)
        rings = list(prefix)
        inlet = bar_centre - radius * up
        start = prefix[-1].mean(0)
        lead = np.linalg.norm(inlet - start) / 3
        control1 = start + lead * unit(start - prefix[-2].mean(0))
        control2 = inlet - lead * tangent
        for t in (.25, .5, .75):
            u = 1 - t
            pos = u**3*start + 3*u*u*t*control1 + 3*u*t*t*control2 + t**3*inlet
            rings.append((1-t)*(prefix[-1]-start) + t*(ring(inlet, width, up)-inlet) + pos)
        for angle in np.linspace(0, np.pi, 13):
            normal = np.cos(angle)*up - np.sin(angle)*tangent
            rings.append(ring(bar_centre - radius*normal, width, normal))

        # The return leaves the other tangent of the same axle. Lay the overlap
        # on the feed itself, including its curved approach to the bar.
        feed_rings = np.array(rings[:-12])[::-1]
        feed_centres = feed_rings.mean(1)
        away = lengths(feed_centres)
        adjust = bar is tail_bar
        # For diagonal pairs prefer the longer side, away from the shell.
        if tail_bar is None:
            adjust = right == (distance[-1]-distance[mid] > distance[mid])
        tail_length = min(take_up,away[-1]-.008) if adjust else .035
        for d in np.linspace(0., tail_length, int(np.ceil(tail_length/.006))+1)[1:]:
            j = np.searchsorted(away, d).clip(1, len(away)-1)
            t = (d-away[j-1]) / (away[j]-away[j-1])
            support = (1-t)*feed_rings[j-1] + t*feed_rings[j]
            normal = unit(support[2] - support[1])
            # At the axle the two runs are its diameter apart. Past the
            # frame the returning web lies one thickness above the feed.
            blend = np.clip(d / .027, 0., 1.)
            blend = blend*blend*(3.-2.*blend)
            gap = (1-blend)*2*radius + blend*(thickness + .00045)
            back = support[[3, 2, 1, 0]] + normal*gap
            if adjust:
                # The heat-cut end lifts and slews off the feed. The stitched
                # overlap on the fixed half stays flush.
                a = d/tail_length
                side = (1. if right else -1.)
                tip = np.clip((a-.69)/.31,0,1)
                lift = .004*np.sin(a*np.pi*1.7)**2*a + .004*tip**2
                back += normal*lift + width*side*.011*a**2
                back += np.outer([-1,1,1,-1],normal)*.003*tip
            rings.append(back)
        if adjust:
            ribbon.adjustable=right
        yield np.array(rings), right


def emit_web(rings, ribbon, right, point_flags, vertices, normals, faces):
    import sked_web_finish as seal
    if right==ribbon.adjustable:
        rings=seal.sealed(rings)
    # Use the actual unwrapped templates for both broad faces and the two
    # selvedges. The native plate has black and tan in separate U islands.
    base = len(vertices)
    vertices.extend([(*p, point_flags) for p in rings.reshape(-1, 3)])
    native = ribbon.piece
    first = native[0][0]
    # Short slot folds make the first step a poor density reference.
    native_v = np.array([[v[3] for v in native[4*j][0]] for j in range(len(ribbon.ids)-1)])
    density = np.median((native_v[:, 2] - native_v[:, 1]) / np.diff(lengths(ribbon.centre)))
    v0 = native_v[-1, 2] if right else first[0][3]
    along = v0 + (-density if right else density)*lengths(rings.mean(1))
    for k in range(len(rings)-1):
        for j, (i0, i1) in enumerate(((0, 1), (2, 3), (1, 2), (3, 0))):
            template, flags, tex, mat = native[j]
            us = [v[2] for v in template]
            if right:
                us = [us[1], us[0], us[3], us[2]]
            idx = [4*k+i0, 4*k+i1, 4*(k+1)+i1, 4*(k+1)+i0]
            normal = unit(straps.geometric(rings.reshape(-1, 3)[idx]))
            verts = [(base+i, len(normals), u, along[i//4]) for i, u in zip(idx, us)]
            normals.append(normal)
            faces.append((verts, flags, tex, mat))
    for k, order in ((0, [3, 2, 1, 0]), (len(rings)-1, [0, 1, 2, 3])):
        n = len(normals)
        normals.append(unit(straps.geometric(rings[k, order])))
        u = .25 if first[0][2] < .5 else .75
        faces.append(([(base+4*k+i, n, u, .5) for i in order], *native[0][1:]))

    if right==ribbon.adjustable:
        seal.finish(faces,first[0][2]>.5)


def sew_thigh_tab(rings, point_flags, vertices, normals, faces):
    """Three bar tacks across the overlap with the vertical harness."""
    inward = -np.sign(rings[0,:,0].mean())
    for k in range(3):
        patch = []
        for fraction, width_fraction in ((.30,.06),(.30,.94),(.65,.94),(.65,.06)):
            cross = (1-fraction)*rings[k] + fraction*rings[k+1]
            top = cross[:2] if inward*cross[0,0] > inward*cross[3,0] else cross[[3,2]]
            point = top[0]+width_fraction*(top[1]-top[0])
            point[0] += inward*.00025
            patch.append(point)
        normal = unit(straps.geometric(patch))
        if normal[0]*inward < 0:
            normal = -normal
        base = len(vertices)
        vertices.extend([(*p,point_flags) for p in patch])
        # Arma front faces are wound clockwise against the supplied normal.
        order = [0,1,2,3] if straps.geometric(patch) @ normal < 0 else [3,2,1,0]
        uv = [(.375,.5),(.5,.5),(.5,.625),(.375,.625)]
        faces.append(([(base+i,len(normals),*uv[i]) for i in order],0,rb"acme_sked\data\seam_ca.paa",b""))
        normals.append(-normal)


def seat_stitches(points, halves):
    """Place the native stitch decal on the exposed face of its threaded web."""
    mid = points.mean(0)
    # The higher of two overlapping runs carries the visible stitches.
    query = mid + np.array([0., .009, 0.])
    candidates = []
    for rings, _ in halves:
        centres = rings.mean(1)
        edges = np.diff(centres, axis=0)
        t = np.clip(np.sum((query - centres[:-1])*edges, axis=1) /
                    np.sum(edges*edges, axis=1), 0., 1.)
        nearest = centres[:-1] + t[:, None]*edges
        distances = np.linalg.norm(query - nearest, axis=1)
        k = distances.argmin()
        candidates.append((distances[k], rings, k, t[k]))
    _, rings, k, t = min(candidates, key=lambda item: item[0])
    edge = rings[k+1].mean(0) - rings[k].mean(0)
    across = unit(rings[k, 1] - rings[k, 0])
    samples = []
    for point in points:
        station = t + (point-mid) @ unit(edge) / np.linalg.norm(edge)
        j = k
        if station < 0 and j > 0:
            j -= 1
            station = 1 + station*np.linalg.norm(edge)/np.linalg.norm(rings[j+1].mean(0)-rings[j].mean(0))
        elif station > 1 and j+2 < len(rings):
            j += 1
            station = (station-1)*np.linalg.norm(edge)/np.linalg.norm(rings[j+1].mean(0)-rings[j].mean(0))
        cross = rings[j] + np.clip(station, 0., 1.)*(rings[j+1]-rings[j])
        normal = unit(cross[2] - cross[1])
        if normal[1] < 0:
            normal = -normal
        width = cross[1] - cross[0]
        offset = np.clip((point-mid) @ across / np.linalg.norm(width), -.48, .48)
        thickness = np.linalg.norm(cross[2] - cross[1])
        samples.append(cross.mean(0) + offset*width + (.5*thickness+.00025)*normal)
    return np.array(samples)


def chest_lead(height):
    """Let the band leave the fixed side eyes on an incline towards the head."""
    t = np.clip((height - .030) / .165, 0., 1.)
    return .076 * (1. - (1. - t)**2)


def build(selection, source, patient):
    points, normals, records, selections = source
    xyz = np.asarray(points)[:, :3]
    pieces = {}
    ribbons = []
    for name, component, first, last in SPANS[selection]:
        if name not in pieces:
            pieces[name] = straps.components([f for f in records if all(v[0] in selections[name] for v in f[0])])
        band = pieces[name][component]
        if name == "strap_pelvis":
            panel, floor = shell_surfaces(xyz, records)
            rail_faces = [f for f in records if all(v[0] in selections["strap_u"] for v in f[0])]
            rail = max(straps.components(rail_faces),key=len)
            ribbons.extend(thigh_ribbons(band, xyz, patient, xyz[point_ids(rail)].reshape(-1,4,3)))
        else:
            ribbons.append(Ribbon(band, xyz, first, last))
    web = {id(pieces[name][i]) for name, i, _, _ in SPANS[selection]}
    for group in pieces.values():
        for piece in group:
            if id(piece) not in web:
                centre = xyz[point_ids(piece)].mean(0)
                min(ribbons, key=lambda r: r.nearest(centre)[0]).attached.append(piece)

    grids = [patient]
    vertices, axes, faces = [], [], []

    def surface(x, z):
        return max((h for g in grids if (h := g.at(x, z)) is not None), default=None)

    arms = ArmSurface() if selection in ("strap_chest", "strap_belly") else None
    if arms is not None:
        grids.append(arms)

    for ribbon in ribbons:
        chest_band = selection == "strap_chest" and ribbon.first == 9
        def support(x, z):
            height = surface(x, z)
            if selection == "strap_pelvis" and height is not None:
                # Preserve finger clearance where the thigh loop passes the hand.
                height += .0055 * np.clip((abs(x) - .17) / .035, 0., 1.)
            if selection=="strap_feet" and ribbon.first==6 and height is not None:
                # The visible toes project past the scan at the instep.
                height += .008*np.exp(-((z+.891)/.049)**2)
            if chest_band and height is not None:
                height = surface(x, z + chest_lead(height))
            return height
        ribbon.fit(xyz, support)
        if selection == "strap_chest" and ribbon.first == 28:
            ribbon.fit_shoulder(surface)
        first_face = len(faces)
        # Length available past the adjustment bar on each closed run.
        take_up = {"strap_pelvis":.105,"strap_knee":.175,"strap_belly":.192,
                   "strap_chest":.177 if chest_band else .116,
                   "strap_feet":.104 if ribbon.first==6 else .146}[selection]
        halves = list(threaded_halves(ribbon, xyz, take_up))
        if chest_band:
            # Route both leaves and the rigid clip in the same frame before
            # measuring the UV length round the buckle.
            for rings, _ in halves:
                rings[:, :, 2] += chest_lead(rings.mean(1)[:, 1])[:, None]
        for rings, right in halves:
            if arms is not None:
                arms.fit_outer_run(rings)
            if selection == "strap_pelvis" and abs(rings[0, :, 0].mean()) < .02:
                tab = ribbon.rings[:3] if ribbon.centre[0, 0] < -.2 else ribbon.rings[:-4:-1]
                rings = under_thigh(rings, tab, floor)
            flags = points[ribbon.ids[0, 0]][3]
            emit_web(rings, ribbon, right, flags, vertices, axes, faces)
            if selection == "strap_pelvis" and abs(rings[0,:,0].mean()) > .20:
                sew_thigh_tab(rings, flags, vertices, axes, faces)
        for piece in ribbon.attached:
            if b"web" in piece[0][2]:
                continue  # already threaded round the actual axles
            mapped = {}
            ids, new, rotation = ribbon.attached_geometry(piece, xyz)
            if chest_band:
                new[:, 2] += chest_lead(new[:, 1].mean())
            if len(piece) == 1:
                new = seat_stitches(new, halves)
            for i, pos in zip(ids, new):
                mapped[i] = len(vertices)
                vertices.append((*pos, points[i][3]))
            for corners, flags, tex, mat in piece:
                out = []
                for i, n, u, v in corners:
                    out.append((mapped[i], len(axes), u, v))
                    axes.append(rotation @ normals[n])
                faces.append((out, flags, tex, mat))
        triangles = [[c[0][0], c[j][0], c[j+1][0]] for c, *_ in faces[first_face:]
                     for j in range(1, len(c)-1)]
        grids.append(straps.Grid.of_mesh(np.asarray(vertices)[:, :3], np.array(triangles),
                                         -.35, .35, -1.1, 1.0))
    return vertices, axes, faces


def main():
    source = straps.talon.read_lod0(straps.SOURCE, pattern=True)
    surface = secured_surface()
    for selection in SPANS:
        vertices, axes, faces = build(selection, source, surface)
        path = straps.ROOT / f"sked_{selection}_bare.p3d"
        straps.talon.write(path, vertices, axes, faces)
        print(path.name, len(vertices), "points,", len(faces), "faces")


if __name__ == "__main__":
    main()
