"""A6b: SKED path/turn, jerk and heading steps per machine.  python a6move.py <run folder>"""
import glob, sys, math
from score import load, jerk, sub, mag, yaw, angd
from collections import defaultdict
D = sys.argv[1]
for role in ('watch', 'helper', 'actor'):
    rs = []
    for f in glob.glob(D + '/' + role + '/*.rpt'): rs += load(f)
    by = defaultdict(list)
    for r in rs: by[r[0]].append(r)
    print('##', role)
    for ph in sorted(by):
        if not ph.startswith('A6b'): continue
        t = [r for r in by[ph] if len(r[3]) > 3 and r[3][0] and r[3][1] and r[3][3]]
        if len(t) < 3: continue
        path = sum(math.dist(t[i][3][1][0][:2], t[i-1][3][1][0][:2]) for i in range(1, len(t)))
        dl = [angd(yaw(t[i][3][1][1]), yaw(t[i-1][3][1][1])) for i in range(1, len(t))]
        turn = sum(abs(x) for x in dl)
        still = sum(1 for x in dl if abs(x) < 0.05) if turn > 20 else 0
        tr = [(r[1], r[2], r[3][1]) for r in t]; j = jerk(tr)
        step = max(mag(sub(tr[i][2][0], tr[i-1][2][0])) for i in range(1, len(tr))) * 1000
        trh = [(r[1], r[2], r[3][3]) for r in t]; jh = jerk(trh)
        steph = max(mag(sub(trh[i][2][0], trh[i-1][2][0])) for i in range(1, len(trh))) * 1000
        print('%-13s SKED %5.2f m %4.0f deg (still frames in turn %3d, max %.1f deg/frame) | SKED p95 %5.1f max %3.0f step %3.0f mm | follower p95 %5.1f max %3.0f step %3.0f mm | %d fr' % (
            ph, path, turn, still, max(abs(x) for x in dl), j['p95'], j['mx'], step, jh['p95'], jh['mx'], steph, len(t)))
