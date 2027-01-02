/* Called in the owner's unscheduled dispatcher. Keep the exact native event
   contract/listeners, then verify only this puncture's site within the same call. */
params ["_medic", "_patient", "_bodyPart", "_type", "_site", "_epoch", ["_receipt", []], ["_refused", [], [[]]], ["_log", [], [[]]]];
// The owner found the site taken and answers here, on the medic's own machine: [donor, item, vehicle].
if (_refused isNotEqualTo []) exitWith {
    _refused params [["_donor", objNull, [objNull]], ["_item", "", [""]], ["_vehicle", objNull, [objNull]]];
    if (_item != "") then {
        if (!isNull _vehicle) then {
            _vehicle addItemCargoGlobal [_item, 1];
        } else {
            if (!isNull _donor) then {[_donor, _item] call ace_common_fnc_addToInventory;};
        };
    };
    [format ["There was already an %1 at this site. Yours was not placed and is returned.",
        ["IV", "IO"] select (_type in [3,4])], 3, _medic] call ace_common_fnc_displayTextStructured;
};
if (isNull _patient || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}) exitWith {
    if (_receipt isNotEqualTo []) then {["ACME_supplySettle", [_receipt, true], parseNumber ((_receipt param [3, "0"]) splitString ":" select 0)] call CBA_fnc_ownerEvent;};
};
if (!local _patient) exitWith {[_patient, "ivSite", _this] call ACME_fnc_ownerDispatch;};
if !(_bodyPart in ["head","body","leftarm","rightarm","leftleg","rightleg"]
    && {!(_bodyPart == "head" && {_site == 2})}
    && {_site in [0,1,2]} && {_type in [0,1,2,5,6]}) exitWith {
    if (_receipt isNotEqualTo []) then {["ACME_supplySettle", [_receipt, true], parseNumber ((_receipt param [3, "0"]) splitString ":" select 0)] call CBA_fnc_ownerEvent;};
};
// Two medics can seat a catheter in the same vein before either sees the other's. The first one stays.
if (_type > 0 && {[_patient, _bodyPart, 0, _site] call ACM_circulation_fnc_hasIV}) exitWith {
    private _item = "";
    if (_receipt isNotEqualTo []) then {
        ["ACME_supplySettle", [_receipt, true], parseNumber ((_receipt param [3, "0"]) splitString ":" select 0)] call CBA_fnc_ownerEvent;
    } else {
        // paid for at the puncture, so there is no open receipt to refund
        _item = ["", "ACME_IV_16g", "ACME_IV_14g", "", "", "ACME_IV_18g", "ACME_IV_20g"] select _type;
    };
    [_medic, "ivSite", [_medic, _patient, _bodyPart, _type, _site, _epoch, [], [_medic, _item]]] call ACME_fnc_ownerDispatch;

    // The second medic's hub mark and leak flag follow right behind this request and replace the first one's, with
    // the steps already finished on that hub. Put the first ones back once they have arrived.
    private _markPart = if (_bodyPart == "head") then {"ej"} else {_bodyPart};
    private _markSite = (if (_bodyPart == "head") then {["left", "right", ""]} else {["upper", "middle", "lower"]}) select _site;
    private _hub = ((_patient getVariable ["ACME_IV_Marks", []]) select {
        (_x param [4, ""]) == "hub" && {toLower (_x param [0, ""]) == _markPart} && {toLower (_x param [10, ""]) == _markSite}
    }) param [0, []];
    private _leakKey = format ["ACME_ivCompromised_%1_%2", _bodyPart, _site];
    [{
        params ["_patient", "_bodyPart", "_site", "_epoch", "_hub", "_leakKey", "_leak"];
        if (isNull _patient || {!local _patient} || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}
            || {!([_patient, _bodyPart, 0, _site] call ACM_circulation_fnc_hasIV)}) exitWith {};
        if !((_patient getVariable [_leakKey, false]) isEqualTo _leak) then {
            if (_leak) then {_patient setVariable [_leakKey, true, true];} else {_patient setVariable [_leakKey, nil, true];};
        };
        private _marks = +(_patient getVariable ["ACME_IV_Marks", []]);
        if (_hub isEqualTo [] || {(_marks findIf {(_x param [14, ""]) == (_hub param [14, ""])}) >= 0}) exitWith {};
        private _at = _marks findIf {(_x param [4, ""]) == "hub" && {(_x param [0, ""]) == (_hub select 0)} && {(_x param [10, ""]) == (_hub select 10)}};
        if (_at < 0) exitWith {};
        _marks set [_at, _hub];
        _patient setVariable ["ACME_IV_Marks", _marks, true];
        _patient setVariable ["ACME_IV_MarkVer", (_patient getVariable ["ACME_IV_MarkVer", 0]) + 1, true];
    }, [_patient, _bodyPart, _site, _epoch, +_hub, _leakKey, _patient getVariable [_leakKey, false]], 1] call CBA_fnc_waitAndExecute;
};
["ACM_circulation_setIVLocal", [_medic, _patient, _bodyPart, _type, true, _site]] call CBA_fnc_localEvent;
if (_type > 0) then {[_patient, _bodyPart, _site, _type, [], _epoch] call ACME_fnc_ivEnforceSite;};
if (_log isNotEqualTo []) then {_log call ace_medical_treatment_fnc_addToLog;};

if (_receipt isNotEqualTo []) then {["ACME_supplySettle", [_receipt, false], parseNumber ((_receipt param [3, "0"]) splitString ":" select 0)] call CBA_fnc_ownerEvent;};
