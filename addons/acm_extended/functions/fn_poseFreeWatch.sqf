/* Head look during CPR and the BVM ("the head should be free moving by default", 2026-11-27). Every frame, on a
 * machine with a player, for the unit that player controls.
 *
 * Arma takes all look control (mouse look and free look) from a player who is attached to something with attachTo,
 * and the CPR and BVM poses attach the provider to the casualty (a free unit at those places is pushed out of the
 * casualty's shape: 0.7 m in 2 s, measured in game 2026-11-27). With collision between the two switched off he
 * stays there unattached: 1 mm of drift in 20 s of compressions (same test).
 *
 * So: once the pose code has him in place (attached, in a compression/bagging loop or its hold, nothing moving for
 * POSE_FREE_STEADY seconds), he is let go and held there without the attachment; he is put back if anything
 * displaces or turns him, and attached again if what he was attached to starts to move (a litter that is lifted).
 * The pose code itself is unchanged: before it moves him again it calls ACME_fnc_poseReattach, so it still finds
 * him attached as it expects. Switch: ACME_pose_freeLook (CBA setting).
 *
 * B435 ("when we are doing CPR or BVM on a casualty on the ground, sometimes we vibrate or bounce a little bit
 * violently on the ground", 2026-12-11): the CPR and BVM places take their height from the casualty's body and the
 * ground under him (fnc_cprSpot.sqf: up to 25 cm above or below the ground at the provider's own place on a cross
 * slope, a kerb or a floor edge). Attached, he stays at that height. Let go, the game sets an unattached man on the
 * ground under him every frame, and the hold put him back up (or down) every frame: the two fought, frame after
 * frame. Now he is only let go where the ground under him is the height he is held at (POSE_FREE_Z_TOL), and a
 * hold that the game keeps moving all the same (further than that up or down, or back again more than
 * POSE_FREE_FIGHT_MAX times in POSE_FREE_FIGHT_WINDOW) ends: he is attached again and stays attached at that place
 * (ACME_poseFreeRefused), with the look locked as before free look, and without the shaking.
 */
#define POSE_FREE_STEADY 0.6
#define POSE_FREE_OFF_GRACE 0.5
#define POSE_FREE_POS_TOL 0.01
#define POSE_FREE_DIR_TOL 0.05
#define POSE_FREE_ANCHOR_TOL 0.02
#define POSE_FREE_COLLISION_FAR 1.5
#define POSE_FREE_COLLISION_MAX 30
#define POSE_FREE_GONE 0.5
#define POSE_FREE_Z_TOL 0.03
#define POSE_FREE_FIGHT_MAX 4
#define POSE_FREE_FIGHT_WINDOW 1.5
private _medic = call ACME_fnc_controlledProvider;
// The player went to another unit (Zeus remote control, team switch, respawn) while this one was held free: nobody
// would watch it any more. Attach it again, so the pose code that ends its treatment lets it go as usual.
private _prev = missionNamespace getVariable ["ACME_poseFreeUnit", objNull];
if !(_prev isEqualTo _medic) then {
    ACME_poseFreeUnit = _medic;
    if (!isNull _prev && {(_prev getVariable ["ACME_poseFree", []]) isNotEqualTo []}) then {[_prev] call ACME_fnc_poseReattach;};
};
private _free = if (isNull _medic) then {[]} else {_medic getVariable ["ACME_poseFree", []]};
// Freelook is a client input toggle. Restore the previous setting even on death or a change of controlled unit.
// (B451: walking beside a litter as he bags he is placed there every frame, attached to nothing: ACME_fnc_bvmWalk)
private _walking = !isNull _medic && {(_medic getVariable ["ACME_bvmWalkMark", ""]) != ""};
private _bagging = !isNull _medic && {local _medic} && {alive _medic} && {lifeState _medic != "INCAPACITATED"}
    && {isNull objectParent _medic} && {isNull curatorCamera} && {missionNamespace getVariable ["ACME_pose_freeLook",true]}
    && {_walking || {_free isNotEqualTo []}} && {isNull attachedTo _medic}
    && {(_medic getVariable ["ACME_bvmPose",[]]) isNotEqualTo []};
