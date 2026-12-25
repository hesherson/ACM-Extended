/* B451: breaths on the move. The provider who bags a casualty on a litter that is wheeled, carried or lifted walks (or
 * jogs) along beside its head end and goes on bagging, instead of being stopped ("sync up BVM guy while walking so we
 * can deliver breaths during evac", exo's suggestion, 2026-12-19). CPR still ends when the litter moves.
 *
 * All of it runs on his own machine: he is placed beside the face every frame, as his machine draws the litter (as the
 * second one at a side lift is, acme_sked_ace fn_bearerLocal.sqf), and the network sends only his own movement and, now
 * and then, a change of step (walk, stand, back, run) or of the height of his hands.
 * The poses are tools/build_bvm_walk_poses.py; SIDE_D and AHEAD_D are its FX and FY.
 *
 *   [medic, patient, "held"]          is the litter in somebody's hands, with the face up where he can reach it standing?
 *   [medic, patient, "offer", kind]   the litter starts to be moved (acme_patient_moving): true when he goes along with it
 *   [medic, patient, "begin", [first breath, oxygen]]   from wherever he is, beside the face
 *   [medic, patient, "ready"]         his hands are on the bag
 *   [medic, patient, "leave", text]   ends the bagging
 *   [medic, patient, "end"]           lets him go; nothing else (ACME_fnc_bvmPose "stop" calls it)
 *   [medic, patient, "frame", state]  its own, every frame
 */
params ["_medic", "_patient", "_what", ["_a", ""]];
// the seat of the mask over the eyes, and its middle toward the chin (fn_bvmPose.sqf); his place from there: to the
// side, and behind it as he faces
#define FACE_PILOT 0.027
#define MASK_CHIN 0.07
#define SIDE_D 0.62
#define AHEAD_D 0.10
// how he gets there, and how fast he turns (degrees a second)
#define PACE_TO 1.7
#define PACE_AT 0.9
#define TURN_RATE 300
// the litter must be in somebody's hands this long after the word that it is being moved
#define GRACE 3
// he turns to face the other way once the litter has gone backwards this long; at its first steps sooner
#define REVERSE_TIME 1.4
#define FIRST_TIME 0.25
#define FACE_LOW 0.66
// his place on a knee behind the head (fn_bvmPose.sqf), and how long he waits for somebody to leave it
#define HEAD_D 0.62
#define HEAD_WAIT 12
#define REACH_LOW 0.45
#define REACH_HIGH 1.55
#define WADE 0.9
#define TOO_FAST 5.5

// what the litter hangs on (acme_sked_ace fn_holder.sqf: through a seat point)
private _holderOf = {
    private _on = attachedTo _this;
    if (typeOf _on == "ACME_SeatPoint") then {_on = attachedTo _on;};
    _on
};
private _rootOf = {
    private _top = _this;
    while {!isNull attachedTo _top} do {_top = attachedTo _top;};
    _top
};

