"""Level the right arm in the four original spasm gestures.

Pass a directory of unbinarized spasm{0,4,5,6}.rtm files from the game.
Preserve the original RTM header, motion, phases and all unrelated bone keys.
"""
import argparse
from pathlib import Path
import struct

import numpy as np

import build_litter_poses as rig


JOINTS = ("rightarm", "rightforearm", "righthand")


def level_arm(frame, names, rest, resting_directions):
    pose = dict(zip(names, frame))
    points = [rig.joint(pose, b) for b in JOINTS]
    # Follow the rolling shoulder, keeping the palm and arm-roll bones in their
    # resting plane. Level joint centers alone still lets the hand twist upright.
    translation = np.eye(4)
    translation[:3, 3] = points[0] - rig.joint(rest, JOINTS[0])
    for bone in rig.tree("rightarm"):
        pose[bone] = translation @ rest[bone]
    for i, bone in enumerate(JOINTS[:2]):
        pivot = rig.joint(pose, bone)
        direction = rig.joint(pose, JOINTS[i + 1]) - pivot
        # Retain some side-to-side motion. As the original arm approaches
        # vertical its azimuth becomes undefined; favor its resting direction.
        target = 0.65 * resting_directions[i] + 0.35 * rig.unit(points[i + 1] - points[i])
        target[2] = 0
        rig.swing(pose, bone, pivot, rig.turn(direction, target))
    return pose


def adapt(source, output):
    raw = bytearray(source.read_bytes())
    if raw[:8] != b"RTM_0101":
        raise ValueError(f"{source} must be an unbinarized RTM_0101")
    source_names, frames = rig.read_rtm(source)
    names = [b.lower() for b in source_names]
    chain = set(rig.tree("rightarm"))
    rest = dict(zip(names, frames[0]))
    axes = np.diff([rig.joint(rest, b) for b in JOINTS], axis=0)
    axes[:, 2] = 0
    resting_directions = [rig.unit(axis) for axis in axes]
    for i, bone in enumerate(JOINTS[:2]):
        pivot = rig.joint(rest, bone)
        direction = rig.joint(rest, JOINTS[i + 1]) - pivot
        rig.swing(rest, bone, pivot, rig.turn(direction, resting_directions[i]))
    offset = 28 + 32 * len(names)
    for frame in frames:
        pose = level_arm(frame, names, rest, resting_directions)
        offset += 4  # original frame phase
        for bone in names:
            if bone in chain:
                m = pose[bone]
                order = (0, 2, 1)
                data = [m[row, col] for col in (*order, 3) for row in order]
                struct.pack_into("<12f", raw, offset + 32, *data)
            offset += 80
    output.write_bytes(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, default=rig.ROOT/"addons/acm_extended/animations")
    args = parser.parse_args()
    for n in (0, 4, 5, 6):
        adapt(args.source/f"spasm{n}.rtm", args.out/f"acme_seizure_{n}.rtm")