if (!isNil "ACME_bvmPreviousFreelook" && {!_bagging || {_prev isNotEqualTo _medic}}) then {
    enableFreeLook ACME_bvmPreviousFreelook;
    ACME_bvmPreviousFreelook = nil;
};
if (isNull _medic || {!local _medic}) exitWith {};
// (is a compression or bagging pose still his: CPR's own mark, or the BVM pose's state)
private _inSession = !isNull (_medic getVariable ["ACM_circulation_CPR_Attached", objNull]) || {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []};
private _now = diag_tickTime;
private _fnc_angle = {params ["_a", "_b"]; abs ((((_a - _b) mod 360) + 540) mod 360 - 180)};

// ---- collision with the last casualty comes back once he has left the place (or after a while)
private _pair = _medic getVariable ["ACME_poseFreePair", []];
if (_pair isNotEqualTo [] && {_free isEqualTo []} && {isNull attachedTo _medic}) then {
    _pair params ["_other", "_endedAt", "_at"];
    if (_endedAt < 0) then {_pair set [1, _now]; _pair set [2, getPosWorld _medic]; _endedAt = _now; _at = getPosWorld _medic;};
    // (After POSE_FREE_COLLISION_MAX only when he is clear of the casualty and treats nobody: switched on while he
    // is still at the chest it pushes him 0.7 m off it.)
    if (_inSession) then {_pair set [1, _now]; _endedAt = _now;};
    if (isNull _other || {((getPosWorld _medic) distance2D _at) > POSE_FREE_COLLISION_FAR}
        || {_now > _endedAt + POSE_FREE_COLLISION_MAX && {(_medic distance2D _other) > POSE_FREE_COLLISION_FAR}}) then {
        _medic setVariable ["ACME_poseFreePair", [], false];
        if (!isNull _other) then {
            _medic enableCollisionWith _other;
            ["ACME_poseCollision", [_other, _medic, true], _other] call CBA_fnc_targetEvent;
        };
    };
};

if (_walking) exitWith {
    if (_bagging && {isNil "ACME_bvmPreviousFreelook"}) then {ACME_bvmPreviousFreelook = enableFreeLook true;};
};

// which poses: the compression and bagging loops and their holds, not the ways in and out of them
private _anim = toLowerANSI animationState _medic;
private _marks = missionNamespace getVariable "ACME_poseFreeMarks";
if (isNil "_marks") then {_marks = createHashMap; ACME_poseFreeMarks = _marks;};
private _marked = _marks get _anim;
if (isNil "_marked") then {
    private _parts = _anim splitString "_";
    _marked = ((_anim select [0, 8]) in ["acme_cpr", "acme_bvm"]) && {!("in" in _parts)} && {!("out" in _parts)};
    _marks set [_anim, _marked];
};

