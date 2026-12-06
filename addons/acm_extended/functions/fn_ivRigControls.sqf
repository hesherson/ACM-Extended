// One placement session can lay several independent spans. RMB abandons only
// the unfastened end. MMB leaves the controls and releases the mouse handlers.
params ["_unit"];
private _display = findDisplay 46;
if (isNull _display || {!isNil "ACME_ivRigControl"}) exitWith {};
if (currentWeapon _unit != "") then {[_unit] call ace_weaponselect_fnc_putWeaponAway;};
private _marker = createSimpleObject ["acm_extended\models\cord_aim.p3d",eyePos _unit,true];
_marker hideObject true;
ACME_ivRigControl = [_unit,_display,false,_marker];
["Set anchor point","Stop setting line","Exit"] call ace_interaction_fnc_showMouseHint;
private _down = _display displayAddEventHandler ["MouseButtonDown",{
    params ["","_button"];
    if (isNil "ACME_ivRigControl" || {!(_button in [0,1,2])}) exitWith {false};
    private _unit = ACME_ivRigControl select 0;
    switch (_button) do {
        case 0: {
            private _mode = ["finish","start"] select (isNull (_unit getVariable ["ACME_ivRigPending",objNull]));
            [_mode,_unit] call ACME_fnc_ivRigAim;
        };
        case 1: {["ACME_ivRigCommand",["cancel",_unit]] call CBA_fnc_serverEvent;};
        case 2: {ACME_ivRigControl set [2,true];};
    };
    true
}];
[{
    params ["_args","_pfh"];
    _args params ["_unit","_display","_down"];
    if (!(ACME_ivRigControl param [2,false]) && {!isNull _display} && {alive _unit}
        && {_unit isEqualTo (call ACME_fnc_controlledProvider)} && {isNull objectParent _unit}
        && {!(_unit getVariable ["ACE_isUnconscious",false])} && {isNull findDisplay 49}
        && {missionNamespace getVariable ["ACME_sys_hang",true]}) exitWith {
        private _point = ["preview",_unit] call ACME_fnc_ivRigAim;
        private _marker = ACME_ivRigControl#3;
        if (_point isNotEqualTo []) then {_marker setPosWorld _point;};
        _marker hideObject (_point isEqualTo []);
    };
    deleteVehicle (ACME_ivRigControl#3);
    if (!isNull _display) then {_display displayRemoveEventHandler ["MouseButtonDown",_down];};
    ["ACME_ivRigCommand",["cancel",_unit]] call CBA_fnc_serverEvent;
    [] call ace_interaction_fnc_hideMouseHint;
    ACME_ivRigControl = nil;
    [_pfh] call CBA_fnc_removePerFrameHandler;
},0,[_unit,_display,_down]] call CBA_fnc_addPerFrameHandler;
