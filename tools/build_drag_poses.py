#!/usr/bin/env python3
"""A casualty who is dragged along the ground by the collar: a limp pose, and the same pose slowly swaying.

The game cannot make a dragged casualty a ragdoll (measured 2026-11-18: a unit that hangs on something never
becomes one, a force does nothing to a unit lying in an animation, and a body moves only in the two seconds of
its own fall). So the limbs are animated instead, which costs nothing on the network and is the same on every
machine:

  acme_drag_rest.rtm   the pose, held: chest and head a little off the ground (he hangs by the collar), the head
                       fallen back and to one side, the arms trailing beside the body with limp hands on the
                       ground, legs straight and apart with the feet fallen outward. It is exactly the first
                       frame of the loop below, so the drag can go from one to the other where the loop starts and
                       ends without a snap: he lies so while he is not pulled.
  acme_drag_limp.rtm   the same, looped, while he is pulled: the hands trail and sway a little, the heels wander,
                       the head rolls, each limb at its own time. One slow sway per loop, nothing faster.

B410 (2026-11-28, "the arms kind of just vibrate and flap around"). What it was:
  - a casualty hangs on the drag's carrier, which hangs on the rescuer: two links, and a unit attached through two
    links plays its animations at twice their speed (measured 2026-11-21 with CPR). The old one-second loop ran
    in half a second (1.9 Hz), and the hands' and heels' bounce, written as abs(sin), had a hard corner at twice
    that (3.8 Hz): the vibration.
  - in that loop the wrist went back and forth 7 cm with the arm nearly straight, so the elbow opened and closed
    29 degrees each time (the flapping), the two arms in opposite time.
  - the drag switched between this loop and the held pose (switchMove, no blend) whenever the rescuer's speed
    crossed 0.4 m/s, looked at four times a second: every start, stop or stumble snapped the arms 10 degrees and
    began the loop again.
Now: only the loop's own frequency (no abs, no harmonics), LOOP_SECONDS long in the config, so 2 x 1 / LOOP_SECONDS
on a casualty on the carrier (and half that if a machine plays it at the plain speed); the wrist sways ARM_ALONG
along the body and ARM_OUT out from it with the elbow bent, so the elbow angle hardly changes; the hands are made
limp as on the litter (relax_hand); and the drag changes between the two states only where the loop comes round
to its first frame (fn_dragLocal.sqf).

Made from ACM's lying pose with the tools of build_litter_poses.py. The place of the pelvis is unchanged.
(In the game the model's axes are turned half round against this file's: the neck printed here at y -0.45 is at
y +0.52 there. fn_dragLocal.sqf uses the places measured in the game.)

  python tools/build_drag_poses.py [--output <folder>]
"""
import argparse
import math
from pathlib import Path

import numpy as np

import build_litter_poses as L

# frames of the loop (and one more: the first again, so it closes)
FRAMES = 32
# how long one loop is, in the config (ACME_Drag_Limp: speed = -LOOP_SECONDS)
LOOP_SECONDS = 3.2
# how far each wrist sways (metres, either way): across the line from its shoulder (the arm swings about the
# shoulder) and along it (the elbow bends and opens: kept small)
ARM_OUT = 0.015
ARM_ALONG = 0.003
# for each arm: the wrist's place (out from the middle line, toward the feet from the pelvis, over the ground), how
# far the forearm has fallen onto its little-finger side (degrees), how far the wrist sags toward the palm
# (degrees), how much the fingers curl (1 = a hand at rest), how far the hand points in toward the thigh (degrees),
# and when in the loop it sways (radians; not opposite each other: two arms that swing in turn look like swimming)
ARMS = {"left": (0.30, 0.04, 0.08, 30, 8, 1.0, 4, 0.0),
        "right": (0.31, 0.06, 0.08, 24, 10, 1.12, 6, 0.9)}


