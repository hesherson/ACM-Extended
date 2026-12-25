/*
 * On the rescuer's machine: drag a thing or a casualty. It trails behind the rescuer on a short strap, like a
 * sled: its near end is pulled toward the rescuer when the strap is taut, its far end follows, and it lies on
 * the ground under it. The rescuer walks as usual (with a reduced sprint for evacuation equipment), in any direction, and keeps the ACE menu.
 *
 * The target is attached to the rescuer, and this machine sets where it hangs on them (see the note at the
 * per-frame part below for how, and for what was measured). A unit is drawn anew every frame on every machine,
 * so what hangs on it moves smoothly for everybody; a helper object did not (measured on a dedicated server,
 * 2026-11-18: steps twice a second here, jumps of metres for others). A casualty strapped on a dragged litter
 * stays attached to the litter (fn_patientRoot.sqf). A dead body is dragged as ACE's clone of it, as ACE does.
 *
 * Arguments: 0: rescuer, 1: target.
 */
params ["_unit", "_target"];
if (!local _unit || {isNull _target}) exitWith {};
if ((_unit getVariable ["acme_drag_target", objNull]) isNotEqualTo _target || {!alive _unit}) exitWith {
    // (a frame later: fn_request.sqf sends nothing from inside a remote call)
    [{_this call acme_sked_fnc_request}, [_unit, "dragEnd"]] call CBA_fnc_execNextFrame;
};
if (isNil {_unit getVariable "acme_drag_state"}) then {[_unit] call acme_sked_fnc_handsTaken;} else {[_unit, false] call acme_sked_fnc_dragStop;};