if (_what isEqualTo "frame") exitWith {
    private _w = _a;
    private _litter = _w get "litter";
    // over, by any way: this handler goes
    if (isNull _medic || {!local _medic} || {!alive _medic} || {!isNull objectParent _medic}
        || {_medic getVariable ["ACE_isUnconscious", false]}
        || {(_medic getVariable ["ACME_bvmWalkId", -1]) != (_w get "id")}) exitWith {
        removeMissionEventHandler ["EachFrame", _w get "eh"];
        // (he belongs to another machine now: nothing of this walk stays behind here for the day he comes back)
        if (!isNull _medic && {!local _medic} && {(_medic getVariable ["ACME_bvmWalkId", -1]) == (_w get "id")}) then {
            [_medic, _patient, "end"] call ACME_fnc_bvmWalk;
        };
    };
    if (isNull _patient || {isNull _litter} || {(_patient getVariable ["acme_sked_litter", objNull]) isNotEqualTo _litter}
        || {!isNull objectParent _patient}) exitWith {
        [_medic, _patient, "leave", "Stopped: the casualty is being moved."] call ACME_fnc_bvmWalk;
    };
    private _now = CBA_missionTime;
    private _real = diag_deltaTime max 0.001;       // (for speeds: the litter has moved for all of a long frame)
    private _dt = _real min 0.1;

    // ---- the litter as it is drawn here: the face, and its head-to-foot line on the level
    private _fwd = vectorDirVisual _litter;
    _fwd set [2, 0];
    if (vectorMagnitude _fwd < 0.3) exitWith {};
    _fwd = vectorNormalized _fwd;
    private _right = [_fwd select 1, -(_fwd select 0), 0];
    private _mask = (_litter modelToWorldVisualWorld (_w get "maskAt")) vectorAdd (_fwd vectorMultiply -MASK_CHIN);
    private _last = _w getOrDefault ["maskLast", _mask];
    _w set ["maskLast", _mask];
    private _v = (_mask vectorDiff _last) vectorMultiply (1 / _real);
    private _vel = _w get "vel";
    // (put somewhere else at once, as by a mission or a hoist: not a speed)
    if (vectorMagnitude _v < 15) then {_vel = _vel vectorAdd ((_v vectorDiff _vel) vectorMultiply ((_dt / 0.15) min 1));};
    _w set ["vel", _vel];
    private _along = _vel vectorDotProduct _fwd;
    private _speed = sqrt ((_vel select 0) ^ 2 + (_vel select 1) ^ 2);
    private _pos = getPosASL _medic;
    if ((_pos distance _mask) > 8) exitWith {[_medic, _patient, "leave", "Stopped: you are too far from the casualty."] call ACME_fnc_bvmWalk;};

    // ---- he gets up (or puts his weapon away) first, where he is
    if (_now < (_w get "goAt")) exitWith {};
    private _side = _w get "side";
    private _rel = _w get "rel";
    if (_side == 0) then {
        private _d = _pos vectorDiff _mask;
        _rel = [_d vectorDotProduct _right, _d vectorDotProduct _fwd];
        // the side he is on; from behind the head the one who leads a SKED decides (he turns with it, the far side
        // swings twice as wide), else the litter's left: the IV pole and its lines are on the right
        private _of = _rel select 0;
        private _lead = _litter getVariable ["acme_sked_lead", objNull];
        if (abs _of < 0.4 && {!isNull _lead}) then {_of = ((getPosASLVisual _lead) vectorDiff _mask) vectorDotProduct _right;};
        _side = [-1, 1] select (_of > 0.05);
        _w set ["side", _side];
        _w set ["z", _pos select 2];
        _w set ["dir", getDirVisual _medic];
        _w set ["safe", _pos];
    };
    // (after a hang, or put somewhere else at once: his height goes along, and the ground is looked for from there)
    if ((_mask distance _last) > 1.5) then {
        _w set ["z", (_w get "z") + (_mask select 2) - (_last select 2)];
        _w set ["groundAt", 0];
        _w set ["groundSeen", _now];
    };

    // ---- which way he faces: the way the litter goes
    private _lead = _w get "lead";
    if (abs _along > 0.35) then {
        private _way = [-1, 1] select (_along > 0);
        if (_way == _lead) then {
            _w set ["backSince", -1];
            _w set ["goodFor", (_w get "goodFor") + _dt];
        } else {
            private _since = _w get "backSince";
            if (_since < 0) then {_w set ["backSince", _now];} else {
                if (_now - _since > ([FIRST_TIME, REVERSE_TIME] select ((_w get "goodFor") > 0.4))) then {
                    _lead = _way;
                    _w set ["lead", _lead];
                    _w set ["backSince", -1];
                    _w set ["goodFor", 1];
                };
            };
        };
    } else {_w set ["backSince", -1];};

    // ---- his place, in the litter's own axes from the face; the way there goes round its corner, never over it
    private _there = [_side * SIDE_D, -_lead * AHEAD_D];
    private _aim = if ((_rel select 0) * _side < 0.5) then {[_there select 0, _rel select 1]} else {_there};
    private _arrived = _w get "arrived";
    private _gap = [(_aim select 0) - (_rel select 0), (_aim select 1) - (_rel select 1)];
    private _far = sqrt ((_gap select 0) ^ 2 + (_gap select 1) ^ 2);
    private _step = _dt * ([PACE_TO, PACE_AT] select _arrived);
    _rel = if (_far <= _step) then {+_aim} else {
        [(_rel select 0) + (_gap select 0) * _step / _far, (_rel select 1) + (_gap select 1) * _step / _far]
    };
    _w set ["rel", _rel];
    private _left = sqrt (((_there select 0) - (_rel select 0)) ^ 2 + ((_there select 1) - (_rel select 1)) ^ 2);
    if (!_arrived && {_left < 0.04}) then {_arrived = true; _w set ["arrived", true];};
    private _to = _mask vectorAdd (_right vectorMultiply (_rel select 0)) vectorAdd (_fwd vectorMultiply (_rel select 1));

    // ---- the ground under him, what one can walk on, as the litter's own (acme_sked_ace fn_dragGround.sqf): a floor is
    // looked for every frame (stairs), the terrain is followed between looks
    if (_now >= (_w get "groundAt")) then {
        private _z0 = _w get "z";
        private _hit = [];
        private _root = _litter call _rootOf;
        {
            _x params ["_at", "", "_obj"];
            // (not people, nor the litter, what it hangs on, and what hangs on either of them)
            private _of = _obj call _rootOf;
            if (isNull _obj || {!(_of isKindOf "CAManBase") && {_of isNotEqualTo _root}}) exitWith {_hit = [_at select 2, isNull _obj];};
        } forEach (lineIntersectsSurfaces [[_to select 0, _to select 1, _z0 + 0.5], [_to select 0, _to select 1, _z0 - 1.2], _medic, objNull, true, 6, "ROADWAY", "NONE"]);
        _w set ["ground", _hit];
        _w set ["groundAt", _now + ([0, 0.1] select (_hit isEqualTo [] || {_hit param [1, true]}))];
        if (_hit isNotEqualTo []) then {_w set ["groundSeen", _now];};
    };
    private _ground = _w get "ground";
    private _z = _w get "z";
    if (_ground isNotEqualTo []) then {
        private _gz = if (_ground select 1) then {getTerrainHeightASL _to} else {_ground select 0};
        // (at most 3 m/s up or down: a kerb is a step, not a jump)
        _z = _z + (((_gz - _z) max (-3 * _dt)) min (3 * _dt));
        _w set ["z", _z];
    };
    _to set [2, _z];

    // ---- his place moves; the way he faces turns
    private _spot = _w getOrDefault ["spot", _to];
    _w set ["spot", _to];
    private _sv = (_to vectorDiff _spot) vectorMultiply (1 / _real);
    if (vectorMagnitude _sv > 9) then {_sv = [0, 0, 0];};
    private _wantDir = ((_fwd select 0) * _lead) atan2 ((_fwd select 1) * _lead);
    if (!_arrived && {_left > 0.35} && {((_sv select 0) ^ 2 + (_sv select 1) ^ 2) > 0.16}) then {_wantDir = (_sv select 0) atan2 (_sv select 1);};
    private _dir = _w get "dir";
    private _turn = (((_wantDir - _dir) mod 360) + 540) mod 360 - 180;
    _dir = _dir + ((_turn max (-TURN_RATE * _dt)) min (TURN_RATE * _dt));
    _w set ["dir", _dir];
    // (with its velocity, so the other machines draw a man who walks, not one who is put somewhere each frame)
    _medic setVelocityTransformation [_pos, _to, velocity _medic, _sv, vectorDir _medic, [sin _dir, cos _dir, 0], vectorUp _medic, [0, 0, 1], 1];

    // ---- his steps
    private _gait = _w get "gait";
    private _ahead = _along * _lead;
    _gait = if (_speed < ([0.35, 0.2] select (_gait != "S"))) then {"S"} else {
        if (_ahead < ([-0.25, -0.1] select (_gait == "B"))) then {"B"} else {
            ["F", "R"] select (_ahead > ([2.3, 1.9] select (_gait == "R")))
        }
    };
    _w set ["gait", _gait];
    private _h = (_mask select 2) - _z;
    private _hands = _arrived && {abs _turn < 35} && {_h > REACH_LOW - 0.06};
    if (_hands) then {
        private _set = _w get "set";
        // (the nearest of the four heights; it keeps the one it has until another has fitted clearly better for a while:
        // each change starts his steps again, and goes to everybody)
        private _better = _set;
        {
            if (abs (_h - _x) + 0.03 < abs (_h - _better)) then {_better = _x;};
        } forEach [0.80, 0.93, 1.06, 1.18];
        if (_better == _set) then {_w set ["setSince", _now];} else {
            if ((_w get "handsAt") < 0 || {_now - (_w getOrDefault ["setSince", _now, true]) > 0.6}) then {_set = _better; _w set ["setSince", _now];};
        };
        _w set ["set", _set];
        _gait = format ["ACME_BVM_Walk_%1%2%3_%4%5", ["B", "A"] select (_lead > 0), round (_set * 100), _w get "airway", _gait, ["", "_L"] select (_side * _lead < 0)];
    } else {
        _gait = ["AmovPercMstpSnonWnonDnon", "ACME_WalkIn"] select (_speed > 0.4 || {_left > 0.1});
    };
    if (_gait != (_w get "state") && {_now >= (_w get "stateAt") + 0.2}) then {
        _w set ["state", _gait];
        _w set ["stateAt", _now];
        ["ACME_poseMove", [_medic, _gait, 0.1]] call CBA_fnc_globalEvent;
    };
    if (_hands) then {if ((_w get "handsAt") < 0) then {_w set ["handsAt", _now];};} else {_w set ["handsAt", -1];};

    // ---- five times a second: may he go on?
    if (_now < (_w get "lookAt")) exitWith {};
    _w set ["lookAt", _now + 0.2];
    private _fnc_for = {
        // how long has this been so: [name, is it so now] -> seconds
        params ["_name", "_is"];
        if (!_is) exitWith {_w deleteAt _name; 0};
        _now - (_w getOrDefault [_name, _now, true])
    };
    private _held = [_medic, _patient, "held"] call ACME_fnc_bvmWalk;
    private _on = _litter call _holderOf;
    // carried by its handles feet first: known a moment after the word, and never taken back, so only of a litter that is
    // in somebody's hands now, and only before he has got there
    if (!_arrived && {!isNull (_litter getVariable ["acme_drag_by", objNull])} && {_litter getVariable ["acme_carry_footFirst", false]}
        && {(_w get "goodFor") == 0}) then {_w set ["lead", -1];};
    // (taken up again: what was said and tried at the last stop does not count for the next one)
    if (_held) then {_w deleteAt "headSaid"; _w deleteAt "noHead";};
    private _mark = ["parked", "held"] select _held;
    if (_mark != (_medic getVariable ["ACME_bvmWalkMark", ""])) then {_medic setVariable ["ACME_bvmWalkMark", _mark, false];};
    // the face, where the casualty has it now; and a tube or i-gel put in or taken out meanwhile
    _w set ["maskAt", ((_w get "maskAt") vectorMultiply 0.6) vectorAdd ((_litter worldToModelVisual (ASLToAGL
        ((_patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"])) vectorAdd [0, 0, FACE_PILOT]))) vectorMultiply 0.4)];
    _w set ["airway", ["", "_AW"] select (((_patient getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA") || {_patient getVariable ["ACME_ETT_Inserted", false]})];
    // another script played something over his walk: his steps again
    if (_now > (_w get "stateAt") + 0.6 && {(toLowerANSI animationState _medic) != toLowerANSI (_w get "state")}) then {_w set ["state", ""];};
    // he walks inside the frame of the wheeled carrier (one partner at a time, and its drawn copy is made anew now and then)
    private _cart = if (isNull _on) then {objNull} else {_on getVariable ["acme_cart_shown", _on]};
    if (!isNull _cart && {_on isKindOf "ACME_WheeledLitterCarrier"} && {_cart isNotEqualTo (_w getOrDefault ["cart", objNull])}) then {
        private _before = _w getOrDefault ["cart", objNull];
        if (!isNull _before) then {_medic enableCollisionWith _before; _before enableCollisionWith _medic;};
        _w set ["cart", _cart];
        _medic disableCollisionWith _cart;
        _cart disableCollisionWith _medic;
    };
    // set down: at a face down there he kneels at the head as before; on its parked carrier he stays where he is
    // (a litter that still glides down hangs on an invisible helper, acme_sked_ace fn_glide.sqf. Nobody may kneel down fixed to
    // that: it is deleted a few seconds later, and his hands with it.)
    private _rests = ["rests", !_held && {_now > (_w get "graceUntil")} && {_speed < 0.15} && {isNull _on || {!(_on isKindOf "Logic")}}] call _fnc_for;
    if (!_held && {_h < FACE_LOW} && {_rests > 0.4}) exitWith {
        // (whoever set it down may still stand there, at the head end: he waits a moment for the place)
        private _way = lineIntersectsSurfaces [_to vectorAdd [0, 0, 0.9], (_mask vectorAdd (_fwd vectorMultiply HEAD_D)) vectorAdd [0, 0, _z + 0.9 - (_mask select 2)], _medic, _patient, true, 1, "GEOM", "NONE"];
        if (_rests < HEAD_WAIT && {_way findIf {(_x select 2) isKindOf "CAManBase"} >= 0}) exitWith {
            if !("headSaid" in _w) then {
                _w set ["headSaid", true];
                ["Somebody stands where you kneel to go on bagging, at the head.", 2, _medic] call ace_common_fnc_displayTextStructured;
            };
        };
        private _oxygen = (_patient getVariable ["ACME_bvmVis", []]) param [3, false];
        [_medic, _patient, "end", "down"] call ACME_fnc_bvmWalk;
        if !([_medic, _patient, "start", serverTime + 1e6, _oxygen] call ACME_fnc_bvmPose) then {
            _medic setVariable ["ACME_poseOwnsExitUntil", CBA_missionTime + 2, false];     // (he stays on his feet)
            [_medic, _patient, "leave", "Cannot reach the head from here."] call ACME_fnc_bvmWalk;
        };
    };
    // on its parked carrier, somebody begins compressions from his side: the two would stand in one another, so he goes
    // behind the head, as on a carrier that was parked from the start (where that place is taken, he stays)
    private _cpr = _patient getVariable ["ACM_circulation_CPR_Medic", objNull];
    if (!_held && {_rests > 0.4} && {!isNull _cpr} && {_cpr isNotEqualTo _medic} && {!("noHead" in _w)} && {(_cpr distance2D _medic) < 0.9}) exitWith {
        private _oxygen = (_patient getVariable ["ACME_bvmVis", []]) param [3, false];
        [_medic, _patient, "end", "down"] call ACME_fnc_bvmWalk;
        if !([_medic, _patient, "start", serverTime + 1e6, _oxygen] call ACME_fnc_bvmPose) then {
            [_medic, _patient, "begin", [serverTime + 1e6, _oxygen]] call ACME_fnc_bvmWalk;
            (_medic getVariable ["ACME_bvmWalk", createHashMap]) set ["noHead", true];
        };
    };
    // something solid between him and the casualty (a wall beside a door): a door frame passes, a passage too narrow for
    // him does not. He is put back where he last had room.
    private _chest = +_to;
    _chest set [2, _z + 1.15];
    private _root = _litter call _rootOf;
    private _wall = ((lineIntersectsSurfaces [_mask vectorAdd [0, 0, 0.2], _chest, _medic, _patient, true, 4, "GEOM", "NONE"]) findIf {
        private _of = (_x select 2) call _rootOf;
        !(_of isKindOf "CAManBase") && {_of isNotEqualTo _root}
    }) >= 0;
    // something lower than that in his way (a crate, sandbags, the bonnet of a car): the ray above goes over it
    private _low = !_wall && {((lineIntersectsSurfaces [_chest, _chest vectorAdd [0, 0, -0.8], _medic, _patient, true, 4, "GEOM", "NONE"]) findIf {
        private _of = (_x select 2) call _rootOf;
        !(_of isKindOf "CAManBase") && {_of isNotEqualTo _root}
    }) >= 0};
    if (!_wall && {!_low} && {(_w get "ground") isNotEqualTo []}) then {_w set ["safe", +_to];};
    private _why = "";
    if ((["blocked", _wall] call _fnc_for) > 0.8 || {(["low", _low] call _fnc_for) > 1.5}) then {_why = "Stopped: there is no room beside the litter.";};
    if ((["fast", _speed > TOO_FAST] call _fnc_for) > 1.5) then {_why = "Stopped: the litter is too fast to keep up with.";};
    if (surfaceIsWater _to && {_z < -WADE}) then {_why = "Stopped: the water is too deep.";};
    if (_now - (_w get "groundSeen") > 1) then {_why = "Stopped: there is no ground beside the litter.";};
    if ((["reach", _held && {_h < REACH_LOW || {_h > REACH_HIGH} || {(vectorUp _litter) select 2 < 0.75}}] call _fnc_for) > 2
        && {_now > (_w get "graceUntil")}) then {_why = "Stopped: you cannot reach the face from here.";};
    if (!_arrived && {_now > (_w get "goAt") + 6}) then {_why = "Stopped: you could not keep up with the litter.";};
    // the word was that it is being moved, and nobody took it in the end (or the foot end was taken alone, or it is
    // carried in a way he cannot go along with): as before
    private _by = _litter getVariable ["acme_drag_by", objNull];
    private _other = !_held && {!isNull _by};
    private _hangs = !_held && {!isNull _on} && {_on isKindOf "CAManBase"};
    // (a litter that is let go hangs on its last lead for up to a second more; and one that never comes to rest, on a slope or a
    // deck under way, is not one to kneel beside)
    if ((["other", _other] call _fnc_for) > 0.5 || {(["hangs", _hangs] call _fnc_for) > 1.2}
        || {(["slides", !_held && {_h < FACE_LOW} && {_rests == 0}] call _fnc_for) > 6}) then {_why = "Stopped: the casualty is being moved.";};
    // the bagging itself is over, however that came about: he does not walk on beside the litter by himself
    if (((missionNamespace getVariable ["ACM_breathing_BVM_LocalSession", []]) param [0, objNull]) isNotEqualTo _medic) exitWith {[_medic, _patient, "end"] call ACME_fnc_bvmWalk;};
    if (_why != "") then {[_medic, _patient, "leave", _why] call ACME_fnc_bvmWalk;};
};

switch (_what) do {
    case "held": {
        private _litter = _patient getVariable ["acme_sked_litter", objNull];
        if (isNull _litter || {!isNull objectParent _patient}) exitWith {false};
        private _on = _litter call _holderOf;
        if (!isNull _on && {_on isKindOf "ACME_WheeledLitterCarrier"}) exitWith {!isNull (_on getVariable ["acme_drag_by", objNull])};
        if (_litter getVariable ["acme_sked_lifted", false]) exitWith {true};
        // a Talon by its handles: the head end up. By its foot end alone the head is on the ground
        !isNull (_litter getVariable ["acme_drag_by", objNull]) && {getNumber (configOf _litter >> "acmeDragLift") > 0}
            && {!(_litter getVariable ["acme_carry_footFirst", false]) || {!isNull (_litter getVariable ["acme_carry_rear", objNull])}}
    };

    case "offer": {
        if (isNull _medic || {!local _medic} || {isNull _patient} || {!isNull objectParent _medic} || {!isNull objectParent _patient}) exitWith {false};
        if !(missionNamespace getVariable ["ACME_bvm_walkBeside", true]) exitWith {false};
        if !(missionNamespace getVariable ["ACME_interventionAnimations", true]) exitWith {false};
        private _session = missionNamespace getVariable ["ACM_breathing_BVM_LocalSession", []];
        if (count _session < 2 || {(_session select 0) isNotEqualTo _medic} || {(_session select 1) isNotEqualTo _patient}) exitWith {false};
        private _litter = _patient getVariable ["acme_sked_litter", objNull];
        if (isNull _litter) exitWith {false};
        // (told before the litter is in anybody's hands, fn_moveStart.sqf: which end was taken shows a moment later)
        if (!(_a in ["lift", "pull", "carry"]) && {_a != "drag" || {getNumber (configOf _litter >> "acmeDragLift") <= 0}}) exitWith {false};
        private _state = _medic getVariable ["ACME_bvmPose", []];
        if (_state isNotEqualTo [] && {((_state select 3) select 3) == "walk"} && {(_state select 0) isEqualTo _patient}) exitWith {
            (_medic getVariable "ACME_bvmWalk") set ["graceUntil", CBA_missionTime + GRACE];
            true
        };
        [_medic, _patient, "begin", [serverTime + 1e6, missionNamespace getVariable ["ACM_breathing_BVM_OxygenActive", false]]] call ACME_fnc_bvmWalk
    };

    case "begin": {
        private _litter = _patient getVariable ["acme_sked_litter", objNull];
        if (isNull _litter || {!alive _medic} || {!isNull objectParent _medic}) exitWith {false};
        private _state = _medic getVariable ["ACME_bvmPose", []];
        private _base = toUpper (_state param [1, ""]);
        if (_state isNotEqualTo []) then {[_state select 2] call CBA_fnc_removePerFrameHandler;};
        // off what he was fixed to, and out of the hold that let him look round (fn_poseFreeWatch.sqf)
        {_medic setVariable [_x, [], false];} forEach ["ACME_poseFree", "ACME_poseFreeTrack", "ACME_poseFreeRefused", "ACME_bvmFromCPR"];
        if (!isNull attachedTo _medic) then {detach _medic;};
        private _now = CBA_missionTime;
        private _wait = 0;
        // (on his way to the head he is as he goes there, not as he will bag)
        if (_state isNotEqualTo [] && {((_state select 3) select 3) == "slide"}) then {_base = "";};
        private _standing = if (_base == "") then {stance _medic == "STAND"} else {"_ST" in _base};
        if (currentWeapon _medic != "") then {
            [_medic] call ace_weaponselect_fnc_putWeaponAway;
            _wait = 0.9;
        };
        if (!_standing) then {
            private _prone = if (_base == "") then {stance _medic == "PRONE"} else {"PRONE" in _base};
            if (_base != "") then {
                ["ACME_poseMove", [_medic, ["AmovPknlMstpSnonWnonDnon", "AmovPpneMstpSnonWnonDnon"] select _prone, 0.2]] call CBA_fnc_globalEvent;
            };
            [_medic, "AmovPercMstpSnonWnonDnon", 1] call ace_common_fnc_doAnimation;
            _wait = _wait max ([0.8, 1.6] select _prone);
        };
        private _id = (_medic getVariable ["ACME_bvmWalkId", 0]) + 1;
        _medic setVariable ["ACME_bvmWalkId", _id, false];
        private _maskAt = _litter worldToModelVisual (ASLToAGL ((_patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"])) vectorAdd [0, 0, FACE_PILOT]));
        private _w = createHashMapFromArray [
            ["id", _id], ["litter", _litter], ["maskAt", _maskAt], ["vel", [0, 0, 0]], ["goAt", _now + _wait], ["graceUntil", _now + GRACE],
            ["side", 0], ["rel", [0, 0]], ["arrived", false], ["dir", 0], ["z", 0],
            ["lead", 1], ["backSince", -1], ["goodFor", 0],
            ["ground", []], ["groundAt", 0], ["groundSeen", _now + _wait], ["gait", "S"], ["set", 1.06], ["airway", ""], ["state", ""], ["stateAt", -1],
            ["handsAt", -1], ["lookAt", 0]
        ];
        _medic setVariable ["ACME_bvmWalk", _w, false];
        _medic setVariable ["ACME_bvmWalkMark", "held", false];
        _medic setVariable ["ACME_bvmPoseBypass", objNull];
        // what everybody draws goes on as it is; begun beside a litter that moves already, it starts here
        _a params [["_t0", serverTime + 1e6], ["_oxygen", false]];
        if (((_patient getVariable ["ACME_bvmVis", []]) param [0, objNull]) isNotEqualTo _medic) then {
            _patient setVariable ["ACME_bvmVis", [_medic, "head", _t0, _oxygen, false, false, 0, []], true];
        };
        _medic setVariable ["ACME_bvmPose", [_patient, "ACME_BVM_WALK", -1,
            [_medic, "ACME_BVM_WALK", objNull, "walk", 0, 0, [], false, _patient, {}, [], [], [], []]], false];
        _w set ["eh", addMissionEventHandler ["EachFrame", {
            _thisArgs params ["_medic", "_patient", "_w"];
            [_medic, _patient, "frame", _w] call ACME_fnc_bvmWalk;
        }, [_medic, _patient, _w]]];
        if !(missionNamespace getVariable ["ACME_bvmWalkHintShown", false]) then {
            ACME_bvmWalkHintShown = true;
            ["You walk beside the litter and keep bagging.", 2.5, _medic] call ace_common_fnc_displayTextStructured;
        };
        true
    };

    case "ready": {
        private _at = (_medic getVariable ["ACME_bvmWalk", createHashMap]) getOrDefault ["handsAt", -1];
        _at >= 0 && {CBA_missionTime > _at + 0.25}
    };

    case "leave": {
        if (_a != "") then {[_a, 2, _medic] call ace_common_fnc_displayTextStructured;};
        ACME_bvmWalkWhy = [_a, CBA_missionTime];      // (read by the network test, and in the debug console)
        private _his = ((_medic getVariable ["ACM_core_ContinuousAction_Session", []]) param [0, objNull]) isEqualTo _patient;
        if (_his && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}) then {
            [false] call ACM_core_fnc_setContinuousActionActive;
        };
        [_medic, _patient, "end"] call ACME_fnc_bvmWalk;
    };

    case "end": {
        private _w = _medic getVariable ["ACME_bvmWalk", createHashMap];
        if (count _w == 0) exitWith {false};
        _medic setVariable ["ACME_bvmWalk", nil, false];
        _medic setVariable ["ACME_bvmWalkMark", nil, false];
        _medic setVariable ["ACME_bvmWalkId", (_w get "id") + 1, false];
        _medic setVariable ["ACME_bvmPose", [], false];
        removeMissionEventHandler ["EachFrame", _w get "eh"];
        private _cart = _w getOrDefault ["cart", objNull];
        if (!isNull _cart) then {_medic enableCollisionWith _cart; _cart enableCollisionWith _medic;};
        // (the medical menu does not come up again over a litter that is still on its way: ACM core's openMedicalMenu)
        if (!isNull _patient && {[_medic, _patient, "held"] call ACME_fnc_bvmWalk}) then {_patient setVariable ["ACME_movedAt", CBA_missionTime];};
        if (!local _medic || {!isNull objectParent _medic}) exitWith {true};
        // (no room there, or nothing under his feet, as past the edge of a bridge: back to where he last had both. Knocked out
        // too: others have to be able to reach him.)
        if ("safe" in _w && {"blocked" in _w || {"low" in _w} || {(_w get "ground") isEqualTo []}}) then {_medic setPosASL (_w get "safe");};
        // dead or knocked out: let go, and nothing is played on him
        if (!alive _medic || {!([_medic] call ace_common_fnc_isAwake)}) exitWith {true};
        _medic setVelocity [0, 0, 0];
        ["ACME_poseMove", [_medic, "AmovPercMstpSnonWnonDnon", 0.2]] call CBA_fnc_globalEvent;
        // (the continuous action's own way out would put him on a knee: core fnc_beginContinuousAction.sqf)
        if (_a != "down") then {_medic setVariable ["ACME_poseOwnsExitUntil", CBA_missionTime + 2, false];};
        true
    };
};
