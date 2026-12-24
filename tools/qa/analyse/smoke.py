"""v1.4.1.2 MP smoke analyser.  python smoke.py <run folder> [phase prefixes for jerk...]

Per run: the CASE verdicts (actor RPT), script errors in every RPT, entities created by clients (server ECRE),
server FPS and casualty animation changes per second (SRATE) per phase, the observer's (watch) frame jerk per phase
and tracked thing (p95 of the frame-to-frame change of movement, mm; biggest one-frame step, mm), casualty juts in
the litter's own axes, and unit drift on a litter (DEV)."""
import glob, math, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import load, jerk, sub, mag, yaw, angd

D = sys.argv[1].rstrip('/\\')
def rpts(role):
    return sorted(glob.glob(os.path.join(D, role, '*.rpt')), key=os.path.getmtime)
def lines(path):
    return open(path, encoding='latin-1').read().splitlines()
out = []
def p(s=''):
    out.append(s); print(s)

p('# ' + os.path.basename(D))
# ---- verdicts
for r in rpts('actor'):
    for l in lines(r):
        i = l.find('MPS|CASE|')
        if i >= 0:
            f = l[i:].split('|', 4)
            p('CASE %-26s %-4s %s' % (f[2], f[3], f[4] if len(f) > 4 else ''))
# ---- errors
p('\n## script errors')
for role in ('server', 'actor', 'helper', 'watch'):
    for r in rpts(role):
        ls = lines(r)
        errs = [i for i, l in enumerate(ls) if 'Error in expression' in l or re.search(r'\bError (Undefined|Type|Generic|Missing|Zero|Foreign|Params|Local)', l)]
        files = defaultdict(int)
        for i, l in enumerate(ls):
            m = re.search(r'File (\S+?\.sqf)\.*, line (\d+)', l)
            if m and any(abs(i - e) < 12 for e in errs):
                files[m.group(1) + ':' + m.group(2)] += 1
        n = sum(1 for l in ls if 'Error in expression' in l)
        p('%-7s %-40s errors %d %s' % (role, os.path.basename(r), n, dict(files) if files else ''))
# ---- server: client-created, fps, anim rate
srv = []
for r in rpts('server'):
    srv += lines(r)
ecre = [l[l.find('MPS|ECRE|'):] for l in srv if 'MPS|ECRE|' in l]
p('\n## entities created by clients: %d' % len(ecre))
for e in ecre[:30]:
    p('  ' + e)
fps = defaultdict(list); rate = defaultdict(lambda: [0, 0, 0, 0, 0]); counts = {}
for l in srv:
    i = l.find('MPS|SRV|')
    if i >= 0:
        f = l[i:].split('|')
        fps[f[-1]].append(float(f[3])); counts[f[-1]] = '|'.join(f[5:-1])
    i = l.find('MPS|SRATE|')
    if i >= 0:
        f = l[i:].split('|')
        v = [int(x) for x in f[4].strip('[]').split(',')]
        a = rate[f[3]]
        for k in range(min(4, len(v))): a[k] += v[k]
        a[4] += 1
