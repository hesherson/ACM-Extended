"""B436 multiplayer probe: python vprobe.py <run folder>  ->  prints the numbers and writes <run>/summary.md
Per scenario (A SKED drag, B side lift, C Lift in Front, D Talon drag, E mount, F carrier pull, G off and on, H long pull):
  smoothness of the moved thing as the observers drew it (helper = full-rate observer, watch = the filming observer),
  lag behind the actor, heading flips, the docked Talon (and casualty) in the carrier's frame, server load and counts,
  the server process and UDP counters (perf.csv) and #monitords lines."""
import csv, datetime, glob, math, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import load, track, jerk, lag, yaw, angd, sub, dot, cross, mag

D = sys.argv[1]
NAMES = {'A': 'SKED drag', 'B': 'side lift', 'C': 'Lift in Front', 'D': 'Talon drag', 'E': 'mount on carrier',
         'F': 'carrier pull + let go', 'G': 'Talon off and back on', 'H': 'long carrier pull (2.5 min)', 'I': 'nobody moves', 'W': 'actor walks, nothing held'}
out = []
def say(s=''):
    print(s); out.append(s)

def rpt(role):
    g = glob.glob(os.path.join(D, role, '*.rpt'))
    return g[0] if g else None

REMAP = dict(x.split('=') for x in sys.argv[2].split(',')) if len(sys.argv) > 2 else {}
def scen(ph):
    m = re.match(r'([A-Z])', ph)
    return REMAP.get(m.group(1), m.group(1)) if m else None

def rows_by(role):
    p = rpt(role)
    if not p: return {}
    g = defaultdict(list)
    seen = set()
    for r in load(p):
        if (r[0], r[2]) in seen: continue   # (an older rig logged each frame twice)
        seen.add((r[0], r[2]))
        s = scen(r[0])
        if s and r[0] not in ('DONE',): g[s].append(r)
    return g

R = {who: rows_by(who) for who in ('actor', 'helper', 'watch')}

def flips(tr):
    # a frame where the drawn heading jumps by more than 20 deg
    return sum(1 for a, b in zip(tr, tr[1:]) if abs(angd(yaw(b[2][1]), yaw(a[2][1]))) > 20)

def frame(c):
    d, u = c[1], c[2]; r = cross(d, u)
    return d, u, r

def relpose(tc, tt):
    # thing tt in the frame of tc, per frame (matched on tick time): (x, y, z in m, yaw in deg)
    byt = {r[1]: r[2] for r in tt}
    res = []
    for t, tk, c in tc:
        if tk not in byt: continue
        o = byt[tk]; d, u, r = frame(c)
        v = sub(o[0], c[0])
        res.append((t, dot(v, r), dot(v, d), dot(v, u), angd(yaw(o[1]), yaw(d))))
    return res

def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else float('nan')

say('# B436 multiplayer probe: %s' % os.path.basename(D.rstrip('/\\')))
say()
say('## Smoothness of the moved thing, as other players drew it')
say()
say('step2 = frame-to-frame change of its movement (mm); a smooth path is a few mm. lag = how far behind the actor it is drawn.')
say()
say('| scenario | machine | frames | step2 p95 mm | step2 max mm | jumps >1 cm | heading p95 deg | heading flips | lag s | off after lag cm (mean/max) |')
say('|---|---|---|---|---|---|---|---|---|---|')
for s in 'ABCDEFGH':
    for who in ('helper', 'watch', 'actor'):
        rs = R[who].get(s, [])
        tr = [x for x in track(rs, 1)]
        if len(tr) < 10: continue
        j = jerk(tr)
        lg = lag(tr, track(R['actor'].get(s, []), 1)) if who != 'actor' and R['actor'].get(s) else None
        say('| %s %s | %s | %d | %.1f | %.1f | %d | %.2f | %d | %s | %s |' % (
            s, NAMES[s], who, j['n'], j['p95'], j['mx'], j['snaps'], j['yp95'], flips(tr),
            '%.2f' % lg['tau'] if lg else '-', '%.1f / %.1f' % (lg['err'], lg['errmax']) if lg else '-'))
