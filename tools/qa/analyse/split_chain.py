"""Cuts the logs of a run_chain.ps1 run at the borders of its missions: <run>/<part>/<role>/<role>.rpt, and writes result.txt.

    python split_chain.py <run folder>
"""
import csv, os, re, shutil, sys

run = sys.argv[1]
START = re.compile(r"CHN\|start\|(\w+)")
order, ends, tally = [], {}, {}
for role in ("server", "actor", "helper", "watch"):
    folder = os.path.join(run, role)
    # (".left": the log of a player who left on purpose and joined again. ".refused": Steam did not let him in)
    logs = sorted(f for f in os.listdir(folder) if f.endswith((".rpt", ".left"))) if os.path.isdir(folder) else []
    out, head, begun = None, [], set()
    for line in (l for f in logs for l in open(os.path.join(folder, f), encoding="utf-8", errors="replace")):
        m = START.search(line)
        if m:
            part = m[1]
            os.makedirs(os.path.join(run, part, role), exist_ok=True)
            if out:
                out.close()
            out = open(os.path.join(run, part, role, role + ".rpt"), "a" if part in begun else "w", encoding="utf-8")
            begun.add(part)
            out.writelines(head)      # (what comes before the line belongs to this mission too: its functions are read before init.sqf)
            head = []
            if part not in order:
                order.append(part)
        void = re.search(r"CHN\|void\|(\w+)", line)      # (a player was silent: this start does not count)
        if void:
            begun.discard(void[1])
            tally.get(void[1], {}).pop(role, None)
        if re.search(r"CHN\|end\|(\w+)\|(.*)", line):
            e = re.search(r"CHN\|end\|(\w+)\|(.*)", line)
            ends[e[1]] = e[2].strip()
        verdict = re.search(r"\b[A-Z]{3,4}R?\|(PASS|FAIL)\|", line) or re.search(r"\|(PASS|FAIL)(?:\||$)", line)
        if verdict and out and role in ("actor", "helper", "server"):
            tally.setdefault(part, {}).setdefault(role, [0, 0])[verdict[1] == "FAIL"] += 1
        # the start of the next mission: the engine says so before any script of it runs
        if out and "CHN|end|" not in line and re.search(r"Mission (file|world): |Reading mission", line) and part in ends:
            out.close()
            out = None
        (out.write if out else head.append)(line)
    if out:
        out.close()
with open(os.path.join(run, "result.txt"), "w", encoding="utf-8") as f:
    for part in order:
        if os.path.exists(os.path.join(run, "perf.csv")):
            shutil.copy(os.path.join(run, "perf.csv"), os.path.join(run, part, "perf.csv"))
        text = "; ".join(f"{r} {p} PASS {x} FAIL" for r, (p, x) in tally.get(part, {}).items())
        line = f"{part} | {ends.get(part, 'NOT FINISHED')} | {text}"
        print(line)
        f.write(line + "\n")
