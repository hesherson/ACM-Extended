#include "..\script_component.hpp"
/*
 * Tells the other machines what changed in a casualty's vital signs since it was sent last.
 * His own machine counts them every second and keeps them to itself; fnc_handleUnitVitals calls this every 10 to 20 s.
 * All of them used to go out each time, and a soldier who is well has hardly anything new to tell (B451).
 * Every two minutes they all go out, changed or not: other code sends some of them as well (an arrest, a heal, Zeus), and
 * what the others have then is not what was sent from here last.
 * ACME_fnc_setVarNet starts anew when he changes owner. The machine that loses him sends its last numbers (fnc_sendVitals).
 *
 * Arguments: 0: unit, local <OBJECT>
 * Returns: nothing
 * Example: [player] call ACM_core_fnc_syncVitals
 */
params ["_unit"];
private _all = CBA_missionTime >= (_unit getVariable [QGVAR(VitalsSentAllUntil), 0]);
if (_all) then {
    _unit setVariable [QGVAR(VitalsSentAllUntil), CBA_missionTime + (missionNamespace getVariable ["ACME_net_keepAliveSec", 120])];
};
{
    private _value = _unit getVariable _x;
    if (!isNil "_value") then {[_unit, _x, _value, _all] call ACME_fnc_setVarNet;};
} forEach [
    VAR_BLOOD_VOL, VAR_HEART_RATE, VAR_BLOOD_PRESS, VAR_SPO2, VAR_PERIPH_RES, VAR_PAIN_SUPP, VAR_PAIN,
    QEGVAR(circulation,Blood_Volume), QEGVAR(circulation,Plasma_Volume), QEGVAR(circulation,Saline_Volume),
    QEGVAR(circulation,Platelet_Count), QEGVAR(circulation,Calcium_Count), QEGVAR(circulation,Overload_Volume),
    QEGVAR(circulation,TransfusedBlood_Volume), QEGVAR(circulation,HemolyticReaction_Volume),
    QEGVAR(breathing,RespirationRate), "ACME_circulatingVolume", "ACME_resp_neuralRR"
];
