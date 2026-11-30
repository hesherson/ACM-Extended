/* Looking around during CPR and bagging with the mouse alone ("i can only look up and down, not side to side
 * freely", 2026-11-27). Every frame, on a machine with a player, for the unit that player controls.
 *
 * Why a camera of our own: in Arma the mouse turns the whole body of a unit on foot, in every animation state tried
 * with a real mouse (2026-11-27: plain kneel, the compression loop with forceAim 0, enableDirectControl 0, head-mask
 * aiming, onLadder). The pose has to keep the body where it is, so the sideways part of the mouse is undone, and the
 * head only turns in Arma's free look (Alt). No command switches free look on.
 *
 * So while the provider is in a compression or bagging pose the view is a camera that turns as a head would, about
 * his own eye point, from the mouse's movement (the same input values that aim him, scaled by what a real turn of
 * his body gave per unit of them just before: so it follows his own mouse speed and inversion). The body, the
 * hands and the pose are not touched. First or third person as he had it; the view key switches between them.
 * It ends the frame he leaves the pose. Setting: ACME_pose_lookCam.
 *
 * A test may set ACME_lookTest = [yaw, pitch] (degrees) to put the view somewhere without input.
 */
#define LOOK_YAW_MAX 100
#define LOOK_PITCH_MIN -80
#define LOOK_PITCH_MAX 70
// from behind him: no higher than this, or the camera goes into the ground under him
#define LOOK_THIRD_PITCH_MAX 15
// where he looks first
// (seen in pictures 2026-11-28: bagging, 55 down shows the casualty's face, the mask and his own hands; compressing,
// his hands are right under his face and too close to show well, so he starts looking over the casualty instead)
#define LOOK_START_PITCH_CPR -30
#define LOOK_START_PITCH_BVM -55
#define LOOK_BVM_OVER 9
// First person: the camera is this far along the line of sight from his eye point. His own head is drawn (a script
// camera cannot leave it out as the game's first person does), bent over the casualty with helmet and goggles on
// it; seen in pictures 2026-11-28, at 0.14 m they filled the top of the view when he looked down, at 0.25 m the
// view is clear of them all the way round.
#define LOOK_BVM_BROW_FORWARD 0.18
#define LOOK_BVM_BROW_UP 0.28
#define LOOK_BVM_HAND_CLEARANCE 0.38
#define LOOK_EYE_FWD 0.25
#define LOOK_THIRD_BACK 2.6
#define LOOK_THIRD_UP 0.3
#define LOOK_SMOOTH 0.18
#define LOOK_K_DEFAULT 0.15
private _medic = call ACME_fnc_controlledProvider;
private _cam = missionNamespace getVariable ["ACME_lookCam", objNull];
private _fnc_end = {
    params ["_cam", "_medic"];
    if (isNull _cam) exitWith {};
    private _third = missionNamespace getVariable ["ACME_lookThird", false];
    // (another camera took over meanwhile, Zeus: only ours goes, its view is left alone)
    if (isNull curatorCamera) then {
        _cam cameraEffect ["terminate", "back"];
        if (!isNull _medic && {alive _medic}) then {_medic switchCamera (["INTERNAL", "EXTERNAL"] select _third);};
    };
    camDestroy _cam;
    ACME_lookCam = objNull;
};
if (isNull _medic || {!local _medic}) exitWith {[_cam, _medic] call _fnc_end;};

private _aimX = (inputAction "AimRight") - (inputAction "AimLeft");
private _aimY = (inputAction "AimUp") - (inputAction "AimDown");
private _anim = toLowerANSI animationState _medic;
private _posed = (_anim select [0, 8]) in ["acme_cpr", "acme_bvm"];
// (Between two poses of one treatment - going prone while bagging - he is in a plain kneel or on his way down for a
// moment: the camera stays for that long, so the view does not jump out to the game's own and back.)
if (_posed) then {ACME_lookPosedAt = diag_tickTime;} else {
    if (!isNull _cam && {diag_tickTime < (missionNamespace getVariable ["ACME_lookPosedAt", -100]) + 2.5}
        && {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []}) then {_posed = true;};
};
private _want = _posed && {missionNamespace getVariable ["ACME_pose_lookCam", true]} && {alive _medic} && {isNull objectParent _medic}
    && {(lifeState _medic) isNotEqualTo "INCAPACITATED"} && {isNull curatorCamera}
    && {!isNull (_medic getVariable ["ACM_circulation_CPR_Attached", objNull]) || {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []}
        || {_medic getVariable ["ACM_circulation_isPerformingCPR", false]}};

