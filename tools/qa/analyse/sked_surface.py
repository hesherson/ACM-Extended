"""Summarise SQ runs: per building and phase, the gap statistics of the dragging phases and the resting gaps.
usage: python summ.py <run dir> [<run dir> ...]"""
import glob
import re
import sys


def load(run):
    rpt = sorted(glob.glob(run.rstrip("/\\") + "/*.rpt"))[-1]
    stat, rest, misc = {}, {}, []
    stat2, walls, jumps = {}, [], {}
    errors = 0
    for line in open(rpt, encoding="utf-8", errors="replace"):
        if "Error in expression" in line or "Error position" in line:
            errors += 1
        if "SQ| " not in line:
            continue
        body = line.split("SQ| ", 1)[1].rstrip()
        parts = body.split("|")
        if parts[0] == "STAT":
            m = re.search(r"frames (\d+)\|mean of the largest gap ([-\d.e]+)\|largest ([-\d.e]+)\|smallest ([-\d.e]+)\|over 3 cm (\d+)%\|over 5 cm (\d+)%\|over 10 cm (\d+)%\|over 30 cm (\d+)%\|deepest under a surface ([-\d.e]+) \(frames over 5 cm: (\d+)\)", body)
            if m:
                stat[(parts[1], parts[2])] = [float(x) for x in m.groups()]
        elif parts[0] == "STAT2":
            m = re.search(r"largest move of an end in one frame ([-\d.e]+)\|frames an end moved faster than 3.5 m/s (\d+)\|longest time over 30 cm ([-\d.e]+)\|deepest into the surface under it ([-\d.e]+) \(frames over 10 cm: (\d+)\)\|largest gap of an end ([-\d.e]+) \(frames over 30 cm: (\d+)\)\|deepest under a surface that is less than 0.6 m over it ([-\d.e]+) \(frames: (\d+)\)", body)
            if m:
                stat2[(parts[1], parts[2])] = [float(x) for x in m.groups()]
        elif parts[0] == "J":
            jumps[(parts[1], parts[2])] = jumps.get((parts[1], parts[2]), 0) + 1
        elif parts[0] == "WALL" or parts[0] == "TALON":
            walls.append(body[:330])
        elif parts[0] == "REST":
            m = re.search(r"gap \[([^\]]*)\]\|sink \[([^\]]*)\].*\|up \[([^\]]*)\]", body)
            if m:
                w = re.search(r"\|wall (\d+) ?(\S*)", body)
                rest[(parts[1], parts[2])] = (m.group(1), m.group(2), m.group(3), w.group(1) if w else "?", w.group(2) if w else "")
        elif parts[0] in ("LAYOUT", "STRAP", "WALK", "START", "DONE") or (parts[0] == "DRAG" and "begun" in body):
            misc.append(body[:230])
    return stat, rest, misc, errors, rpt, stat2, walls


for run in sys.argv[1:]:
    stat, rest, misc, errors, rpt, stat2, walls = load(run)
    print("=" * 20, run, "| script errors in RPT:", errors)
    print("-- dragging (frames, mean of largest gap, largest, smallest, %>5cm, %>10cm, %>30cm, deepest under, frames under)")
    for (b, ph), v in sorted(stat.items()):
        if ph.startswith("drag") or ph == "lifted" or ph.startswith("talon"):
            print(f"{b:22s} {ph:18s} n={int(v[0]):5d} mean={v[1]:6.3f} max={v[2]:6.3f} min={v[3]:6.3f} >5cm={int(v[5]):3d}% >10cm={int(v[6]):3d}% >30cm={int(v[7]):3d}% under={v[8]:5.2f} ({int(v[9])})")
    if stat2:
        print("-- dragging, more (largest move of an end in a frame, frames faster than 3.5 m/s, longest time over 30 cm, deepest into the surface under it (frames >10 cm), largest gap of an end (frames >30 cm), under a step: deepest (frames))")
        tot = {}
        for (b, ph), v in sorted(stat2.items()):
            if (ph.startswith("drag") or ph.startswith("talon")) and not ph.endswith("still"):
                n = int(stat[(b, ph)][0]) if (b, ph) in stat else 0
                print(f"{b:22s} {ph:18s} n={n:5d} move={v[0]:6.3f} fast={int(v[1]):3d} long30={v[2]:5.2f}s into={v[3]:5.3f} ({int(v[4])}) endgap={v[5]:6.3f} ({int(v[6])}) buried={v[7]:5.2f} ({int(v[8])})")
                if ph.startswith("drag"):
                    t = tot.setdefault("all drags", [0, 0.0, 0, 0.0, 0.0, 0, 0.0, 0, 0])
                    t[0] += n; t[1] = max(t[1], v[0]); t[2] += int(v[1]); t[3] = max(t[3], v[2]); t[4] = max(t[4], v[3]); t[5] += int(v[4]); t[6] = max(t[6], v[5]); t[7] += int(v[6]); t[8] += int(v[8])
        for k, t in tot.items():
            print(f"{k:22s} frames {t[0]} largest move {t[1]:.3f} fast frames {t[2]} longest over 30 cm {t[3]:.2f}s deepest into {t[4]:.3f} (frames >10 cm {t[5]}) largest end gap {t[6]:.3f} (frames >30 cm {t[7]}) frames under a step {t[8]}")
    print("-- at rest (gap head, middle, foot | sunk under a surface | up | lines of its outline in something solid)")
    bad = {"set down": [0, 0], "let go": [0, 0], "wall trial": [0, 0]}
    for (b, ph), v in sorted(rest.items()):
        gaps = [float(x) for x in v[0].split(",")] if v[0] else []
        up = [float(x) for x in v[2].split(",")] if v[2] else [0, 0, 1]
        # (on an uneven floor one end of a stiff board is in the air: thrown is on its side, or its middle in the air)
        thrown = up[2] < 0.9 or (len(gaps) == 3 and (gaps[1] > 0.25 or max(gaps) > 0.6))
        inwall = v[3] not in ("0", "?")
        kind = "wall trial" if ph.startswith("wall_") else "set down" if ph.startswith("setdown") else "let go" if ph.startswith("dropped") else None
        if kind:
            bad[kind][0] += 1
            bad[kind][1] += 1 if (thrown or inwall) else 0
        print(f"{b:22s} {ph:18s} gap [{v[0]}] sink [{v[1]}] up [{v[2]}] wall {v[3]} {v[4]}{'  <-- THROWN' if thrown else ''}{'  <-- IN SOMETHING SOLID' if inwall else ''}")
    print("-- thrown (up under 0.9, its middle over 25 cm or an end over 60 cm in the air) or left in something solid:", ", ".join(f"{k}: {v[1]} of {v[0]}" for k, v in bad.items()))
    for w in walls:
        print("  ", w)
    print("-- notes")
    for m in misc:
        if m.startswith(("LAYOUT", "STRAP", "START", "DONE")) or "stuck true" in m:
            print("  ", m)