// ---- held free
if (_free isNotEqualTo []) exitWith {
    _free params ["_anchor", "_offset", "_relDir", "_pos", "_dir", "_anchorPos", "_anchorDir", "_offSince"];
    // someone attached him again without asking (or he is gone): this hold is over
    if (isNull _anchor || {!alive _medic} || {!isNull objectParent _medic} || {!isNull attachedTo _medic}
        || {(lifeState _medic) isEqualTo "INCAPACITATED"}) exitWith {
        _medic setVariable ["ACME_poseFree", [], false];
    };
    // Switched off in the settings while he is held: back to the attachment, he is still treating (a provider let
    // loose here would sit unheld inside the casualty's shape).
    if !(missionNamespace getVariable ["ACME_pose_freeLook", true]) exitWith {[_medic] call ACME_fnc_poseReattach;};
    if (!_marked) exitWith {
        // another pose: a blend between two loops passes. Longer than that: while the treatment still runs he is
        // attached again (its code will move or release him); once it is over, the hold is simply over too (its
        // code found him not attached and left him).
        if (_offSince < 0) then {_free set [7, _now];} else {
            if (_now > _offSince + POSE_FREE_OFF_GRACE) then {
                if (_inSession) then {[_medic] call ACME_fnc_poseReattach;} else {_medic setVariable ["ACME_poseFree", [], false];};
            };
        };
    };
    if (_bagging && {_anim select [0,8] == "acme_bvm"} && {isNil "ACME_bvmPreviousFreelook"}) then {
        ACME_bvmPreviousFreelook = enableFreeLook true;
    };
    _free set [7, -1];
    // Moved a long way by something else (a teleport, a vehicle, a blast): that is not drift to undo. The hold ends
    // and the treatment's own distance check decides what happens next.
    if (((getPosWorld _medic) distance _pos) > POSE_FREE_GONE) exitWith {_medic setVariable ["ACME_poseFree", [], false];};
    // what he was attached to moves: only the attachment follows that exactly
    if (((getPosWorld _anchor) distance _anchorPos) > POSE_FREE_ANCHOR_TOL || {([getDir _anchor, _anchorDir] call _fnc_angle) > 1}) exitWith {
        [_medic] call ACME_fnc_poseReattach;
    };
    // B435: his height is the game's (it sets him on the ground under him); only where he is across the ground is
    // held. The game putting him more than POSE_FREE_Z_TOL off the held height, or pushing him off his place again
    // and again, ends the hold for this place: attached again, where nothing fights over him.
    private _at = getPosWorld _medic;
    private _refuse = abs ((_at select 2) - (_pos select 2)) > POSE_FREE_Z_TOL;
    if (!_refuse && {(_at distance2D _pos) > POSE_FREE_POS_TOL}) then {
        private _fights = ((_medic getVariable ["ACME_poseFreeFights", []]) select {_x > _now - POSE_FREE_FIGHT_WINDOW}) + [_now];
        _medic setVariable ["ACME_poseFreeFights", _fights, false];
        if (count _fights > POSE_FREE_FIGHT_MAX) then {_refuse = true;} else {
            _medic setPosWorld [_pos select 0, _pos select 1, _at select 2];
            _medic setVelocity [0, 0, 0];
        };
    };
    if (_refuse) exitWith {
        _medic setVariable ["ACME_poseFreeRefused", [_anchor, _offset], false];
        _medic setVariable ["ACME_poseFreeFights", nil, false];
        [_medic] call ACME_fnc_poseReattach;
    };
    if (([getDir _medic, _dir] call _fnc_angle) > POSE_FREE_DIR_TOL) then {_medic setDir _dir;};
};

// ---- attached by the pose code: let go once nothing has moved for a moment
if !(missionNamespace getVariable ["ACME_pose_freeLook", true]) exitWith {};
private _anchor = attachedTo _medic;
if (isNull _anchor || {!_marked} || {!isPlayer _medic}) exitWith {_medic setVariable ["ACME_poseFreeTrack", [], false];};
private _offset = _anchor worldToModel (ASLToAGL getPosASL _medic);
private _relDir = (getDir _medic) - (getDir _anchor);
private _anchorPos = getPosWorld _anchor;
// (B435: a place where the hold was ended, or where the ground is not at his height, stays attached; a new place,
// or another casualty, is looked at afresh)
private _refused = _medic getVariable ["ACME_poseFreeRefused", []];
if (_refused isNotEqualTo [] && {!((_refused select 0) isEqualTo _anchor) || {((_refused select 1) distance _offset) > 0.02}}) then {
    _medic setVariable ["ACME_poseFreeRefused", [], false];
    _refused = [];
};
if (_refused isNotEqualTo []) exitWith {};
private _track = _medic getVariable ["ACME_poseFreeTrack", []];
if (_track isEqualTo [] || {!((_track select 0) isEqualTo _anchor)} || {((_track select 1) distance _offset) > 0.003}
    || {([_track select 2, _relDir] call _fnc_angle) > 0.3} || {((_track select 3) distance _anchorPos) > 0.003}) exitWith {
    _medic setVariable ["ACME_poseFreeTrack", [_anchor, _offset, _relDir, _anchorPos, _now], false];
};
if (_now < (_track select 4) + POSE_FREE_STEADY) exitWith {};

