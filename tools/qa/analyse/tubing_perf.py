"""Pulls the M| measure lines (and shape/mode lines, errors) out of a TP/TPM run's RPT files.  python parse.py <run dir>"""
import sys, re
from pathlib import Path
run = Path(sys.argv[1])
for rpt in sorted(run.rglob("*.rpt")):
    print("==", rpt.relative_to(run))
    txt = rpt.read_text(errors="replace")
    rows = []
    for line in txt.splitlines():
        m = re.search(r"(TP[BM])\| (.*)$", line)
        if m:
            body = m.group(2)
            if body.startswith("M|"):
                parts = body.split("|")
                kv = dict(p.split("=", 1) for p in parts[3:])
                rows.append((parts[1], parts[2], kv))
            elif body.startswith("SRV|"):
                continue
            else:
                print("  ", body[:400])
    for impl, label, kv in rows:
        print(f"  {impl:5} {label:16} " + " ".join(f"{k}={v}" for k, v in kv.items()))
    srv = [l for l in txt.splitlines() if "TPM| SRV|" in l]
    if srv:
        by = {}
        for l in srv:
            f = dict(p.split("=", 1) for p in l.split("SRV|", 1)[1].split("|")[1:])
            by.setdefault(f["phase"], []).append(f)
        for ph, fs in by.items():
            avg = lambda k: sum(float(x[k]) for x in fs) / len(fs)
            print(f"  SRV {ph:14} n={len(fs)} fps={avg('fps'):.1f} fpsMin={avg('fpsMin'):.1f} ropes={max(int(x['ropes']) for x in fs)} ropeSegments={max(int(x['ropeSegments']) for x in fs)} objects={max(int(x['objects']) for x in fs)} all={max(int(x['all']) for x in fs)}")
    errs = [l for l in txt.splitlines() if re.search(r"Error|error in expression|Warning Message", l) and "TPB|" not in l]
    print("  error lines:", len(errs))
    for l in errs[:25]:
        print("   !", l[:300])
