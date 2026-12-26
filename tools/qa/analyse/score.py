"""Score what the watcher client drew against what the actor drew (MPS|F lines), per scenario.
usage: python score.py <run folder>"""
import sys, glob, math, re, statistics as st
from collections import defaultdict

def load(path):
    rows = []
    for line in open(path, encoding='latin-1'):
        i = line.find('MPS|F|')
        if i < 0:
            continue
        parts = line[i:].strip().split('|')
        ph, ts, tk = parts[2], float(parts[3]), float(parts[4])
        objs = []
        for o in parts[5:]:
            if o == '-' or not o:
                objs.append(None)
            else:
                v = [float(x) for x in o.split(',')]
                objs.append((v[0:3], v[3:6], v[6:9]))
        rows.append((ph, ts, tk, objs))
    return rows

def yaw(d):
    return math.degrees(math.atan2(d[0], d[1]))

def angd(a, b):
    return (a - b + 540) % 360 - 180

def sub(a, b): return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def mag(a): return math.sqrt(dot(a, a))

def group(rows):
    g = defaultdict(list)
    for r in rows:
        base = r[0].split('-')[0]
        if base in ('', 'idle', 'DONE'):
            continue
        g[base].append(r)
    return g

def track(rs, k):
    return [(r[1], r[2], r[3][k]) for r in rs if len(r[3]) > k and r[3][k] is not None]

def jerk(tr):
    # second difference of the drawn place (mm) and of the drawn heading (deg), frame to frame
    d2, y2, frozen, moving = [], [], 0, 0
    for i in range(1, len(tr) - 1):
        a, b, c = tr[i-1][2], tr[i][2], tr[i+1][2]
        d2.append(mag([c[0][j] - 2*b[0][j] + a[0][j] for j in range(3)]) * 1000)
        y2.append(abs(angd(angd(yaw(c[1]), yaw(b[1])), angd(yaw(b[1]), yaw(a[1])))))
        step_ab = mag(sub(b[0], a[0])); step_bc = mag(sub(c[0], b[0]))
        if step_ab > 0.004 or step_bc > 0.004:
            moving += 1
            if step_bc < 0.0002:
                frozen += 1
    if not d2:
        return None
    q = lambda v, p: sorted(v)[min(len(v)-1, int(p*len(v)))]
    return dict(p95=q(d2, .95), mx=max(d2), snaps=sum(1 for x in d2 if x > 10), yp95=q(y2, .95), ymx=max(y2), ysnaps=sum(1 for x in y2 if x > 1.0),
                frozen=frozen, moving=moving, n=len(d2))

def interp(tr, t):
    # actor's drawn pose at server time t (linear)
    lo, hi = 0, len(tr) - 1
    if t <= tr[0][0]: return tr[0][2][0]
    if t >= tr[-1][0]: return tr[-1][2][0]
    while hi - lo > 1:
        m = (lo + hi) // 2
        if tr[m][0] <= t: lo = m
        else: hi = m
    a, b = tr[lo], tr[hi]
    f = (t - a[0]) / max(1e-6, b[0] - a[0])
    return [a[2][0][j] + (b[2][0][j] - a[2][0][j]) * f for j in range(3)]

def lag(wt, at):
    best = None
    for k in range(0, 61):
        tau = k * 0.01
        errs = [mag(sub(w[2][0], interp(at, w[0] - tau))) for w in wt]
        m = sum(errs) / len(errs)
        if best is None or m < best[1]:
            best = (tau, m, max(errs))
    e0 = [mag(sub(w[2][0], interp(at, w[0]))) for w in wt]
    return dict(tau=best[0], err=best[1]*100, errmax=best[2]*100, err0=sum(e0)/len(e0)*100)

