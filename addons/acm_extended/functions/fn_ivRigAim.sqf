params ["_mode","_unit"];
if (_mode in ["cancel","remove"]) exitWith {};
private _from = eyePos _unit;
private _to = _from vectorAdd ((getCameraViewDirection _unit) vectorMultiply (getNumber (configFile >> "CfgVehicles" >> "ACME_IVRigAnchor" >> "ACME_placementReach")));
private _hit = [_from,_to,_unit] call ACME_fnc_ivRigSurface;
if (_mode == "preview") exitWith {
    if (_hit isEqualTo []) exitWith {[]};
    private _pos = (_hit#0) vectorAdd ((_hit#1) vectorMultiply 0.045);
    private _pin = _unit getVariable ["ACME_ivRigPending",objNull];
    if (!isNull _pin && {([getPosWorld _pin,_pos] call ACME_fnc_ivRigLayout) isEqualTo []}) exitWith {[]};
    _pos
};
if (_hit isEqualTo []) exitWith {["Aim at a hard surface within reach.",2] call ace_common_fnc_displayTextStructured;};
["ACME_ivRigCommand",[_mode,_unit,_hit select 0,_hit select 1]] call CBA_fnc_serverEvent;
