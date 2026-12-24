/* 2026-12-15 Measure Respirations quality note (Check Breathing merged into it, mavis).
 * Returns the breathing-quality reading Check Breathing used to give: [hint text, short log text].
 * Same decision table as breathing/functions/fnc_checkBreathingLocal.sqf (ventilator, Cheyne-Stokes, ACM's switch).
 * Runs on the medic's machine: every value read here is a replicated patient variable or a function over them
 * (fn_respirationRate already reads the same set there). Read-only, no network traffic.
 */
params [["_patient", objNull, [objNull]]];
if (isNull _patient) exitWith {["", ""]};
private _lz = {
    params ["_k"];
    private _c = if (isNil "ACME_fnc_clinTerm") then {""} else {[_k] call ACME_fnc_clinTerm};
    if (_c isNotEqualTo "") exitWith {_c};
    localize _k
};
if ((missionNamespace getVariable ["ACME_sys_vent", true]) && {_patient getVariable ["ACME_vent_driving", false]} && {alive _patient}) exitWith {
    private _vte = (_patient getVariable ["ACME_vent_vte", 0]) max 0;
    private _mv = (_patient getVariable ["ACME_vent_mvDelivered", 0]) max 0;
    if (_vte < 50 || {_mv < 0.2}) then {
        ["Patient is mechanically ventilated; effective exhaled tidal volume is minimal.", "Ventilated, minimal tidal volume"]
    } else {
        [format ["Patient is mechanically ventilated with approximately %1 mL exhaled tidal volume.", round _vte],
            format ["Ventilated, VTe %1 mL", round _vte]]
    }
};
if ((_patient getVariable ["ACME_cs_active", false]) && {alive _patient}) exitWith {
    ["Breathing is irregular in rate and depth.", "Irregular rate and depth"]
};
private _hintKey = "STR_ACM_Breathing_CheckBreathing_Normal";
private _logKey = "STR_ACM_Breathing_CheckBreathing_Normal_Short";
// The same rate Measure Respirations counts: none in arrest or paralysis unless he is bagged, so the words can never
// contradict the number beside them (2026-12-24).
private _rr = [_patient] call ACME_fnc_respirationRate;
private _pneumothorax = (_patient getVariable ["ACM_breathing_Pneumothorax_State", 0]) > 0;
private _arrest = _rr < 1
    || {!alive _patient}
    || {_patient getVariable ["ACM_breathing_TensionPneumothorax_State", false]}
    || {(_patient getVariable ["ACM_breathing_Hemothorax_Fluid", 0]) > 1.4};
private _airwayBlocked = ([_patient] call ACM_airway_fnc_getAirwayState) == 0;
private _airwayCollapsed = (_patient getVariable ["ACM_airway_AirwayCollapse_State", 0]) > 0;
private _reflex = _patient getVariable ["ACM_airway_AirwayReflex_State", false];
private _inflamed = (_patient getVariable ["ACM_CBRN_AirwayInflammation", 0]) > 15;
private _lungDamage = (_patient getVariable ["ACM_CBRN_LungTissueDamage", 0]) > 20;
private _maneuver = (_patient getVariable ["ACM_airway_RecoveryPosition_State", false])
    || {_patient getVariable ["ACM_airway_HeadTilt_State", false]};
private _oral = _patient getVariable ["ACM_airway_AirwayItem_Oral", ""];
private _adjunct = (_oral == "OPA") || {(_patient getVariable ["ACM_airway_AirwayItem_Nasal", ""]) == "NPA"} || {_maneuver};
private _secure = (_oral == "SGA") || {_maneuver};
// ACM's precedence, unchanged (see fnc_checkBreathingLocal.sqf).
switch (true) do {
    case (_arrest || _airwayBlocked): {
        _hintKey = "STR_ACM_Breathing_CheckBreathing_None";
        _logKey = "STR_ACM_Breathing_CheckBreathing_None_Short";
    };
    case (_pneumothorax || _airwayCollapsed && !_secure || !_secure && !_reflex && !_adjunct || _inflamed || _lungDamage): {
        _hintKey = "STR_ACM_Breathing_CheckBreathing_Shallow";
        _logKey = "STR_ACM_Breathing_CheckBreathing_Shallow_Short";
        if (_rr < 15.9) then {
            _hintKey = "STR_ACM_Breathing_CheckBreathing_ShallowSlow";
            _logKey = "STR_ACM_Breathing_CheckBreathing_ShallowSlow_Short";
        } else {
            if (_rr > 22) then {
                _hintKey = "STR_ACM_Breathing_CheckBreathing_ShallowRapid";
                _logKey = "STR_ACM_Breathing_CheckBreathing_ShallowRapid_Short";
            };
        };
    };
    case (_rr < 15.9): {
        _hintKey = "STR_ACM_Breathing_CheckBreathing_Slow";
        _logKey = "STR_ACM_Breathing_CheckBreathing_Slow_Short";
    };
    case (_rr > 22): {
        _hintKey = "STR_ACM_Breathing_CheckBreathing_Rapid";
        _logKey = "STR_ACM_Breathing_CheckBreathing_Rapid_Short";
    };
    default {};
};
[[_hintKey] call _lz, [_logKey] call _lz]
