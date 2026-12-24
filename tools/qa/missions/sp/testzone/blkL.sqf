// Block L (2026-12-24): adenosine IV push with the flush rule on is held in the line, and the Narc Box flush delivers it.
private _pat = (createGroup west) createUnit ["B_Soldier_F", player modelToWorld [0, 1.2, 0], [], 0, "CAN_COLLIDE"];
_pat disableAI "ALL"; sleep 2;
(format ["L flush rule %1, flush meds %2", missionNamespace getVariable ["ACME_flushReqEnabled", "nil"], missionNamespace getVariable ["ACME_flushReqMeds", "nil"]]) call TQ_log;
[player, _pat, "leftarm", 1, true, true, 0] call ACM_circulation_fnc_setIV; sleep 2;
private _hasIV = [_pat, "leftarm", 0, 0] call ACM_circulation_fnc_hasIV;
["L_iv", _hasIV, str (_pat getVariable ["ACM_circulation_IV_Placement", []])] call TQ_check;
private _meds = {
    private _r = []; {if ("adenosine" in toLowerANSI (_x select 0)) then {_r pushBack _x}} forEach (_pat getVariable ["ace_medical_medications", []]); _r
};
private _hr0 = _pat getVariable ["ace_medical_heartRate", -1];
[player, _pat, "leftarm", [["Adenosine_IV", 6, true, "Adenosine", 5]], "administer", 0] call ACME_fnc_medicationRequest;
sleep 3;
private _pend = _pat getVariable ["ACME_pendingFlush", []];
(format ["L after push: pending %1, adenosine records %2, HR %3", _pend, count (call _meds), _pat getVariable ["ace_medical_heartRate", -1]]) call TQ_log;
["L_held", (count _pend) == 1 && {(count (call _meds)) == 0}, "push is parked in the line until flushed"] call TQ_check;
private _n0 = [player, "ACME_SalineFlush_10"] call ACME_fnc_itemCount;
// The Body Map flow: open the Narc Box on the patient, arm Flush 10 mL, click the left arm IV site.
ACME_infusion_pendingContext = nil; [10] call ACME_fnc_skOpenDraw;
[{!isNull findDisplay 84000}, 10] call TQ_wait; sleep 1;
private _d = findDisplay 84000;
_d setVariable ["ACME_SK_ReturnPatient", _pat];
uiNamespace setVariable ["ACME_SK_View", "body"]; call ACME_fnc_skSetView; sleep 1;
[_d displayCtrl 84159] call ACME_fnc_skToggleFlush; sleep 0.5;
uiNamespace setVariable ["ACME_SK_SiteIdx", 0];
["leftarm"] call ACME_fnc_skFlushSite;
sleep 4;
private _rec = call _meds;
private _pend2 = _pat getVariable ["ACME_pendingFlush", []];
(format ["L after flush: pending %1, adenosine records %2, flushes %3 -> %4, HR %5 -> %6", _pend2, _rec, _n0, [player, "ACME_SalineFlush_10"] call ACME_fnc_itemCount, _hr0, _pat getVariable ["ace_medical_heartRate", -1]]) call TQ_log;
["L_delivered", (count _pend2) == 0 && {(count _rec) >= 1}, "adenosine reached the patient"] call TQ_check;
["L_spent", ([player, "ACME_SalineFlush_10"] call ACME_fnc_itemCount) == _n0 - 1, "one flush used"] call TQ_check;
sleep 6;
(format ["L 10 s later: HR %1, records %2", _pat getVariable ["ace_medical_heartRate", -1], call _meds]) call TQ_log;
closeDialog 2; (findDisplay 84000) closeDisplay 2;
"L"
