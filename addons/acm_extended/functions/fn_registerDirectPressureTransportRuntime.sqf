/*
 * v1.4.1.2: Direct Pressure ends when its casualty is moved, or when its provider picks up anything.
 *
 * ("when you have direct pressure and use the Carry button in the medical menu it bugs out and the patient gets
 * attached to the person at the feet. direct pressure seems to cause a lot of glitches", mavis 2026-12-13.)
 * The pressure hold outlived the carry: its tick saw the provider "moving" and played its stand-up exit on him
 * over ACE's pick-up animation, so ACE attached the casualty to a provider who was no longer in the carry pose, and
 * the casualty lay at his feet. Now:
 *   - "acme_patient_moving" (acme_sked_fnc_moveStart: ACE drag/carry of the body, litter drag, lift, carrier, load
 *     into a vehicle) ends every hold on that casualty, on the provider's own machine. The same event already ends
 *     CPR and bagging (acme_sked_ace XEH_postInit.sqf).
 *   - ACE's drag or carry of anything by the provider ends his own hold (his hands are on the handle).
 *   - fn_directPressurePoseBusy.sqf: while a provider drags or carries, the hold never plays a pose on him, so no
 *     exit animation can cut into the carry.
 * Events only; nothing runs per frame. No network message of its own: the stop releases the claim as it always did.
 */
if (!hasInterface) exitWith {};
private _stopFor = {
    params ["_medic", "_why"];
    if (isNull _medic || {!local _medic}) exitWith {};
    if !((_medic getVariable ["ACME_DP_Active", false]) || {(_medic getVariable ["ACME_DP_ClaimPending", []]) isNotEqualTo []}) exitWith {};
    [true, _medic] call ACME_fnc_directPressureStop;
    [_why, 2, _medic] call ace_common_fnc_displayTextStructured;
};
missionNamespace setVariable ["ACME_DP_transportStop", _stopFor];

["acme_patient_moving", {
    params [["_patient", objNull]];
    if (isNull _patient) exitWith {};
    private _medic = call ACME_fnc_controlledProvider;
    if (isNull _medic || {!local _medic}) exitWith {};
    private _held = _medic getVariable ["ACME_DP_Patient", objNull];
    if (isNull _held) then {_held = (_medic getVariable ["ACME_DP_ClaimPending", []]) param [0, objNull];};
    if !(_held isEqualTo _patient) exitWith {};
    [_medic, "Direct pressure released: the casualty is being moved."] call ACME_DP_transportStop;
}] call CBA_fnc_addEventHandler;

{
    [_x, {
        params ["_unit"];
        if (isNull _unit || {!local _unit}) exitWith {};
        [_unit, "Direct pressure released."] call ACME_DP_transportStop;
    }] call CBA_fnc_addEventHandler;
} forEach ["ace_dragging_setupDrag", "ace_dragging_setupCarry"];
