# Network packets of the server for each step of a run of this mission.
#   python net.py M:\ACME-qa-runs\mplfta20261224061000
# The actor's RPT gives the clock time of each step (START / END lines). perf.csv gives the packets of this PC for each
# second (server and clients run on the same PC, so a packet from the server to a client counts as sent and as received).
import csv, datetime, glob, os, re, sys

run = sys.argv[1]
rpt = glob.glob(os.path.join(run, 'actor', '*.rpt'))
perf = os.path.join(run, 'perf.csv')
if not rpt or not os.path.exists(perf):
    sys.exit('no actor RPT or no perf.csv in ' + run)

def seconds(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

steps, began = [], {}
line = re.compile(r'LFT\|INFO\|(\S+) step\|(START|END) (.*?) at (\d+):(\d+):(\d+)\.(\d+)')
for text in open(rpt[0], encoding='utf-8', errors='replace'):
    m = line.search(text)
    if not m:
        continue
    key, at = m[1] + ' ' + m[3], seconds(*m.group(4, 5, 6, 7))
    if m[2] == 'START':
        began[key] = at
    elif key in began:
        steps.append((key, began.pop(key), at))

rows = list(csv.reader(open(perf, encoding='utf-8', errors='replace')))
head = rows[0]
sent = next(i for i, h in enumerate(head) if 'Datagrams Sent' in h)
got = next(i for i, h in enumerate(head) if 'Datagrams Received' in h)
cpu = next((i for i, h in enumerate(head) if '% Processor Time' in h), None)
data = []
for r in rows[1:]:
    try:
        t = datetime.datetime.strptime(r[0], '%m/%d/%Y %H:%M:%S.%f')
        data.append((seconds(t.hour, t.minute, t.second, t.microsecond // 1000), float(r[sent]), float(r[got]), float(r[cpu]) if cpu and r[cpu].strip() else 0.0))
    except (ValueError, IndexError):
        continue
if not steps or not data:
    sys.exit(f'{len(steps)} steps and {len(data)} samples: nothing to compare')

print(f'{"step":58}{"s":>6}{"sent/s":>9}{"got/s":>9}{"peak":>8}{"packets":>10}{"cpu %":>8}')
for name, a, b in steps:
    if b < a:
        b += 86400          # over midnight
    inside = [d for d in data if a <= (d[0] if d[0] >= a - 43200 else d[0] + 86400) <= b]
    if not inside:
        print(f'{name[:57]:58}{b - a:6.1f}   no sample')
        continue
    n = len(inside)
    print(f'{name[:57]:58}{b - a:6.1f}{sum(d[1] for d in inside) / n:9.0f}{sum(d[2] for d in inside) / n:9.0f}{max(d[1] for d in inside):8.0f}{sum(d[1] for d in inside):10.0f}{sum(d[3] for d in inside) / n:8.0f}')
