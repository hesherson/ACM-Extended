/*
 * On the rescuer's machine: let go. The target is set down where it is, the helper is removed, and the server
 * is told. Safe to call when nothing is being dragged.
 * Arguments: 0: rescuer, 1: tell the server <BOOL> (default: true), 2: put it back where it lay before he climbed
 * <BOOL> (default: false; B434, fn_dragLocal.sqf. Also when he is in a vehicle now.)
 */
params ["_unit", ["_tell", true], ["_putBack", false]];
private _state = _unit getVariable ["acme_drag_state", []];
_unit setVariable ["acme_drag_state", nil];
private _drop = [];
private _released = objNull;
if (_state isNotEqualTo []) then {
    _state params ["_target", "_body", "_pfh", "_key", ["_carrier", objNull], ["_geometry", []], ["_motion",[]],["_pickup",[]]];
    _released = _target;
    // B434: he climbed over something or got into a vehicle with it: it is let go where it lay before, the lowest
    // place his feet were at in the last second (fn_dragLocal.sqf keeps that), not up on the wall or in the vehicle.
    private _before = [];
    if ((_putBack || {!isNull objectParent _unit}) && {!isNull _body} && {isNull objectParent _body}) then {
        private _history = _motion param [27, []];
        if (_history isNotEqualTo []) then {
            private _low = selectMin (_history apply {_x select 1});
            {if ((_x select 1) <= _low + 0.15) then {_before = _x;};} forEach _history;
        };
    };
    if (!isNull _body && {getNumber (configOf _body >> "acmeDragStrap") > 0}
        && {attachedTo _body isEqualTo _carrier} && {!isNull _carrier}) then {
        private _grip = _body getVariable ["acme_sked_towHandle",objNull];
        _drop = if (isNull _grip) then {[_unit] call acme_sked_fnc_dragHand} else {[getPosWorldVisual _grip,vectorDirVisual _grip]};
        // (put back: the strap falls from its own end, not from his hand up on the wall)
        if (_before isNotEqualTo []) then {_drop = [_before select 5, vectorNormalized ((_before select 3) vectorCrossProduct (_before select 4))];};
        private _motionSample = _body getVariable ["acme_sked_towMotion",[]];
        private _velocity = velocity _unit;
        if (_motionSample isNotEqualTo [] && {_motionSample select 0 == _carrier} && {time-(_motionSample select 1) < 0.15}) then {
            _velocity = _motionSample select 2;
        };
        _drop append [_velocity,serverTime];
    };
    [_unit] call acme_sked_fnc_carryBandEnd;
    [_unit, "acme_drag", true] call acme_sked_fnc_dragPace;
    // (B426: how he held a wheeled carrier or a litter, and whether he faced it)
    _unit setVariable ["acme_pivotHold", nil];
    _unit setVariable ["acme_litterAhead", nil];
    // Observers can still be gripping during a local interruption. Each
    // recipient checks its own gesture before opening the hand.
    ["acme_drag_grip", [_unit,false]] call CBA_fnc_globalEvent;
    [_pfh] call CBA_fnc_removePerFrameHandler;
    if (_pickup param [4,false] && {alive _unit} && {isNull objectParent _unit} && {stance _unit in ["STAND","CROUCH"]}
        && {!(_unit getVariable ["ACE_isUnconscious",false])} && {!([_unit] call acme_sked_fnc_isCaptive)}) then {_unit playActionNow "PlayerStand";};
    if (_key >= 0) then {[_key, "keydown"] call CBA_fnc_removeKeyHandler;};
    if (_unit isEqualTo (call ace_common_fnc_player)) then {[] call ace_interaction_fnc_hideMouseHint;};
    [_unit, "forceWalk", "acme_drag", false] call ace_common_fnc_statusEffect_set;
    [_unit, "blockSprint", "acme_drag", false] call ace_common_fnc_statusEffect_set;
    if (!isNull _body) then {
        if (_body getVariable ["acme_drag_clear",false]) then {_body setVariable ["acme_drag_clear",false,true];};
        private _holder = attachedTo _body;
        // The wheeled carrier is a static thing: its own place reaches the other machines only every two seconds or
        // so, from the server, whose it is (measured 2026-12-11 on a dedicated server: let go, it stood where it was
        // for two seconds for everybody, him too, then dropped 4 cm, and the Talon docked on it jumped 8 cm half a
        // second later). So it stays on its carrier, which is set where it comes to rest: everybody sees it settle
        // there at once, the Talon with it. The server takes it off a moment later (fn_dragSrvEnd.sqf), where it is.
        private _park = typeOf _body == "ACME_WheeledLitterCarrier" && {!isNull _carrier} && {_holder isEqualTo _carrier}
            && {isNull objectParent _body};
        if (!isNull _holder && {_holder isEqualTo _unit || {_holder isEqualTo _carrier}}) then {
            // (read off the carrier: the target sits on it centre on centre; drawn off it, B435, it would be wrong)
            private _from = [_body, _carrier] select (_holder isEqualTo _carrier);
            private _at = getPosWorldVisual _from;
            private _dir = vectorDirVisual _from;
            private _up = vectorUpVisual _from;
            // (its two ends, for a litter that has to be set down flat)
            private _front = _body modelToWorldVisualWorld ((_geometry param [0, [0, 0, 0]]));
            private _back = _body modelToWorldVisualWorld ((_geometry param [1, [0, 0, 0]]));
            if (_before isNotEqualTo []) then {
                _before params ["", "", "_beforeAt", "_beforeDir", "_beforeUp", "_beforeFront", "_beforeBack"];
                _at = _beforeAt;
                _dir = _beforeDir;
                _up = _beforeUp;
                _front = _beforeFront;
                _back = _beforeBack;
            };
            // A SKED is not left lying through a wall or anything else that is solid (dragged, it passes through
            // walls): it is let go at the nearest clear place on the same floor (fn_clearSpot.sqf).
            private _spot = [];
            if (_geometry isNotEqualTo [] && {getNumber (configOf _body >> "acmeDragStrap") > 0} && {isNull objectParent _body}) then {
                _spot = if (_before isEqualTo []) then {
                    [_body, getPosASLVisual _body, (_dir select 0) atan2 (_dir select 1), _unit] call acme_sked_fnc_clearSpot
                } else {
                    // (put back: from where it lay; he is up on the wall or in a vehicle, so he is not asked where its floor is)
                    [_body, _at, (_dir select 0) atan2 (_dir select 1), objNull] call acme_sked_fnc_clearSpot
                };
            };
            if (_spot isNotEqualTo []) then {
                _spot params ["_east", "_north", "_turn"];
                private _mid = +_at;
                private _put = {
                    private _rx = (_this select 0) - (_mid select 0);
                    private _ry = (_this select 1) - (_mid select 1);
                    [(_mid select 0) + _east + _rx * cos _turn + _ry * sin _turn, (_mid select 1) + _north - _rx * sin _turn + _ry * cos _turn, _this select 2]
                };
                _front = _front call _put;
                _back = _back call _put;
                _at = _at call _put;
                _dir = [(_dir select 0) * cos _turn + (_dir select 1) * sin _turn, (_dir select 1) * cos _turn - (_dir select 0) * sin _turn, _dir select 2];
            };
            // B437: a litter held up by its handles (the Talon II) is lowered flat over a third of a second on every
            // machine, on the drag's carrier (fn_glide.sqf; until B436 its raised end fell 0.65 m in one frame, measured on
            // a dedicated server), not when it is put back after a climb
            private _lower = !_park && {_before isEqualTo []} && {!(_body isKindOf "CAManBase")} && {_holder isEqualTo _carrier}
                && {isNull objectParent _body} && {_geometry isNotEqualTo []} && {(_geometry select 4) > 0}
                && {missionNamespace getVariable ["acme_sked_glide", true]};
            // (B437b: where the drag's carrier stands now, for a parked carrier: it is turned onto the ground over a
            // third of a second below)
            private _parkFrom = [getPosWorldVisual _carrier, vectorDirVisual _carrier, vectorUpVisual _carrier];
            if (!_park && {!_lower}) then {detach _body;};
            // (a casualty who was put into a vehicle while dragged stays in it)
            if (isNull objectParent _body && {!_lower}) then {([_carrier, _body] select !_park) setPosWorld _at;};
            if !(_body isKindOf "CAManBase") then {
                if (_geometry isNotEqualTo [] && {(_geometry select 4) > 0 || {(_motion param [20,0]) > 0} || {_spot isNotEqualTo []}} && {isNull objectParent _body}) then {
                    // a litter that was held by its handles is set down flat where it is (so is a SKED at its clear place)
                    _geometry params ["_tow", "_rear", "_rise", "_length"];
                    private _hx = (_front select 0) - (_back select 0);
                    private _hy = (_front select 1) - (_back select 1);
                    private _h = (sqrt (_hx * _hx + _hy * _hy)) max 0.01;
                    _hx = _hx / _h;
                    _hy = _hy / _h;
                    private _ceilings = if ((_geometry select 4) > 0) then {[(_front select 2) - _rise,(_back select 2) - _rise]} else {[]};
                    ([_front, _back, [getPosASL _unit, [_at select 0, _at select 1, _before param [1, 0]]] select (_before isNotEqualTo []), _body, _unit,0,_ceilings] call acme_sked_fnc_dragLie) params ["_zFront", "_zRear", "_side"];
                    private _t = ((((_at select 0) - (_back select 0)) * _hx + ((_at select 1) - (_back select 1)) * _hy) / _length) max 0 min 1;
                    private _along = vectorNormalized [_hx * _length, _hy * _length, _zFront - _zRear];
                    _up = (vectorNormalized [_hy, -_hx, _side]) vectorCrossProduct _along;
                    private _flat = vectorNormalized [_dir select 0, _dir select 1, 0];
                    _dir = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));
                    _at = [_at select 0, _at select 1, _zRear + (_zFront - _zRear) * _t + _rise];
                    // (at its clear place: what is solid there can stand higher than the walk surface, fn_liftClear.sqf)
                    if (_spot isNotEqualTo []) then {
                        _at = _at vectorAdd [0, 0, 0.02 + ([_body, _at, _dir, _up, _rise] call acme_sked_fnc_liftClear)];
                    };
                    if (_park) then {_carrier setPosWorld _at;} else {if (!_lower) then {_body setPosWorld _at;};};
                };
                if (_park) then {
                    _carrier setVectorDirAndUp [_dir, _up];
                    // B437b: and goes there over 0.3 s, eased, from where it was pulled (until B437 it tilted onto its legs,
                    // about 5 degrees, in one frame: the Talon's far end moved 78 mm, on every machine). The carrier is
                    // local here and the engine passes its place on, as all through the pull; the server takes the
                    // wheeled carrier off it half a second after the let-go (fn_dragSrvEnd.sqf), when it has arrived.
                    if (missionNamespace getVariable ["acme_sked_glide", true]) then {
                        private _goal = [getPosWorld _carrier, vectorDir _carrier, vectorUp _carrier];
                        _carrier setPosWorld (_parkFrom select 0);
                        _carrier setVectorDirAndUp [_parkFrom select 1, _parkFrom select 2];
                        [{
                            params ["_args", "_handle"];
                            _args params ["_c", "_from", "_goal", "_t0"];
                            if (isNull _c) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
                            private _s = ((diag_tickTime - _t0) / 0.3) min 1;
                            private _e = _s * _s * (3 - 2 * _s);
                            _c setPosWorld (((_from select 0) vectorMultiply (1 - _e)) vectorAdd ((_goal select 0) vectorMultiply _e));
                            _c setVectorDirAndUp [
                                vectorNormalized (((_from select 1) vectorMultiply (1 - _e)) vectorAdd ((_goal select 1) vectorMultiply _e)),
                                vectorNormalized (((_from select 2) vectorMultiply (1 - _e)) vectorAdd ((_goal select 2) vectorMultiply _e))];
                            if (_s >= 1) then {[_handle] call CBA_fnc_removePerFrameHandler;};
                        }, 0, [_carrier, _parkFrom, _goal, diag_tickTime]] call CBA_fnc_addPerFrameHandler;
                    };
                } else {
                    if (_lower && {[_body, ["world", _at, _dir, _up], missionNamespace getVariable ["acme_drag_lowerTime", 0.35], {true}, _carrier] call acme_sked_fnc_glide}) exitWith {};
                    if (_lower) then {detach _body; _body setPosWorld _at;};
                    // (a thing can only be turned where it is local: the machine it belongs to sets it down)
                    ["acme_drag_setDown", [_body, _at, _dir, _up], _body] call CBA_fnc_targetEvent;
                };
            };
        };
        // a casualty who still lies in the drag's own pose goes back to an ordinary one (one wrapped in the HPMK:
        // to the one wrapped pose, never to another; he is not put in the drag's pose at all, see fn_dragLocal.sqf)
        if (_body isEqualTo _target && {_body isKindOf "CAManBase"} && {alive _body}
            && {(toLowerANSI animationState _body) in ["acme_drag_rest", "acme_drag_limp", "acme_drag_trail_left", "acme_drag_trail_right"]}) then {
            private _back = ["AmovPpneMstpSnonWnonDnon", "unconscious"] select (_body getVariable ["ACE_isUnconscious", false]);
            if (_body getVariable ["ACM_core_Lying_State",false] && {!(_body getVariable ["ACE_isUnconscious",false])}) then {_back = "ACM_LyingState";};
            if ((_body getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]) then {_back = "ACME_Litter_Side";};
            ["ACME_poseMove", [_body, _back, 0]] call CBA_fnc_globalEvent;
        };
        if (_body isNotEqualTo _target) then {
            // a dead body was dragged as ACE's clone of it: the body is put where the clone lies
            [_unit, _body, false] call ace_dragging_fnc_deleteClone;
            if (!isNull _target) then {_target setVariable ["acme_drag_clone", nil, true];};
        };
    };
    // (a carrier that holds the wheeled carrier where it rests is removed by the server: fn_dragSrvEnd.sqf)
    if (!isNull _carrier && {isNull _body || {(attachedTo _body) isNotEqualTo _carrier}}) then {deleteVehicle _carrier;};
    if (!isNull _target) then {["acme_drag_stopped", [_unit, _target]] call CBA_fnc_localEvent;};
};
if (_tell) then {[_unit,"dragEnd",_released,objNull,objNull,_drop] call acme_sked_fnc_request;};
