"""python seatcheck.py <run>: B439 seat-point probe (mpx4.VR, run_mpv2.ps1 -Rejoin). Per machine (actor, helper, its
rejoined copy, watch), wrong-way frames of what sits on a seat point, the seats as drawn, helper counts and network.

Wrong-way frame: a frame where the thing is drawn more than 45 deg off the turn it should have on what holds it.
  Lift in Front (C*, K*: litter = object 1, actor = 0): its yaw on the actor, against the yaw it has on him at the end of
    the lift (C0/K0), from the first frame it is within 3 deg of that, through the walk; and in the set down (Crel/Krel)
    against its final yaw in the world.
  Docked Talon (Talon = 3, carrier = 1): its yaw on the carrier against 180 deg, from the first frame within 3 deg of it
    (E0: mounted, Gon: lowered in from carry) and in every frame of F*, H* (pulled, let go, parked) and J (a player who
    joined later: the rejoined helper).
  Seat: the seat column (last) against the same turn, wherever a seat is drawn.
Counts: the server's LEAK lines (seats, glide logics, carriers at each check). Network: UDP datagrams sent a second
(whole PC, typeperf) per phase, against I0 (nobody moves)."""
import csv, datetime, glob, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import load, yaw, angd

D = sys.argv[1].rstrip('/\\')


def rel(r, a, b):
    o = r[3]
    if len(o) <= max(a, b) or not o[a] or not o[b]:
        return None
    return angd(yaw(o[a][1]), yaw(o[b][1]))


def count_off(rows, a, b, want, settle=True):
    """frames off by > 45 deg from want (deg, yaw of a on b); with settle, only from the first frame within 3 deg."""
    n = 0; seen = not settle; first = None
    for r in rows:
        v = rel(r, a, b)
        if v is None:
            continue
        d = abs(angd(v, want))
        if not seen and d < 3:
            seen = True; first = r[1]
        if seen and d > 45:
            n += 1
    return n, seen


def machines():
    out = []
    for who in ('actor', 'helper', 'watch'):
        rpts = sorted(glob.glob(D + '/%s/*.rpt' % who))
        for i, p in enumerate(rpts):
            out.append((who if i == 0 else who + '-rejoined', load(p)))
    return out


def lift(rows, base):
    """Lift in Front wrong-way frames: on the actor (lift and walk), and in the set down."""
    up = [r for r in rows if r[0] == base + '0' and len(r[3]) > 1 and r[3][1] and r[3][0]]
    if not up:
        return None
    ref = rel(up[-1], 1, 0)
    walk = up + [r for r in rows if r[0].startswith(base + '-')]
    n, seen = count_off(walk, 1, 0, ref)
    dn = [r for r in rows if r[0] == base + 'rel' and r[3][1]]
    m = 0
    if dn:
        fin = yaw(dn[-1][3][1][1])
        m = sum(1 for r in dn if abs(angd(yaw(r[3][1][1]), fin)) > 45)
    # the seat as drawn on him (last column), from its first frame
    seat = [r for r in walk if r[3][-1]]
    s = sum(1 for r in seat if abs(angd(angd(yaw(r[3][-1][1]), yaw(r[3][0][1])), ref)) > 45)
    return n, m, len(seat), s, seen


def docked(rows, phases, settle):
    rs = [r for r in rows if any(r[0] == p or r[0].startswith(p + '-') for p in phases)]
    if not rs:
        return None
    n, seen = count_off(rs, 3, 1, 180, settle)
    seat = [r for r in rs if r[3][-1] and r[3][1]]
    s = sum(1 for r in seat if abs(angd(angd(yaw(r[3][-1][1]), yaw(r[3][1][1])), 180)) > 45)
    return n, len(rs), len(seat), s, seen


print('==== %s' % D)
for who, R in machines():
    print('--', who, '(%d frames)' % len(R))
    for base in ('C', 'K'):
        x = lift(R, base)
        if x:
            print('  Lift in Front %s: on him %d wrong-way frames%s, set down %d; seat drawn %d frames, %d of them off' % (
                base, x[0], '' if x[4] else ' (never arrived)', x[1], x[2], x[3]))
    for name, ph, settle in (('mount E0', ['E0'], True), ('dock from carry Gon', ['Gon'], True),
                             ('pull F', ['F', 'Frel', 'Fpark'], False), ('pull H', ['H', 'Hrel', 'Hpark'], False),
                             ('joined later J', ['J'], False)):
        x = docked(R, ph, settle)
        if x:
            print('  Talon %s: %d wrong-way frames of %d%s; seat drawn %d frames, %d of them off' % (
                name, x[0], x[1], '' if x[4] else ' (never in the clamps)', x[2], x[3]))
    j = [r for r in R if r[0] == 'J']
    if j and who.endswith('rejoined'):
        print('  joined: first J frame at serverTime %.1f, Talon drawn from the first frame %s' % (j[0][1], bool(j[0][3][3])))

# server: seats, glide logics and carriers at each check point
srv = sorted(glob.glob(D + '/server/*.rpt'))
if srv:
    print('-- server checks')
    for line in open(srv[0], encoding='latin-1'):
        i = line.find('MPS|LEAK|')
        if i >= 0:
            p = line[i:].strip().split('|')
            m = re.search(r'seats (\d+)\|glides (\d+)\|carts (\d+)', line)
            print('  %-4s %s' % (p[2], 'seats %s glide logics %s carriers %s' % m.groups() if m else '(no seat counts)'))

# network: UDP datagrams sent a second, per phase (server's SRV lines give the phase each second, by RPT clock)
perf = os.path.join(D, 'perf.csv')
if srv and os.path.exists(perf):
    ph = {}
    for line in open(srv[0], encoding='latin-1'):
        i = line.find('MPS|SRV|')
        if i >= 0:
            t = line[:i].strip()
            ph[t] = line[i:].strip().split('|')[-1] or '-'
    per = defaultdict(list)
    with open(perf, newline='') as f:
        rd = csv.reader(f); next(rd)
        for row in rd:
            try:
                ts = datetime.datetime.strptime(row[0], '%m/%d/%Y %H:%M:%S.%f'); v = float(row[6])
            except (ValueError, IndexError):
                continue
            k = '%d:%02d:%02d' % (ts.hour, ts.minute, ts.second)
            if k in ph:
                per[ph[k].split('-')[0]].append(v)
    base = per.get('I0idle') or per.get('I0')
    b = sum(base) / len(base) if base else None
    print('-- UDP datagrams sent a second (whole PC), mean per phase' + (' (I0 %.0f)' % b if b else ''))
    for k in sorted(per, key=lambda k: k):
        v = per[k]
        print('  %-10s %6.0f  (%d s)%s' % (k, sum(v) / len(v), len(v), '  +%.0f%%' % (100 * (sum(v) / len(v) / b - 1)) if b else ''))
