// Both views share a display. Keep the live pointer and the current preparation.
private _body = (uiNamespace getVariable ["ACME_SK_View","syringe"]) == "body";
if (isNull findDisplay 84000 || {((findDisplay 84000) getVariable ["ACME_SK_Return",[]]) isNotEqualTo []}) exitWith {};
[["right","left"] select _body] call ACME_fnc_skPageNavigate;
