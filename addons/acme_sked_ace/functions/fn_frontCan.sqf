params ["_actor","_target"];
if (isNull _target || {([_actor, _target] call acme_sked_fnc_reach) > 3} || {_target isKindOf "CAManBase"}) exitWith {false};
// The SKED uses ACE Carry. Reject stale frontLift requests on the server too.
if (typeOf _target in ["ACME_SKED_Pack","ACME_SKED_Rolled","ACME_SKED_Open","ACME_SKED_Wrapped"]) exitWith {false};
private _litter = getText (configOf _target >> "acmeLitterOpen") != "";
private _case = typeOf _target == "ACME_WheelCase";
private _portable = _target getVariable ["ace_dragging_canCarry",getNumber (configOf _target >> "ace_dragging_canCarry") == 1];
(_litter || {_case} || {_portable && {getMass _target <= 75}})
&& {!_case || {((_target getVariable ["acme_caseStage",0]) == 0 || {isNull (_target getVariable ["acme_caseCarrier",objNull])}) && {serverTime >= (_target getVariable ["acme_caseBusyUntil",-1])}}}
&& {[_actor,_target,true] call acme_sked_fnc_dragCan}
