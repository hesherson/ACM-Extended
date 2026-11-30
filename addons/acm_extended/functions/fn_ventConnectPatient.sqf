/* Reserve one device before any patient state or provider inventory changes. */
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_interface", "INVASIVE", [""]]];
if (isNull _medic || {!local _medic} || {isNull _patient}) exitWith {false};
if !([_medic, "ventilator"] call ACME_fnc_procedureAllowed) exitWith {false};
if !([_patient, _interface] call ACME_fnc_ventCanAttach) exitWith {
    private _reason = if (_interface == "MASK") then {"CPAP requires an awake, spontaneously breathing patient with a free mask interface."} else {"Check for an i-gel, cuffed ET tube or established surgical airway and move the patient out of recovery position."};
    [_reason, 3] call ace_common_fnc_displayTextStructured;
    false
};
[{ace_medical_gui_pendingReopen = false;}, []] call CBA_fnc_execNextFrame;
["ACME_ventCustodyRequest", ["attach", _medic, _patient, _interface]] call CBA_fnc_serverEvent;
true