p('\n## server per phase: fps median/min, casualty anim changes per s [p1,p2,p3], counts at the end')
for ph in sorted(set(fps) | set(rate), key=lambda x: (x == '', x)):
    f = sorted(fps.get(ph, [0]))
    a = rate.get(ph, [0, 0, 0, 0, 1])
    p('%-14s fps %5.1f/%5.1f  anim/s %s  n %3d  %s' % (ph, f[len(f)//2], f[0], ['%.2f' % (a[k] / max(1, a[4])) for k in range(4)], a[4], counts.get(ph, '')))
# ---- observer jerk per phase
def jtab(role):
    rs = []
    for r in rpts(role):
        rs += load(r)
    byph = defaultdict(list)
    for r in rs:
        byph[r[0]].append(r)
    return byph
for role in ('watch', 'helper'):
    byph = jtab(role)
    if not byph: continue
    p('\n## %s: per phase, per tracked thing (0 = actor): p95 jerk mm / max jerk mm / max one-frame step mm, frames' % role)
    for ph in sorted(byph):
        rs = byph[ph]
        cols = []
        n = max(len(r[3]) for r in rs)
        for k in range(n - 1):
            tr = [(r[1], r[2], r[3][k]) for r in rs if len(r[3]) > k and r[3][k] is not None]
            if len(tr) < 5: cols.append('-'); continue
            j = jerk(tr)
            step = max(mag(sub(tr[i][2][0], tr[i-1][2][0])) for i in range(1, len(tr))) * 1000
            cols.append('%d:%.1f/%.0f/%.0f' % (k, j['p95'], j['mx'], step))
        p('%-16s n %4d  %s' % (ph, len(rs), '  '.join(cols)))
# ---- casualty juts in the litter's axes (casualty = thing 1, litter = thing 2 in hold phases)
def juts(role, ph, ci, li):
    rs = [r for r in jtab(role).get(ph, []) if len(r[3]) > max(ci, li) and r[3][ci] and r[3][li]]
    if len(rs) < 12: return None
    pts = []
    for r in rs:
        L, C = r[3][li], r[3][ci]
        d = L[1]; u = L[2]; s = [d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0]]
        v = sub(C[0], L[0])
        pts.append((sum(a*b for a, b in zip(v, s)), sum(a*b for a, b in zip(v, d)), sum(a*b for a, b in zip(v, u))))
    bad = 0; worst = 0
    for i in range(5, len(pts) - 5):
        nb = pts[i-5:i] + pts[i+1:i+6]
        med = [sorted(x[k] for x in nb)[5] for k in range(3)]
        dev = math.sqrt(sum((pts[i][k] - med[k])**2 for k in range(3))) * 1000
        worst = max(worst, dev)
        if dev > 10: bad += 1
    ups = [abs(r[3][ci][2][2]) for r in rs]
    return bad, worst, len(pts)
# Which logged thing is the Talon in a carrier phase: the first one that rides 0.5 to 1.1 m over the carrier (thing 1). Some
# missions log the drag point between them, which steps at the server's rate and is not drawn.
def talon(role, ph):
    rs = [r for r in jtab(role).get(ph, []) if len(r[3]) > 2 and r[3][1]]
    for i in range(2, 6):
        up = sorted(r[3][i][0][2] - r[3][1][0][2] for r in rs if len(r[3]) > i and r[3][i])
        if up and 0.5 < up[len(up) // 2] < 1.1: return i
    return 2
p('\n## casualty in the litter axes (watch): frames > 10 mm off the local median, worst mm')
for ph in sorted(jtab('watch')):
    if ph.endswith('hold') or ph.endswith('on') or ph.startswith('C') or ph.startswith('F'):
        t = talon('watch', ph)
        j = juts('watch', ph, t + 1, t) if (ph.startswith('C') or ph.startswith('F')) else juts('watch', ph, 1, 2)
        if j: p('%-16s juts %d worst %.1f mm of %d frames' % (ph, j[0], j[1], j[2]))
# ---- married pair: the Talon in the carrier's axes (thing 1), carrier phases
def pair(role, ph, ai, bi):
    rs = [r for r in jtab(role).get(ph, []) if len(r[3]) > max(ai, bi) and r[3][ai] and r[3][bi]]
    if len(rs) < 12: return None
    pts = []; yws = []
    for r in rs:
        A, B = r[3][ai], r[3][bi]
        d = A[1]; u = A[2]; s = [d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0]]
        v = sub(B[0], A[0])
        pts.append([sum(a*b for a, b in zip(v, x)) for x in (s, d, u)])
        yws.append(angd(yaw(B[1]), yaw(A[1])))
    rng = ['%.0f' % ((max(x[k] for x in pts) - min(x[k] for x in pts)) * 1000) for k in range(3)]
    return rng, max(yws) - min(yws), len(pts)
for role in ('watch', 'helper'):
    rows = []
    for ph in sorted(jtab(role)):
        if ph[:1] in ('C', 'F'):
            q = pair(role, ph, 1, talon(role, ph))
            if q: rows.append('%-16s Talon in carrier axes: range side/fore/up %s mm, yaw range %.2f deg, %d frames' % (ph, q[0], q[1], q[2]))
    if rows:
        p('\n## married pair (%s)' % role)
        for x in rows: p(x)
# ---- unit drift on the litter
dev = defaultdict(list)
for r in rpts('watch'):
    for l in lines(r):
        i = l.find('MPS|DEV|')
        if i >= 0:
            f = l[i:].split('|')
            dev[f[3]].append([[float(x) for x in c.split(',')] if c != '-' else None for c in f[4:]])
if dev:
    p('\n## units on the litter (watch, litter axes): drift = biggest minus smallest per axis, mm')
    for ph, rows in dev.items():
        n = max(len(r) for r in rows)
        for k in range(n):
            v = [r[k] for r in rows if len(r) > k and r[k]]
            if v: p('%-14s unit %d: %s over %d samples' % (ph, k, ['%.0f' % ((max(x[a] for x in v) - min(x[a] for x in v)) * 1000) for a in range(3)], len(v)))
# ---- A6b: each bearer's side in the SKED's axes (thing 0 actor, 3 helper, SKED 1), wrong-way SKED turns
def side_tab(role):
    out = []
    for ph, rs in sorted(jtab(role).items()):
        if not ph.startswith('A6b'): continue
        rs = [r for r in rs if len(r[3]) > 3 and r[3][0] and r[3][1] and r[3][3]]
        if len(rs) < 8: continue
        la, lh, wrong, turn = [], [], 0, 0
        for i, r in enumerate(rs):
            L = r[3][1]; d = L[1]; u = L[2]; sx = [d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0]]
            for k, acc in ((0, la), (3, lh)):
                v = sub(r[3][k][0], L[0]); acc.append(sum(a*b for a, b in zip(v, sx)))
            if i:
                q = rs[i-1]
                da = angd(yaw(r[3][0][1]), yaw(q[3][0][1])); dl = angd(yaw(L[1]), yaw(q[3][1][1]))
                if abs(da) > 0.3:
                    turn += 1
                    if da * dl < 0 and abs(dl) > 0.1: wrong += 1
        out.append('%-18s actor side %+.2f..%+.2f m (range %3.0f mm)  helper side %+.2f..%+.2f m (range %3.0f mm)  wrong-way %d of %d turning frames, %d frames' % (
            ph, min(la), max(la), (max(la)-min(la))*1000, min(lh), max(lh), (max(lh)-min(lh))*1000, wrong, turn, len(rs)))
    return out
for role in ('watch', 'helper', 'actor'):
    rows = side_tab(role)
    if rows:
        p('\n## A6b sides in the SKED axes as %s draws them' % role)
        for x in rows: p('  ' + x)
# ---- block G/D: treatments, HPMK and gear as each machine draws them
for tag in ('MPS|HTREAT|', 'MPS|ATREAT|', 'MPS|G6|', 'MPS|helper run', 'MPS|PRB|', 'MPS|D5 ', 'MPS|EXP|'):
    rows = []
    for role in ('actor', 'helper', 'watch', 'server'):
        for r in rpts(role):
            rows += [role + ' ' + l[l.find(tag):][:300] for l in lines(r) if tag in l]
    if rows:
        p('\n## ' + tag)
        for x in rows[:80]: p('  ' + x)
hpv = []
for role in ('actor', 'helper', 'watch'):
    for r in rpts(role):
        hpv += [l[l.find('MPS|HPV|'):][:330] for l in lines(r) if 'MPS|HPV|' in l]
if hpv:
    p('\n## HPV (what each machine draws of each casualty, at each change)')
    for x in hpv: p('  ' + x)
# ---- what each player knew at each look
p('\n## looks (VIS/PEL)')
for role in ('watch', 'helper'):
    for r in rpts(role):
        for l in lines(r):
            for tag in ('MPS|PEL|', 'MPS|VIS|'):
                i = l.find(tag)
                if i >= 0:
                    p('  ' + l[i:i+260])
open(os.path.join(D, 'summary.md'), 'w', encoding='utf-8').write('\n'.join(out))
