"""python treatcheck.py <run>: B439 treatment at the carrier (mpx4.VR phases L1-L6, mavis 2026-12-12). Per machine:

  L1/L3  the actor drawn in the standing set (acme_cpr_s*, acme_bvm_*_st*), his feet within 0.15 m of the ground, and
         no frame of a kneel (amovpknl*) or a ground/Talon set (acme_cpr, acme_cpr_t*, acme_bvm_head, *_t) while there.
  L2/L4  the move-start event (MOVE line) as it reached this machine, and the frames until the actor's held pose ended
         here (his animation left the loop/hold). On the actor's own machine: at most 1 frame. Elsewhere: reported
         (it arrives over the network with his animation).
  L5/L6  the HPMK "prepped" before L6, and "wrapped" here before (or on) the first frame the carrier has moved 0.3 m
         as drawn here (the carrier is tracked object 1).
  Counts: the server's LEAK lines at L2, L4, L6 against H (seat points, glide logics, carriers: nothing left over).
Exit code 1 when a pass criterion fails."""
import glob, math, os, re, sys

D = sys.argv[1].rstrip('/\\')
LOOPS = {"L2": ("acme_cpr_s", "acme_cpr_s_l", "acme_cpr_s_hold"), "L4": None}
bad = []


def lines(path, tag):
    out = []
    for line in open(path, encoding='latin-1'):
        i = line.find('MPS|' + tag + '|')
        if i >= 0:
            out.append(line[i:].strip().split('|')[2:])
    return out


def frames(path):
    """phase -> [(tick, carrier position)] from the F lines (tracked object 1 = the carrier)."""
    res = {}
    for line in open(path, encoding='latin-1'):
        i = line.find('MPS|F|')
        if i < 0:
            continue
        p = line[i:].strip().split('|')
        ph, tk = p[2], float(p[4])
        c = p[6] if len(p) > 6 else '-'
        pos = None if c == '-' else [float(x) for x in c.split(',')[:3]]
        res.setdefault(ph, []).append((tk, pos))
    return res


def held(anim, phase):
    if phase == "L2":
        return anim in LOOPS["L2"]
    return anim.startswith("acme_bvm_head_st") and not anim.endswith("_out") and not anim.endswith("_in")


for who in ("actor", "watch", "helper"):
    for p in sorted(glob.glob(D + '/%s/*.rpt' % who)):
        tag = '%s/%s' % (who, os.path.basename(p))
        anims = [(int(f), float(t), ph, a, float(z)) for f, t, ph, a, z in lines(p, 'ANIM')]
        moves = [(int(f), float(t), ph, k) for f, t, ph, k in lines(p, 'MOVE')]
        hpmk = [(int(f), float(t), ph, s) for f, t, ph, s in lines(p, 'HPMK')]
        if not anims:
            continue
        print('== %s' % tag)
        # standing sets in L1/L3
        for ph, want in (("L1", "acme_cpr_s"), ("L3", "acme_bvm_head_st")):
            seen = [a for a in anims if a[2] == ph]
            standing = [a for a in seen if a[3].startswith(want)]
            wrong = [a[3] for a in seen if a[3].startswith("amovpknl") or a[3] in ("acme_cpr", "acme_cpr_l", "acme_cpr_t", "acme_cpr_t_l")
                     or re.match(r"acme_bvm_(head|side)(_lo|_t)?(_aw)?(_l)?(_in|_out|_hold)?$", a[3])]
            feet = [a[4] for a in standing]
            ok = bool(standing) and not wrong and all(abs(z) < 0.15 for z in feet)
            print('  %s standing %s (%d changes), feet %s, kneel/ground/Talon states %s  %s' % (
                ph, sorted({a[3] for a in standing}), len(seen), [round(z, 3) for z in feet[:3]], wrong, 'PASS' if ok else 'FAIL'))
            if not ok:
                bad.append('%s %s' % (tag, ph))
        # ended on the move start
        for ph in ("L2", "L4"):
            mv = [m for m in moves if m[2] == ph]
            if not mv:
                print('  %s no move-start event here  FAIL' % ph); bad.append('%s %s no event' % (tag, ph)); continue
            f0, t0 = mv[0][0], mv[0][1]
            # his animation at the event, then the first change out of the held pose
            before = [a for a in anims if a[0] <= f0]
            now = before[-1][3] if before else '?'
            after = [a for a in anims if a[0] > f0 and not held(a[3], ph)]
            if not held(now, ph):
                print('  %s event (%s) at frame %d, but the pose here was already %s  %s' % (ph, mv[0][3], f0, now, 'FAIL' if who == 'actor' else 'note'))
                if who == 'actor':
                    bad.append('%s %s not held at the event' % (tag, ph))
                continue
            if not after:
                print('  %s event at frame %d, the pose never ended  FAIL' % (ph, f0)); bad.append('%s %s never ended' % (tag, ph)); continue
            df, dt = after[0][0] - f0, after[0][1] - t0
            ok = who != 'actor' or df <= 1
            print('  %s event (%s) frame %d -> %s after %d frame(s), %.3f s  %s' % (ph, mv[0][3], f0, after[0][3], df, dt, 'PASS' if ok else 'FAIL'))
            if not ok:
                bad.append('%s %s %d frames' % (tag, ph, df))
        # HPMK wrapped before the carrier moves
        fr = frames(p)
        prepped = any(h[3] == 'prepped' for h in hpmk if h[2] in ('L5', 'L6'))
        wrap = [h for h in hpmk if h[2] == 'L6' and h[3] == 'wrapped']
        rows = fr.get('L6', [])
        start = next((r[1] for r in rows if r[1]), None)
        moved = next((r[0] for r in rows if r[1] and start and math.dist(r[1][:2], start[:2]) > 0.3), None)
        if not prepped or not wrap:
            print('  L5/L6 prepped %s wrapped %s  FAIL' % (prepped, bool(wrap))); bad.append('%s HPMK' % tag)
        else:
            ok = moved is None or wrap[0][1] <= moved
            print('  L6 wrapped at %.3f, the carrier 0.3 m off at %s  %s' % (wrap[0][1], 'never' if moved is None else '%.3f' % moved, 'PASS' if ok else 'FAIL'))
            if not ok:
                bad.append('%s HPMK wrapped late' % tag)

# server counts
for p in sorted(glob.glob(D + '/server/*.rpt')):
    leak = {l[0]: l[1:] for l in lines(p, 'LEAK')}
    for n in ("H", "L2", "L4", "L6"):
        if n in leak:
            print('server LEAK %s %s' % (n, '|'.join(leak[n][:10])))
    if "H" in leak and "L6" in leak:
        h = leak["H"]; l6 = leak["L6"]
        same = [h[i] == l6[i] for i in (1, 2, 7, 8, 9)]
        print('server counts after L6 as at H (logics, drag carriers, seats, glides, carriers): %s  %s' % (same, 'PASS' if all(same) else 'FAIL'))
        if not all(same):
            bad.append('server counts')
    moves = lines(p, 'MOVE')
    print('server move-start events: %s' % [(m[2], m[3], m[4]) for m in moves])

print('\n' + ('ALL PASS' if not bad else 'FAILED: ' + '; '.join(bad)))
sys.exit(1 if bad else 0)
