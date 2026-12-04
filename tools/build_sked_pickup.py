"""Build SKED ground reaches and their in-game palm target tables."""
import math

import numpy as np

import build_litter_poses as rig
from build_drag_poses import close_drag_hand


def smooth(value):
    t = np.clip(value, 0, 1)
    return t*t*(3-2*t)


def frame(t, crouch):
    low = smooth(t/.45) * (1-smooth((t-.52)/.48))
    idle = .26 if crouch else 0.
    squat = idle + (.565-idle)*low
    pose = {b: np.eye(4) for b,_ in rig.H}
    for matrix in pose.values():
        matrix[:3,3] = [0, .13*squat, 1.008-squat]
    for side,sign in (("left",1),("right",-1)):
        foot = np.array([.152*sign,.065+.052*sign,.116])
        rig.limb(pose,side+"upleg",side+"leg",side+"foot",foot,np.array([sign*.14,-1.,0.]))
        # Preserve the sole's world orientation after solving at knee and ankle.
        rig.swing(pose,side+"foot",rig.joint(pose,side+"foot"),pose[side+"foot"][:3,:3].T)
    pitch = math.radians(12+(74-12)*low)
    rig.swing(pose,"spine",rig.joint(pose,"spine"),rig.spin([1,0,0],pitch))
    rig.swing(pose,"neck",rig.joint(pose,"neck"),rig.spin([1,0,0],-.34*pitch))
    wrist = np.array([.245, .10-.55*low, .945-idle-(.945-idle-.084)*low])
    rig.limb(pose,"leftarm","leftforearm","lefthand",wrist,np.array([.8,.35,-.2]))
    close_drag_hand(pose,smooth((t-.38)/.14))
    return pose


def write_pickup(name, poses, names, grip):
    # The towing gesture owns the left shoulder through the fingertips. Match
    # that whole chain in the moving chest frame during the last part of the rise.
    arm = rig.tree("leftshoulder")
    chest_inverse = np.linalg.inv(grip["spine3"])
    frames = []
    for t, pose in zip(np.linspace(0, 1, len(poses)), poses):
        weight = smooth((t-.60)/.32)
        if weight > 0:
            chest = pose["spine3"] @ chest_inverse
            target = {**pose, **{b: chest @ grip[b] for b in arm}}
            pose = rig.between(pose, target, weight) if weight < 1 else target
        frames.append([pose[b.lower()] for b in names])
    # Eight extra samples hold the last pose while the controller changes masks.
    rig.write_rtm(rig.OUTPUT/f"sked_pickup_{name}.rtm", names, frames + [frames[-1]]*8)


# The animation bank is addressed by start phase. Each slot is an ordinary
# reach, with a resting grip at the end to tolerate a late network handoff.
SLOT_SECONDS = 1.30
SAMPLE_TIMES = (0,.10,.23,.35,.45,.52,.60,.72,.83,.92,1.0,1.25)
# The neutral kneeling and prone pelvis bases sampled from Arma's Memory LOD.
# Runtime selection transforms the actual sleeve through the live pelvis basis.
BASES = {
    "Kneel": (.427, (.332,.931,.150), (.220,-.231,.948)),
    "Prone": (.121, (.093,.052,-.994), (-.048,.998,.047)),
}
FLIP = np.diag([-1.,-1.,1.])
PALM = np.array([.6183,.07325,.0012])
MARKER_OFFSET = np.array([.0004,.001,-.010])


def pelvis_basis(stance):
    height, forward, up = BASES[stance]
    forward = rig.unit(forward)
    right = rig.unit(np.cross(forward, up))
    return np.column_stack((right, forward, np.cross(right,forward))), np.array([0.,0.,height])