_target setVariable ["acme_drag_liftLevel",nil];
_target setVariable ["acme_drag_soloBalanced",false];
_target setVariable ["acme_drag_lowerToRest",false];
private _body = _target;
// A casualty wrapped in the HPMK (or with its chest opened) gets no drag animation at all, from start to release:
// he stays in the one wrapped pose the shell is made for (ACME_Litter_Side, ACME_fnc_hpmkPose; "we must force the
// patient to be in the single wrapped animation", 2026-11-20). (A dead one is dragged as ACE's clone, which does
// not carry his variables: the target is asked too.)
private _wrapped = {(_this getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]};
if (_target isKindOf "CAManBase" && {!alive _target}) then {
    _body = [_unit, _target] call ace_dragging_fnc_createClone;
    // The clone is a living unit and would stand: it lies on its back, as the body it stands in for.
    if (!isNull _body) then {
        private _lying = ["AinjPpneMstpSnonWrflDnon", "ACM_LyingState"] select (isClass (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACM_LyingState"));
        if (_target call _wrapped && {isClass (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACME_Litter_Side")}) then {_lying = "ACME_Litter_Side";};
        ["ace_common_switchMove", [_body, _lying]] call CBA_fnc_globalEvent;
    };
};
if (isNull _body) exitWith {[{_this call acme_sked_fnc_request}, [_unit, "dragEnd"]] call CBA_fnc_execNextFrame;};

// The end that is pulled and the end that trails, in the target's own axes, on the ground.
private _tow = [0, 0, 0];
private _rear = [0, 0, 0];
private _rope = 0.8;
// How far a lifted end is raised (0: the thing is not lifted, it trails flat). See the Talon in Talon.hpp.
private _lift = 0;
// Its strap is taken up to the rescuer's hip (a SKED, fn_dragStrapAim.sqf)?
private _strapped = false;
// A bare casualty has a collar grip. Signed turns and tension select held poses for the loose limbs.
private _limp = _body isKindOf "CAManBase" && {missionNamespace getVariable ["acme_drag_limp", true]}
    && {isClass (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACME_Drag_Limp")}
    // (not one who is wrapped in an HPMK: he stays in the one pose the shell is made for, dragged too; any other
    // pulls the shell out of shape: ACME_fnc_hpmkPose)
    && {!(_body call _wrapped)} && {!(_target call _wrapped)};
if (_body isKindOf "CAManBase") then {
    if (_limp) then {
        ["acme_drag_bodyPose", [_body, _target, "ACME_Drag_Rest"]] call CBA_fnc_globalEvent;
        _unit setVariable ["acme_drag_bodyPose","ACME_Drag_Rest"];
        // the neck and the middle of the feet in that pose, as the game has them (measured in game; the axes of
        // the animation file are turned half round against the model's)
        _tow = [-0.07, 0.47, 0];
        _rear = [0.15, -0.99, 0];
    } else {
        _tow = _body selectionPosition ["neck", "Memory"];
        private _feet = ((_body selectionPosition ["leftfoot", "Memory"]) vectorAdd (_body selectionPosition ["rightfoot", "Memory"])) vectorMultiply 0.5;
        if (_tow isEqualTo [0, 0, 0] || {_tow distance2D _feet < 0.6}) then {
            _tow = [0, 0.55, 0];
            _feet = [0, -1.0, 0];
        };
        _rear = _feet;
    };
    _rope = 0.95; // Taut horizontal reach from the hand to the casualty's head end.
} else {
    private _cfg = configOf _body;
    private _named = getText (_cfg >> "acmeDragPoint");
    (0 boundingBoxReal _body) params ["_min", "_max"];
    private _mid = (_min vectorAdd _max) vectorMultiply 0.5;
    private _hasTow = getNumber (_cfg >> "acmeDragStrap") > 0;
    private _point = if (_hasTow) then {getArray (_cfg >> "acmeTowRest")} else {
        if (_named == "") then {[]} else {_body selectionPosition [_named,"Memory"]}
    };
    if (count _point == 3 && {_point isNotEqualTo [0,0,0]}) then {
        _tow = _point;
        private _far = getText (_cfg >> "acmeDragRear");
        _rear = if (_far != "") then {_body selectionPosition [_far, "Memory"]} else {(_mid vectorMultiply 2) vectorDiff _tow};
        // (the wheeled carrier: it trails on its axle, the middle of the two wheels' axis points)
        private _pair = (getArray (_cfg >> "acmeDragRearPair")) apply {_body selectionPosition [_x, "Memory"]};
        if (count _pair == 2 && {(_pair findIf {_x isEqualTo [0,0,0]}) < 0}) then {
            _rear = ((_pair select 0) vectorAdd (_pair select 1)) vectorMultiply 0.5;
        };
        // A SKED whose strap is taken up to the hip (fn_dragStrapAim.sqf) is pulled by its head end, and the
        // rescuer walks a strap's reach in front of that.
        if (_hasTow && {([] call acme_sked_fnc_dragStrapClass) != ""}) then {
            private _from = getArray (_cfg >> "acmeTowRoot");
            if (count _from == 3) then {
                _tow = _from;
                _rope = (getNumber (_cfg >> "acmeDragStrapReach")) max 0.5;
                _strapped = true;
            };
        };
    } else {
        // The end nearest to the rescuer; a long thing is always taken by an end, never by its side.
        private _half = (_max vectorDiff _min) vectorMultiply 0.5;
        private _to = (_body worldToModel (ASLToAGL getPosASL _unit)) vectorDiff _mid;
        _half params ["_hx", "_hy"];
        _to params ["_tx", "_ty"];
        private _alongX = if (_hx > _hy * 1.5) then {true} else {
            if (_hy > _hx * 1.5) then {false} else {(abs _tx) * _hy > (abs _ty) * _hx}
        };
        private _end = if (_alongX) then {[_hx * ([1, -1] select (_tx < 0)), 0, 0]} else {[0, _hy * ([1, -1] select (_ty < 0)), 0]};
        _tow = _mid vectorAdd _end;
        _rear = _mid vectorDiff _end;
    };
    // The first rescuer takes the nearer pair of handles. A second can lift the opposite end.
    _lift = getNumber (_cfg >> "acmeDragLift");
    if (_lift > 0) then {
        private _handles = (getArray (_cfg >> "acmeLitterHandles")) apply {_body selectionPosition [_x, "Memory"]};
        if (count _handles == 4 && {(_handles findIf {_x isEqualTo [0, 0, 0]}) < 0}) then {
            _tow = ((_handles select 0) vectorAdd (_handles select 1)) vectorMultiply 0.5;
            _rear = ((_handles select 2) vectorAdd (_handles select 3)) vectorMultiply 0.5;
            if (_body getVariable ["acme_carry_footFirst",false]) then {
                private _first = _rear; _rear = _tow; _tow = _first;
            };
        };
        _rope = (getNumber (_cfg >> "acmeDragReach")) max 0.2;
    };
};
_tow set [2, 0];
_rear set [2, 0];
private _length = (_tow distance2D _rear) max 0.3;
private _forward = vectorNormalized (_tow vectorDiff _rear);
private _modelAngle = (_forward select 0) atan2 (_forward select 1);

// (Model centres throughout: an object hangs by its centre, and its points are measured from it.)
private _startASL = getPosWorld _body;
private _ground = [_startASL select 0, _startASL select 1, (getPosASL _unit) select 2, _body, _unit, ((_unit distance2D _body) max 0.5) min 3] call acme_sked_fnc_dragGround;
// The lower edge of the lying head's hit box is 18.6 mm above the model origin.
if (_lift > 0) then {
    _ground = ([_startASL,_startASL select 2,_body,_unit] call acme_sked_fnc_dragSupport) select 0;
};
private _rise = if (_limp) then {-0.018} else {((_startASL select 2) - _ground) max 0 min 3};
// A thing dragged flat is never carried higher than its own shape stands over flat ground. (Measured 2026-12-09 in
// Mehland: a SKED set down against the steps of a barn lay tilted, its middle 19 cm up, and was then dragged 19 cm in
// the air all the way.) Not what is taken by its handles (the Talon II, the wheeled carrier): that stands on its support.
if (!_limp && {_lift <= 0} && {!(_body isKindOf "CAManBase")}) then {
    _rise = _rise min ((0.03 - (((0 boundingBoxReal _body) select 0) select 2)) max 0);
};
private _dir = vectorDir _body;
_dir set [2, 0];
_dir = vectorNormalized _dir;
private _angle = (_dir select 0) atan2 (_dir select 1);
private _world = {
    params ["_point", "_origin", "_angle"];
    [(_origin select 0) + (_point select 0) * cos _angle + (_point select 1) * sin _angle,
     (_origin select 1) - (_point select 0) * sin _angle + (_point select 1) * cos _angle]
};
private _towAt = [_tow, _startASL, _angle] call _world;
private _rearAt = [_rear, _startASL, _angle] call _world;
// It comes into line as a sled this long would, whatever its own length: a long litter that took its whole
// length to come round was still turning 14 s into a straight walk (measured on a server), and while it turns
// its place is sent every frame. _rearAt is the trailing end of that short sled, not of the target.
private _axle = _length min 1.0;
// (a wheeled carrier trails on its real axle: it pivots on its wheels, fn_carrierCommand.sqf; B426: a litter held at
// its handles pivots on its far end, the pivot hold below)
private _pivots = _lift > 0 && {!_strapped} && {getNumber (configOf _body >> "acmeHoldStandOff") > 0};
if (_body isKindOf "ACME_WheeledLitterCarrier" || {_pivots}) then {_axle = _length;};
_rearAt = [(_towAt select 0) + ((_rearAt select 0) - (_towAt select 0)) * _axle / _length,
    (_towAt select 1) + ((_rearAt select 1) - (_towAt select 1)) * _axle / _length];
if (_body isNotEqualTo _target) then {_target setVariable ["acme_drag_clone", _body, true];};
// how far apart two rescuers who carry it belong: its length and a reach at either end
if (_lift > 0) then {_body setVariable ["acme_carry_span", _length + 2 * _rope, true];};

[_unit, "forceWalk", "acme_drag", true] call ace_common_fnc_statusEffect_set;
[_unit, "blockSprint", "acme_drag", true] call ace_common_fnc_statusEffect_set;
if (_unit isEqualTo (call ace_common_fnc_player)) then {["", "Let go"] call ace_interaction_fnc_showMouseHint;};
// The gameplay display owns the entire cancel click, including release.

// How the target hangs on the rescuer, and why there are two ways (measured in game and on a dedicated server,
// 2026-11-18).
//   following: its place on him is set every frame, worked out against where he is DRAWN. A player's own unit
//       is drawn exactly where it is simulated (0.0 mm apart at any pace), so on the rescuer's machine the target
//       is exactly where the strap puts it; and the places sent to the other machines change evenly, so there
//       it moves evenly on him as they draw him (a thing set this way: 4 mm of jitter for another player).
//       (Worked out against where he is SIMULATED it was exact for the owner of an AI rescuer too, whose drawn
//       and simulated places are centimetres apart, but then that difference went out with every place sent,
//       and other players saw the target jitter by 2 to 5 cm. Players matter more than the owner of an AI.)
//   riding: its place on him is kept, as a thing fixed behind him would ride.
// What is set is not the target itself but a carrier (ACME_DragCarrier: an invisible logic unit) on which the
// target is fixed once. Since 2026-12-11 the carrier no longer hangs on him: it is set in the world every frame,
// in both ways, where he would have carried it. (Measured on a dedicated server: its place on him, sent anew
// every frame, reached the other players late and in bursts. Between bursts what hung on it swung round with him
// as they drew him turning, then snapped back, 14 to 19 cm a frame: the litter swung the wrong way on every turn
// and jumped as he walked. A logic unit set in the world is drawn smooth there, 0.05 s late.)
// The measurements that made it a carrier (when it still hung on him), on a dedicated server: a thing with physics (a box, a litter) whose own place on a
// walking unit is set anew every frame stands still on 42 to 45 % of another player's frames and jitters by 21
// to 23 mm; a static thing set the same way, 0 % and 1 mm; a box fixed on a static carrier that is set, 3 to
// 8 % and 7 to 9 mm.
// It follows while it has to turn or catch up, and rides once it trails straight behind a steady walk, or lies
// still. The state: [riding, steady since, rescuer's direction when it began to ride, attached yet,
// his direction a frame ago, since when he walks across the target, how fast he turns (smoothed, degrees a second)].
// The last two: the angle between the target and the way he goes a frame ago, and how fast that angle changes
// (smoothed, degrees a second).
// The last two after those: how high its middle rode over the ground under its pulled end and under its trailing
// end when it began to ride (1e9: not measured yet), each as fn_dragLie.sqf would lay it.
// And last: when the casualty's animation is looked at next; how far its head end and its foot end are lifted (0 to 1).
// And: the place it was last set at on him, how often that is still to be set again, and when next.
private _state = [false, -1, 0, false, getDir _unit, -1, 0, 0, 999, 1e9, 1e9, 0, 0, 0, 0, 0, [[0, 0, 0], [0, 1, 0], [0, 0, 1]], 0, 0, 0, 0, 0];
// B434: and after those [support probe, when next, where its ends were drawn last (22-24), resting (25), the turn
// last sent to the other machines (26), where it lay the last second (27: [when, his feet's height, its place, direction,
// up, pulled end, trailing end], ten times a second), when that is looked at next (28), where it was put in the last
// frame (29), since when it has lain still (30)].
_state append [[], 0, [], false, [], [], 0, [], -1];
private _carrierGroup = createGroup [sideLogic, true];
private _carrier = _carrierGroup createUnit ["ACME_DragCarrier", ASLToAGL getPosASL _body, [], 0, "CAN_COLLIDE"];
_carrier setPosWorld getPosWorld _body;
// (turned from its first moment: made without a turn, the server took it as turned to nothing ("Setting invalid
// pitch" in its log, 2026-12-11), and a wheeled carrier fixed on it then was drawn on this machine kilometres off)
// B443c: it is born where the thing it will carry lies, and turned as that is. Born at his feet, it was drawn on the
// other machines sliding from him to the wheeled carrier for a moment after the carrier was fixed on it (that reaches them
// two network hops later), and the carrier with it ("still a little desync when dragging the NAR litter carrier",
// 2026-12-13). Everything that is dragged since 2026-12-24: a SKED taken by its tow handle jumped 2 m to his feet and
// back on the other players' screens, for a tenth of a second.
private _born = vectorDir _body;
if (vectorMagnitude _born < 0.5 || {abs (_born select 2) > 0.99}) then {_born = [sin getDir _unit, cos getDir _unit, 0]};
_carrier setVectorDirAndUp [_born, vectorUp _body];
_carrier setVariable ["acme_drag_made", diag_tickTime];
_carrier setVariable ["acme_drag_carrier", true, true];
// (whose it is: a carrier that rests on the ground, B434, belongs to a drag still going on, XEH_postInit.sqf)
_carrier setVariable ["acme_drag_unit", _unit, true];
["acme_drag_carrierMade", [_carrier]] call CBA_fnc_serverEvent;
private _pickup = [];
if (_strapped) then {_pickup = [0,time,stance _unit,0,false,time];};
if (_body isKindOf "CAManBase") then {
    private _grip = ["acme_drag_grip", [_unit,true,_carrier,_body,_target], "acme_drag_grip_" + netId _carrier] call CBA_fnc_globalEventJIP;
    [_grip,_carrier] call CBA_fnc_removeGlobalEventJIP;
};
// B426, the pivot hold: a wheeled carrier (fn_carrierCommand.sqf, cartPull; empty, the carrier's grips; docked, the
// Talon's head handles) and a litter taken at its handles (the Talon II) move one way ("i want it to be like it was
// before where i could spin 360 but depending on the direction i am looking, it will still always pivot off the wheels
// and not physically turn the litter just because i spun around ... you decided to add 2 options to move the litter
// instead of just integrating it into the litter movement", 2026-12-09). [steering point behind his feet, its lean
// toward the pivot, how much nearer the pivot than the pinned point the held point rides, how far from his feet along
// it the held point is kept, how quickly it rolls back to that]. (B425's fold guard and the Talon's "ahead" mode are
// gone; B422-B424 pushed the carrier as a second mode, gone since B425.)
_unit setVariable ["acme_pivotHold", nil];
_unit setVariable ["acme_litterAhead", nil];
if (_body isKindOf "ACME_WheeledLitterCarrier") then {
    ([_body] call acme_sked_fnc_carrierHold) params ["_steer", "_steerLean", "_holdLean", "_standOff", "_cartLift"];
    _lift = _cartLift;
    _unit setVariable ["acme_pivotHold", [_steer, _steerLean, _holdLean, _standOff, (getNumber (configOf _body >> "acmeHoldEase")) max 0.01]];
} else {
    if (_pivots) then {
        private _cfg = configOf _body;
        _unit setVariable ["acme_pivotHold", [(getNumber (_cfg >> "acmeSteerReach")) max 0.05, 0, 0,
            (getNumber (_cfg >> "acmeHoldStandOff")) max 0.2, (getNumber (_cfg >> "acmeHoldEase")) max 0.01,
            getNumber (_cfg >> "acmeHoldPushAlign")]];
    };
};
if (_lift > 0) then {[_unit, true] call acme_sked_fnc_onFeet;};
// A SKED dragged on its strap rolls over an edge it is pulled over, and may lie into the edge by what it can bend:
// a quarter of its height, at most 8 cm (fn_dragLie.sqf). Everything else lies stiff, as before (-1): what is taken
// by its handles (the Talon II), the wheeled carrier, a casualty, a chest or a crate.
private _bend = -1;
if (_lift <= 0 && {getNumber (configOf _body >> "acmeDragStrap") > 0}) then {
    (0 boundingBoxReal _body) params ["_low", "_high"];
    _bend = ((((_high select 2) - (_low select 2)) * 0.25) max 0) min 0.08;
};
private _pfh = [{
    params ["_args", "_handle"];
    _args params ["_unit", "_target", "_body", "_tow", "_rear", "_length", "_modelAngle", "_rope", "_rise", "_towAt", "_rearAt", "_state", "_axle", "_carrier", "_limp", "_lift", "_strapped", "_pickup", ["_bend", -1]];
    if (isNull _unit || {!alive _unit} || {!local _unit} || {_unit getVariable ["ACE_isUnconscious", false]}
        || {!isNull objectParent _unit} || {isNull _body} || {!isNull objectParent _body}
        // he began to drag or carry something with ACE: one thing at a time
        || {_unit getVariable ["ace_dragging_isDragging", false]} || {_unit getVariable ["ace_dragging_isCarrying", false]}
        || {(_unit getVariable ["acme_drag_target", objNull]) isNotEqualTo _target}
        || {isNull _carrier} || {!(_target isKindOf "CAManBase") && {!simulationEnabled _target}}
        || {(_state select 3) && {(attachedTo _body) isNotEqualTo _carrier || {!isNull attachedTo _carrier}}}
        // a casualty who has come round walks by himself; one who has died is let go (and can be dragged again)
        || {_body isEqualTo _target && {_body isKindOf "CAManBase"} && {!alive _body || {!([_body] call acme_sked_fnc_dragCasualtyDown)}}}
        || {_strapped && {!(_state select 3)} && {_unit distance (_body modelToWorld ([_body] call acme_sked_fnc_towRest)) > 1.50}}
        || {(getPosASL _unit) distance2D _towAt > 6}
        // (its end hangs at his hand: not while he lies prone)
        || {_lift > 0 && {!([_unit] call acme_sked_fnc_onFeet)}}) exitWith {
        [_unit, true] call acme_sked_fnc_dragStop;
    };
    // B434: he climbs (Enhanced Movement, the game's step over, a ladder: fn_dragClimbing.sqf) or went up faster than
    // stairs take anybody (0.9 m in half a second): he lets go, and it is put back where it lay before he went up
    // (fn_dragStop.sqf), not taken over the wall with him. (Until B433 it went up with him, the ground under it being
    // taken from where his feet were.)
    private _feetZ = (getPosASL _unit) select 2;
    private _history = _state select 27;
    private _rose = (_history findIf {diag_tickTime - (_x select 0) <= 0.5 && {_feetZ - (_x select 1) > 0.9}}) >= 0;
    if (_rose || {[_unit] call acme_sked_fnc_dragClimbing}) exitWith {
        [_unit, true, _state select 3] call acme_sked_fnc_dragStop;
    };
    // B451: into water too deep to wade he lets go at the edge (fn_tooDeep.sqf)
    if ([_unit] call acme_sked_fnc_tooDeep) exitWith {
        [_unit, true] call acme_sked_fnc_dragStop;
    };
    if ((_state select 3) && {diag_tickTime >= (_state select 28)}) then {
        _state set [28, diag_tickTime + 0.1];
        // (ACE's clone of a dead body can drown on the way: its oxygen is refilled, as in ACE's own drag)
        if (_body isNotEqualTo _target && {getOxygenRemaining _body < 0.8}) then {_body setOxygenRemaining 1;};
        _history pushBack [diag_tickTime, _feetZ, getPosWorldVisual _body, vectorDirVisual _body, vectorUpVisual _body,
            _body modelToWorldVisualWorld _tow, _body modelToWorldVisualWorld _rear];
        if (count _history > 10) then {_history deleteAt 0;};
    };
    // (measured 2026-12-11 on a dedicated server: the first pull of a wheeled carrier sometimes left it drawn on this
    // machine as far from its carrier as the carrier is from the map's corner, swinging round with him, for up to
    // five seconds; let go then, it was set down there for everybody. Fixed on its carrier again, it is back.)
    if ((_state select 3) && {(getPosWorldVisual _body) distance (getPosWorldVisual _carrier) > 1}
        && {diag_tickTime > (_carrier getVariable ["acme_drag_refix", 0])}) then {
        _carrier setVariable ["acme_drag_refix", diag_tickTime + 0.5];
        diag_log text format ["[ACME] drag: %1 drawn %2 m off its carrier, fixed on it again", typeOf _body, round ((getPosWorldVisual _body) distance (getPosWorldVisual _carrier))];
        _body attachTo [_carrier, [0, 0, 0]];
        _body setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
    };
    // Leave the tube on its support while the hand descends. Normal cancellation
    // above remains live even before the sled attaches to the drag carrier.
    private _pickupTime = if (_strapped) then {[_unit,_body,_carrier,_pickup] call acme_sked_fnc_towPickup} else {2};
    // The reach bottoms out around .45 s. Take an early contact when
    // possible, then let the flexible web blend into a slightly missed
    // grip. The live sleeve range above still cancels walking away.
    if (_pickupTime < .37) exitWith {};
    if (_strapped && {!(_state select 3)} && {_pickupTime < .47} && {
        private _hand = ([_unit] call acme_sked_fnc_dragHand) select 0;
        private _sleeve = _body modelToWorldVisualWorld ([_body] call acme_sked_fnc_towRest);
        private _tube = _body getVariable ["acme_sked_towHandle",objNull];
        private _axis = if (isNull _tube) then {[0,0,0]} else {vectorDirVisual _tube};
        private _along = (((_hand vectorDiff _sleeve) vectorDotProduct _axis) max -.055) min .055;
        private _gap = _hand distance (_sleeve vectorAdd (_axis vectorMultiply _along));
        _gap > .07
    }) exitWith {};
    // A second rescuer at the foot end? Then it is carried: it lies between the two, and each is held to the
    // other's pace (fn_carryBand.sqf). It never rides then: where it lies depends on both of them.
    private _mate = if (_lift > 0) then {_body getVariable ["acme_carry_rear", objNull]} else {objNull};
    if (!isNull _mate && {!alive _mate || {!isNull objectParent _mate}}) then {_mate = objNull;};
    if (isNull _mate) then {
        [_unit] call acme_sked_fnc_carryBandEnd;
    } else {
        // (B443c: a foot end locked to him walks in his steps, fn_carryRearLocal.sqf: no band between them)
        if (!isNull _carrier && {(attachedTo _mate) isEqualTo _carrier}) then {[_unit] call acme_sked_fnc_carryBandEnd;} else {[_unit, _mate, _body, true] call acme_sked_fnc_carryBand;};
        _state set [0, false];
        _state set [1, -1];
    };
    // he may jog with it while he holds the sprint key (fn_dragPace.sqf)
    if (_pickupTime >= 1) then {[_unit, "acme_drag"] call acme_sked_fnc_dragPace;};
    // a casualty who is dragged onto a laid out litter is put into it (fn_dragOnto.sqf), looked at four times a second
    private _loaded = false;
    if (_target isKindOf "CAManBase" && {diag_tickTime >= (_unit getVariable ["acme_drag_ontoAt", 0])}) then {
        _unit setVariable ["acme_drag_ontoAt", diag_tickTime + 0.25];
        _loaded = [_unit, _target] call acme_sked_fnc_dragOnto;
    };
    // (the drag has ended in there: nothing more to do in this frame)
    if (_loaded) exitWith {};
    // a wheeled carrier's wheels turn with the way it rolls (fn_carrierRoll.sqf)
    if (typeOf _body == "ACME_WheeledLitterCarrier") then {[_body] call acme_sked_fnc_carrierRoll;};
    private _facing = getDir _unit;
    // how fast he turns, smoothed over about a fifth of a second
    private _rate = (abs ((((_facing - (_state select 4)) mod 360) + 540) mod 360 - 180)) / (diag_deltaTime max 0.001);
    _state set [4, _facing];
    private _turning = (_state select 6) + ((_rate min 720) - (_state select 6)) * ((diag_deltaTime * 5) min 1);
    _state set [6, _turning];
    private _velocity = velocity _unit;
    private _speed = sqrt ((_velocity select 0) ^ 2 + (_velocity select 1) ^ 2);
    // (not while he faces what he holds (the pivot hold, below): the one-handed hold reaches back, and it is in front of him)
    if (_pickupTime >= 1 && {_body isKindOf "CAManBase" || {_strapped} || {_lift > 0}}
        && {!((_unit getVariable ["acme_litterAhead", [false]]) select 0)}) then {[_unit] call acme_sked_fnc_updateDragGrip;};
    // The resting strap is replaced by the webbing running to the drawn fist during this drag.

    private _collar = _limp && {!((_body getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"])}
        && {!((_target getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"])};
    if (!_collar && {_limp}) then {
        if (_unit getVariable ["acme_drag_bodyPose", ""] != "") then {
            _unit setVariable ["acme_drag_bodyPose",""];
            _state set [0,false];
            _state set [13,0];
        };
    };
    if (_collar && {diag_tickTime >= (_state select 12)}) then {
        // A steady pull holds a pose. A turn lets the feet trail behind the shoulders.
        private _previous = _unit getVariable ["acme_drag_bodyPose","ACME_Drag_Rest"];
        private _want = "ACME_Drag_Rest";
        if (_speed > ([0.18,0.36] select (_previous == _want))) then {
            private _towYaw = (_velocity select 0) atan2 (_velocity select 1);
            private _lag = ((_towYaw - (getDirVisual _body + _modelAngle) + 540) mod 360) - 180;
            _want = "ACME_Drag_Limp";
            if (abs _lag > ([17,10] select (_previous in ["ACME_Drag_Trail_Left","ACME_Drag_Trail_Right"]))) then {
                _want = ["ACME_Drag_Trail_Right","ACME_Drag_Trail_Left"] select (_lag > 0);
            };
        };
        if (_want != _previous || {toLowerANSI animationState _body != toLowerANSI _want}) then {
            ["acme_drag_bodyPose", [_body, _target, _want]] call CBA_fnc_globalEvent;
            _unit setVariable ["acme_drag_bodyPose",_want];
            _state set [12, diag_tickTime + 0.48];
        } else {_state set [12, diag_tickTime + 0.12];};
    };

    private _leadLevel = _target getVariable ["acme_drag_liftLevel",[0,-1] select (_lift > 0)];
    if (!isNull _mate && {_target getVariable ["acme_drag_soloBalanced",false]}) then {_target setVariable ["acme_drag_soloBalanced",false];};
    if (_lift > 0 && {_leadLevel > 0} && {_target getVariable ["acme_drag_soloBalanced",false]}) then {
        _leadLevel = (_leadLevel - 0.04 * (diag_deltaTime min 0.1)) max 0;
        if (_leadLevel == 0) then {
            _leadLevel = -1;
            _target setVariable ["acme_drag_soloBalanced",false];
        };
        _target setVariable ["acme_drag_liftLevel",_leadLevel];
    };
    private _adjusting = _lift > 0 || {_leadLevel > 0} || {((_state select 20) max (_state select 21)) > 0};
    if (_adjusting) then {_state set [0,false]; _state set [1,-1];};
    if (_state select 0 && {_rate > 300}) then {
        // He turned sharply in this very frame (a flick of the mouse: measured, a quarter turn in one frame threw
        // a riding SKED 3.9 m sideways). Riding, it has swung round with him; it follows again at once, from
        // where it was a frame ago (the strap's ends still hold that place), so it is seen not to have swung.
        _state set [0, false];
        _state set [1, -1];
        _state set [5, -1];
    };
    if (_state select 0) then {
        // riding: is there a reason to follow again? The rescuer turned, or he no longer walks along the target.
        private _towNow = _body modelToWorldVisualWorld _tow;
        private _rearNow = _body modelToWorldVisualWorld _rear;
        private _ridesAt = getPosWorldVisual _body;
        // What is dragged flat: where it will be drawn in this frame, from where he is now and its place on him.
        // (Where it is seen now is where it was drawn in the last frame. Measured 2026-12-10: when he stepped up
        // onto a stair or a floor's edge, 0.2 to 0.47 m in one frame, it was drawn that far over the ground in that
        // frame, and followed again only in the next.)
        if (_bend >= 0) then {
            (_state select 16) params ["_place", "_placeDir", "_placeUp"];
            private _ahead = _unit vectorModelToWorldVisual _placeDir;
            private _upward = _unit vectorModelToWorldVisual _placeUp;
            private _right = _ahead vectorCrossProduct _upward;
            _ridesAt = _unit modelToWorldVisualWorld _place;
            _towNow = ((_ridesAt vectorAdd (_right vectorMultiply (_tow select 0))) vectorAdd (_ahead vectorMultiply (_tow select 1))) vectorAdd (_upward vectorMultiply (_tow select 2));
            _rearNow = ((_ridesAt vectorAdd (_right vectorMultiply (_rear select 0))) vectorAdd (_ahead vectorMultiply (_rear select 1))) vectorAdd (_upward vectorMultiply (_rear select 2));
        };
        private _ax = (_towNow select 0) - (_rearNow select 0);
        private _ay = (_towNow select 1) - (_rearNow select 1);
        private _al = sqrt (_ax * _ax + _ay * _ay) max 0.001;
        private _across = if (_speed > 0.4) then {acos ((((_ax * (_velocity select 0)) + (_ay * (_velocity select 1))) / (_al * _speed)) max -1 min 1)} else {0};
        // He may turn while it rides: a thing fixed behind a walking man swings round with him in a curve, and
        // that is smooth on every machine. It follows again only when he turns sharply or walks across it.
        // (Measured on a server: a walking unit's direction wanders all the time and it walks in arcs; with
        // narrow limits the target was following, and jittering for others, for most of a walk.)
        // Where a trailing thing lies in a steady curve: behind the way he goes by about his rate of turn times
        // the time he takes to walk the strap and the short sled (measured on a server: 30 to 40 degrees at 20
        // to 27 degrees a second). Standing, it must not be swept round him.
        private _wrong = if (_speed > 0.4) then {
            abs (_across - (((_turning * (_rope + _axle)) / _speed) min 60)) > 15
        } else {
            _turning > 20
        };
        if (_wrong) then {
            if ((_state select 5) < 0) then {_state set [5, diag_tickTime];};
        } else {
            _state set [5, -1];
        };
        // Riding keeps its place on him, and that is right only while the ground is even: on a change of slope,
        // a step or a kerb it would float or sink. So how it would lie now is worked out every frame, and it
        // follows again as soon as either end would lie 4 cm from where it rides.
        private _middle = _ridesAt select 2;
        ([_towNow, _rearNow, getPosASL _unit, _body, _unit, [0, 0.3] select (_body isKindOf "CAManBase"), [],
            [(_towNow select 2) - _rise - (_state select 20), (_rearNow select 2) - _rise - (_state select 21)], _bend] call acme_sked_fnc_dragLie) params ["_lieFront", "_lieRear", "_lieSide"];
        private _overFront = _middle - _lieFront;
        private _overRear = _middle - _lieRear;
        if ((_state select 9) > 1e8) then {
            _state set [9, _overFront];
            _state set [10, _overRear];
            _state set [11, _lieSide];
        };
        private _uneven = abs (_overFront - (_state select 9)) > 0.04 || {abs (_overRear - (_state select 10)) > 0.04} || {abs (_lieSide - (_state select 11)) > 0.07};
        _unit setVariable ["acme_drag_dbg", ["riding", _turning, _across, _speed, _uneven]];
        // The strap's ends are kept where the target is, so following goes on from there, and so the check
        // that the rescuer has not been taken away from his target holds while he walks.
        _towAt set [0, _towNow select 0];
        _towAt set [1, _towNow select 1];
        _rearAt set [0, (_towNow select 0) - _ax / _al * _axle];
        _rearAt set [1, (_towNow select 1) - _ay / _al * _axle];
        if (_uneven || {_turning > 70} || {(_state select 5) >= 0 && {diag_tickTime - (_state select 5) > 0.3}}) then {
            _state set [5, -1];
            _state set [0, false];
            _state set [1, -1];
        };
        // (where its ends are drawn in this frame, while it rides: its fall in the next one is counted from here)
        if (_state select 0) then {
            _state set [24, [(_towNow select 2) - _rise - (_state select 20), (_rearNow select 2) - _rise - (_state select 21), diag_frameNo]];
        };
    };
    if (_state select 0) exitWith {
        // It keeps its place on him: set in the world where that place is in this frame.
        (_state select 16) params ["_place", "_placeDir", "_placeUp"];
        _carrier setPosWorld (_unit modelToWorldVisualWorld _place);
        _carrier setVectorDirAndUp [_unit vectorModelToWorldVisual _placeDir, _unit vectorModelToWorldVisual _placeUp];
    };

    private _hand = if (_collar || {_strapped}) then {_unit modelToWorldVisualWorld (_unit selectionPosition "lefthand")} else {getPosASLVisual _unit};
    private _gap = _hand distance2D _towAt;
    private _hx = (_towAt select 0) - (_rearAt select 0);
    private _hy = (_towAt select 1) - (_rearAt select 1);
    private _h = sqrt (_hx * _hx + _hy * _hy);
    if (_h < 0.001) exitWith {};
    _hx = _hx / _h;
    _hy = _hy / _h;
    private _taut = false;
    // Take up the slack as the hand rises, so the sled does not jump at contact.
    private _reach = if (_strapped && {_pickupTime < 1}) then {
        private _groundReach = (getArray (configOf _body >> "acmeTowRest")) distance2D _tow;
        private _takeUp = linearConversion [.52,1,_pickupTime,0,1,true];
        (_groundReach max _rope) + (_rope - (_groundReach max _rope))*_takeUp^2*(3-2*_takeUp)
    } else {_rope};
    // B426, the pivot hold (a wheeled carrier, empty or with a Talon docked; a litter held at its handles). One
    // movement, no modes and no limits. It is steered as B424 pulled the carrier: the line from its pivot (the wheel
    // axle; a litter's far end) to a point acmeSteerReach behind his feet, so it swings about its pivot only when that
    // point moves to the side of it. Spun round on the spot, the point only circles his feet: it turns a few degrees
    // and is never swept round with him. Then it is rolled along that line, and only along it (its wheels never slip
    // sideways), so the point he holds stays acmeHoldStandOff from his feet along it: behind him as he walks away
    // (the pull), ahead of him as he faces it and walks (it goes where he looks), and never inside him. The roll keeps
    // pace with his walk and eases out the rest over about three of acmeHoldEase seconds; the steering is never eased.
    private _pivotHold = _unit getVariable ["acme_pivotHold", []];
    if (_pivotHold isNotEqualTo [] && {isNull _mate}) then {
        _pivotHold params ["_steer", "_steerLean", "_holdLean", "_standOff", "_ease", ["_align", 0]];
        private _face = getDirVisual _unit;
        private _feet = getPosASLVisual _unit;
        private _dt = (diag_deltaTime min 0.1) max 0.001;
        // the steering point (B424: G = his feet - facing * reach, then _steerLean along the carrier toward him)
        private _vx = (_feet select 0) - (sin _face) * _steer + _hx * _steerLean;
        private _vy = (_feet select 1) - (cos _face) * _steer + _hy * _steerLean;
        private _ux = _vx - (_rearAt select 0);
        private _uy = _vy - (_rearAt select 1);
        private _ul = sqrt (_ux * _ux + _uy * _uy);
        if (_ul > 0.05) then {_ux = _ux / _ul; _uy = _uy / _ul;} else {_ux = _hx; _uy = _hy;};
        // how far to roll it along that line: his feet to be _standOff past the held point
        private _fu = ((_feet select 0) - (_rearAt select 0)) * _ux + ((_feet select 1) - (_rearAt select 1)) * _uy;
        private _want = _fu - (_axle - _holdLean + _standOff);
        private _ff = ((_velocity select 0) * _ux + (_velocity select 1) * _uy) * _dt;
        _ff = (_ff max (_want min 0)) min (_want max 0);
        private _roll = _ff + (_want - _ff) * (1 - exp (-_dt / _ease));
        private _px = (_rearAt select 0) + _ux * _roll;
        private _py = (_rearAt select 1) + _uy * _roll;
        _towAt set [0, _px + _ux * _axle];
        _towAt set [1, _py + _uy * _axle];
        // A litter (no wheels: its far end lies on the ground) pushed ahead of him, facing it, is also turned toward
        // the way he faces about the end he holds, as far as he walks it (1/_align radians a metre across): it goes
        // where he looks, its far end pushed round over the ground. Standing still nothing turns it; walking away from
        // it, it only trails. (A wheeled carrier: _align 0, its wheels never slip: pushed, it goes where its wheels
        // point, as B424's pull walked into it.)
        if (_align > 0) then {
            private _push = -((_velocity select 0) * _ux + (_velocity select 1) * _uy);
            private _gate = ((-_ux) * (sin _face) + (-_uy) * (cos _face)) max 0;
            if (_push > 0 && {_gate > 0}) then {
                private _turn = deg ((_push * _dt / _align) * ((-_ux) * (cos _face) - (-_uy) * (sin _face)) * _gate);
                private _nx = _ux * cos _turn - _uy * sin _turn;
                private _ny = _ux * sin _turn + _uy * cos _turn;
                _ux = _nx;
                _uy = _ny;
                _px = (_towAt select 0) - _ux * _axle;
                _py = (_towAt select 1) - _uy * _axle;
            };
        };
        _hx = _ux;
        _hy = _uy;
        _taut = true;
        // He faces it (the held point in front of him): both hands are on it there, not the one-handed hold that
        // reaches back (fn_updateDragGrip.sqf, above)
        private _front = ((_towAt select 0) - _ux * _holdLean - (_feet select 0)) * (sin _face) + ((_towAt select 1) - _uy * _holdLean - (_feet select 1)) * (cos _face);
        private _on = (_unit getVariable ["acme_litterAhead", [false]]) select 0;
        if (_on) then {
            if (_front < -0.1) then {_on = false;};
        } else {
            if (_front > 0.1) then {
                _on = true;
                ["acme_drag_grip", [_unit, false]] call CBA_fnc_globalEvent;
            };
        };
        _unit setVariable ["acme_litterAhead", [_on]];
        // (for the scripted tests)
        if (missionNamespace getVariable ["acme_cart_debug", false]) then {
            _unit setVariable ["acme_cart_dbg", [diag_frameNo, _face, _ux atan2 _uy, _roll, _want, +_feet, +_towAt, [_px, _py], _front, _on]];
        };
    } else {
    if (_gap > _reach) then {
        private _dx = ((_hand select 0) - (_towAt select 0)) / _gap;
        private _dy = ((_hand select 1) - (_towAt select 1)) / _gap;
        // Pulled straight back along itself (the rescuer walked past it, end over end): a strap cannot push, and
        // on that exact line it would never turn by itself. It is eased off the line, at 110 degrees a second;
        // from there the pull turns it the rest of the way as it would a sled.
        if (_hx * _dx + _hy * _dy < -0.8) then {
            private _cross = _hx * _dy - _hy * _dx;
            private _turn = (110 * diag_deltaTime) * ([1, -1] select (_cross < 0));
            private _nx = _hx * cos _turn - _hy * sin _turn;
            private _ny = _hx * sin _turn + _hy * cos _turn;
            _hx = _nx;
            _hy = _ny;
        } else {
            // (caught up at no more than 6 m/s, so nothing jumps after a swing)
            private _pull = _gap - _reach;
            // taut: it is being pulled and keeps up (one frame of walking is up to 5 cm at 30 frames a second)
            _taut = _pull < 0.12;
            _pull = _pull min (6 * diag_deltaTime);
            _towAt set [0, (_towAt select 0) + _dx * _pull];
            _towAt set [1, (_towAt select 1) + _dy * _pull];
            _hx = (_towAt select 0) - (_rearAt select 0);
            _hy = (_towAt select 1) - (_rearAt select 1);
            _h = sqrt (_hx * _hx + _hy * _hy);
            if (_h > 0.001) then {
                _hx = _hx / _h;
                _hy = _hy / _h;
            };
        };
    };
    };
    if (!isNull _mate) then {
        // carried by two: it points from the second rescuer to its head end
        private _m = getPosASLVisual _mate;
        private _mx = (_towAt select 0) - (_m select 0);
        private _my = (_towAt select 1) - (_m select 1);
        private _ml = sqrt (_mx * _mx + _my * _my);
        if (_ml > 0.5) then {
            _hx = _mx / _ml;
            _hy = _my / _ml;
        };
    };
    _rearAt set [0, (_towAt select 0) - _hx * _axle];
    _rearAt set [1, (_towAt select 1) - _hy * _axle];
    // where the target's own trailing end is
    private _endAt = [(_towAt select 0) - _hx * _length, (_towAt select 1) - _hy * _length];
    // The target's own axes turned so that its pulled end leads.
    private _angle = (_hx atan2 _hy) - _modelAngle;
    private _ox = (_towAt select 0) - ((_tow select 0) * cos _angle + (_tow select 1) * sin _angle);
    private _oy = (_towAt select 1) + (_tow select 0) * sin _angle - (_tow select 1) * cos _angle;
    // It lies as a board does on what is under it (fn_dragLie.sqf).
    // (with the ground under its two ends as it lies now: what it cannot have got up onto is not its ground)
    private _liesNow = [((_body modelToWorldVisualWorld _tow) select 2) - _rise - (_state select 20), ((_body modelToWorldVisualWorld _rear) select 2) - _rise - (_state select 21)];
    ([_towAt, _endAt, getPosASL _unit, _body, _unit, [0, 0.3] select (_body isKindOf "CAManBase"), [],
        _liesNow, _bend] call acme_sked_fnc_dragLie) params ["_zFront", "_zRear", "_side"];
    // A thing dragged flat comes down no faster than it would fall (2.5 m/s): an end that has left an edge sinks to
    // the ground under it instead of being there in the next frame. It goes up at once: it is never left inside a step.
    // (Not a drop of 1.5 m and more: he has been moved, and it goes with him.)
    // The fall is counted from where its ends were drawn in the last frame, not from where they are now: it hangs on
    // him, and when he has stepped up since, it is up there with him before it is placed again.
    // (Measured 2026-12-10, counted from where it was: every time he stepped up onto a stair or a floor's edge, 0.2
    // to 0.47 m in one frame, it was drawn that much over the ground and sank back over up to 0.17 s: a hop.)
    private _settling = false;
    if (_bend >= 0 && {_state select 3}) then {
        private _fall = 2.5 * (diag_deltaTime min 0.1);
        private _was = _state param [24, []];
        if (count _was < 3 || {(_was select 2) < diag_frameNo - 1}) then {_was = _liesNow;};
        {
            private _low = (_was select _forEachIndex) - _fall;
            if (_x < _low && {_low - _x < 1.5}) then {
                if (_forEachIndex == 0) then {_zFront = _low;} else {_zRear = _low;};
                _settling = true;
            };
        } forEach [_zFront, _zRear];
    };
    _state set [24, [_zFront, _zRear, diag_frameNo]];
    private _rearLevel = if (isNull _mate) then {0} else {_target getVariable ["acme_carry_liftLevel",0]};
    if (_lift > 0 || {_adjusting}) then {
        private _step = (diag_deltaTime min 0.1) * 1.2;
        // An untouched leading handle uses the original tow angle, with the far runners on the ground.
        private _frontGoal = if (_leadLevel < 0) then {_lift} else {
            (((eyePos _unit select 2) - _zFront) max 0) * _leadLevel
        };
        private _rearGoal = if (isNull _mate) then {
            if (_lift <= 0 || {_target getVariable ["acme_drag_soloBalanced",false]}) then {_frontGoal} else {0}
        } else {(((eyePos _mate select 2) - _zRear) max 0) * _rearLevel};
        if (_lift > 0 && {_leadLevel > 0} && {isNull _mate} && {_target getVariable ["acme_drag_soloBalanced",false]}) then {
            _frontGoal = _frontGoal max _lift;
        };
        private _frontHeight = _state select 20;
        private _rearHeight = _state select 21;
        _frontHeight = _frontHeight + (((_frontGoal - _frontHeight) max -_step) min _step);
        _rearHeight = _rearHeight + (((_rearGoal - _rearHeight) max -_step) min _step);
        _state set [20,_frontHeight];
        _state set [21,_rearHeight];
        if (_lift > 0) then {
            private _clear = (_frontHeight min _rearHeight) > 0.055;
            if (_clear isNotEqualTo (_body getVariable ["acme_drag_clear",false])) then {_body setVariable ["acme_drag_clear",_clear,true];};
        };
        _zFront = _zFront + _frontHeight;
        _zRear = _zRear + _rearHeight;
        if (_lift > 0 && {_leadLevel >= 0 || {_rearLevel > 0}}) then {_side = 0;};
    };
    if (_lift > 0 && {_state select 3}) then {
        // Keep the bottom on a bed as the rescuers lower their hands. Probe at 10 Hz while carrying.
        private _support = _state param [22,[]];
        if (_support isEqualTo [] || {diag_tickTime >= (_state select 23)}) then {
            private _frontZ = ((_body modelToWorldVisualWorld _tow) select 2) - _rise;
            private _rearZ = ((_body modelToWorldVisualWorld _rear) select 2) - _rise;
            _support = [_towAt,_endAt,getPosASL _unit,_body,_unit,0,[_frontZ,_rearZ]] call acme_sked_fnc_dragLie;
            _state set [22,_support];
            _state set [23,diag_tickTime + 0.10];
        };
        if ((_support select 0) > _zFront || {(_support select 1) > _zRear}) then {_side = _support select 2;};
        _zFront = _zFront max (_support select 0);
        _zRear = _zRear max (_support select 1);
    };
    if (_lift > 0 && {_leadLevel == 0} && {_rearLevel == 0} && {!isNull _mate || {_target getVariable ["acme_drag_lowerToRest",false]}}
        && {(_state select 20) < 0.005} && {(_state select 21) < 0.005}) exitWith {
        [_unit,true] call acme_sked_fnc_dragStop;
    };
    // how far along the line from the trailing end to the pulled end the origin lies
    private _t = (((_ox - (_endAt select 0)) * _hx + (_oy - (_endAt select 1)) * _hy) / _length) max 0 min 1;
    private _along = vectorNormalized [_hx * _length, _hy * _length, _zFront - _zRear];
    private _up = (vectorNormalized [_hy, -_hx, _side]) vectorCrossProduct _along;
    private _flat = [sin _angle, cos _angle, 0];
    private _dir = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));
    private _want = [_ox, _oy, _zRear + (_zFront - _zRear) * _t + _rise];
    // The hand steers the horizontal pull. The supporting ground sets the body's height and pitch.
    private _place = _unit worldToModelVisual (ASLToAGL _want);
    private _placeDir = _unit vectorWorldToModelVisual _dir;
    private _placeUp = _unit vectorWorldToModelVisual _up;
    _state set [16, [_place, _placeDir, _placeUp]];
    // B434, resting: what lies still on the ground while he stands (he turns on the spot, looks round, treats somebody)
    // no longer hangs on him. It hung on him until B433, and its place on him was sent anew every frame as he turned;
    // another machine draws him turning a moment late, so for its players the litter swung out the opposite way and
    // back (mavis 2026-12-11: "the sked rotates opposite of how it is supposed to turn"), and standing still it rode on
    // him and was swept round with him by any slow turn. Now, once nothing about where it lies has changed for 0.3 s,
    // its carrier is left where it is (2026-12-11: it is set in the world in every case now; resting, it is simply
    // not set again) until the frame he pulls it.
    private _was = _state select 29;
    private _moved = count _was < 3 || {(_want distance (_was select 0)) > 0.002} || {(_dir vectorDotProduct (_was select 1)) < 0.99999}
        || {(_up vectorDotProduct (_was select 2)) < 0.99999};
    _state set [29, [_want, _dir, _up]];
    private _still = (_state select 3) && {!_moved} && {!_settling} && {isNull _mate} && {_pickupTime >= 1} && {_speed < 0.2};
    if (_still) then {
        if ((_state select 30) < 0) then {_state set [30, diag_tickTime];};
    } else {
        _state set [30, -1];
    };
    if ((_state select 25) && {!_still}) then {
        _state set [25, false];
        _carrier setVariable ["acme_drag_resting", false, true];
    };
    if !(_state select 25) then {
        // (2026-12-11: set in the world, where it hung on him until then. The engine passes its place and turn on
        // to the other machines by itself; nothing is sent.)
        // B437b: a wheeled carrier taken up from where it stood (tilted on its legs) is not snapped onto the walking
        // pose in one frame (measured: 78 mm and 5 degrees on every machine, B437). Until it is fixed on the carrier,
        // the carrier stands where it stands; then it is eased onto the walking pose over 0.3 s.
        private _setAt = _want;
        private _setDir = _dir;
        private _setUp = _up;
        if ((_body isKindOf "NonStrategic") && {missionNamespace getVariable ["acme_sked_glide", true]}) then {
            private _from = [];
            if !(_state select 3) then {
                _from = [getPosWorldVisual _body, vectorDirVisual _body, vectorUpVisual _body];
            } else {
                private _blend = _carrier getVariable ["acme_drag_blend", []];
                if (_blend isNotEqualTo []) then {
                    private _s = ((diag_tickTime - (_blend select 1)) / 0.3) min 1;
                    if (_s >= 1) then {
                        _carrier setVariable ["acme_drag_blend", nil];
                    } else {
                        _from = +(_blend select 0);
                        _from pushBack (_s * _s * (3 - 2 * _s));
                    };
                };
            };
            if (_from isNotEqualTo []) then {
                private _s = if (count _from > 3) then {_from select 3} else {0};
                _setAt = (_from select 0) vectorAdd ((_want vectorDiff (_from select 0)) vectorMultiply _s);
                _setUp = vectorNormalized ((_from select 2) vectorAdd ((_up vectorDiff (_from select 2)) vectorMultiply _s));
                _setDir = (_from select 1) vectorAdd ((_dir vectorDiff (_from select 1)) vectorMultiply _s);
                _setDir = vectorNormalized (_setDir vectorDiff (_setUp vectorMultiply (_setDir vectorDotProduct _setUp)));
            };
        };
        _carrier setPosWorld _setAt;
        _carrier setVectorDirAndUp [_setDir, _setUp];
        if ((_state select 30) >= 0 && {diag_tickTime - (_state select 30) > 0.3}) then {
            _state set [25, true];
            _carrier setVariable ["acme_drag_resting", true, true];
        };
    };
    if !(_state select 3) then {
        // once: the target on the carrier, centre on centre, facing as the carrier faces (a static thing, the wheeled
        // carrier, only once the carrier has stood in the world for 0.3 s: the server has it there by then)
        if (!(_body isKindOf "NonStrategic") || {diag_tickTime - (_carrier getVariable ["acme_drag_made", 0]) >= 0.3}) then {
            if (_body isKindOf "NonStrategic") then {
                _carrier setVariable ["acme_drag_blend", [[getPosWorldVisual _body, vectorDirVisual _body, vectorUpVisual _body], diag_tickTime]];
            };
            _body attachTo [_carrier, [0, 0, 0]];
            _body setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
            _state set [3, true];
        };
    };
    // Is it still coming round? The angle between the target and the way he goes, and how fast it changes
    // (measured against the way he goes, not the way he faces: a walking unit's facing wanders).
    private _lie = if (_speed > 0.4) then {
        (((_velocity select 0) * _hy) - ((_velocity select 1) * _hx)) atan2 (((_velocity select 0) * _hx) + ((_velocity select 1) * _hy))
    } else {_state select 7};
    private _swing = (_state select 8) + (((((((_lie - (_state select 7)) mod 360) + 540) mod 360) - 180) / (diag_deltaTime max 0.001)) - (_state select 8)) * ((diag_deltaTime * 5) min 1);
    _state set [7, _lie];
    _state set [8, _swing];
    _unit setVariable ["acme_drag_want", _want];
    _unit setVariable ["acme_drag_sends", (_unit getVariable ["acme_drag_sends", 0]) + 1];   // for the tests

    // Steady? Walking with the strap taut and the target behind the way he goes, and not turning (a rate: a walking
    // unit's direction wanders, so it is not held to one direction). (Standing still it rode on him until B433; it
    // rests on the ground now, above.)
    private _reachTakenUp = !(_body isKindOf "CAManBase") || {_gap >= _rope - 0.06};
    private _steady = _reachTakenUp && {!_adjusting} && {!_settling} && {isNull _mate} && {_lift <= 0 || {abs ((_state select 20) - _lift) < 0.005 && {(_state select 21) <= 0.005}}} && {_turning < 60} && {if (_speed > 0.4) then {_taut && {abs _swing < 8}} else {false}};
    _unit setVariable ["acme_drag_dbg", ["following", _turning, abs _swing, _speed, _taut, _lie]];
    if (_steady) then {
        if ((_state select 1) < 0) then {_state set [1, diag_tickTime];};
        if (diag_tickTime - (_state select 1) > 0.25) then {
            _state set [0, true];
            _state set [2, _facing];
            _state set [5, -1];
            _state set [9, 1e9];
            _state set [10, 1e9];
            _state set [17, 3];
            _state set [18, diag_tickTime + 0.3];
        };
    } else {
        _state set [1, -1];
    };
}, 0, [_unit, _target, _body, _tow, _rear, _length, _modelAngle, _rope, _rise, _towAt, _rearAt, _state, _axle, _carrier, _limp, _lift, _strapped, _pickup, _bend]] call CBA_fnc_addPerFrameHandler;

_unit setVariable ["acme_drag_state", [_target, _body, _pfh, -1, _carrier, [_tow, _rear, _rise, _length, _lift],_state,_pickup]];
["acme_drag_started", [_unit, _target]] call CBA_fnc_localEvent;
