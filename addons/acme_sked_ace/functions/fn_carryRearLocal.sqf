/*
 * Where the second rescuer is local: he has the foot end of a litter that another rescuer drags by its head end
 * (the Talon). He walks by himself; the litter is laid between the two on the first rescuer's machine
 * (fn_dragLocal.sqf), and the rubber band (fn_carryBand.sqf) holds him to the first one's pace. He lets go
 * when he is told to, when either of them cannot go on, or when they are torn 1.6 m apart (B443c: 0.9 m until then,
 * which network delay alone used up at a walk, and he was dropped).
 * Arguments: 0: rescuer, 1: litter.
 */
params ["_unit", "_litter"];
if (!local _unit || {isNull _litter}) exitWith {};
if ((_unit getVariable ["acme_carry_litter", objNull]) isNotEqualTo _litter) exitWith {
    // (a frame later: fn_request.sqf sends nothing from inside a remote call)
    [{_this call acme_sked_fnc_request}, [_unit, "carryRearEnd"]] call CBA_fnc_execNextFrame;
};
if (isNil {_unit getVariable "acme_carry_pfh"}) then {[_unit] call acme_sked_fnc_handsTaken;} else {[_unit, false] call acme_sked_fnc_carryRearStop;};
[_unit, "forceWalk", "acme_carry", true] call ace_common_fnc_statusEffect_set;
[_unit, "blockSprint", "acme_carry", true] call ace_common_fnc_statusEffect_set;
[_unit, true] call acme_sked_fnc_onFeet;
private _pfh = [{
    params ["_args"];
    _args params ["_unit", "_litter"];
    private _lead = if (isNull _litter) then {objNull} else {_litter getVariable ["acme_drag_by", objNull]};
    if (isNull _unit || {!alive _unit} || {!local _unit} || {_unit getVariable ["ACE_isUnconscious", false]} || {!isNull objectParent _unit}
        || {isNull _lead} || {!alive _lead}
        || {(_litter getVariable ["acme_carry_rear", objNull]) isNotEqualTo _unit}
        || {_unit getVariable ["ace_dragging_isDragging", false]} || {_unit getVariable ["ace_dragging_isCarrying", false]}
        || {[_unit] call acme_sked_fnc_dragClimbing} || {[_unit] call acme_sked_fnc_tooDeep}
        // (his end is held at a share of his eye height: lying prone he would hold it on the ground)
        || {!([_unit] call acme_sked_fnc_onFeet)}) exitWith {
        [_unit, true] call acme_sked_fnc_carryRearStop;
    };
    // B443c: once the litter lies level between them he rides at the foot end, on what carries it on the first one's
    // machine (the drag's carrier: there the litter trails behind the first one as a trailer does, and he with it), and
    // steps as he is carried ("doesn't allow us to drag him in unison", 2026-12-13). Tilted far (a slope, an end raised
    // or lowered) he walks by himself again. Off: acme_sked_bearerLock false.
    private _logic = attachedTo _litter;
    private _rode = !isNull _logic && {(attachedTo _unit) isEqualTo _logic};
    if (missionNamespace getVariable ["acme_sked_bearerLock", true] && {!isNull _logic} && {_logic getVariable ["acme_drag_carrier", false]}) then {
        private _tilt = abs ((vectorDirVisual _litter) select 2);
        if (!_rode && {_tilt < 0.09} && {isNull attachedTo _unit}) then {
            private _off = _logic worldToModelVisual (ASLToAGL getPosASLVisual _unit);
            private _rel = (getDirVisual _unit) - (getDirVisual _logic);
            _unit attachTo [_logic, _off];
            _unit setDir _rel;
            _unit setVariable ["acme_carry_step", ["", getPosASLVisual _logic, diag_tickTime]];
            // (he is carried along now: no band holds him to the other's pace)
            [_unit] call acme_sked_fnc_carryBandEnd;
            _rode = true;
        };
        if (_rode && {_tilt > 0.17}) then {
            detach _unit;
            _unit setVariable ["acme_carry_step", nil];
            if (stance _unit != "PRONE") then {_unit playMoveNow "AmovPercMstpSnonWnonDnon";};
            _rode = false;
        };
        // (his feet stay on what is under him: the carrier rises to carry height, or the ground falls away. Fixed
        // again where he stands at most twice a second, and only when he is off by more than 5 cm)
        if (_rode && {diag_tickTime > (_unit getVariable ["acme_carry_floor", 0])}) then {
            private _h = (getPosVisual _unit) select 2;
            if (abs _h > 0.05) then {
                _unit setVariable ["acme_carry_floor", diag_tickTime + 0.5];
                private _rel = (getDirVisual _unit) - (getDirVisual _logic);
                // (half of it at a time: where he is drawn lags one attach behind, x11c: a full step overshot)
                private _off = _logic worldToModelVisual ((ASLToAGL getPosASLVisual _unit) vectorAdd [0, 0, -0.5 * _h]);
                _unit attachTo [_logic, _off];
                _unit setDir _rel;
            };
        };
        if (_rode) then {
            (_unit getVariable ["acme_carry_step", ["", getPosASLVisual _logic, diag_tickTime]]) params ["_was", "_from", "_at"];
            if (diag_tickTime - _at >= 0.2) then {
                private _v = _unit vectorWorldToModelVisual (((getPosASLVisual _logic) vectorDiff _from) vectorMultiply (1 / (diag_tickTime - _at)));
                private _step = if (vectorMagnitude _v < 0.6) then {"AmovPercMstpSnonWnonDnon"} else {
                    if (abs (_v select 1) >= abs (_v select 0)) then {["AmovPercMwlkSnonWnonDb", "AmovPercMwlkSnonWnonDf"] select ((_v select 1) > 0)}
                    else {["AmovPercMwlkSnonWnonDl", "AmovPercMwlkSnonWnonDr"] select ((_v select 0) > 0)}
                };
                if (_step != _was && {stance _unit != "PRONE"}) then {_unit playMoveNow _step;};
                _unit setVariable ["acme_carry_step", [_step, getPosASLVisual _logic, diag_tickTime]];
            };
        };
    };
    [_unit] call acme_sked_fnc_updateDragGrip;
    if (_rode) exitWith {};
    [_unit, "acme_carry"] call acme_sked_fnc_dragPace;
    private _stretch = [_unit, _lead, _litter, false] call acme_sked_fnc_carryBand;
    if (_stretch > 1.6 || {_stretch < -2.0}) then {[_unit, true] call acme_sked_fnc_carryRearStop;};
}, 0, [_unit, _litter]] call CBA_fnc_addPerFrameHandler;
_unit setVariable ["acme_carry_pfh", _pfh];
// (his right click sets the litter down for both, XEH_postInit.sqf and fn_request.sqf "carryRearDown")
if (_unit isEqualTo (call ace_common_fnc_player)) then {["", "Set down"] call ace_interaction_fnc_showMouseHint;};
