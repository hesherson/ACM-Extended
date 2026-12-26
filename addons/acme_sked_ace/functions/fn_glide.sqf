/*
 * B437: a litter that is lifted or set down moves there over a short time instead of in one frame ("it MUST be smooth,
 * network stable and not hard on server performance", mavis 2026-12-12). Until B436 a side lift, Lift in Front and the
 * Talon's let-go moved it 0.3 to 1.1 m in one frame on every machine (measured on a dedicated server, B436).
 *
 * Run on one machine: the server (B442: lifts, set downs and Lift in Front, fn_glideServer.sqf; a player's machine that
 * made the logic below was kicked by BattlEye), or a dragging player's machine on his drag's own carrier
 * (fn_dragStop.sqf, which makes no new logic). The thing rides an
 * invisible logic unit (ACME_GlideCarrier) that this machine sets in the world every frame, from where the thing lies
 * to where it ends, eased in and out. The engine passes that logic's place on to the other machines by itself, smooth
 * and 0.05 s late, as for the drag's carrier (fn_dragLocal.sqf): nothing is sent by script per frame. At the end it is
 * fixed on what it ends on (its place and turn on it as given), or set down in the world, and the logic is removed.
 *
 * Arguments: 0: the thing, 1: where it ends: ["attach", parent, offset (parent's axes), direction, up (parent's axes)]
 * or ["world", place (getPosWorld), direction, up], 2: seconds <NUMBER>, 3: it starts to move only once this is true
 * (at most 1 s; code, given the thing) <CODE>, 4: a logic it already rides on (the drag's carrier, which is then
 * removed at the end) <OBJECT>, 5: run here at the end instead of fixing or setting it down (given [thing, end, logic];
 * the logic stays where the thing ends for another second) <CODE>, 6: fixed on the logic at once, not a fifth of a
 * second after it is made (a thing that would fall meanwhile) <BOOL>, 7: (B439) an "attach" end with a turn ends on a
 * seat point, made here at once and turned on the parent (fn_seatMake.sqf), and the thing is fixed on that without a turn
 * <BOOL> (default: false).
 * Returns: true if it glides.
 */
