"""Make one arms-only carrier treatment reach from ACME's standing CPR entry."""
from pathlib import Path

import numpy as np

from build_standing_poses import BVM, CPR, C, L, Pose, tree, two_bone


def build():
    src = C.read(str(Path(CPR) / "acme_cpr_in_s.rtm"))
    times = np.linspace(0, 1, 39)
    frames = []
    for t in times:
        p = Pose(src["names"], src["R"][0], src["T"][0])
        for side, sign in (("left", 1), ("right", -1)):
            # Brace with the left, then work slightly inward with the right. No compression or root motion.
            u = np.clip(min(t - .045 * (sign < 0), 1 - t - .035 * (sign > 0)) / .32, 0, 1)
            w = u * u * (3 - 2 * u)
            slide = .5 - .5 * np.cos(2 * np.pi * np.clip((t - .36) / .35, 0, 1))
            hand = side + "hand"
            i = p.idx[hand]
            start = p.j(hand)
            touch = p.hips() + np.array([sign * .104, .216, -.419])
            if sign < 0:
                touch += slide * np.array([.042, -.009, -.025])
            target = (1 - w) * start + w * touch
            target[1] += .09 * np.sin(np.pi * w)
            two_bone(p, side + "arm", side + "forearm", hand, target, np.array([sign * .65, -.55, .68]))
            palm = L.slerp(src["R"][0, i], src["R"][-1, i], w)
            palm = C.rot_axis(np.array([1., 0., 0.]), -.36 * w) @ palm
            p.move(tree(hand), palm @ p.R[i].T, p.j(hand))
            assert np.linalg.norm(p.j(hand) - target) < .004
        frames.append(p)
    C.write(str(Path(BVM) / "acme_carrier_reach.rtm"), dict(src, times=times,
            R=np.stack([p.R for p in frames]), T=np.stack([p.T for p in frames])))


if __name__ == "__main__":
    build()
