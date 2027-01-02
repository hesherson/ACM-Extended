/* Only the IV display owns these controls and the lock. They are never saved
   in the patient, the IV view journal, or the eFAST chest session. */
disableSerialization;
params ["_d"];
if ((uiNamespace getVariable ["ACME_IV_InsSite",""]) in ["usneck","uslimb"]) then {
    [_d] call ACME_fnc_ivUSCancel;
};
_d setVariable ["ACME_IV_USChoice",""];
_d setVariable ["ACME_IV_USRisk",[]];
_d setVariable ["ACME_IV_USLock",[]];
_d setVariable ["ACME_IV_USNeedle",[]];
_d setVariable ["ACME_IV_USTip",[]];
_d setVariable ["ACME_IV_USWall",[]];
_d setVariable ["ACME_IV_USShape",[]];
_d setVariable ["ACME_IV_USPerf",[]];
_d setVariable ["ACME_IV_USMoving",false];
_d setVariable ["ACME_IV_USFrameAt",0];
_d setVariable ["ACME_IV_USButtonText",""];
_d setVariable ["ACME_IV_USYaw",0];
{if (!isNull _x) then {_x ctrlShow false;};} forEach (_d getVariable ["ACME_IV_USPanel",[]]);