// the casualty: what he is attached to, or the person lying on it nearest to him (a litter)
private _other = _anchor;
if !(_anchor isKindOf "CAManBase") then {
    private _people = (attachedObjects _anchor) select {_x isKindOf "CAManBase" && {!(_x isEqualTo _medic)}};
    if (_people isEqualTo []) exitWith {_other = objNull;};
    _people = _people apply {[_x distance _medic, _x]};
    _people sort true;
    _other = (_people select 0) select 1;
};
// A casualty on a litter (Talon II, measured in game 2026-11-27): a free provider at the compression place is not
// pushed at all there, with collision on or off (a casualty fixed to a litter pushes nobody, and he kneels beside
// the litter). Inside a vehicle he stays attached: its hull would push him, and it may drive off.
if (!(_anchor isKindOf "CAManBase") && {_anchor isKindOf "LandVehicle" || {_anchor isKindOf "Air"} || {_anchor isKindOf "Ship"}}) exitWith {};

// B435: let go, the game stands him on what is under him. Only where that is the height he is held at: the CPR and
// BVM places take their height from the casualty (fnc_cprSpot.sqf), which on a cross slope, a kerb or a floor edge
// is not the ground at his own place, and there the hold and the game fought every frame (the bounce).
private _feet = getPosASL _medic;
private _ground = getTerrainHeightASL _feet;
{
    _x params ["_hit", "", "_obj"];
    if (isNull _obj) exitWith {_ground = _hit select 2;};
    // (not the casualty, nor anything a man carries or has fixed to him: the props on his face, the sheet under him)
    private _top = _obj;
    while {!isNull attachedTo _top} do {_top = attachedTo _top;};
    if (!(_obj isKindOf "CAManBase") && {!(_top isKindOf "CAManBase")}) exitWith {_ground = _hit select 2;};
} forEach (lineIntersectsSurfaces [_feet vectorAdd [0, 0, 0.5], _feet vectorAdd [0, 0, -1], _medic, _other, true, 6, "ROADWAY", "GEOM"]);
if (abs ((_feet select 2) - _ground) > POSE_FREE_Z_TOL) exitWith {
    _medic setVariable ["ACME_poseFreeRefused", [_anchor, _offset], false];
    _medic setVariable ["ACME_poseFreeTrack", [], false];
};

private _old = (_medic getVariable ["ACME_poseFreePair", []]) param [0, objNull];
if (!isNull _old && {!(_old isEqualTo _other)}) then {
    _medic enableCollisionWith _old;
    ["ACME_poseCollision", [_old, _medic, true], _old] call CBA_fnc_targetEvent;
};
private _pos = getPosWorld _medic;
private _dir = getDir _medic;
private _vd = vectorDir _medic;
private _vu = vectorUp _medic;
if (!isNull _other) then {
    _medic disableCollisionWith _other;
    ["ACME_poseCollision", [_other, _medic, false], _other] call CBA_fnc_targetEvent;
    _medic setVariable ["ACME_poseFreePair", [_other, -1, _pos], false];
};
detach _medic;
_medic setVectorDirAndUp [_vd, _vu];
_medic setPosWorld _pos;
_medic setVelocity [0, 0, 0];
_medic setVariable ["ACME_poseFreeTrack", [], false];
_medic setVariable ["ACME_poseFree", [_anchor, _offset, _relDir, _pos, _dir, _anchorPos, getDir _anchor, -1], false];
