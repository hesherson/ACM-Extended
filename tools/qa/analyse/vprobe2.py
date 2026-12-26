"""B437 extras: python vprobe2.py <run folder>
Per scenario and machine, for every tracked thing: biggest frame-to-frame change of movement (step2, mm) and biggest
single-frame move (mm); the casualty in the litter's frame (range, cm); for the carrier parts the frames where the drawn
carrier and the docked Talon moved differently (>12 mm, the B436 hitch)."""
import glob, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import load, track, jerk, sub, mag, dot, cross, yaw, angd
D = sys.argv[1]
def rows(role):
    g = glob.glob(os.path.join(D, role, '*.rpt'))
    return load(g[0]) if g else []
NAMES = {1: 'thing 1', 2: 'thing 2', 3: 'thing 3', 4: 'thing 4'}
LBL = {'B': ['SKED', 'casualty', 'helper'], 'C': ['SKED', 'casualty'], 'D': ['Talon', 'drag helper'], 'G': ['carrier', '-', 'Talon', 'casualty'],
       'F': ['carrier', 'drag helper', 'Talon', 'casualty'], 'H': ['carrier', 'drag helper', 'Talon', 'casualty']}
def rel(tc, tt):
    byt = {r[1]: r[2] for r in tt}; out = []
    for t, tk, c in tc:
        if tk not in byt: continue
        o = byt[tk]; d, u = c[1], c[2]; r = cross(d, u); v = sub(o[0], c[0])
        out.append((t, dot(v, r), dot(v, d), dot(v, u), angd(yaw(o[1]), yaw(d))))
    return out
for who in ('helper', 'watch', 'actor'):
    R = rows(who)
    print('==', who)
    for s in 'BCDGFH':
        rs = [r for r in R if r[0][:1] == s and r[0] not in ('DONE',)]
        if not rs: continue
        line = []
        for k, nm in enumerate(LBL[s], 1):
            if nm == '-': continue
            tr = track(rs, k)
            if len(tr) < 10: continue
            j = jerk(tr)
            st = max(mag(sub(b[2][0], a[2][0])) for a, b in zip(tr, tr[1:])) * 1000
            line.append('%s step2 max %.1f mm (p95 %.1f, >1cm %d) biggest move in a frame %.0f mm' % (nm, j['mx'], j['p95'], j['snaps'], st))
        print(' ', s, len(rs), 'frames;', '; '.join(line))
        lit = 1 if s in 'BC' else 3
        pat = 2 if s in 'BC' else 4
        if s in 'BCGFH':
            rp = rel(track(rs, lit), track(rs, pat))
            if rp:
                rg = [(max(x[i] for x in rp) - min(x[i] for x in rp)) * 100 for i in (1, 2, 3)]
                print('    casualty in the litter frame: range x %.1f y %.1f z %.1f cm, turn %.2f deg' % (rg[0], rg[1], rg[2], max(x[4] for x in rp) - min(x[4] for x in rp)))
        if s in 'FH':
            tc, tt = track(rs, 1), track(rs, 3)
            byt = {r[1]: r for r in tt}; bad = []
            for i in range(1, len(tc)):
                c, pc = tc[i], tc[i - 1]
                if c[1] not in byt or pc[1] not in byt: continue
                dc = math.dist(c[2][0], pc[2][0]); dtl = math.dist(byt[c[1]][2][0], byt[pc[1]][2][0])
                if abs(dc - dtl) > 0.012: bad.append('%.2f (%s) cart %.0f talon %.0f mm' % (c[0], rs[0][0], dc * 1000, dtl * 1000))
            # Talon in the drawn carrier frame, only while docked (within 1.5 m)
            rp = [x for x in rel(tc, tt) if abs(x[1]) < 1.5 and abs(x[2]) < 1.5]
            if rp:
                med = [sorted(v)[len(v) // 2] for v in zip(*[x[1:] for x in rp])]
                apart = sum(1 for x in rp if math.dist(x[1:4], med[:3]) > 0.01 or abs(angd(x[4], med[3])) > 0.5)
                rg = [(max(x[i] for x in rp) - min(x[i] for x in rp)) * 100 for i in (1, 2, 3)]
                print('    Talon in the carrier frame: %d frames, range x %.1f y %.1f z %.1f cm, apart (>1 cm or 0.5 deg) %d; carrier/Talon step mismatch >12 mm: %d %s' % (len(rp), rg[0], rg[1], rg[2], apart, len(bad), bad[:4]))