def rel(tr_c, tr_t):
    # Talon in the carrier's frame, as drawn
    byt = {r[1]: r[2] for r in tr_t}
    xs, ys, zs, yws = [], [], [], []
    for t, tk, c in tr_c:
        if tk not in byt: continue
        tl = byt[tk]
        d, u = c[1], c[2]; r = cross(d, u)
        v = sub(tl[0], c[0])
        xs.append(dot(v, r)); ys.append(dot(v, d)); zs.append(dot(v, u))
        yws.append(angd(yaw(tl[1]), yaw(d)))
    if not xs: return None
    rg = lambda v: (max(v) - min(v)) * 100
    yw0 = yws[0]; yr = [angd(y, yw0) for y in yws]
    return dict(x=rg(xs), y=rg(ys), z=rg(zs), yaw=max(yr) - min(yr), n=len(xs))

def against(rs, k):
    # on the turn-on-the-spot segments: how far the thing turned AGAINST his turn (deg)
    out = []
    segs = defaultdict(list)
    for r in rs:
        if r[0].endswith('-turn'):
            segs[r[0]].append(r)
    for name, s in segs.items():
        s = [r for r in s if r[3][0] is not None and len(r[3]) > k and r[3][k] is not None]
        if len(s) < 3: continue
        sign = 1 if angd(yaw(s[-1][3][0][1]), yaw(s[0][3][0][1])) >= 0 else -1
        y0 = yaw(s[0][3][k][1])
        ex = [angd(yaw(r[3][k][1]), y0) * sign for r in s]
        out.append((name, min(ex), ex[-1]))
    return out

def main(folder):
    A = group(load(glob.glob(folder + '/actor/*.rpt')[0]))
    W = group(load(glob.glob(folder + '/watch/*.rpt')[0]))
    names = {'sked': ['actor', 'SKED', 'dragcarrier'], 'talon': ['actor', 'Talon', 'dragcarrier'], 'cart': ['actor', 'cart', 'dragcarrier', 'cart', 'dockedTalon'],
             'front': ['actor', 'SKED'], 'acecarry': ['actor', 'Talon']}
    for base in ['sked', 'talon', 'cart', 'front', 'acecarry']:
        if base not in W:
            print(base, 'no watcher rows'); continue
        print('==', base, 'watcher frames', len(W[base]), 'actor frames', len(A.get(base, [])))
        for k, nm in enumerate(names[base]):
            if base == 'cart' and k == 3: continue
            wt, at = track(W[base], k), track(A.get(base, []), k)
            if not wt: continue
            jw, ja = jerk(wt), jerk(at)
            lg = lag(wt, at) if at else None
            print('  %-11s watcher: step2 p95 %5.1f mm max %6.1f snaps>1cm %3d | yaw2 p95 %5.2f max %6.2f snaps>1deg %3d | frozen %3d/%3d' % (
                nm, jw['p95'], jw['mx'], jw['snaps'], jw['yp95'], jw['ymx'], jw['ysnaps'], jw['frozen'], jw['moving']))
            if ja:
                print('  %-11s actor  : step2 p95 %5.1f mm max %6.1f snaps>1cm %3d | yaw2 p95 %5.2f max %6.2f snaps>1deg %3d | frozen %3d/%3d' % (
                    '', ja['p95'], ja['mx'], ja['snaps'], ja['yp95'], ja['ymx'], ja['ysnaps'], ja['frozen'], ja['moving']))
            if lg:
                print('  %-11s lag behind the actor %.2f s, then off by %.1f cm mean / %.1f max (with no shift %.1f cm)' % ('', lg['tau'], lg['err'], lg['errmax'], lg['err0']))
        if base == 'cart':
            for who, G in (('watcher', W), ('actor', A)):
                r = rel(track(G[base], 1), track(G[base], 4))
                if r: print('  docked Talon in the cart frame (%s): range x %.1f y %.1f z %.1f cm, yaw %.2f deg (%d frames)' % (who, r['x'], r['y'], r['z'], r['yaw'], r['n']))
        for who, G in (('watcher', W), ('actor', A)):
            ag = against(G[base], 1)
            for name, mn, net in ag:
                print('  turn %s %-18s against the turn at most %5.1f deg, net %6.1f' % (who, name, -mn, net))

if __name__ == '__main__':
    main(sys.argv[1])
