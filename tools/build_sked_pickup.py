"""One-second ground pickup. Keep both soles planted through the hip hinge."""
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


if __name__ == "__main__":
    names,_ = rig.read_rtm(rig.OUTPUT/"acme_drag_grip.rtm")
    for name,crouch in (("standing",False),("crouched",True)):
        poses = [frame(t,crouch) for t in np.linspace(0,1,31)]
        frames = [[pose[b.lower()] for b in names] for pose in poses]
        rig.write_rtm(rig.OUTPUT/f"sked_pickup_{name}.rtm",names,frames)
    # Already lying flat: reach along the ground with the left arm alone.
    prone = []
    for t in np.linspace(0,1,31):
        pose = frame(0, False)
        reach = smooth(t/.45)*(1-smooth((t-.52)/.48))
        shoulder = rig.joint(pose,"leftarm")
        wrist = shoulder + [.08, .05-.24*reach, -.50+.96*reach]
        rig.limb(pose,"leftarm","leftforearm","lefthand",wrist,np.array([1.,0.,0.]))
        close_drag_hand(pose,smooth((t-.38)/.14))
        prone.append([pose[b.lower()] for b in names])
    rig.write_rtm(rig.OUTPUT/"sked_pickup_prone.rtm",names,prone)

