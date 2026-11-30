#!/usr/bin/env python3
"""Build held collar-drag poses. The controller blends them as the pull starts, turns and stops."""
import argparse
import math
from pathlib import Path

import numpy as np

import build_litter_poses as L

ARMS = {"left": (0.30, 0.00, 0.105, 30, 8, 1.0, 4),
        "right": (0.31, 0.02, 0.105, 24, 10, 1.12, 6)}


def pose_drag(source, tension, trail):
    """Trail displaces the loose limbs opposite the direction of a turn."""
    pose = {b: m.copy() for b, m in source.items()}
    origin, head, left, up = L.body_frame(pose)

    # Keep the source lying pose from the pelvis through the head in every phase.
    # The heels stay low and trail laterally through a turn.
    for side, sign in (("left", 1), ("right", -1)):
        hip = L.joint(pose, side + "upleg")
        length = np.linalg.norm(L.PIV[side + "leg"] - L.PIV[side + "upleg"]) + np.linalg.norm(L.PIV[side + "foot"] - L.PIV[side + "leg"])
        lateral = (hip - origin) @ left
        out = sign * 0.15 + 0.078 * trail
        height = 0.075
        ankle = origin + head * ((hip - origin) @ head) + left * out + up * height
        ankle = ankle - head * math.sqrt(max((length * 0.995) ** 2 - (out - lateral) ** 2 - (height - hip[2]) ** 2, 0))
        L.limb(pose, side + "upleg", side + "leg", side + "foot", ankle, up)
        # the foot keeps its ankle; the limp leg rolls outward in the hip, and rolls a little as it is dragged
        L.roll_leg(pose, side, sign, left, up, 32 + sign * 4 * trail)
    # the arms: beside the body and a little away from it, trailing toward the feet, the elbow a little bent and
    # out (never in through the body), the hands limp on the ground
    for side, sign in (("left", 1), ("right", -1)):
        out, along, height, half_turn, sag, curl, inward = ARMS[side]
        wrist = origin + left * (sign * out) - head * along + up * height
        wrist += left * (0.03 * trail) - head * (0.022 * tension)
        L.limb(pose, side + "arm", side + "forearm", side + "hand", wrist, left * sign - up * 0.2)
        aim = -head * math.cos(math.radians(inward)) - left * (sign * math.sin(math.radians(inward)))
        L.relax_hand(pose, side, up, half_turn, sag, curl, aim)
    return pose


def elbow_angle(pose, side):
    shoulder, elbow, wrist = (L.joint(pose, side + b) for b in ("arm", "forearm", "hand"))
    a, b = shoulder - elbow, wrist - elbow
    return math.degrees(math.acos(max(-1.0, min(1.0, (a @ b) / np.linalg.norm(a) / np.linalg.norm(b)))))


def report(name, pose):
    origin, head, left, up = L.body_frame(pose)
    low, lowest = min((L.joint(pose, b)[2], b) for b, _ in L.H if b not in ("camera", "weapon", "launcher"))
    neck = L.joint(pose, "neck")
    feet = (L.joint(pose, "leftfoot") + L.joint(pose, "rightfoot")) / 2
    print("%s | lowest joint %s %.3f | neck (model x, y, z) %.3f %.3f %.3f | middle of the feet %.3f %.3f %.3f | elbows %.0f %.0f" % (
        name, lowest, low, *neck, *feet, elbow_angle(pose, "left"), elbow_angle(pose, "right")))
    if low < 0.01:
        raise ValueError("%s has %s %.3f m over the ground" % (name, lowest, low))
    # no arm in through the body: elbow and wrist stay out beside the trunk
    for side, sign in (("left", 1), ("right", -1)):
        for b in ("forearm", "hand"):
            if sign * ((L.joint(pose, side + b) - origin) @ left) < 0.2:
                raise ValueError("%s: %s%s is inside the body" % (name, side, b))


def write_webbing(path):
    from build_pocket_bvm import PModel, RES_PROPS, col, write
    model = PModel()
    # One metre between shoulder and fist. Two flat strips meet inside the grip.
    for sign in (-1, 1):
        for face in (-1, 1):
            corners = [(sign*.045-.010,-.5), (sign*.045+.010,-.5),
                       (sign*.008+.010,.5), (sign*.008-.010,.5)]
            points = [model.addf((x,face*.001,y)) for x,y in corners]
            model.quad(points,col(.064,.069,.047),(0,face,0),False)
    write(path, [model.level(1.0, RES_PROPS)])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=L.OUTPUT)
    args = parser.parse_args()
    names, mats = L.read_rtm(L.SOURCE)
    lower = [n.lower() for n in names]
    source = {b: mats[0, i] for i, b in enumerate(lower)}
    args.output.mkdir(parents=True, exist_ok=True)
    for name, tension, trail in (("rest", 0, 0), ("limp", 1, 0),
                                 ("trail_left", 1, 1), ("trail_right", 1, -1)):
        pose = pose_drag(source, tension, trail)
        report(name, pose)
        L.write_rtm(args.output / f"acme_drag_{name}.rtm", names, np.array([[pose[b] for b in lower]] * 2))

    write_webbing(args.output / "acme_drag_webbing.p3d")

    # Use the existing upright medical gesture's torso and mirror its right arm.
    from build_bvm_poses import mirror
    arm_names, frames = L.read_rtm(L.ROOT / "addons/acm_extended/animations/acme_hangbag_arm_hold.rtm")
    arm = mirror({b.lower(): frames[0, i] for i, b in enumerate(arm_names)})
    shoulder = L.joint(arm, "leftarm")
    wrist = shoulder + np.array([0.05, 0.22, -0.58])
    L.limb(arm, "leftarm", "leftforearm", "lefthand", wrist, np.array([0.9, 0.4, 0]))
    L.relax_hand(arm, "left", np.array([0, 0, 1.0]), 38, 8, 2.2, np.array([0, 1.0, 0]))
    L.write_rtm(args.output / "acme_drag_grip.rtm", arm_names,
                np.array([[arm[b.lower()] for b in arm_names]] * 2))


if __name__ == "__main__":
    main()

