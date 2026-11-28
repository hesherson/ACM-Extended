"""The slung rifle in the mirrored BVM side poses (acme_bvm_side*_l_*.rtm).

"my gun floats when switching from CPR to BVM" (2026-11-27): the mirrored sets were made by reflecting every bone
(tools/build_bvm_poses.py mirror). A rifle is not a left/right pair: its bone ("weapon", and "launcher") carries the
weapon from where it sits in the rest pose, at the right hand, and the reflected bone carried it 2.56 m away from the
body. Here each mirrored file gets its weapon and launcher bones again from its unmirrored twin, riding the mirrored
chest (spine3) exactly as they ride the chest there, so the rifle stays slung on his back.

  python tools/fix_bvm_mirrored_weapon.py          rewrite the files
  python tools/fix_bvm_mirrored_weapon.py --check  only report (exit 1 if a rifle is off the back)
The generator's mirror() does the same since this fix, so regenerated files need no second pass.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_litter_poses as L  # noqa: E402

ANIM = ROOT / "addons/acm_extended/animations"
RIDERS = ("weapon", "launcher")


def twin(path):
    """acme_bvm_side_lo_aw_l_loop.rtm -> acme_bvm_side_lo_aw_loop.rtm"""
    parts = path.stem.split("_")
    i = len(parts) - 1 - parts[::-1].index("l")
    return path.with_name("_".join(parts[:i] + parts[i + 1:]) + ".rtm")


def off_back(names, mats, ref_names, ref_mats):
    """The largest distance between where the weapon bone carries the rifle and where the twin has it on the chest."""
    low, rlow = [n.lower() for n in names], [n.lower() for n in ref_names]
    worst = 0.0
    for fr, rf in zip(mats, ref_mats):
        want = fr[low.index("spine3")] @ np.linalg.inv(rf[rlow.index("spine3")]) @ rf[rlow.index("weapon")]
        worst = max(worst, float(np.abs(fr[low.index("weapon")] - want).max()))
    return worst


def main():
    check = "--check" in sys.argv
    bad = 0
    for path in sorted(ANIM.glob("acme_bvm_side*_l_*.rtm")):
        ref = twin(path)
        names, mats = L.read_rtm(path)
        ref_names, ref_mats = L.read_rtm(ref)
        if len(mats) != len(ref_mats):
            raise SystemExit("%s and %s differ in length" % (path.name, ref.name))
        before = off_back(names, mats, ref_names, ref_mats)
        if check:
            if before > 1e-3:
                bad += 1
                print("%-34s rifle off the back (%.2f)" % (path.name, before))
            continue
        low, rlow = [n.lower() for n in names], [n.lower() for n in ref_names]
        for fr, rf in zip(mats, ref_mats):
            ride = fr[low.index("spine3")] @ np.linalg.inv(rf[rlow.index("spine3")])
            for bone in RIDERS:
                if bone in low and bone in rlow:
                    fr[low.index(bone)] = ride @ rf[rlow.index(bone)]
        L.write_rtm(path, names, mats)
        print("%-34s %d frames, weapon was off by %.2f" % (path.name, len(mats), before))
    if check:
        print("mirrored side poses checked:", "all rifles on the back" if not bad else "%d files wrong" % bad)
        raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
