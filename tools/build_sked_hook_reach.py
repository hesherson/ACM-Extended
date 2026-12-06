"""Standing and kneeling glove poses for picking up and presenting the SKED sling connector."""
import math
from functools import lru_cache
from itertools import product
import numpy as np
import build_sked_pickup as pickup

rig = pickup.rig
# Sample the live gate position, distance to the staged clip, and the reach phase.
START = (-.16, .33, .26)
STEP = (.08, .076, .08)
SIZE = (5, 6, 9)
GROUND = (.35, .425, .50, .575, .65, .725)
PHASES = 10
LEFT = rig.tree("leftshoulder")
TORSO = ["pelvis","spine","spine1","spine2","spine3","neck","neck1","head"]
MIRROR = np.diag([-1.,1.,1.,1.])


@lru_cache(maxsize=8192)
def arm_at(x,y,z,phase,closure,standing,hip_yaw,brace=False):
    target = np.array([x,y,z])
    origin = pelvis_origin(standing, phase)
    pose = {bone: np.eye(4) for bone, _ in rig.H}
    for m in pose.values():
        m[:3, 3] = pickup.FLIP @ origin
    # Both arm solves use the same moving rib cage in mirrored coordinates.
    side = -1 if brace else 1
    pitch = (48,53,65,75,69,59,54,53,51,48)[phase]
    bank = (-14,-16,-17,-18,-18,-17,-18,-18,-17,-14)[phase]
    twist = (0,2,5,7,6,3,0,-1,-1,0)[phase]
    gaze = (-16,-4,6,3,-7,-17,-19,-18,-15,-14)[phase]
    glance = (-5,1,9,9,2,-6,-8,-8,-5,-2)[phase]

    def rotate(bone, axis, degrees):
        rig.swing(pose,bone,rig.joint(pose,bone),rig.spin(axis,math.radians(degrees)))

    rotate("pelvis",[0,0,1],side*hip_yaw)
    rotate("spine",[0,1,0],side*bank)
    for bone, share in (("spine",.78),("spine1",.14),("spine2",.08)):
        rotate(bone,[1,0,0],share*pitch)
    rotate("spine3",[0,0,1],side*twist)
    rotate("neck",[0,1,0],side*bank*.65)
    rotate("neck",[1,0,0],gaze*.65)
    rotate("neck1",[1,0,0],gaze*.35)
    rotate("head",[0,0,1],side*glance)
    rotate("leftshoulder",[0,1,0],.10*pitch)
    goal = pickup.FLIP @ (target - pickup.MARKER_OFFSET)
    wrist = goal + [.024,0,.065]
    for _ in range(5):
        rig.limb(pose,"leftarm","leftforearm","lefthand",wrist,np.array([.75,.16,-1.] if brace else [.68,.20,-.85]))
        hand = pose["lefthand"]
        palm = hand[:3,:3] @ pickup.PALM + hand[:3,3]
        wrist = rig.joint(pose,"lefthand") + goal-palm
    pickup.close_drag_hand(pose,closure)
    return [pose[name] for name in TORSO+LEFT]


def pelvis_origin(standing, phase):
    # Flex both knees to collect the clip. The standing rescuer comes back up
    # towards the gate while the kneeling rescuer keeps the back knee down.
    height = (.75,.60,.48,.415,.45,.49,.54,.56,.62,.78)[phase] if standing else (.427,.427,.415,.40,.416,.427,.427,.427,.427,.427)[phase]
    forward = (0,.015,.045,.090,.067,.038,.021,.014,.006,0)[phase]
    return np.array([0.,forward,height])


# Foot marker position and orientation measured in Arma's unarmed idle poses.
# The marker is on the boot sole; the rig's foot pivot is at the ankle.
BOOTS = {
    True: (((-.190,.106,-.008),(-.103,.994,-.031),(-.032,.028,.999)),
           ((.156,-.005,-.006),(.421,.906,-.031),(.051,.011,.999))),
    False: (((-.200,.422,-.009),(-.130,.991,-.027),(.010,.028,1.)),
            ((-.072,-.240,.082),(-.364,-.045,-.930),(.541,.803,-.251))),
}
LEGS = rig.tree("leftupleg") + rig.tree("rightupleg")


