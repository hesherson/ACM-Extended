"""python summ.py <run dir>: TQA lines, script errors and shot list from the run's RPT."""
import sys, re, glob, os
d = sys.argv[1]
rpts = glob.glob(os.path.join(d, "*.rpt"))
txt = open(rpts[0], encoding="utf-8", errors="replace").read() if rpts else ""
lines = txt.splitlines()
tq = [l for l in lines if "TQA|" in l or "VW| DONE" in l]
errs = []
for i, l in enumerate(lines):
    if "Error in expression" in l or re.search(r"Error (Undefined|Type|Missing|Zero|Generic|Foreign|Local|Reserved|Invalid|position|Division|select|Ungültig)", l) or "Error Undefined" in l:
        errs.append("\n".join(lines[max(0, i - 2): i + 6]))
other = [l for l in lines if ("Warning Message" in l or "ERROR" in l) and "TQA|" not in l]
print("\n".join(tq))
print("\n==== script errors:", len(errs))
for e in errs[:25]:
    print("----\n" + e)
print("\n==== other ERROR/Warning lines:", len(other))
for l in other[:30]:
    print(l)
pngs = sorted(glob.glob(os.path.join(d, "**", "*.png"), recursive=True))
print("\n==== pngs:", len(pngs))