def reach_bank(stance, names, grip):
    import struct
    basis, origin = pelvis_basis(stance)
    prone = stance == "Prone"
    columns = []
    samples = []
    phases = []
    # Keep the RTM ancestors needed by the upper-body mask.
    bones = {"pelvis", "spine", "spine1", "spine2", "spine3", "neck", "neck1", *rig.tree("leftshoulder")}
    names = [n for n in names if n.lower() in bones]
    arm = rig.tree("leftshoulder")
    chest_inverse = np.linalg.inv(grip["spine3"])
    for z in (-.12,-.055,.011,.077,.145,.21):
        for y in np.arange(-.12,.96,.09):
            for x in np.arange(-.44,.20,.09):
                goal = np.array([x,y,z])
                slot = len(columns)
                for t in SAMPLE_TIMES:
                    # Look, load the near shoulder, then let the arm follow.
                    # On the way up the elbow draws in before the chest unwinds.
                    bend = smooth(t/.43) * (1-smooth((t-.54)/.45))
                    reach = smooth((t-.035)/.415) * (1-smooth((t-.52)/.40))
                    look = smooth(t/.28) * (1-smooth((t-.49)/.36))
                    pose = {b: np.eye(4) for b,_ in rig.H}
                    for m in pose.values():
                        m[:3,3] = FLIP @ origin
                    low_pitch = 85 if prone else 68
                    idle_pitch = 76 if prone else 29
                    flex = (low_pitch-idle_pitch)*bend
                    # Hinge low, round the upper back and turn the reaching
                    # shoulder towards the grip. The opposite arm stays native.
                    for bone, degrees in (("spine",idle_pitch+.84*flex),("spine1",.10*flex),("spine2",.06*flex)):
                        rig.swing(pose,bone,rig.joint(pose,bone),rig.spin([1,0,0],math.radians(degrees)))
                    # Let the shoulder blade travel down with the extended arm.
                    rig.swing(pose,"leftshoulder",rig.joint(pose,"leftshoulder"),rig.spin([0,1,0],math.radians(9*bend)))
                    twist = (-3 + 3*x) * bend * (.5 if prone else 1)
                    rig.swing(pose,"spine3",rig.joint(pose,"spine3"),rig.spin([0,0,1],math.radians(twist)))
                    gaze = -.32*(idle_pitch+flex) + (5 if prone else 12)*look
                    rig.swing(pose,"neck",rig.joint(pose,"neck"),rig.spin([1,0,0],math.radians(gaze)))
                    chest = pose["spine3"] @ chest_inverse
                    hold = {**pose, **{b:chest @ grip[b] for b in arm}}
                    # Start near the native crouched wrist or prone forearm.
                    # Return by the hip with the sleeve, on a shorter path.
                    returning = t > .45
                    rest_hand = hold["lefthand"]
                    rest_palm = rest_hand[:3,:3] @ PALM + rest_hand[:3,3]
                    start_palm = np.array([.14,-.88,.05] if prone else [.14,-.46,.51])
                    anchor = rest_palm if returning else start_palm
                    target = FLIP @ (goal-basis @ MARKER_OFFSET)
                    arc = 4*reach*(1-reach)
                    clearance = np.array([.025,.025,.055] if returning else [.032,0,.06])
                    palm_goal = anchor + reach*(target-anchor) + arc*clearance
                    elbow = np.array([1., .16+.26*arc, .20-.16*arc])
                    wrist = palm_goal + [.024,0,.066]
                    for _ in range(4):
                        rig.limb(pose,"leftarm","leftforearm","lefthand",wrist,elbow)
                        hand = pose["lefthand"]
                        palm = hand[:3,:3] @ PALM + hand[:3,3]
                        wrist = rig.joint(pose,"lefthand") + palm_goal-palm
                    if t == .45:
                        # The sleeve sits inside the curled glove, offset from
                        # the wrist joint. Calibrated against its in-game marker.
                        hand = pose["lefthand"]
                        palm = hand[:3,:3] @ PALM + hand[:3,3]
                        columns.append(basis.T @ (FLIP @ palm-origin) + MARKER_OFFSET)
                    close_drag_hand(pose,.14 + .86*smooth((t-.35)/.17))
                    if t >= .72:
                        w=smooth((t-.72)/.20)
                        pose = rig.between(pose,hold,w) if w < 1 else hold
                    pose["pelvis"] = pose["pelvis"].copy()
                    pose["pelvis"][:3,:3] = FLIP @ basis @ FLIP
                    samples.append([pose[n.lower()] for n in names])
                    phases.append(slot*SLOT_SECONDS+t)
    duration = phases[-1]
    path = rig.OUTPUT / ("sked_pickup_"+("crouched" if not prone else "prone")+".rtm")
    rig.write_rtm(path,names,samples)
    # RTM permits nonuniform key times. Spend keys on contact and the rise.
    data=bytearray(path.read_bytes())
    header=28+32*len(names)
    for i,t in enumerate(phases):
        struct.pack_into("<f",data,header+i*(4+80*len(names)),t/duration)
    path.write_bytes(data)
    coords=",\n        ".join("{"+",".join(f"{v:.5f}" for v in p)+"}" for p in columns)
    return (f"    speed = -{duration:.4f};\n    acmeSlotDuration = {SLOT_SECONDS};\n"
            "    acmeGripPoints[] = {\n        "+coords+"\n    };\n")


if __name__ == "__main__":
    names, grip_frames = rig.read_rtm(rig.OUTPUT/"acme_drag_grip.rtm")
    grip = dict(zip(map(str.lower,names),grip_frames[0]))
    # Retain the standalone prior standing gesture for missions referencing it.
    write_pickup("standing", [frame(t,False) for t in np.linspace(0,1,31)], names, grip)
    for stance in BASES:
        path = rig.OUTPUT.parent / f"TowPickup{stance}.hpp"
        path.write_text("// Generated by tools/build_sked_pickup.py\n"+reach_bank(stance,names,grip))
