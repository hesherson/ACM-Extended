/*
 * On the rescuer's machine: let go. The target is set down where it is, the helper is removed, and the server
 * is told. Safe to call when nothing is being dragged.
 * Arguments: 0: rescuer, 1: tell the server <BOOL> (default: true).
 */
params ["_unit", ["_tell", true]];
private _state = _unit getVariable ["acme_drag_state", []];
_unit setVariable ["acme_drag_state", nil];
private _drop = [];
private _released = objNull;
if (_state isNotEqualTo []) then {
    _state params ["_target", "_body", "_pfh", "_key", ["_carrier", objNull], ["_geometry", []], ["_motion",[]],["_pickup",[]]];
    _released = _target;
    if (!isNull _body && {getNumber (configOf _body >> "acmeDragStrap") > 0}
        && {attachedTo _body isEqualTo _carrier} && {!isNull _carrier}) then {
        private _grip = _body getVariable ["acme_sked_towHandle",objNull];
        _drop = if (isNull _grip) then {[_unit] call acme_sked_fnc_dragHand} else {[getPosWorldVisual _grip,vectorDirVisual _grip]};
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
    private _gesture = toLowerANSI gestureState _unit;
    if (_gesture in ["acme_collargrip","acme_dragriflegrip"] || {_gesture find "acme_towpickup" == 0}) then {
        ["acme_drag_grip", [_unit,false]] call CBA_fnc_globalEvent;
    };
    [_pfh] call CBA_fnc_removePerFrameHandler;
    if (_pickup param [4,false] && {alive _unit} && {isNull objectParent _unit} && {stance _unit in ["STAND","CROUCH"]}
        && {!(_unit getVariable ["ACE_isUnconscious",false])}) then {_unit playActionNow "PlayerStand";};
    if (_key >= 0) then {[_key, "keydown"] call CBA_fnc_removeKeyHandler;};
    if (_unit isEqualTo (call ace_common_fnc_player)) then {[] call ace_interaction_fnc_hideMouseHint;};
    [_unit, "forceWalk", "acme_drag", false] call ace_common_fnc_statusEffect_set;
    [_unit, "blockSprint", "acme_drag", false] call ace_common_fnc_statusEffect_set;
    if (!isNull _body) then {
        if (_body getVariable ["acme_drag_clear",false]) then {_body setVariable ["acme_drag_clear",false,true];};
        private _holder = attachedTo _body;
        if (!isNull _holder && {_holder isEqualTo _unit || {_holder isEqualTo _carrier}}) then {
            private _at = getPosWorldVisual _body;
            private _dir = vectorDirVisual _body;
            private _up = vectorUpVisual _body;
            // (its two ends, for a litter that has to be set down flat)
            private _front = _body modelToWorldVisualWorld ((_geometry param [0, [0, 0, 0]]));
            private _back = _body modelToWorldVisualWorld ((_geometry param [1, [0, 0, 0]]));
            detach _body;
            // (a casualty who was put into a vehicle while dragged stays in it)
            if (isNull objectParent _body) then {_body setPosWorld _at;};
            if !(_body isKindOf "CAManBase") then {
                if (_geometry isNotEqualTo [] && {(_geometry select 4) > 0 || {(_motion param [20,0]) > 0}} && {isNull objectParent _body}) then {
                    // a litter that was held by its handles is set down flat where it is
                    _geometry params ["_tow", "_rear", "_rise", "_length"];
                    private _hx = (_front select 0) - (_back select 0);
                    private _hy = (_front select 1) - (_back select 1);
                    private _h = (sqrt (_hx * _hx + _hy * _hy)) max 0.01;
                    _hx = _hx / _h;
                    _hy = _hy / _h;
                    private _ceilings = if ((_geometry select 4) > 0) then {[(_front select 2) - _rise,(_back select 2) - _rise]} else {[]};
                    ([_front, _back, getPosASL _unit, _body, _unit,0,_ceilings] call acme_sked_fnc_dragLie) params ["_zFront", "_zRear", "_side"];
                    private _t = ((((_at select 0) - (_back select 0)) * _hx + ((_at select 1) - (_back select 1)) * _hy) / _length) max 0 min 1;
                    private _along = vectorNormalized [_hx * _length, _hy * _length, _zFront - _zRear];
                    _up = (vectorNormalized [_hy, -_hx, _side]) vectorCrossProduct _along;
                    private _flat = vectorNormalized [_dir select 0, _dir select 1, 0];
                    _dir = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));
                    _at = [_at select 0, _at select 1, _zRear + (_zFront - _zRear) * _t + _rise];
                    _body setPosWorld _at;
                };
                // (a thing can only be turned where it is local: the machine it belongs to sets it down)
                ["acme_drag_setDown", [_body, _at, _dir, _up], _body] call CBA_fnc_targetEvent;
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
    if (!isNull _carrier) then {deleteVehicle _carrier;};
    if (!isNull _target) then {["acme_drag_stopped", [_unit, _target]] call CBA_fnc_localEvent;};
};
if (_tell) then {[_unit,"dragEnd",_released,objNull,objNull,_drop] call acme_sked_fnc_request;};
