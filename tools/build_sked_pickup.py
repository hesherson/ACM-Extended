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
SAMPLE_TIMES = (0,.15,.30,.45,.54,.66,.80,.92,1.0,1.25)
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
                    down = smooth(t/.45)*(1-smooth((t-.54)/.40))
                    pose = {b: np.eye(4) for b,_ in rig.H}
                    for m in pose.values():
                        m[:3,3] = FLIP @ origin
                    # The engine supplies the pelvis and both complete legs.
                    # Author the torso in world coordinates, then express its
                    # root against the native pelvis when exporting the track.
                    low_pitch = 88 if prone else 85 + 26*max(0,1-3*abs(y))
                    idle_pitch = 80 if prone else 20
                    pitch = idle_pitch + (low_pitch-idle_pitch)*down
                    rig.swing(pose,"spine",rig.joint(pose,"spine"),rig.spin([1,0,0],math.radians(pitch)))
                    rig.swing(pose,"neck",rig.joint(pose,"neck"),rig.spin([1,0,0],math.radians(-pitch*.32)))
                    chest = pose["spine3"] @ chest_inverse
                    hold = {**pose, **{b:chest @ grip[b] for b in arm}}
                    wrist = rig.joint(hold,"lefthand")*(1-down)+(FLIP @ goal + [.024,0,.066])*down
                    rig.limb(pose,"leftarm","leftforearm","lefthand",wrist,np.array([1.,.12,.20]))
                    if down > 0:
                        # Aim the glove's contact point, not the wrist pivot.
                        # Re-solving after the forearm turns also covers a grip
                        # directly between the rescuer's boots.
                        for _ in range(3):
                            hand = pose["lefthand"]
                            palm = hand[:3,:3] @ PALM + hand[:3,3]
                            rest_hand = hold["lefthand"]
                            rest_palm = rest_hand[:3,:3] @ PALM + rest_hand[:3,3]
                            error = (1-down)*rest_palm + down*(FLIP @ (goal-basis @ MARKER_OFFSET)) - palm
                            wrist = rig.joint(pose,"lefthand") + down*error
                            rig.limb(pose,"leftarm","leftforearm","lefthand",wrist,np.array([1.,.12,.20]))
                    if t == .45:
                        # The sleeve sits inside the curled glove, offset from
                        # the wrist joint. Calibrated against its in-game marker.
                        hand = pose["lefthand"]
                        palm = hand[:3,:3] @ PALM + hand[:3,3]
                        columns.append(basis.T @ (FLIP @ palm-origin) + MARKER_OFFSET)
                    close_drag_hand(pose,smooth((t-.32)/.13))
                    if t >= .80:
                        w=smooth((t-.80)/.12)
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