params ["_object", "_end", ["_time", 0.45], ["_wait", {true}], ["_helper", objNull], ["_done", {}], ["_atOnce", false], ["_seat", false]];
if (isNull _object || {!isNull objectParent _object}) exitWith {false};
private _start = [getPosWorldVisual _object, vectorDirVisual _object, vectorUpVisual _object];
private _own = isNull _helper;
if (_own) then {
    if (isNull (missionNamespace getVariable ["acme_glide_group", grpNull])) then {acme_glide_group = createGroup [sideLogic, true];};
    _helper = acme_glide_group createUnit ["ACME_GlideCarrier", ASLToAGL (_start select 0), [], 0, "CAN_COLLIDE"];
    if (isNull _helper) exitWith {};
    _helper setPosWorld (_start select 0);
    // (turned from its first moment, as the drag's carrier: fn_dragLocal.sqf)
    _helper setVectorDirAndUp [_start select 1, _start select 2];
    _helper setVariable ["acme_glide_made", diag_tickTime];
    ["acme_glide_made", [_helper]] call CBA_fnc_serverEvent;
};
if (isNull _helper) exitWith {false};
// B439: Lift in Front ends on a seat point on him, made now, while it glides up (0.9 s at least: fn_seatMake.sqf); until
// B437 it was fixed on him and turned a quarter there, and that turn reached the other machines apart from the attachment
// (a quarter turn flick at the end of the lift, measured on a dedicated server, B437b). Where it ends is still worked out
// from him: the seat is turned off and back once meanwhile.
private _seatPoint = objNull;
if (_seat && {(_end select 0) == "attach"} && {!isNull (_end select 1)}) then {
    _end params ["", "_parent", "_offset", "_dir", "_up"];
    if ((_dir vectorDistance [0, 1, 0]) > 0.001 || {(_up vectorDistance [0, 0, 1]) > 0.001}) then {
        _seatPoint = [_parent, _offset, _dir, _up] call acme_sked_fnc_seatMake;
    };
};
// (a Lift in Front seat it sits on now, at the set down: removed once it is off it)
private _from = attachedTo _object;
// (public: until when it glides, so that the casualty stays on the litter meanwhile, fn_patientRoot.sqf, and the server
// does not take it off the logic, fn_dragSrvEnd.sqf)
_object setVariable ["acme_glideUntil", serverTime + _time + 1.2 + ([0, 0.2] select _own), true];
[{
    params ["_args", "_handle"];
    _args params ["_object", "_end", "_time", "_wait", "_helper", "_done", "_own", "_start", "_state", "_atOnce", "_seatPoint", "_from"];
    _state params ["_phase", "_since"];
    private _now = diag_tickTime;
    // the end pose in the world, in this frame
    private _goal = if ((_end select 0) == "attach") then {
        _end params ["", "_parent", "_offset", "_dir", "_up"];
        if (isNull _parent) then {[]} else {[_parent modelToWorldVisualWorld _offset, _parent vectorModelToWorldVisual _dir, _parent vectorModelToWorldVisual _up]}
    } else {
        _end params ["", "_at", "_dir", "_up"];
        [_at, _dir, _up]
    };
    private _quit = isNull _object || {isNull _helper} || {_goal isEqualTo []}
        || {_phase in [1, 2] && {(attachedTo _object) isNotEqualTo _helper}}
        || {_phase == 0 && {(_object getVariable ["acme_glideStop", -1]) > _since}};
    if (_quit && {_phase < 3}) exitWith {
        [_handle] call CBA_fnc_removePerFrameHandler;
        if (!isNull _object) then {
            _object setVariable ["acme_glideUntil", nil, true];
            // (its ending never runs: the mark that ending takes off, fn_carrierCommand.sqf, kept a Talon unusable for good)
            if (_done isNotEqualTo {}) then {_object setVariable ["acme_talon_busy", nil, true];};
            // (nor does it sit in the clamps it was on its way to: that carrier is empty again)
            if ((_end select 0) == "attach" && {((_end select 1) getVariable ["acme_cartLitter", objNull]) isEqualTo _object}) then {
                (_end select 1) setVariable ["acme_cartLitter", nil, true];
            };
        };
        if (!isNull _helper && {(attachedObjects _helper) isEqualTo []}) then {deleteVehicle _helper;};
        if (!isNull _seatPoint && {(attachedObjects _seatPoint) isEqualTo []}) then {deleteVehicle _seatPoint;};
    };
    switch (_phase) do {
        case 0: {
            // a fresh logic stands where the thing is for a fifth of a second (so that every machine has it there and
            // turned before the thing is fixed on it), and the casualty is on the litter
            if (_own) then {
                _helper setPosWorld (_start select 0);
                _helper setVectorDirAndUp [_start select 1, _start select 2];
            };
            if ((!_own || {_atOnce} || {_now - _since >= 0.2}) && {(_object call _wait) || {_now - _since > 1}}) then {
                if ((attachedTo _object) isNotEqualTo _helper) then {
                    ["acme_glide_turn", [_object, _helper, [0, 1, 0], [0, 0, 1]]] call CBA_fnc_globalEvent;
                    _object attachTo [_helper, [0, 0, 0]];
                    _object setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
                    // (B439: off the Lift in Front seat it sat on: that goes; a carrier's seat stays with the carrier)
                    if (typeOf _from == "ACME_SeatPoint" && {(_from getVariable ["acme_seat_kind", ""]) == "front"} && {local _from}
                        && {(attachedObjects _from) isEqualTo []}) then {deleteVehicle _from;};
                };
                _state set [0, 1];
                _state set [1, _now];
                // (where it lies now: a thing that rode on the logic already starts from the logic)
                if (!_own) then {_args set [7, [getPosWorldVisual _helper, vectorDirVisual _helper, vectorUpVisual _helper]];};
            };
        };
        case 1: {
            private _s = ((_now - _since) / (_time max 0.01)) min 1;
            private _e = _s * _s * (3 - 2 * _s);
            _start params ["_p0", "_d0", "_u0"];
            _goal params ["_p1", "_d1", "_u1"];
            // turned about the vertical by the shorter way (a half turn included), its up blended
            private _y0 = (_d0 select 0) atan2 (_d0 select 1);
            private _y1 = (_d1 select 0) atan2 (_d1 select 1);
            private _yaw = _y0 + ((((_y1 - _y0) mod 360) + 540) mod 360 - 180) * _e;
            private _up = vectorNormalized ((_u0 vectorMultiply (1 - _e)) vectorAdd (_u1 vectorMultiply _e));
            private _dir = [sin _yaw, cos _yaw, 0];
            _dir = vectorNormalized (_dir vectorDiff (_up vectorMultiply (_dir vectorDotProduct _up)));
            _helper setPosWorld ((_p0 vectorMultiply (1 - _e)) vectorAdd (_p1 vectorMultiply _e));
            _helper setVectorDirAndUp [_dir, _up];
            if (_s >= 1) then {
                _helper setPosWorld _p1;
                _helper setVectorDirAndUp [_d1, _u1];
                _state set [0, 2];
                _state set [1, _now];
            };
        };
        case 2: {
            // it has arrived: held there for a few frames (every machine has the logic there), then the ending
            _helper setPosWorld (_goal select 0);
            _helper setVectorDirAndUp [_goal select 1, _goal select 2];
            // (B437: a quarter of a second: the other machines draw the logic up to a tenth of a second late and now and
            // then miss an update; ended sooner, the last part of the way was drawn in one or two frames there)
            // (B439: and on a seat point, until it is a second old: its turn has reached every machine, fn_seatMake.sqf)
            if (_now - _since >= 0.25 && {isNull _seatPoint || {_now - (_seatPoint getVariable ["acme_seat_made", 0]) >= (missionNamespace getVariable ["acme_seat_settle", 1])}}) then {
                if (_done isNotEqualTo {}) then {
                    [_object, _end, _helper] call _done;
                } else {
                    if ((_end select 0) == "attach") then {
                        if (!isNull _seatPoint) then {
                            // (B439: on its seat point at its middle: nothing to turn)
                            _object attachTo [_seatPoint, [0, 0, 0]];
                        } else {
                            _end params ["", "_parent", "_offset", "_dir", "_up"];
                            // (every machine turns it on its parent itself, from the moment it hangs there: XEH_postInit.sqf)
                            ["acme_glide_turn", [_object, _parent, _dir, _up]] call CBA_fnc_globalEvent;
                            _object attachTo [_parent, _offset];
                            _object setVectorDirAndUp [_dir, _up];
                            // (a player who joins later is told the turn: XEH_postInit.sqf)
                            if ((_up select 2) > 0.999) then {_object setVariable ["acme_attach_heading", [_parent, _dir], true];};
                        };
                    } else {
                        _end params ["", "_at", "_dir", "_up"];
                        detach _object;
                        if (local _object) then {
                            _object setPosWorld _at;
                            _object setVectorDirAndUp [_dir, _up];
                            _object setVelocity [0, 0, 0];
                        };
                        // (a thing is turned where it is local)
                        ["acme_drag_setDown", [_object, _at, _dir, _up], _object] call CBA_fnc_targetEvent;
                    };
                };
                _object setVariable ["acme_glideUntil", nil, true];
                _state set [0, 3];
                _state set [1, _now];
            };
        };
        case 3: {
            // the logic follows the end for another second (another machine may not yet have the thing off it), and as long
            // as the thing still rides it (an ending that hands it on later: ACE's carry, fn_applyLocal.sqf), then goes
            if (_goal isNotEqualTo [] && {!isNull _helper}) then {
                _helper setPosWorld (_goal select 0);
                _helper setVectorDirAndUp [_goal select 1, _goal select 2];
            };
            if (isNull _helper || {_now - _since >= 4} || {_now - _since >= 1 && {isNull _object || {(attachedTo _object) isNotEqualTo _helper}}}) then {
                [_handle] call CBA_fnc_removePerFrameHandler;
                if (!isNull _helper && {(attachedObjects _helper) isEqualTo []}) then {deleteVehicle _helper;};
            };
        };
    };
}, 0, [_object, _end, _time, _wait, _helper, _done, _own, _start, [0, diag_tickTime], _atOnce, _seatPoint, _from]] call CBA_fnc_addPerFrameHandler;
true
