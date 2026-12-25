/* The provider's Pocket BVM pose and what everyone sees of the bag (B398). Called on the provider's machine by
 * ACM_breathing_fnc_useBVM:
 *   [medic, patient, "start", firstBreathServerTime, oxygen]   kneel at the head, or (coming from CPR) stay at the
 *                                                              chest and reach over; the loop starts on the first breath
 *   [medic, patient, "pause"] / [medic, patient, "resume", nextBreathServerTime]
 *   [medic, patient, "oxygen", on]
 *   [medic, patient, "stop", swapToCPR]
 * ("the left hand should be making a C grip and the right hand should be inflating the bag every 6s, over 1s ... the
 * CPR provider should just make the right knee stay in place and only move the left knee", 2026-11-23.)
 *
 * The poses are tools/build_bvm_poses.py. A loop is 6 s long and starts with the squeeze, so it is (re)started at every
 * breath: hands, bag (ACME_fnc_bvmVisualTick, from the same first-breath time) and the breath stay together.
 * The patient's "ACME_bvmVis" = [medic, place, firstBreathServerTime, oxygen, paused] tells every machine what to draw.
 */
params ["_medic", "_patient", "_what", ["_a", 0], ["_b", false]];
// [medic, patient, "ready"] -> may a breath be given now: the hands are on the bag (or there is no pose at all)
if (_what isEqualTo "ready") exitWith {
    if (isNull _medic) exitWith {false};
    private _st = _medic getVariable ["ACME_bvmPose", []];
    if (_st isEqualTo []) exitWith {
        !isNull _patient && {(_medic getVariable ["ACME_bvmPoseBypass", objNull]) isEqualTo _patient}
    };
    if (((_st select 3) select 3) == "walk") exitWith {(_st select 0) isEqualTo _patient && {[_medic, _patient, "ready"] call ACME_fnc_bvmWalk}};
    (_st select 0) isEqualTo _patient && {((_st select 3) select 3) in ["hold", "loop"]}
};
// (A deleted casualty - a body bag, a disconnect, a clean-up - still needs the "stop": before, it returned here, the
// per-frame handler below lived on and kept the provider in the bagging loop until his next BVM. Review 2026-11-27.)
if (isNull _medic || {!local _medic} || {isNull _patient && {_what isNotEqualTo "stop"}}) exitWith {};

#define HEAD_D 0.62
// (B405: 1.00 + 0.22: he stops short and the animation shuffles him forward, tools/build_bvm_poses.py PRONE_CRAWL;
// at 1.00 the prone idle's folded hands lay inside the casualty's head before the arms came up)
#define PRONE_D 1.22
#define IN_TIME 1.4

// Walking to the head or prone place instead of gliding there ("not make the person glide into place to do CPR or
// BVM, and instead opt to show an animation of them walking", 2026-11-27). He stays attached (the place is inside
// the casualty's collision shape); the attach point moves at WALK_PACE while the walk loop plays, so tune the pace
// to where his feet stop sliding. A provider who is prone crawls there instead (CRAWL_*).
#define WALK_PACE 1.95
#define CRAWL_PACE 0.7
#define WALK_ANIM "ACME_WalkIn"
#define CRAWL_ANIM "ACME_CrawlIn"
// crouched (kneeling) when he starts: he goes there crouched instead of standing up into a walk
#define CROUCH_ANIM "ACME_CrouchWalkIn"
#define CROUCH_PACE 1.27
#define CROUCH_STOP_TIME 0.35
// closer than this: no walk, a short eased shuffle of at most SHUFFLE_MAX s
#define WALK_MIN 0.5
#define SHUFFLE_MAX 0.4
// on arrival: turn to the place's direction, then down to the kneel (or still prone) before the entry state
#define TURN_TIME 0.3
#define KNEEL_TIME 1.0
#define PRONE_STOP_TIME 0.4
// the weapon goes away before the unarmed walk; give up waiting after this long
#define STOW_MAX 2.0
// with a weapon in his hands he puts it away first, where he is: this long before the first step (the game counts
// it as put away at once, and he set off with the rifle jumping onto his back)
#define STOW_MIN 0.9
// A change of stance while bagging ("stance" below): he lets go, goes down (or comes up) with the game's own
// transition while he slides to the other stance's place (the prone place is 0.6 m further from the head), and
// takes the bag again. STANCE_SLIDE for the slide, STANCE_TIME before the hands go back.
#define STANCE_SLIDE 1.0
#define STANCE_TIME 1.5

// The provider's height at the head and prone places (complaint: "my arms could be misplaced on the BVM"
// "sometimes depending on the terrain"). The poses are authored for a mask seat this high over his feet:
// 0.235 (ACM's flat pose), 0.177 (_LO, ACE's unconscious pose), 0.359 (_T, Talon II, bed 0.124), tools/build_bvm_poses.py
// HEIGHTS. The seat is FACE_PILOT over the casualty's "pilot" eye point; FACE_SPLIT (between 0.177 and 0.235) picks
// the set from the face's height over the ground under the face. His feet go to the face minus the set's seat height,
// at most LIFT_MAX from the ground at the place; within LIFT_DEADBAND of it (flat ground) exactly on the ground.
#define FACE_PILOT 0.027
#define FACE_SPLIT 0.206
#define LIFT_MAX 0.25
#define LIFT_DEADBAND 0.02
// B439: standing ("_ST" sets) at a Talon II docked on the wheeled carrier: a face more than FACE_STAND over the ground
// under it ("ensure that there is a CPR animation for when the litter is on a litter carrier so that it does not make
// the provider go to the floor CPR animation", 2026-12-12; the bag the same). The standing sets are the _T sets
// raised 0.775 m (tools/build_standing_poses.py RISE), so their seat is 0.359 + 0.775. They start from and end in the
// stand (REST_OF) instead of the kneel.
#define FACE_STAND 0.8
#define SEAT_ST 1.134
#define REST_OF(B) ([["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select ("_ST" in (B)), "AmovPpneMstpSnonWnonDnon"] select ("PRONE" in (B)))

private _animated = (missionNamespace getVariable ["ACME_interventionAnimations", true])
    && {isNull objectParent _medic} && {isNull objectParent _patient};