say()
say('## Carrier and Talon as one: the Talon (and the casualty on it) in the carrier frame, every frame')
say()
say('Range over the scenario of the docked Talon position in the carrier frame (cm) and its turn (deg); "apart" = frames more than 1 cm or 0.5 deg from its usual seat.')
say()
say('| part | machine | frames | x cm | y cm | z cm | yaw deg | apart | casualty on Talon range cm |')
say('|---|---|---|---|---|---|---|---|---|')
for who in ('helper', 'watch', 'actor'):
    for part, sel in (('pull + turns (F)', lambda p: p.startswith('F-')), ('let go (F)', lambda p: p == 'Frel'), ('parked (F)', lambda p: p == 'Fpark'),
                      ('long pull (H)', lambda p: p.startswith('H'))):
        rs = [r for s in 'FGH' for r in R[who].get(s, []) if sel(REMAP.get(r[0][:1], r[0][:1]) + r[0][1:])]
        if part.startswith('off'):
            # only the frames it is docked: the Talon within 1.5 m of the carrier
            pass
        tc, tt, tp = track(rs, 1), track(rs, 3), track(rs, 4)
        rp = relpose(tc, tt)
        if part.startswith('off'):
            rp = [x for x in rp if abs(x[1]) < 1.5 and abs(x[2]) < 1.5]
        if len(rp) < 5: continue
        med = [sorted(v)[len(v) // 2] for v in zip(*[x[1:] for x in rp])]
        apart = sum(1 for x in rp if math.dist(x[1:4], med[:3]) > 0.01 or abs(angd(x[4], med[3])) > 0.5)
        rg = lambda i: (max(x[i] for x in rp) - min(x[i] for x in rp))
        yr = [angd(x[4], med[3]) for x in rp]
        pp = relpose(tt, tp)
        prg = max((max(x[i] for x in pp) - min(x[i] for x in pp)) for i in (1, 2, 3)) * 100 if len(pp) > 5 else float('nan')
        say('| %s | %s | %d | %.1f | %.1f | %.1f | %.2f | %d | %.1f |' % (part, who, len(rp), rg(1) * 100, rg(2) * 100, rg(3) * 100, max(yr) - min(yr), apart, prg))
say()

# ---- server: load, counts, leak points ----
sp = rpt('server')
srv, leaks, mon = [], [], []
if sp:
    for line in open(sp, encoding='latin-1'):
        i = line.find('MPS|SRV|')
        if i >= 0:
            p = line[i:].strip().split('|')
            # SRV|time|fps|fpsmin|pfh|logics|dragcarriers|groups|objects|scripts|litters|phase
            srv.append((line[:9].strip(), p))
        i = line.find('MPS|LEAK|')
        if i >= 0: leaks.append(line[i + 9:].strip())
        if re.search(r'kbps|Kbps|Server load', line) and 'MPS|' not in line: mon.append(line.strip())
say('## Server')
say()
if srv:
    per = defaultdict(list)
    for t, p in srv:
        per[scen(p[-1]) or 'idle'].append(p)
    say('| scenario | seconds | server FPS mean | lowest FPS (min of diag_fpsMin) | CBA per-frame handlers | Logic units | drag helpers |')
    say('|---|---|---|---|---|---|---|')
    for s in ['I', 'W', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'idle']:
        v = per.get(s)
        if not v: continue
        fps = [float(x[3]) for x in v]; mn = [float(x[4]) for x in v]
        say('| %s %s | %d | %.1f | %.1f | %s | %s | %s |' % (s, NAMES.get(s, ''), len(v), sum(fps) / len(fps), min(mn),
            '%s-%s' % (min(x[5] for x in v), max(x[5] for x in v)), '%s-%s' % (min(x[6] for x in v), max(x[6] for x in v)),
            '%s-%s' % (min(x[7] for x in v), max(x[7] for x in v))))
    say()
say('Check points (after each scenario): per-frame handlers | Logic units | drag helpers | groups | mission objects | scripts | litters | cost of ACME server handlers (ms per call)')
say()
for l in leaks: say('    ' + l)
say()
if mon:
    say('Server #monitords lines (first and last 3 of %d):' % len(mon))
    for l in mon[:3] + ['...'] + mon[-3:]: say('    ' + l)
    say()

# ---- perf.csv: server process CPU and UDP datagrams per scenario (wall clock mapped from the server RPT lines) ----
pc = os.path.join(D, 'perf.csv')
if os.path.exists(pc) and srv:
    rows = list(csv.reader(open(pc, encoding='latin-1')))
    head = rows[0]; data = rows[1:]
    def hms(s):
        h, m, x = s.split(':'); return int(h) * 3600 + int(m) * 60 + int(x)
    phase_at = []
    for t, p in srv:
        try: phase_at.append((hms(t), scen(p[-1]) or 'idle'))
        except Exception: pass
    def ph(sec):
        best = None
        for a, s in phase_at:
            if a <= sec: best = s
            else: break
        return best
    agg = defaultdict(lambda: defaultdict(list))
    for r in data:
        try:
            ts = datetime.datetime.strptime(r[0], '%m/%d/%Y %H:%M:%S.%f')
        except Exception:
            continue
        sec = ts.hour * 3600 + ts.minute * 60 + ts.second
        s = ph(sec)
        if not s: continue
        for k in range(1, len(head)):
            try: agg[s][k].append(float(r[k]))
            except Exception: pass
    say('## Server process and network counters (typeperf, per second, mean per scenario)')
    say()
    cols = [k for k in range(1, len(head))]
    say('| scenario | ' + ' | '.join(re.sub(r'.*\\', '', head[k]) for k in cols) + ' |')
    say('|---|' + '---|' * len(cols))
    for s in ['I', 'W', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'idle']:
        if s not in agg: continue
        say('| %s %s | ' % (s, NAMES.get(s, '')) + ' | '.join('%.0f' % (sum(agg[s][k]) / len(agg[s][k])) if agg[s][k] else '-' for k in cols) + ' |')
    say()

# ---- the actor's own events ----
ap = rpt('actor')
if ap:
    say('## Actor log')
    say()
    for line in open(ap, encoding='latin-1'):
        i = line.find('MPS|')
        if i >= 0 and '|F|' not in line and 'phase|' not in line and '|X|' not in line and '|CAP|' not in line:
            say('    ' + line[i + 4:].strip()[:200])
open(os.path.join(D, 'summary.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
