/* The panel button uses the same patient-scoped pairing action as the medical menu. */
params ["_ls"];
if (isNull _ls) exitWith {};
if (!isNull (_ls getVariable ["acme_tempusls_link",objNull])) exitWith {["Already paired with the Tempus Pro.",2] call ace_common_fnc_displayTextStructured;};
private _patient = _ls getVariable ["acme_tempusls_pat",objNull];
if (isNil "ACME_fnc_equipmentMonitorAction" || {!([ACE_player,_patient,"ls","pair",true,_ls] call ACME_fnc_equipmentMonitorAction)}) then {
    ["To pair: a switched-on Tempus Pro on the same patient, within 2 m of the LS.",2] call ace_common_fnc_displayTextStructured;
};
