// A handle claim leaves both the provider's movement and camera under player control.
params ["_unit", "_litter", "_mode", ["_side", -1]];
if (!local _unit) exitWith {};
if !((_unit getVariable ["acme_sked_bearing", objNull]) isEqualTo _litter) exitWith {};
if (_mode == "side") then {
    // At his side of the SKED, beside the middle of its side, facing its head: it is lifted from where it lies, and
    // carried there at his side (fn_srvLift.sqf).
    private _handles = (getArray (configOf _litter >> "acmeLitterHandles")) apply {_litter selectionPosition [_x, "Memory"]};
    if (_side in [0, 1] && {count _handles == 4}) then {
        private _mid = ((_handles select _side) vectorAdd (_handles select (_side + 2))) vectorMultiply 0.5;
        private _spot = _litter modelToWorld [(_mid select 0) + ([-0.42, 0.42] select ((_mid select 0) > 0)), _mid select 1, 0];
        if (_unit distance2D _spot < 3.2) then {
            _unit setPosASL [_spot select 0, _spot select 1, (getPosASL _unit) select 2];
            _unit setDir getDir _litter;
        };
    };
    if (hasInterface && {_unit isEqualTo player} && {isNull ((_litter getVariable ["acme_sked_bearers", []]) param [1 - _side, objNull])}) then {
        ["Holding the side. A second person takes the other side to lift it."] call ace_common_fnc_displayTextStructured;
    };
};
if (_mode == "lead" && {currentWeapon _unit != ""}) then {_unit action ["SwitchWeapon", _unit, _unit, 299]};
_unit setVariable ["acme_sked_leading",_mode == "lead"];
if (_mode != "lead") then {[_unit,"acme_sked",true] call acme_sked_fnc_dragPace;};
[_unit, "blockSprint", "acme_sked", _mode == "lead"] call ace_common_fnc_statusEffect_set;
[_unit, "forceWalk", "acme_sked", _mode == "lead"] call ace_common_fnc_statusEffect_set;
if ((_unit getVariable ["acme_sked_bearerWatch", -1]) >= 0) exitWith {};
private _watch = [{
    params ["_args", "_id"];
    _args params ["_unit", "_litter"];
    if (!local _unit || {!alive _unit} || {isNull _litter} || {!((_unit getVariable ["acme_sked_bearing", objNull]) isEqualTo _litter)}) exitWith {
        [_id] call CBA_fnc_removePerFrameHandler;
        _unit setVariable ["acme_sked_bearerWatch", nil];
    };
    if (_unit getVariable ["acme_sked_leading",false]) then {[_unit,"acme_sked"] call acme_sked_fnc_dragPace;};
    // he walked away from it, or took something else up with ACE: he lets go
    // (or climbs, or gets into a vehicle: B435)
    if (_unit distance _litter > 3.5 || {_unit getVariable ["ace_dragging_isDragging", false]} || {_unit getVariable ["ace_dragging_isCarrying", false]}
        || {!isNull objectParent _unit} || {[_unit] call acme_sked_fnc_dragClimbing}) then {
        [_unit, "letGo"] call acme_sked_fnc_request;
    };
}, 0.1, [_unit, _litter]] call CBA_fnc_addPerFrameHandler;
_unit setVariable ["acme_sked_bearerWatch", _watch];
