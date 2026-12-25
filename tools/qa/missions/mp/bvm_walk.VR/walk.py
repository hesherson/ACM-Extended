"""Reads one run of bvm_walk.VR: verdicts, his place beside the face on each machine, hands to face, frame rates.
    python walk.py <run folder>"""
import glob, re, statistics as st, sys
def pc(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else float('nan')
for role in ('actor', 'watch', 'server', 'helper'):
    for f in glob.glob(f'{sys.argv[1]}/{role}/*.rpt'):
        t = open(f, encoding='utf-8', errors='replace').read()
        if role == 'server':
            v = {}
            for m in re.finditer(r'BWK\|SRV\|(\w*)\|[\d.]+\|fps ([\d.]+)', t): v.setdefault(m[1], []).append(float(m[2]))
            print('server fps', {k: round(st.median(x), 1) for k, x in v.items()}); continue
        for l in re.findall(r'BWK\|((?:PASS|FAIL|COST|pace|second|helper|mark|bagging|litters|compressions)[^"\r\n]*)', t): print(f'{role:6s} {l}')
        rows = {}
        for m in re.finditer(r'BWK\|W\|([^"\r\n]*)', t):
            c = m[1].split('|'); rows.setdefault(c[0], []).append(c)
        for ph, r in rows.items():
            walk = [c for c in r if 'acme_bvm_walk' in c[8]]
            fps = [float(c[2]) for c in r]
            if not walk: print(f'{role:6s} {ph:10s} fps {st.median(fps):.0f}, no walking pose'); continue
            x = [abs(float(c[3])) for c in walk]; y = [float(c[4]) for c in walk]
            near = [min(float(c[6]), float(c[7])) for c in walk]; feet = [float(c[9]) for c in walk]
            print(f'{role:6s} {ph:10s} fps {st.median(fps):.0f} (low {pc(fps, .05):.0f}) aside {st.median(x):.2f} [{pc(x, .05):.2f}..{pc(x, .95):.2f}] ahead {st.median(y):+.2f} [{pc(y, .05):+.2f}..{pc(y, .95):+.2f}] '
                  f'hand to face {st.median(near):.3f} [{pc(near, .05):.3f}..{pc(near, .95):.3f}] feet {st.median(feet):+.3f} [{pc(feet, .05):+.3f}..{pc(feet, .95):+.3f}] face {st.median(float(c[10]) for c in walk):.2f}')
        if role == 'watch':
            e = re.findall(r'BWK\|FPS\|(\w*)\|[^|]*\|[^|]*\|poses (\d+)', t); d = {}
            for ph, n in e: d.setdefault(ph, []).append(int(n))
            print('watch  pose messages', {k: f'{v[-1] - v[0]} in {len(v)} s' for k, v in d.items()})
