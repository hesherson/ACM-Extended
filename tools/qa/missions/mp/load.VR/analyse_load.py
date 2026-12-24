"""One table of a finished load test.

    python missions\\mp\\load.VR\\analyse_load.py M:\\ACME-qa-runs\\<run folder>

Reads the four logs (server, actor, helper, watch) and perf.csv (one line a second for the server process), puts the
real bytes and the processor time of the server beside each hold, and prints the cost of one casualty.
"""
import collections, csv, datetime, glob, os, re, statistics, sys

LINE = re.compile(r'^\s*(\d+):(\d\d):(\d\d)\s+"?LOD\|(.*?)"?\s*$')
ROLES = ['server', 'actor', 'helper', 'watch']


def read(folder):
    """role -> [(second of the day, [fields])]"""
    out = {}
    for role in ROLES:
        files = sorted(glob.glob(os.path.join(folder, role, '*.rpt')))
        rows = []
        for name in files:
            with open(name, encoding='utf-8', errors='replace') as f:
                for line in f:
                    m = LINE.match(line)
                    if m:
                        rows.append((int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), m[4].split('|')))
        out[role] = rows
    return out


def holds(rows):
    """hold -> [casualties, first second, last second] of the clean part"""
    out = collections.OrderedDict()
    for t, f in rows:
        if f[0] != 'INFO' or len(f) < 5:
            continue
        if f[1] == 'open' and f[3] == 'hold':
            m = re.match(r'(\S+) with (\d+) casualties', f[4])
            if m:
                out[m[1]] = [int(m[2]), t, None]
        elif f[3] == 'frames' and f[1] in out:
            m = re.search(r'casualties, ([\d.]+) s,', f[4])
            if m:
                out[f[1]][2] = out[f[1]][1] + float(m[1])
    return out


def perf(folder):
    name = os.path.join(folder, 'perf.csv')
    if not os.path.exists(name):
        return [], []
    rows = [r for r in csv.reader(open(name, encoding='latin-1')) if r]
    if not rows:
        return [], []
    head = [re.sub(r'.*\\', '', h) for h in rows[0]]
    data = []
    for r in rows[1:]:
        try:
            t = datetime.datetime.strptime(r[0], '%m/%d/%Y %H:%M:%S.%f')
        except ValueError:
            continue
        vals = []
        for x in r[1:]:
            try:
                vals.append(float(x))
            except ValueError:
                vals.append(None)
        data.append((t.hour * 3600 + t.minute * 60 + t.second, vals))
    return head[1:], data


def table(head, rows):
    rows = [[str(c) for c in r] for r in rows]
    wide = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(head)]
    print('  '.join(h.ljust(w) for h, w in zip(head, wide)))
    print('  '.join('-' * w for w in wide))
    for r in rows:
        print('  '.join(c.rjust(w) if re.match(r'^-?[\d.]+$', c) else c.ljust(w) for c, w in zip(r, wide)))
    print()


def main():
    folder = sys.argv[1]
    logs = read(folder)
    for role in ROLES:
        if not logs[role]:
            print('no LOD lines from', role)
    act = [f for _, f in logs['actor']]
    count = collections.Counter(f[0] for f in act)
    done = [f for f in act if f[0] == 'DONE']
    print('passed %d, failed %d, skipped %d, last line: %s\n' % (count['PASS'], count['FAIL'], count['SKIP'], 'DONE' if done else 'MISSING'))
    for kind in ('FAIL', 'SKIP'):
        for f in act:
            if f[0] == kind:
                print(kind, '|'.join(f[1:]))
    print()

    # ---- the steps, one row for each machine ----
    step = re.compile(r'(\d+) casualties: ([\d.]+) fps, longest frame (\d+) ms, handlers (\d+) with ([\d.]+) ms/s, loops (\d+), waits (\d+), '
                      r'objects (\d+) \((\d+) only there\), in: ([\d.]+) events/s (\d+) characters/s, variables ([\d.]+)/s (\d+) characters/s, asked ([\d.]+)/s, held back ([\d.]+)/s')
    rows = []
    for f in act:
        if f[0] == 'INFO' and len(f) > 4 and f[3].startswith('step on '):
            m = step.match(f[4])
            if m:
                rows.append([f[1], f[3][8:]] + list(m.groups()))
    print('Steps')
    table(['hold', 'machine', 'n', 'fps', 'longest ms', 'handlers', 'their ms/s', 'loops', 'waits', 'objects', 'only here', 'events/s', 'chars/s', 'vars/s', 'chars/s', 'asked/s', 'held/s'], rows)

    # ---- the server process ----
    head, data = perf(folder)
    spans = holds(logs['server'])
    mean = {}
    if data and spans:
        rows = []
        for name, (n, a, b) in spans.items():
            if b is None:
                continue
            # two seconds off at the start: the hold is just being opened
            inside = [v for t, v in data if a + 2 <= t <= b]
            m = []
            for i in range(len(head)):
                x = [v[i] for v in inside if i < len(v) and v[i] is not None]
                m.append(statistics.mean(x) if x else None)
            mean[name] = (n, m)
            rows.append([name, n, len(inside)] + ['-' if v is None else '%.1f' % v for v in m])
        print('The server process, mean of the clean part of each hold (perf.csv)')
        table(['hold', 'n', 'samples'] + head, rows)
        rows = []
        for name, (n, m) in mean.items():
            base = mean.get(re.match(r'[A-Z]', name)[0] + '0')
            if n and base and not name.endswith('H'):
                rows.append([name, n] + ['-' if v is None or b is None else '%.2f' % ((v - b) / n) for v, b in zip(m, base[1])])
        print('The same for one casualty (without the hold with none)')
        table(['hold', 'n'] + head, rows)
    else:
        print('no perf.csv or no holds in the server log: real bytes and processor time are missing\n')

    # ---- what costs most, at the step with the most casualties of each block ----
    last = {}
    for name, (n, a, b) in spans.items():
        if n and not name.endswith('H'):
            last[name[0]] = name
    for block, name in last.items():
        for role in ROLES:
            pick = [f for _, f in logs[role] if f[0] == 'INFO' and len(f) > 4 and f[1] == name]
            for what, top in (('top network in by rate', 10), ('top network in by size', 10), ('handler ', 12)):
                got = [f[4] for f in pick if re.match(re.escape(what) + r' ?\d+$', f[3])][:top]
                if got:
                    print('%s on %s: %s' % (name, role, 'most time in handlers' if what == 'handler ' else what))
                    for g in got:
                        print('   ', g)
        print()
    fast = [(role, f) for role in ROLES for _, f in logs[role] if f[0] == 'INFO' and len(f) > 4 and f[3] == 'faster than the casualties']
    print('Grows faster than the number of casualties: %d' % len(fast))
    for role, f in fast:
        print('   ', f[1], role, f[4])


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main()
