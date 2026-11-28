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
 */
#define POSE_FREE_STEADY 0.6
#define POSE_FREE_OFF_GRACE 0.5
#define POSE_FREE_POS_TOL 0.01
#define POSE_FREE_DIR_TOL 0.05
#define POSE_FREE_ANCHOR_TOL 0.02
#define POSE_FREE_COLLISION_FAR 1.5
#define POSE_FREE_COLLISION_MAX 30
private _medic = call ACME_fnc_controlledProvider;
if (isNull _medic || {!local _medic}) exitWith {};
private _now = diag_tickTime;
private _fnc_angle = {params ["_a", "_b"]; abs ((((_a - _b) mod 360) + 540) mod 360 - 180)};

// ---- collision with the last casualty comes back once he has left the place (or after a while)
private _pair = _medic getVariable ["ACME_poseFreePair", []];
private _free = _medic getVariable ["ACME_poseFree", []];
if (_pair isNotEqualTo [] && {_free isEqualTo []} && {isNull attachedTo _medic}) then {
    _pair params ["_other", "_endedAt", "_at"];
    if (_endedAt < 0) then {_pair set [1, _now]; _pair set [2, getPosWorld _medic]; _endedAt = _now; _at = getPosWorld _medic;};
    if (isNull _other || {((getPosWorld _medic) distance2D _at) > POSE_FREE_COLLISION_FAR} || {_now > _endedAt + POSE_FREE_COLLISION_MAX}) then {
        _medic setVariable ["ACME_poseFreePair", [], false];
        if (!isNull _other) then {
            _medic enableCollisionWith _other;
            ["ACME_poseCollision", [_other, _medic, true], _other] call CBA_fnc_targetEvent;
        };
    };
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
        || {(lifeState _medic) isEqualTo "INCAPACITATED"} || {!(missionNamespace getVariable ["ACME_pose_freeLook", true])}) exitWith {
        _medic setVariable ["ACME_poseFree", [], false];
    };
    if (!_marked) exitWith {
        // another pose: a blend between two loops passes; anything longer means the pose ended without a detach
        // (its code found him not attached and left him), so the hold ends too
        if (_offSince < 0) then {_free set [7, _now];} else {
            if (_now > _offSince + POSE_FREE_OFF_GRACE) then {_medic setVariable ["ACME_poseFree", [], false];};
        };
    };
    _free set [7, -1];
    // what he was attached to moves: only the attachment follows that exactly
    if (((getPosWorld _anchor) distance _anchorPos) > POSE_FREE_ANCHOR_TOL || {([getDir _anchor, _anchorDir] call _fnc_angle) > 1}) exitWith {
        [_medic] call ACME_fnc_poseReattach;
    };
    if (((getPosWorld _medic) distance _pos) > POSE_FREE_POS_TOL) then {
        _medic setPosWorld _pos;
        _medic setVelocity [0, 0, 0];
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