if (!_want) exitWith {
    [_cam, _medic] call _fnc_end;
    // How far one unit of the aiming input turns him, learnt whenever he turns on foot by the mouse: the same
    // scale is then used for the camera, so it follows his own sensitivity.
    private _dir = getDir _medic;
    private _last = missionNamespace getVariable ["ACME_lookLastDir", _dir];
    ACME_lookLastDir = _dir;
    private _turn = (((_dir - _last) mod 360) + 540) mod 360 - 180;
    if (isNull objectParent _medic && {isNull attachedTo _medic} && {!freeLook} && {(abs _aimX) > 0.3} && {(abs _turn) > 0.05} && {(abs _turn) < 30} && {_turn * _aimX > 0}) then {
        private _k = ((_turn / _aimX) max 0.005) min 2;
        private _old = missionNamespace getVariable ["ACME_lookK", -1];
        ACME_lookK = if (_old < 0) then {_k} else {_old + 0.05 * (_k - _old)};
    };
};

// ---- the camera
private _dt = diag_deltaTime min 0.1;
private _eye = _medic modelToWorldVisualWorld (_medic selectionPosition ["pilot", "Memory"]);
private _bp = _medic getVariable ["ACME_bvmPose", []];
private _bagView = _bp isNotEqualTo [] && {(_anim select [0,8]) != "acme_cpr"};
if (isNull _cam) then {
    private _fov = ((getObjectFOV _medic) max 0.4) min 1.2;
    ACME_lookThird = (cameraView isEqualTo "EXTERNAL");
    _cam = "camera" camCreate (ASLToAGL _eye);
    _cam cameraEffect ["internal", "back"];
    cameraEffectEnableHUD true;
    showCinemaBorder false;
    _cam camSetFov _fov;
    _cam camCommit 0;
    ACME_lookCam = _cam;
    ACME_lookYaw = 0;
    ACME_lookAimBase = "";
    ACME_lookPitch = [LOOK_START_PITCH_BVM, LOOK_START_PITCH_CPR] select ((_anim select [0, 8]) == "acme_cpr");
    ACME_lookPivot = _eye;
    ACME_lookViewKey = (inputAction "personView") > 0;
    private _saved = profileNamespace getVariable ["ACME_lookK", -1];
    if ((missionNamespace getVariable ["ACME_lookK", -1]) < 0) then {ACME_lookK = [_saved, LOOK_K_DEFAULT] select (_saved < 0);} else {
        profileNamespace setVariable ["ACME_lookK", ACME_lookK];
    };
};
// the view key: first person / third person
private _viewKey = (inputAction "personView") > 0;
if (_viewKey && {!(missionNamespace getVariable ["ACME_lookViewKey", false])}) then {ACME_lookThird = !ACME_lookThird;};
ACME_lookViewKey = _viewKey;
private _third = ACME_lookThird;
if (_bagView && {!_third}) then {
    // The medic bends over the mask. Put the viewpoint above the brow and
    // hands in body axes so looking down cannot drive it through the equipment.
    private _heading = getDirVisual _medic;
    _eye = _eye vectorAdd [LOOK_BVM_BROW_FORWARD * sin _heading, LOOK_BVM_BROW_FORWARD * cos _heading, LOOK_BVM_BROW_UP];
    private _left = _medic modelToWorldVisualWorld (_medic selectionPosition "lefthand");
    private _right = _medic modelToWorldVisualWorld (_medic selectionPosition "righthand");
    _eye set [2, (_eye select 2) max (((_left select 2) max (_right select 2)) + LOOK_BVM_HAND_CLEARANCE)];
};