@lru_cache(maxsize=1024)
def leg_pose(standing, phase, hip_yaw):
    pose = {bone: np.eye(4) for bone, _ in rig.H}
    for matrix in pose.values():
        matrix[:3,3] = pickup.FLIP @ pelvis_origin(standing, phase)
    rig.swing(pose,"pelvis",rig.joint(pose,"pelvis"),rig.spin([0,0,1],math.radians(hip_yaw)))
    for side, (sole, forward, up) in zip(("left","right"), BOOTS[standing]):
        up = rig.unit(up)
        forward = rig.unit(forward)
        basis = np.column_stack((rig.unit(np.cross(forward,up)),forward,up))
        ankle = pickup.FLIP @ (np.array(sole) + .115*up)
        hint = np.array([.15 if side=="left" else -.32,-1.,0.])
        rig.limb(pose,side+"upleg",side+"leg",side+"foot",ankle,hint)
        foot = side+"foot"
        rotation = pickup.FLIP @ basis @ pickup.FLIP
        rig.swing(pose,foot,ankle,rotation @ pose[foot][:3,:3].T)
    return [pose[b] for b in LEGS]


def frame(gate, floor_y, phase, standing=False):
    x,y,z = gate  # left palm on the carabiner spine at seating
    floor = np.array([0.,floor_y,.015])
    idle = np.array([-.095,.39,.51])
    seat = np.array(gate)
    left = [idle,idle,(idle+floor)*.5+[0,.025,.045],floor,
            floor*.76+seat*.24+[0,-.013,.018], (floor+seat)*.5+[0,-.026,.032], seat+[0,-.020,.027], seat, seat+[-.055,-.06,.005], idle][phase]
    # The second glove encloses the upper hook body, leaving the bowl clear.
    right = np.array([x+.032,y-.012,z+.166]) if phase else np.array([.18,.38,.49])
    if phase == 9:
        right = np.array([.18,.38,.49])
    # Open the fingers during approach. Peel the left hand off the clip
    # before the right lets go of the swivel.
    left_curl = (.24,.24,.32,.70,.89,.89,.89,.89,.34,.22)[phase]
    right_curl = (.22,.76,.80,.80,.80,.80,.80,.80,.66,.22)[phase]
    # Lead the cross-body reach with the pelvis before the shoulder follows.
    hip_yaw = -round((1,4,10,15,14,11,8,7,4,1)[phase] + x*(0,10,18,20,20,18,15,14,8,0)[phase],2)
    l = arm_at(*np.round(left,4), phase,left_curl,standing,hip_yaw)
    r = arm_at(*np.round(right*[-1,1,1],4), phase,right_curl,standing,hip_yaw,brace=True)
    return l + [MIRROR @ m @ MIRROR for m in r[len(TORSO):]] + leg_pose(standing,phase,hip_yaw)


if __name__ == "__main__":
    names = TORSO + LEFT + rig.tree("rightshoulder") + LEGS
    # Each phase is adjacent so the engine interpolates both arms together.
    # Stream the frames to keep builder memory independent of the grid size.
    def poses(standing):
        for cell in np.ndindex(SIZE):
            gate = np.array(START) + np.array(STEP)*cell
            for distance, phase in product(GROUND, range(PHASES)):
                yield frame(gate,distance,phase,standing)

    for standing, filename in ((False,"sked_hoist_reach.rtm"),(True,"sked_hoist_reach_stand.rtm")):
        rig.write_rtm(rig.OUTPUT/filename,names,poses(standing),
                      count=math.prod(SIZE)*len(GROUND)*PHASES)
    def array(values):
        return "{"+",".join(map(str,values))+"}"
    (rig.OUTPUT.parent/"HoistReach.hpp").write_text(
        "// Generated by tools/build_sked_hook_reach.py\n" +
        f"origin[] = {array(START)}; spacing[] = {array(STEP)}; counts[] = {array(SIZE)};\n" +
        f"floorDistances[] = {array(GROUND)}; phases = {PHASES};\n")