def pose_drag(source, phase=None):
    """phase None: the held pose. Otherwise the pose at this angle (radians) of the loop."""
    pose = {b: m.copy() for b, m in source.items()}
    origin, head, left, up = L.body_frame(pose)

    def wave(amount, shift=0.0):
        return 0.0 if phase is None else amount * math.sin(phase + shift)

    # the chest and the head, lifted by what he is pulled by
    lift = math.radians(9) + wave(math.radians(0.3), 0.4)
    at = L.joint(pose, "spine1")
    L.swing(pose, "spine1", at, L.turn(head, math.cos(lift) * head + math.sin(lift) * up))
    # the head falls back and to the side, and rolls a little
    back = math.radians(11)
    roll = math.radians(7) + wave(math.radians(2.0), 2.1)
    at = L.joint(pose, "neck")
    L.swing(pose, "neck", at, L.turn(up, math.cos(back) * up + math.sin(back) * head))
    L.swing(pose, "neck", at, L.turn(up, math.cos(roll) * up + math.sin(roll) * left))
    # the legs: straight, apart, the feet fallen outward; each heel wanders a little at its own time, on the ground
    for side, sign, shift in (("left", 1, 0.0), ("right", -1, 2.5)):
        hip = L.joint(pose, side + "upleg")
        length = np.linalg.norm(L.PIV[side + "leg"] - L.PIV[side + "upleg"]) + np.linalg.norm(L.PIV[side + "foot"] - L.PIV[side + "leg"])
        lateral = (hip - origin) @ left
        out = sign * 0.15 + wave(0.012, shift)
        height = 0.075
        ankle = origin + head * ((hip - origin) @ head) + left * out + up * height
        ankle = ankle - head * math.sqrt(max((length * 0.995) ** 2 - (out - lateral) ** 2 - (height - hip[2]) ** 2, 0))
        L.limb(pose, side + "upleg", side + "leg", side + "foot", ankle, up)
        # the foot keeps its ankle; the limp leg rolls outward in the hip, and rolls a little as it is dragged
        L.roll_leg(pose, side, sign, left, up, 32 + math.degrees(wave(0.03, shift + 1.0)))
    # the arms: beside the body and a little away from it, trailing toward the feet, the elbow a little bent and
    # out (never in through the body), the hands limp on the ground
    for side, sign in (("left", 1), ("right", -1)):
        out, along, height, half_turn, sag, curl, inward, shift = ARMS[side]
        wrist = origin + left * (sign * out) - head * along + up * height
        # it sways about the shoulder (across the line from the shoulder to the wrist, on the ground), so the arm
        # swings as a whole and the elbow hardly bends: a limp arm dragged over the ground
        reach = wrist - L.joint(pose, side + "arm")
        reach[2] = 0
        across = L.unit(np.cross(up, reach))
        wrist = wrist + across * wave(ARM_OUT, shift) + L.unit(reach) * wave(ARM_ALONG, shift + 1.2)
        L.limb(pose, side + "arm", side + "forearm", side + "hand", wrist, left * sign * 0.6 - up * 0.8)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=L.OUTPUT)
    args = parser.parse_args()
    names, mats = L.read_rtm(L.SOURCE)
    lower = [n.lower() for n in names]
    source = {b: mats[0, i] for i, b in enumerate(lower)}
    args.output.mkdir(parents=True, exist_ok=True)
    # the held pose is the loop's first frame, exactly
    rest = pose_drag(source, 0.0)
    report("rest", rest)
    L.write_rtm(args.output / "acme_drag_rest.rtm", names, np.array([[rest[b] for b in lower]] * 2))
    loop = []
    for k in range(FRAMES):
        pose = pose_drag(source, 2 * math.pi * k / FRAMES)
        report("limp %2d" % k, pose)
        loop.append([pose[b] for b in lower])
    loop.append(loop[0])
    L.write_rtm(args.output / "acme_drag_limp.rtm", names, np.array(loop))
    print("wrote acme_drag_rest.rtm and acme_drag_limp.rtm (loop %.1f s in the config: %.2f Hz, %.2f Hz on a casualty hung on the carrier)" % (
        LOOP_SECONDS, 1 / LOOP_SECONDS, 2 / LOOP_SECONDS))


if __name__ == "__main__":
    main()
