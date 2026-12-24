/*
 * v1.4.1.2: bagging and every other airway procedure never run at the same time.
 *
 * ("ensure that while EITHER someone is bagging the patient OR someone tries to intubate, that neither of those
 * things can coexist at the same time and it gives a dialog as to why. you cannot bag while you tube, and same goes
 * to any other airway maneuver", mavis 2026-12-13.)
 *
 * Modes:
 *   ["check", medic, patient, class]  -> the reason this action cannot start now, or "" when it can. Called where an
 *                                         action is clicked (core fnc_treatment.sqf) and where bagging starts
 *                                         (breathing fnc_useBVM.sqf). The caller shows the reason and starts nothing.
 *   ["mark", medic, patient, label, seconds] -> this provider works on the airway: one public value on the casualty,
 *                                         ACME_airwayWork = [provider, label, until (serverTime)], so a medic on
 *                                         another machine is refused while it lasts. seconds < 0 clears it (only the
 *                                         provider who set it). Sent once when the work starts and once when it ends.
 *   ["isAirway", class] / ["isBVM", class] -> the action lists; ["label", class] / ["seconds", class] -> its name
 *                                         and how long its mark lasts. ACE's start, done and failed events
 *                                         set and clear a short action's mark (fn_registerAirwayConflictRuntime.sqf).
 * The work mark is ignored once its time is over, its provider is gone, down or more than 5 m away, so a crash or a
 * disconnect never locks the airway.
 */
params [["_mode", "", [""]], ["_a", objNull], ["_b", objNull], ["_c", ""], ["_d", 0]];

// every airway procedure that cannot happen while somebody bags (the mask is on the face, the hands are on it)
private _airway = [
    "headturn", "beginheadtiltchinlift", "recoveryposition",
    "usesuctionbag", "useaccuvac",
    "insertopa", "insertnpa", "insertigel", "removeopa", "removenpa", "removeigel",
    "establishsurgicalairway",
    "acme_intubatestart", "acme_extubate", "acme_openairwayview",
    "acme_applynrb", "acme_removenrb"
];
private _bvm = ["usebvm", "usebvm_oxygen", "usebvm_vehicleoxygen", "usebvm_portableoxygen"];

switch (_mode) do {
    case "label": {
        private _cfg = configFile >> "ace_medical_treatment_actions" >> _a;
        private _dn = getText (_cfg >> "displayName");
        if ((_dn select [0, 1]) == "$") then {_dn = localize (_dn select [1]);};
        if (_dn == "") then {_dn = "airway"};
        _dn
    };
    case "seconds": {
        // the action's own time (ACE treatmentTime: a number, or the name of a setting), plus a moment
        private _cfg = configFile >> "ace_medical_treatment_actions" >> _a >> "treatmentTime";
        private _t = 10;
        if (isNumber _cfg) then {_t = getNumber _cfg;} else {
            if (isText _cfg) then {
                private _v = missionNamespace getVariable [getText _cfg, 10];
                if (_v isEqualType 0) then {_t = _v;};
            };
        };
        ((_t + 1) max 1) min 30
    };
    case "isAirway": {(toLowerANSI _a) in _airway};
    case "isBVM": {(toLowerANSI _a) in _bvm};
    case "mark": {
        private _medic = _a;
        private _patient = _b;
        if (isNull _medic || {isNull _patient} || {!local _medic}) exitWith {};
        if (_d < 0) exitWith {
            private _work = _patient getVariable ["ACME_airwayWork", []];
            if ((_work param [0, objNull]) isEqualTo _medic && {(_c == "") || {(_work param [1, ""]) == _c}}) then {
                _patient setVariable ["ACME_airwayWork", nil, true];
            };
        };
        _patient setVariable ["ACME_airwayWork", [_medic, _c, serverTime + _d], true];
    };
    case "check": {
        private _medic = _a;
        private _patient = _b;
        private _class = toLowerANSI _c;
        if (isNull _medic || {isNull _patient}) exitWith {""};
        private _name = {
            params ["_unit"];
            if (_unit isEqualTo _medic) then {"You are"} else {format ["%1 is", [_unit, false, true] call ace_common_fnc_getName]}
        };
        if (_class in _airway) exitWith {
            // hand bagging only: the ventilator has its own connect and disconnect steps
            private _bagger = _patient getVariable ["ACM_breathing_BVM_Medic", objNull];
            if ([_patient, false] call ACM_core_fnc_bvmActive) exitWith {
                private _who = _patient getVariable ["ACM_breathing_BVM_provider", _bagger];
                if (isNull _who || {_who isEqualTo _patient}) then {_who = _bagger;};
                if (isNull _who) then {"Someone is bagging this casualty. Stop bagging before any other airway procedure."}
                else {format ["%1 bagging this casualty. Stop bagging before any other airway procedure.", [_who] call _name]};
            };
            private _work = _patient getVariable ["ACME_airwayWork", []];
            _work params [["_by", objNull, [objNull]], ["_label", "", [""]], ["_until", -1, [0]]];
            if (!isNull _by && {!(_by isEqualTo _medic)} && {serverTime < _until} && {alive _by}
                && {[_by] call ace_common_fnc_isAwake} && {(_by distance _patient) <= 5}) exitWith {
                format ["%1 already working on the airway (%2). Wait until they finish.", [_by] call _name, _label]
            };
            ""
        };
        if (_class in _bvm) exitWith {
            private _work = _patient getVariable ["ACME_airwayWork", []];
            _work params [["_by", objNull, [objNull]], ["_label", "", [""]], ["_until", -1, [0]]];
            if (!isNull _by && {serverTime < _until} && {alive _by}
                && {[_by] call ace_common_fnc_isAwake} && {(_by distance _patient) <= 5}) exitWith {
                format ["%1 working on the airway (%2). You cannot bag until that is finished.", [_by] call _name, _label]
            };
            if (_patient getVariable ["ACM_airway_SurgicalAirway_InProgress", false]) exitWith {
                "A surgical airway is in progress. You cannot bag until it is finished."
            };
            if (_patient getVariable ["ACM_airway_HeadTilt_State", false]) exitWith {
                private _session = _patient getVariable ["ACM_airway_HeadTilt_State_Session", []];
                private _by = _session param [0, objNull];
                if (_by isEqualType objNull && {!isNull _by}) then {
                    format ["%1 holding a head tilt chin lift. Release it before bagging.", [_by] call _name]
                } else {"A head tilt chin lift is being held. Release it before bagging."};
            };
            ""
        };
        ""
    };
    default {""};
};