private _k = missionNamespace getVariable ["ACME_lookK", LOOK_K_DEFAULT];
private _yaw = (missionNamespace getVariable ["ACME_lookYaw", 0]) + _k * _aimX;
private _pitch = (missionNamespace getVariable ["ACME_lookPitch", LOOK_START_PITCH_BVM]) + _k * _aimY;
private _test = missionNamespace getVariable ["ACME_lookTest", []];
if (_test isNotEqualTo []) then {_yaw = _test select 0; _pitch = _test select 1;};
// Frame the equipment once on arrival, then leave the view direction to the medic.
if (_bagView && {!_third} && {((_bp select 3) select 3) in ["hold", "loop"]}
    && {(_bp select 1) isNotEqualTo (missionNamespace getVariable ["ACME_lookAimBase", ""])}) then {
    private _entry = (missionNamespace getVariable ["ACME_bvmVisuals", createHashMap]) getOrDefault [hashValue (_bp select 0), []];
    private _mask = _entry param [1, objNull];
    private _bag = _entry param [2, objNull];
    if (!isNull _bag) then {
        private _target = getPosASLVisual _bag;
        if (!isNull _mask) then {_target = _target vectorAdd (((getPosASLVisual _mask) vectorDiff _target) vectorMultiply 0.5);};
        private _to = _target vectorDiff _eye;
        private _flat = sqrt (((_to select 0) ^ 2) + ((_to select 1) ^ 2));
        _yaw = if (_flat < 0.03) then {0} else {((((_to select 0) atan2 (_to select 1)) - getDirVisual _medic + 540) mod 360) - 180};
        _pitch = ((_to select 2) atan2 _flat) + LOOK_BVM_OVER;
        ACME_lookAimBase = _bp select 1;
    };
};
// (a head turns so far; from behind him, in third person, all the way round)
if (_third) then {_yaw = ((_yaw + 540) mod 360) - 180;} else {_yaw = (_yaw max (-LOOK_YAW_MAX)) min LOOK_YAW_MAX;};
_pitch = (_pitch max LOOK_PITCH_MIN) min ([LOOK_PITCH_MAX, LOOK_THIRD_PITCH_MAX] select _third);
ACME_lookYaw = _yaw;
ACME_lookPitch = _pitch;

// his head moves with the compressions: the view follows it softly
private _pivot = missionNamespace getVariable ["ACME_lookPivot", _eye];
if ((_pivot distance _eye) > 1) then {_pivot = _eye;};
_pivot = _pivot vectorAdd ((_eye vectorDiff _pivot) vectorMultiply ((_dt / LOOK_SMOOTH) min 1));
ACME_lookPivot = _pivot;

private _heading = (getDirVisual _medic) + _yaw;
private _dir = [(sin _heading) * (cos _pitch), (cos _heading) * (cos _pitch), sin _pitch];
private _side = [cos _heading, -(sin _heading), 0];
private _up = _side vectorCrossProduct _dir;
private _pos = [];
if (_third) then {
    private _target = _pivot vectorAdd [0, 0, LOOK_THIRD_UP];
    _pos = _target vectorDiff (_dir vectorMultiply LOOK_THIRD_BACK);
    // not through a wall or the ground behind him
    // (people are looked past: the casualty lies right there, and the camera ended up inside him)
    private _hits = (lineIntersectsSurfaces [_target, _pos, _medic, objNull, true, 4, "VIEW", "FIRE"]) select {!((_x select 2) isKindOf "CAManBase")};
    if (_hits isNotEqualTo []) then {_pos = ((_hits select 0) select 0) vectorAdd (_dir vectorMultiply 0.25);};
    private _ground = (getTerrainHeightASL _pos) + 0.2;
    if ((_pos select 2) < _ground) then {_pos set [2, _ground];};
} else {
    _pos = if (_bagView) then {
        [_pivot select 0, _pivot select 1, (_pivot select 2) max (_eye select 2)]
    } else {_pivot vectorAdd (_dir vectorMultiply LOOK_EYE_FWD)};
};
_cam setPosASL _pos;
_cam setVectorDirAndUp [_dir, _up];
private _nvg = (currentVisionMode _medic) == 1;
if (_nvg isNotEqualTo (missionNamespace getVariable ["ACME_lookNvg", false])) then {
    ACME_lookNvg = _nvg;
    camUseNVG _nvg;
};