// (r3 smoothing, 2026-12-14: blended, not cut. The swap from compressions starts the reach from wherever the CPR loop
// is, up to 6 cm off its first frame, and a stop or pause can come mid-squeeze; a plain switchMove popped the hands
// there. ACME_pose_blend semantics, fn_registerPoseFreeRuntime.sqf: 0.2 is about 0.19 s.)
#define MOVE_BLEND 0.2
private _move = {
    params ["_unit", "_state"];
    ["ACME_poseMove", [_unit, _state, MOVE_BLEND]] call CBA_fnc_globalEvent;
};
private _state = _medic getVariable ["ACME_bvmPose", []];
// The walkable surface's height (ASL) under the point _p, looked for from _top down to _bottom, skipping the people
// and the litter in _skip (none of them objNull: the terrain's hits have objNull as their object). [] if none.
private _groundAt = {
    params ["_p", "_top", "_bottom", "_skip"];
    private _z = [];
    {
        if (!((_x select 2) in _skip) && {!((_x select 3) in _skip)}) exitWith {_z = [(_x select 0) select 2];};
    } forEach (lineIntersectsSurfaces [[_p select 0, _p select 1, _top], [_p select 0, _p select 1, _bottom], objNull, objNull, true, 6, "ROADWAY", "GEOM"]);
    _z
};
// Where his feet go (ASL height) at the head or prone place: the casualty's face as it is now minus the seat height
// of the set it calls for, kept within LIFT_MAX of the ground at the place (see FACE_PILOT above).
private _placeH = {
    params ["_patient", "_gFace", "_gPlace", "_raised"];
    private _face = ((_patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"])) select 2) + FACE_PILOT;
    private _seat = if (_raised) then {[0.359, SEAT_ST] select ((_face - _gFace) > FACE_STAND)} else {[0.235, 0.177] select ((_face - _gFace) < FACE_SPLIT)};
    private _off = _face - _seat - _gPlace;
    if ((abs _off) <= LIFT_DEADBAND) then {_off = 0;};
    _gPlace + ((_off max (-LIFT_MAX)) min LIFT_MAX)
};

// Held in place without the attachment so that he can look around (ACME_fnc_poseFreeWatch): attached again before
// he is moved (start, stop); a breath, the oxygen and the old pause leave him where he is, free.
if (_what in ["start", "stop", "stance"]) then {[_medic] call ACME_fnc_poseReattach;};
// Hold again at the end of the native squeeze recording.
#define BREATH_TIME 1.227
switch (_what) do {
    case "start": {
        private _t0 = _a;
        private _oxygen = _b;
        // B451: beside a litter that is on its way he walks along (ACME_fnc_bvmWalk); already on it: nothing to start
        if (_state isNotEqualTo [] && {((_state select 3) select 3) == "walk"}) then {
            if ((_state select 0) isEqualTo _patient) exitWith {};
            [_medic, _state select 0, "end"] call ACME_fnc_bvmWalk;
            _state = [];
        };
        if (_state isNotEqualTo [] && {((_state select 3) select 3) == "walk"}) exitWith {true};
        if (_animated && {missionNamespace getVariable ["ACME_bvm_walkBeside", true]}
            && {!(((_medic getVariable ["ACME_bvmFromCPR", []]) param [0, objNull]) isEqualTo _patient)}
            && {[_medic, _patient, "held"] call ACME_fnc_bvmWalk}) exitWith {
            [_medic, _patient, "begin", [_t0, _oxygen]] call ACME_fnc_bvmWalk
        };
        if (_state isNotEqualTo []) then {
            [_state select 2] call CBA_fnc_removePerFrameHandler;
            // started again while still walking there: let go and kneel (or lie) first, so that whatever this start
            // does (or does not) he is never left fixed to the casualty in a walk or crawl loop
            private _old = _state select 3;
            if ((_old select 3) == "slide") then {
                if ((attachedTo _medic) isEqualTo (_old select 2)) then {detach _medic;};
                [_medic, REST_OF(_old select 1), 2] call ace_common_fnc_doAnimation;
            };
        };
        _medic setVariable ["ACME_bvmPose", [], false];

        private _from = _medic getVariable ["ACME_bvmFromCPR", []];
        _medic setVariable ["ACME_bvmFromCPR", [], false];
        private _side = ((_from param [0, objNull]) isEqualTo _patient) && {CBA_missionTime < (_from param [1, 0])};
        private _previous = _patient getVariable ["ACME_bvmVis", []];
        private _reservoir = if (_oxygen && {_previous param [3, false]}) then {_previous param [7, []]} else {[]};
        _patient setVariable ["ACME_bvmVis", [_medic, ["head", "side"] select _side, _t0, _oxygen, false, false, 0, _reservoir], true];
        _medic setVariable ["ACME_bvmPoseBypass", objNull];
        if (!_animated) exitWith {_medic setVariable ["ACME_bvmPoseBypass", _patient]; true};

        private _litter = _patient getVariable ["acme_sked_litter", objNull];
        private _raised = !isNull _litter && {getNumber (configOf _litter >> "acmeLitterBedHeight") >= 0.1};
        // (on his own anchor beside a parked carrier, acme_sked_ace fn_freeHold.sqf: from the litter, as if he
        // hung on it; that anchor is deleted whenever he is put back, and nobody may be fixed to it)
        private _anchor = _patient getVariable ["acme_sked_freeOn", objNull];
        // (his machine names the litter a moment after it attaches him to the anchor: go by what he hangs on too)
        if (isNull _anchor && {(attachedTo _patient) isKindOf "Logic"}) then {_anchor = _litter;};
        if (isNull _anchor) then {_anchor = _patient;};
        // (never the helper that a litter glides down on: it is deleted a few seconds later, fn_glide.sqf)
        while {!isNull attachedTo _anchor && {!((attachedTo _anchor) isKindOf "ACME_GlideCarrier")}} do {_anchor = attachedTo _anchor;};
        private _base = "";
        // which set: the face's height over where he kneels (ACE's unconscious pose has it 6 cm lower than ACM's)
        private _pilotH = ((_patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"])) select 2) - ((getPosASL _medic) select 2);
        private _low = (_pilotH + 0.027) < 0.206;
        // A provider straightens the head before bagging: a casualty still in ACE's unconscious pose (the head turned
        // to one side, so the mask and bag would face sideways) is put face up, in ACM's lying state, through the
        // casualty animation arbiter (another treatment's lease wins). The grips are made for that face (B398).
        // Never over a pose of its own: on a litter or SKED, in the HPMK, in any ACM/ACME casualty state (the
        // litter, wrapped and lying states), head elevated, recovery position, or while another lease holds him.
        // Which set (ground or _LO) is picked again once the slide in ends, from where the face then is: a request
        // to a casualty on another machine can still be refused there.
        private _faceUp = missionNamespace getVariable ["ACME_uncon_faceUp", "ACM_LyingState"];
        private _as = toLowerANSI animationState _patient;
        if (!_side && {!_raised} && {_as != toLowerANSI _faceUp}
            && {(_as select [0, 4]) != "acm_"} && {(_as select [0, 5]) != "acme_"}
            && {isNull (_patient getVariable ["acme_sked_litter", objNull])}
            && {(_patient getVariable ["ACME_hpmk_state", ""]) isEqualTo ""}
            && {!(_patient getVariable ["ACME_headElevated", false])}
            && {!(_patient getVariable ["ACM_airway_RecoveryPosition_State", false])}
            && {!([_patient] call ACME_fnc_patientAnimHeld)}) then {
            [_patient, _faceUp, 2, "bvm-faceup", _medic, 1.0, 1] call ACME_fnc_patientAnimRequest;
        };
        private _slide = [];
        if (_side) then {
            // Where the CPR left him: the right knee stays, the animation moves the left one (fnc_beginCPR keeps him
            // fixed to the casualty through the swap).
            private _loop = toUpper (_from param [2, "ACME_CPR"]);
            _base = "ACME_BVM_SIDE" + (if ("ACME_CPR_S" in _loop) then {"_ST"} else {if ("_T" in _loop) then {"_T"} else {["", "_LO"] select _low}}) + (["", "_L"] select ((_loop select [(count _loop) - 2]) == "_L"));
            if (isNull attachedTo _medic) then {
                private _dir = (getDir _medic) - (getDir _anchor);
                // (twice: after one attachTo + setDir a unit shows facing along what it is attached to for some frames and then turns; done twice it faces right at once, measured in game B403)
                private _at = _anchor worldToModel (ASLToAGL getPosASL _medic);
                _medic attachTo [_anchor, _at];
                _medic setDir _dir;
                _medic attachTo [_anchor, _at];
                _medic setDir _dir;
            };
        } else {
            // Behind the head, facing the feet, the mask HEAD_D in front of him; lying on his front if he is prone
            // ("ensure that there is the ability to provide rescue breaths while prone as well", 2026-11-23).
            // (a stance asked for while bagging, "stance" below, decides instead of the one he is in)
            private _wantStance = _medic getVariable ["ACME_bvmStanceWant", ""];
            _medic setVariable ["ACME_bvmStanceWant", "", false];
            private _prone = ([stance _medic == "PRONE", _wantStance == "PRONE"] select (_wantStance != "")) && {!_raised};
            // how he gets there: 0 walking upright, 1 crouched, 2 crawling
            private _gait = if (_prone) then {2} else {[0, 1] select (stance _medic == "CROUCH")};
            private _dist = [HEAD_D, PRONE_D] select _prone;
            private _pilot = _patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"]);
            private _head = _patient modelToWorldVisualWorld (_patient selectionPosition "head");
            private _pelvis = _patient modelToWorldVisualWorld (_patient selectionPosition "pelvis");
            private _axis = _head vectorDiff _pelvis;
            _axis set [2, 0];
            if ((vectorMagnitude _axis) < 0.2) exitWith {};
            _axis = vectorNormalized _axis;
            private _mask = (_pilot vectorAdd [0, 0, 0.03]) vectorDiff (_axis vectorMultiply 0.07);
            private _pos = _mask vectorAdd (_axis vectorMultiply _dist);
            _pos set [2, (getPosASL _medic) select 2];
            if ((_pos distance2D (getPosASL _medic)) > 3) exitWith {};
            private _hits = lineIntersectsSurfaces [(getPosASL _medic) vectorAdd [0, 0, 0.9], _pos vectorAdd [0, 0, 0.9], _medic, _patient, true, 1, "GEOM", "NONE"];
            if (_hits isNotEqualTo []) exitWith {};
            // Heights (before: his feet stayed at the height, in the casualty's frame, he had where he stood, and the
            // set came from the face over those feet, so on a slope both were off by the ground's rise). Now: the set
            // from the face over the ground under the face, his feet from the face (_placeH), each ground found
            // below the point itself, past the casualty, the litter and him; with none found, where his feet are.
            private _feet = (getPosASL _medic) select 2;
            private _skip = [_medic, _patient, _litter, _anchor] select {!isNull _x};
            private _gFace = ([_pilot, _pilot select 2, (_pilot select 2) - 1.0, _skip] call _groundAt) param [0, _feet];
            private _gPlace = ([_pos, (_pilot select 2) + 0.6, (_pilot select 2) - 1.5, _skip] call _groundAt) param [0, _feet];
            _low = ((_pilot select 2) + FACE_PILOT - _gFace) < FACE_SPLIT;
            _base = if (_prone) then {"ACME_BVM_PRONE" + (["", "_LO"] select _low)} else {
                "ACME_BVM_HEAD" + (if (_raised) then {["_T", "_ST"] select (((_pilot select 2) + FACE_PILOT - _gFace) > FACE_STAND)} else {["", "_LO"] select _low})
            };
            // (B440: to bag standing he walks there upright, from a crouch too: until B439 he crouch-walked to the head
            // and stood up there)
            if ("_ST" in _base) then {_gait = 0;};
            _pos set [2, [_patient, _gFace, _gPlace, _raised] call _placeH];
            private _fromM = _anchor worldToModel (ASLToAGL getPosASL _medic);
            private _toM = _anchor worldToModel (ASLToAGL _pos);
            private _fromDir = (getDir _medic) - (getDir _anchor);
            private _toDir = (((_axis select 0) * -1) atan2 ((_axis select 1) * -1)) - (getDir _anchor);
            _medic attachTo [_anchor, _fromM];
            _medic setDir _fromDir;
            _medic attachTo [_anchor, _fromM];
            _medic setDir _fromDir;
            // Getting there. Farther than WALK_MIN: weapon away ("stow"), turn to the way and walk (or crawl, prone)
            // at a steady pace, the height on a straight line ("walk"), turn to the place's way ("turn"), kneel or lie
            // still ("settle"), and only then the entry state. Closer: a short eased shuffle while he kneels
            // ("shuffle"), as the old glide did. args 6 (slide): [fromM, fromDir, toM, toDir, t1, t2, patient,
            // axis (world, level), dist, walk, move time, stage, gFace, gPlace, raised, prone, next walk re-issue,
            // travel dir, placeH]; t1 is when the move began (for "stow": when the stowing began), t2 when the
            // entry state begins.
            private _d = (getPosASL _medic) distance2D _pos;
            private _walk = _d > WALK_MIN && {_wantStance == ""};
            private _now = CBA_missionTime;
            private _hadWeapon = currentWeapon _medic != "";
            if (_hadWeapon) then {[_medic] call ace_weaponselect_fnc_putWeaponAway;};
            private _moveT = 0;
            private _t2 = 0;
            if (_walk) then {
                _moveT = _d / ([WALK_PACE, CROUCH_PACE, CRAWL_PACE] select _gait);
                _t2 = _now + _moveT + TURN_TIME + ([KNEEL_TIME, CROUCH_STOP_TIME, PRONE_STOP_TIME] select _gait);
            } else {
                _moveT = ((_d / WALK_PACE) + 0.1) min SHUFFLE_MAX;
                // standing up he needs the kneel's time before the entry state (as the old glide's 0.5 s gave him)
                _t2 = _now + (_moveT max ([0, KNEEL_TIME] select (stance _medic == "STAND")));
                // a change of stance while bagging: the slide lasts as long as going down or coming up does
                if (_wantStance != "") then {_moveT = STANCE_SLIDE; _t2 = _now + STANCE_TIME;};
                [_medic, [["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select ("_ST" in _base), "AmovPpneMstpSnonWnonDnon"] select _prone, 1] call ace_common_fnc_doAnimation;
            };
            private _travel = ((_toM select 0) - (_fromM select 0)) atan2 ((_toM select 1) - (_fromM select 1));
            _slide = [_fromM, _fromDir, _toM, _toDir, _now, _t2, _patient, _axis, _dist, _walk, _moveT,
                ["shuffle", "stow"] select _walk, _gFace, _gPlace, _raised, _prone, 0, _travel, _placeH, _gait, _hadWeapon];
        };
        if (_base == "") exitWith {_patient setVariable ["ACME_bvmVis", nil, true]; false};
        // B401: with an i-gel or ET tube in there is no mask; the bag sits on the airway's connector and the hand that
        // held the mask steadies it there (the "_AW" states, tools/build_bvm_poses.py). The mirrored side set keeps
        // its "_L" last: ACME_BVM_SIDE_LO_AW_L.
        if (((_patient getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA") || {_patient getVariable ["ACME_ETT_Inserted", false]}) then {
            _base = if ((_base select [(count _base) - 2]) == "_L") then {
                (_base select [0, (count _base) - 2]) + "_AW_L"
            } else {
                _base + "_AW"
            };
        };
        _medic setVariable ["ACME_bvmPoseLog", [_base, _side, _raised, _pilotH], false];

        // [patient, base, pfh, args]; args: [medic, base, anchor, phase, until, firstBreathLocal, slide, side]
        private _args = [_medic, _base, _anchor, ["in", "slide"] select (_slide isNotEqualTo []), 0,
            CBA_missionTime + (_t0 - serverTime), _slide, _side, _patient, _groundAt, [], [], [], []];
        if (_slide isEqualTo []) then {
            [_medic, _base + "_IN"] call _move;
            _args set [4, CBA_missionTime + IN_TIME];
        };
        private _pfh = [{
            params ["_args", "_id"];
            _args params ["_medic", "_base", "_anchor", "_phase", "_until", "_breath", "_slide", "_side", "_patient"];
            if (isNull _medic || {!alive _medic} || {!local _medic}) exitWith {[_id] call CBA_fnc_removePerFrameHandler;};
            // the casualty, or what the provider is fixed to, was deleted: out of the pose here and now
            if (isNull _anchor || {isNull _patient}) exitWith {
                [_id] call CBA_fnc_removePerFrameHandler;
                _medic setVariable ["ACME_bvmPose", [], false];
                _medic setVariable ["ACME_poseFree", [], false];
                if (!isNull attachedTo _medic && {(attachedTo _medic) isEqualTo _anchor}) then {detach _medic;};
                if (isNull objectParent _medic && {[_medic] call ace_common_fnc_isAwake}) then {
                    ["ace_common_switchMove", [_medic, REST_OF(_base)]] call CBA_fnc_globalEvent;
                };
            };
            private _now = CBA_missionTime;
            private _switch = {["ace_common_switchMove", [_medic, _this]] call CBA_fnc_globalEvent;};
            // Keep both grips registered to the settled face. Save the first side offset for the return to CPR.
            if (_phase in ["in", "hold", "loop"]) then {
                private _fit = _args param [11, []];
                if ((count _fit) == 6) then {
                    _fit params ["_from", "_to", "_t1", "_time", "_d0", "_d1"];
                    private _s = ((_now - _t1) / _time) min 1;
                    private _k = _s * _s * (3 - 2 * _s);
                    if ((attachedTo _medic) isEqualTo _anchor) then {
                        _medic attachTo [_anchor, vectorLinearConversion [0, 1, _k, _from, _to, true]];
                        _medic setDir (_d0 + _k * (_d1 - _d0));
                    } else {_s = 1;};
                    if (_s >= 1) then {_args set [11, [_now + 0.75]];};
                } else {
                    if (_phase != "loop" && {_now >= (_fit param [0, 0])}) then {
                        _args set [11, [_now + 0.25]];
                        private _e = (missionNamespace getVariable ["ACME_bvmVisuals", createHashMap]) getOrDefault [hashValue _patient, []];
                        private _mask = _e param [1, objNull];
                        private _awOff = 0;
                        if (isNull _mask) then {_mask = _e param [11, objNull];};
                        private _hd = _patient modelToWorldVisualWorld (_patient selectionPosition "head");
                        private _pv = _patient modelToWorldVisualWorld (_patient selectionPosition "pelvis");
                        private _axis = _hd vectorDiff _pv;
                        _axis set [2, 0];
                        if (!isNull _mask && {(vectorMagnitude _axis) >= 0.2}) then {
                            _axis = vectorNormalized _axis;
                            private _rel = _anchor worldToModelVisual (ASLToAGL getPosASLVisual _mask);
                            private _last = _args param [12, []];
                            if (_last isEqualTo [] || {((_last select 0) distance _rel) > 0.003}) then {
                                _args set [12, [_rel, _now]];
                            } else {
                                if ((_now - (_last select 1)) >= 0.3) then {
                                    private _here = getPosASLVisual _medic;
                                    private _w = (getPosASLVisual _mask) vectorAdd (_axis vectorMultiply (_awOff + ([HEAD_D, PRONE_D] select ("PRONE" in _base))));
                                    if (_side) then {
                                        private _across = [0.406, 0.393] select (_awOff > 0);
                                        if ((_base select [(count _base)-2]) == "_L") then {_across = -_across;};
                                        _w = (getPosASLVisual _mask) vectorAdd (_medic vectorModelToWorld [_across, -0.7175, 0]);
                                    };
                                    private _seat = if ("_ST" in _base) then {SEAT_ST} else {if ("_T" in _base) then {0.359} else {[0.235, 0.177] select ("_LO" in _base)}};
                                    private _pilot = _patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"]);
                                    private _ground = ([_w, (_pilot select 2) + 0.6, (_pilot select 2) - 1.5,
                                        [_patient, _medic, _anchor] select {!isNull _x}] call (_args select 9)) param [0, _here select 2];
                                    private _lift = ((_pilot select 2) + FACE_PILOT - _seat - _ground) max (-LIFT_MAX) min LIFT_MAX;
                                    _w set [2, _ground + _lift];
                                    // (r3 smoothing, 2026-12-14: held free, ACME_fnc_poseFreeWatch, the game stands him on the
                                    // ground and that watch only lets him go where that is within 3 cm of his place. Fitting
                                    // the height then fought it: a ground head BVM with the face 2.7 cm low was attached
                                    // down, let go up, attached down again, a 2.7 cm bob about once a second, and every
                                    // attach and detach went over the network, where a second player saw the hands jump
                                    // off the bag and the bag tip down. Held free, only his place across the ground is fitted.)
                                    if ((_medic getVariable ["ACME_poseFree", []]) isNotEqualTo []) then {_w set [2, _here select 2];};
                                    private _off = _w distance _here;
                                    private _turn = (((((_axis select 0) * -1) atan2 ((_axis select 1) * -1)) - (getDir _medic)) mod 360 + 540) mod 360 - 180;
                                    if (_side) then {_turn = 0;};
                                    if ((_off > 0.012 || {(abs _turn) > 2}) && {_off < 0.3} && {(abs _turn) < 40}) then {
                                        [_medic] call ACME_fnc_poseReattach;
                                        if ((attachedTo _medic) isEqualTo _anchor) then {
                                            private _from = _anchor worldToModel (ASLToAGL getPosASL _medic);
                                            private _to = _anchor worldToModel (ASLToAGL _w);
                                            if (_side && {(_args select 10) isEqualTo []}) then {
                                                _args set [10, [_from, (getDir _medic) - (getDir _anchor)]];
                                            };
                                            private _d0 = (getDir _medic) - (getDir _anchor);
                                            _args set [11, [_from, _to, _now, ((_off / 0.10) max ((abs _turn) / 40)) max 0.35, _d0, _d0 + _turn]];
                                        };
                                    };
                                };
                            };
                        };
                    };
                };
            };
            switch (_phase) do {
                case "slide": {
                    _slide params ["_fromM", "_fromDir", "_toM", "_toDir", "_t1", "_t2", "_patient", "_axis", "_dist",
                        "_walk", "_moveT", "_stage", "_gFace", "_gPlace", "_raised", "_prone", "_reissue", "_travel", "_placeH", ["_gait", 0], ["_hadWeapon", false]];
                    // Knocked out on the way: let go where he is and leave him to ACE's unconscious pose (nothing here
                    // may play the walk over it again); "stop" then finds no pose left to undo.
                    if !([_medic] call ace_common_fnc_isAwake) exitWith {
                        [_id] call CBA_fnc_removePerFrameHandler;
                        _medic setVariable ["ACME_bvmPose", [], false];
                        if ((attachedTo _medic) isEqualTo _anchor) then {detach _medic;};
                    };
                    // once the mask is drawn on this machine, aim at the mask itself (the eye point is off the face's
                    // middle when the head lies turned: 6 cm in the first test)
                    if (!isNull _patient) then {
                        // his body's way as it is now (he may have been turned face up as the slide began): where to
                        // stand and which way to face follow it. Level (z dropped): on a slope the engine tilts a
                        // lying unit to the ground, and the head-pelvis line then climbs or falls.
                        private _hd = _patient modelToWorldVisualWorld (_patient selectionPosition "head");
                        private _pv = _patient modelToWorldVisualWorld (_patient selectionPosition "pelvis");
                        private _ax = _hd vectorDiff _pv;
                        _ax set [2, 0];
                        if ((vectorMagnitude _ax) >= 0.2) then {
                            _axis = vectorNormalized _ax;
                            _slide set [7, _axis];
                            _toDir = (((_axis select 0) * -1) atan2 ((_axis select 1) * -1)) - (getDir _anchor);
                            _slide set [3, _toDir];
                        };
                        private _e = (missionNamespace getVariable ["ACME_bvmVisuals", createHashMap]) getOrDefault [hashValue _patient, []];
                        private _mask = _e param [1, objNull];
                        // (with an airway in: the bag's foot on its connector, 13 mm further toward his chin than
                        // the mask's place would be; tools/build_bvm_poses.py AIRWAY_PORT)
                        private _awOff = 0;
                        if (isNull _mask) then {_mask = _e param [11, objNull];};
                        // the place in the world (from the mask once it is drawn, else where it was), and his feet at
                        // the height the face calls for now (it changes when he is turned face up on the way)
                        private _w = if (!isNull _mask) then {
                            (getPosASLVisual _mask) vectorAdd (_axis vectorMultiply (_awOff + _dist))
                        } else {
                            private _pilot = _patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"]);
                            (_pilot vectorAdd [0, 0, 0.03]) vectorAdd (_axis vectorMultiply (_dist - 0.07))
                        };
                        _w set [2, [_patient, _gFace, _gPlace, _raised] call _placeH];
                        _toM = _anchor worldToModel (ASLToAGL _w);
                        _slide set [2, _toM];
                    };
                    // [from, to, part] -> the direction that part of the way round (the short way)
                    private _turn = {
                        params ["_a", "_b", "_e"];
                        _a + _e * ((((_b - _a) mod 360) + 540) mod 360 - 180)
                    };
                    private _ease = {private _s = (_this max 0) min 1; _s * _s * (3 - 2 * _s)};
                    private _loopAnim = [WALK_ANIM, CROUCH_ANIM, CRAWL_ANIM] select _gait;
                    // (into the walk from the pose he is in, blended: he does not appear in it)
                    private _blendTo = {["ACME_poseMove", [_medic, _this]] call CBA_fnc_globalEvent;};
                    private _at = _fromM;
                    private _dir = _fromDir;
                    // weapon away (or waited long enough): the walk starts now, and every later time with it
                    if (_stage == "stow" && {(currentWeapon _medic == "") || {_now >= _t1 + STOW_MAX}} && {!_hadWeapon || {_now >= _t1 + STOW_MIN}}) then {
                        _t1 = _now;
                        _t2 = _now + _moveT + TURN_TIME + ([KNEEL_TIME, CROUCH_STOP_TIME, PRONE_STOP_TIME] select _gait);
                        _slide set [4, _t1];
                        _slide set [5, _t2];
                        _stage = "walk";
                        _slide set [11, _stage];
                        _loopAnim call _blendTo;
                        _slide set [16, _now + 0.5];
                    };
                    if (_stage == "walk") then {
                        private _s = (_now - _t1) / (_moveT max 0.01);
                        if (_s >= 1) then {
                            _stage = "turn";
                            _slide set [11, _stage];
                        } else {
                            // a steady pace along the line, the height with it; facing the way he goes
                            _at = vectorLinearConversion [0, 1, _s, _fromM, _toM, true];
                            _dir = [_fromDir, _travel, ((_now - _t1) / TURN_TIME) call _ease] call _turn;
                            // the walk is a moving state the engine may leave (a player's own controls asking to stop):
                            // play it again then, at most twice a second
                            if ((toLowerANSI animationState _medic) != (toLowerANSI _loopAnim) && {_now >= _reissue}) then {
                                _loopAnim call _blendTo;
                                _slide set [16, _now + 0.5];
                            };
                        };
                    };
                    if (_stage == "turn") then {
                        private _tt = _t1 + _moveT;
                        _at = _toM;
                        _dir = [_travel, _toDir, ((_now - _tt) / TURN_TIME) call _ease] call _turn;
                        if (_now >= _tt + TURN_TIME) then {
                            _stage = "settle";
                            _slide set [11, _stage];
                            [_medic, [["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select ("_ST" in _base), "AmovPpneMstpSnonWnonDnon"] select _prone, 1] call ace_common_fnc_doAnimation;
                        };
                    };
                    if (_stage == "settle") then {
                        _at = _toM;
                        _dir = _toDir;
                    };
                    if (_stage == "shuffle") then {
                        private _e = ((_now - _t1) / (_moveT max 0.01)) call _ease;
                        _at = vectorLinearConversion [0, 1, _e, _fromM, _toM, true];
                        _dir = [_fromDir, _toDir, _e] call _turn;
                    };
                    _medic attachTo [_anchor, _at];
                    _medic setDir _dir;
                    if (_now >= _t2 && {_stage in ["settle", "shuffle"]} && {[_patient, _args select 13] call ACME_fnc_resusPoseSettled}) then {
                        // the set for the face's height now (ACE's turned-head pose has it 6 cm lower than ACM's),
                        // over the ground under the face (it was over his feet, which a slope moved)
                        if (!isNull _patient && {!("_T" in _base)} && {!("_ST" in _base)}) then {
                            private _h = ((_patient modelToWorldVisualWorld (_patient selectionPosition ["pilot", "Memory"])) select 2) - _gFace;
                            // (the airway sets end in "_AW", after the height: ACME_BVM_HEAD_LO_AW)
                            private _awS = ["", "_AW"] select ((_base select [(count _base) - 3]) == "_AW");
                            private _stem = _base select [0, (count _base) - (count _awS)];
                            if ((_stem select [(count _stem) - 3]) == "_LO") then {_stem = _stem select [0, (count _stem) - 3];};
                            private _new = _stem + (["", "_LO"] select ((_h + FACE_PILOT) < FACE_SPLIT)) + _awS;
                            if (_new != _base) then {
                                _base = _new;
                                _args set [1, _base];
                                private _st = _medic getVariable ["ACME_bvmPose", []];
                                if (_st isNotEqualTo []) then {_st set [1, _base];};
                                private _log = _medic getVariable ["ACME_bvmPoseLog", []];
                                if (_log isNotEqualTo []) then {_log set [0, _base]; _log set [3, _h];};
                            };
                        };
                        ["ACME_poseMove", [_medic, _base + "_IN", MOVE_BLEND]] call CBA_fnc_globalEvent;
                        _args set [3, "in"];
                        _args set [4, _now + IN_TIME];
                    };
                };
                case "in": {
                    if (_now >= _until) then {
                        if (_now < _breath) then {(_base + "_HOLD") call _switch; _args set [3, "hold"];} else {
                            _base call _switch;
                            _args set [3, "loop"];
                            _args set [4, _breath + 6 * (1 + floor ((_now - _breath) / 6))];
                        };
                    };
                };
                case "hold": {
                    if (_now >= _breath) then {
                        _base call _switch;
                        _args set [3, "loop"];
                        _args set [4, _breath + 6];
                    };
                };
                case "loop": {
                    // Manual breaths (2026-11-27): the loop state starts with the squeeze and is played once for each
                    // breath ("breath" below); after it the hands rest on the bag until the next click.
                    if (_now >= _until) then {
                        ["ACME_poseMove", [_medic, _base + "_HOLD", 0.35]] call CBA_fnc_globalEvent;
                        _args set [3, "hold"];
                    };
                };
                default {};
            };
        }, 0, _args] call CBA_fnc_addPerFrameHandler;
        _medic setVariable ["ACME_bvmPose", [_patient, _base, _pfh, _args], false];
        true
    };

    case "pause": {
        private _vis = +(_patient getVariable ["ACME_bvmVis", []]);
        if (_vis isNotEqualTo []) then {_vis set [4, true]; _patient setVariable ["ACME_bvmVis", _vis, true];};
        if (_state isEqualTo []) exitWith {};
        private _args = _state select 3;
        if ((_args select 3) in ["loop", "hold", "in"]) then {
            _args set [3, "paused"];
            [_medic, (_state select 1) + "_HOLD"] call _move;
        };
    };

    case "resume": {
        private _vis = +(_patient getVariable ["ACME_bvmVis", []]);
        if (_vis isNotEqualTo []) then {_vis set [2, _a]; _vis set [4, false]; _patient setVariable ["ACME_bvmVis", _vis, true];};
        if (_state isEqualTo []) exitWith {};
        private _args = _state select 3;
        _args set [5, CBA_missionTime + (_a - serverTime)];
        if ((_args select 3) in ["paused", "loop"]) then {_args set [3, "hold"];};
    };

    // [medic, patient, "stance", "PRONE" | "KNEEL"] -> true when the change was begun.
    // Only from a settled pose (hands on the bag). The bag and mask stay on the face; the oxygen stays as it is;
    // the session goes on, and breaths are possible again once the hands are back ("ready").
    case "stance": {
        if (_state isEqualTo [] || {!_animated} || {!(_a isEqualType "")} || {!(_a in ["PRONE", "KNEEL"])}) exitWith {false};
        private _args = _state select 3;
        if !((_args select 3) in ["hold", "loop"]) exitWith {false};
        private _isProne = "PRONE" in (toUpper (_state select 1));
        if ((_a == "PRONE") isEqualTo _isProne) exitWith {false};
        // (no lying down at a raised litter: the face is out of reach from the ground)
        private _litter = _patient getVariable ["acme_sked_litter", objNull];
        if (_a == "PRONE" && {!isNull _litter} && {getNumber (configOf _litter >> "acmeLitterBedHeight") >= 0.1}) exitWith {false};
        private _oxygen = (_patient getVariable ["ACME_bvmVis", []]) param [3, false];
        [_state select 2] call CBA_fnc_removePerFrameHandler;
        _medic setVariable ["ACME_bvmPose", [], false];
        // hands off the bag into the plain kneel (or lying) he is in, blended; the start below then takes him down
        // or up with the game's own transition, slides him to the place and puts the hands back
        ["ACME_poseMove", [_medic, ["AmovPknlMstpSnonWnonDnon", "AmovPpneMstpSnonWnonDnon"] select _isProne]] call CBA_fnc_globalEvent;
        _medic setVariable ["ACME_bvmStanceWant", _a, false];
        [_medic, _patient, "start", serverTime + 1e6, _oxygen] call ACME_fnc_bvmPose;
        // no way to the other stance's place (something stands there): back into the one he had
        if ((_medic getVariable ["ACME_bvmPose", []]) isEqualTo []) then {
            _medic setVariable ["ACME_bvmStanceWant", ["KNEEL", "PRONE"] select _isProne, false];
            [_medic, _patient, "start", serverTime + 1e6, _oxygen] call ACME_fnc_bvmPose;
        };
        _medic setVariable ["ACME_bvmStanceWant", "", false];
        private _nowBase = toUpper ((_medic getVariable ["ACME_bvmPose", []]) param [1, ""]);
        _nowBase != "" && {("PRONE" in _nowBase) isEqualTo (_a == "PRONE")}
    };

    // [medic, patient, "breath", serverTime of the squeeze]: hands, bag and reservoir squeeze once
    case "breath": {
        private _vis = +(_patient getVariable ["ACME_bvmVis", []]);
        if (_vis isNotEqualTo []) then {
            private _last = _vis param [7, []];
            if ((_vis select 3) && {_last isEqualTo [] || {_a > (_last select 0)}}) then {
                _vis set [7, [_a, [_last, _a] call ACME_fnc_bvmReservoirDeficit]];
            };
            _vis set [2, _a];
            _vis set [4, false];
            _patient setVariable ["ACME_bvmVis", _vis, true];
        };
        if (_state isEqualTo []) exitWith {};
        private _args = _state select 3;
        // (B451: walking beside a moving litter his steps go on; who joined meanwhile is told which with each breath)
        if ((_args select 3) == "walk") exitWith {
            private _steps = (_medic getVariable ["ACME_bvmWalk", createHashMap]) getOrDefault ["state", ""];
            if (_steps != "") then {["ACME_poseMove", [_medic, _steps, 0.1, true]] call CBA_fnc_globalEvent;};
        };
        if ((_args select 3) in ["hold", "loop", "paused"]) then {
            // An i-gel or ET tube put in or taken out since the start: the mask is drawn or gone at once
            // (ACME_fnc_bvmVisualTick), and the hands take the matching grip from this breath on (the "_AW" sets).
            private _base = _state select 1;
            private _l = (_base select [(count _base) - 2]) == "_L";
            private _core = if (_l) then {_base select [0, (count _base) - 2]} else {_base};
            private _hasAw = (_core select [(count _core) - 3]) == "_AW";
            private _wantAw = ((_patient getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA") || {_patient getVariable ["ACME_ETT_Inserted", false]};
            if (_hasAw isNotEqualTo _wantAw) then {
                if (_hasAw) then {_core = _core select [0, (count _core) - 3];};
                _base = _core + (["", "_AW"] select _wantAw) + (["", "_L"] select _l);
                _state set [1, _base];
                _args set [1, _base];
                private _log = _medic getVariable ["ACME_bvmPoseLog", []];
                if (_log isNotEqualTo []) then {_log set [0, _base];};
            };
            ["ACME_poseMove", [_medic, _state select 1, 0.5]] call CBA_fnc_globalEvent;
            _args set [3, "loop"];
            _args set [4, CBA_missionTime + BREATH_TIME];
        };
    };

    case "oxygen": {
        private _vis = +(_patient getVariable ["ACME_bvmVis", []]);
        if (_vis isNotEqualTo []) then {
            if (!_a) then {_vis set [7, []];};
            _vis set [3, _a];
            _patient setVariable ["ACME_bvmVis", _vis, true];
        };
    };

    case "stop": {
        _medic setVariable ["ACME_bvmPoseBypass", objNull];
        private _swap = _a isEqualTo true;
        missionNamespace setVariable ["ACME_bvmSwapDelay", 0.1];
        if ((_patient getVariable ["ACME_bvmVis", []]) param [0, objNull] isEqualTo _medic) then {
            // One provider swapping to compressions lets go of the bag and leaves it where it is, on the face (or on
            // the airway); it is there again when he comes back for the next breaths. It is taken away when his
            // compressions end (ACME_fnc_bvmVisualTick). Before (B403) the mask and bag vanished out of his hands on
            // every swap and came back on the next ("the BVM still freaks out a little bit when swapping back and
            // forth between CPR and breaths", 2026-11-26). [.., paused, resting, kept without him until (server time)]
            if (_swap && {!(_patient getVariable ["ACME_nrb_on", false])} && {_state isNotEqualTo []} && {(_state select 3) select 7}) then {
                private _vis = +(_patient getVariable ["ACME_bvmVis", []]);
                _vis set [4, true];
                _vis set [5, true];
                _vis set [6, serverTime + 4];
                _patient setVariable ["ACME_bvmVis", _vis, true];
            } else {
                _patient setVariable ["ACME_bvmVis", nil, true];
            };
        };
        if (_state isEqualTo []) exitWith {};
        if (((_state select 3) select 3) == "walk") exitWith {
            // (he stands beside the litter already: compressions, on a parked carrier, may begin at once)
            missionNamespace setVariable ["ACME_bvmSwapDelay", 0.3];
            [_medic, _patient, "end"] call ACME_fnc_bvmWalk;
        };
        _medic setVariable ["ACME_bvmPose", [], false];
        _state params ["", "_base", "_pfh", "_args"];
        [_pfh] call CBA_fnc_removePerFrameHandler;
        private _anchor = _args select 2;
        private _side = _args select 7;
        // Dead, unconscious or in a vehicle (review 2026-11-27): he is let go and nothing is played on him; the way
        // out and the kneel went over ACE's unconscious pose, or onto a corpse. The same when what he was fixed to
        // is gone.
        if (!alive _medic || {!isNull objectParent _medic} || {!([_medic] call ace_common_fnc_isAwake)} || {isNull _anchor}) exitWith {
            if (!isNull _anchor && {(attachedTo _medic) isEqualTo _anchor}) then {detach _medic;};
            _medic setVariable ["ACME_poseFree", [], false];
            if (isNull _anchor && {alive _medic} && {isNull objectParent _medic} && {[_medic] call ace_common_fnc_isAwake}) then {
                [_medic, REST_OF(_base)] call _move;
            };
        };
        if ((_args select 3) == "slide") exitWith {
            if ((attachedTo _medic) isEqualTo _anchor) then {detach _medic;};
            // stopped while walking or crawling there: straight into the kneel (or still prone), since a walk loop
            // let go of would carry him off; otherwise the kneel is played as before
            private _moving = (((_args select 6) param [11, ""]) in ["walk", "turn"]);
            [_medic, REST_OF(_base), [1, 2] select _moving] call ace_common_fnc_doAnimation;
        };
        [_medic, _base + "_OUT"] call _move;
        // This pose plays its own way out (and, on a swap, hands him to the compressions where he is): the continuous
        // action's generic "kneel up" must not play over it. It did (B403): from the side it walked the move graph
        // OUT -> CPR loop -> CPR out -> kneel, so he let go, knelt up and went back in on every swap to CPR.
        _medic setVariable ["ACME_poseOwnsExitUntil", CBA_missionTime + 2, false];
        // back from the fit to the mask (above) to where CPR had him, so his hands come down on the sternum again
        private _back = _args param [10, []];
        if (_side && {_back isNotEqualTo []} && {(attachedTo _medic) isEqualTo _anchor}) then {
            private _from = _anchor worldToModel (ASLToAGL getPosASL _medic);
            private _t1 = CBA_missionTime;
            [{
                params ["_args", "_id"];
                _args params ["_medic", "_anchor", "_from", "_to", "_dir", "_t1"];
                if (isNull _medic || {!((attachedTo _medic) isEqualTo _anchor)}) exitWith {[_id] call CBA_fnc_removePerFrameHandler;};
                private _s = ((CBA_missionTime - _t1) / 0.6) min 1;
                _medic attachTo [_anchor, vectorLinearConversion [0, 1, _s * _s * (3 - 2 * _s), _from, _to, true]];
                _medic setDir _dir;
                if (_s >= 1) then {[_id] call CBA_fnc_removePerFrameHandler;};
            }, 0, [_medic, _anchor, _from, _back select 0, _back select 1, _t1]] call CBA_fnc_addPerFrameHandler;
        };
        if (_side && _swap) then {
            // back to compressions where he is: fnc_beginCPR takes over the attachment and skips its entry
            private _t = if ("_ST" in _base) then {"_S"} else {["", "_T"] select ("_T" in _base)};
            private _l = (["", "_L"] select ((_base select [(count _base) - 2]) == "_L"));
            private _handoff = [_patient, CBA_missionTime + 4,
                ["ACME_CPR" + _t + "_In" + _l, "ACME_CPR" + _t + _l, "ACME_CPR" + _t + "_Hold", "ACME_CPR" + _t + "_Out",
                    ["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select (_t == "_S")]];
            _medic setVariable ["ACME_cprFromBVM", _handoff, false];
            missionNamespace setVariable ["ACME_bvmSwapDelay", IN_TIME + 0.05];
            // If compressions never take him over (fnc_beginCPR reads and clears this hand-over when it starts), he
            // must not stay fixed to the casualty: let go and kneel up, as a stop without a swap does.
            [{
                params ["_medic", "_handoff", "_anchor", "_base"];
                if (isNull _medic || {!local _medic}) exitWith {};
                if !((_medic getVariable ["ACME_cprFromBVM", []]) isEqualTo _handoff) exitWith {};
                if ((_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []) exitWith {};
                _medic setVariable ["ACME_cprFromBVM", [], false];
                if ((attachedTo _medic) isEqualTo _anchor) then {detach _medic;};
                if (isNull objectParent _medic && {alive _medic} && {[_medic] call ace_common_fnc_isAwake}) then {
                    [_medic, "ACME_CPR" + (if ("_ST" in _base) then {"_S"} else {["", "_T"] select ("_T" in _base)}) + "_Out", 2] call ace_common_fnc_doAnimation;
                    [{
                        params ["_medic", "_rest"];
                        if (isNull _medic || {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []}) exitWith {};
                        [_medic, _rest, 0] call ace_common_fnc_doAnimation;
                    }, [_medic, REST_OF(_base)], 1.3] call CBA_fnc_waitAndExecute;
                };
            }, [_medic, _handoff, _anchor, _base], 4.3] call CBA_fnc_waitAndExecute;
        } else {
            if (_swap) then {missionNamespace setVariable ["ACME_bvmSwapDelay", IN_TIME + 0.05];};
            [{
                params ["_medic", "_anchor", "_side", "_base"];
                if (isNull _medic || {!local _medic} || {(_medic getVariable ["ACME_bvmPose", []]) isNotEqualTo []}) exitWith {};
                // (knocked out, killed or seated in the 1.35 s since the stop: let go, nothing played on him)
                if (alive _medic && {isNull objectParent _medic} && {[_medic] call ace_common_fnc_isAwake}) then {
                    if (_side) then {
                        [_medic, "ACME_CPR" + (if ("_ST" in _base) then {"_S"} else {["", "_T"] select ("_T" in _base)}) + "_Out", 2] call ace_common_fnc_doAnimation;
                    };
                    [_medic, REST_OF(_base), 0] call ace_common_fnc_doAnimation;
                };
                if ((attachedTo _medic) isEqualTo _anchor && {(_medic getVariable ["ACM_circulation_CPR_Anchor", objNull]) isNotEqualTo _anchor}) then {
                    detach _medic;
                };
            }, [_medic, _anchor, _side, _base], IN_TIME - 0.05] call CBA_fnc_waitAndExecute;
        };
    };
};
