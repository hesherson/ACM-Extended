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


def close_drag_hand(pose, closure):
    """Roll the four fingers around the sleeve, then lay the thumb over them."""
    hand = "lefthand"
    def joint(name):
        return L.joint(pose, hand+name)
    forward = L.unit(joint("middle1")-joint(""))
    across = L.unit(joint("pinky1")-joint("index1"))
    palm = -L.unit(np.cross(forward,across))
    across = L.unit(np.cross(forward,palm))
    # The fingertip keeps rotating in the same direction after the middle
    # phalanx passes perpendicular. This brings the pads back to the palm.
    for finger,bends in (("index",(78,92,52)),("middle",(82,95,54)),
                         ("ring",(84,95,56)),("pinky",(86,94,57))):
        along = L.unit(joint(finger+"2")-joint(finger+"1"))
        hinge = L.unit(np.cross(along,palm))
        for i,bend in enumerate(bends,1):
            bone = finger+str(i)
            L.swing(pose,hand+bone,joint(bone),L.spin(hinge,math.radians(bend*closure)))
    # Reach across the folded index finger with the thumb pad. Its middle
    # joint stays outboard, leaving the web space around the grip unobstructed.
    if closure == 0:
        return
    root = joint("thumb1")
    ip = joint("thumb3")
    length = sum(np.linalg.norm(L.PIV[hand+"thumb"+str(i+1)]-L.PIV[hand+"thumb"+str(i)]) for i in (1,2))
    goal = joint("index3") + across*.010 + palm*.014
    goal = root + L.unit(goal-root)*min(np.linalg.norm(goal-root),length*.91)
    open_hint = L.unit(joint("thumb2")-root)
    hint = open_hint*(1-closure) + (-across+palm*.45)*closure
    L.limb(pose,hand+"thumb1",hand+"thumb2",hand+"thumb3",ip+(goal-ip)*closure,hint)
    # The thumbnail faces out and the distal pad lies over the first two
    # fingers. Keep the original thumb orientation at the open endpoint.
    direction = pose[hand+"thumb3"][:3,:3] @ L.unit(L.PIV[hand+"thumb3"]-L.PIV[hand+"thumb2"])
    target = L.unit(joint("middle3")+palm*.010-joint("thumb3"))
    L.swing(pose,hand+"thumb3",joint("thumb3"),L.turn(direction,L.unit(direction*(1-closure)+target*closure)))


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
    # Start the pulling arm in its neutral pose relative to the chest. The
    # source gesture carries an IV bag and has its own shoulder and wrist roll.
    for bone in L.tree("leftshoulder"):
        arm[bone] = arm["spine3"].copy()
    chest_axes = arm["spine3"][:3, :3]
    frames = []
    for t in np.linspace(0, 1, 13):
        pose = {b: m.copy() for b, m in arm.items()}
        ease = t*t*(3-2*t)
        shoulder = L.joint(pose, "leftarm")
        # Keep a slight bend under load and let the elbow soften on release.
        wrist = shoulder + chest_axes @ [0.065, 0.15 - 0.04*ease, -0.53 + 0.014*ease]
        L.limb(pose, "leftarm", "leftforearm", "lefthand", wrist, chest_axes @ [0.2, 1.0, 0])
        # The palm follows the forearm. Only the digits turn around the grip.
        close_drag_hand(pose, 1-ease)
        frames.append([pose[b.lower()] for b in arm_names])
    L.write_rtm(args.output / "acme_drag_grip.rtm", arm_names, np.array([frames[0]] * 2))
    L.write_rtm(args.output / "acme_drag_hand_open.rtm", arm_names, np.array(frames))


if __name__ == "__main__":
    main()

