/* A threaded IJ can leave a catheter in tissue. Keep the explicit outcome
   with this paid puncture and wait for the patient owner before reporting it. */
disableSerialization;
params ["_d"];
private _medic = uiNamespace getVariable ["ACME_IV_Medic",objNull];
private _patient = uiNamespace getVariable ["ACME_IV_Patient",objNull];
private _side = uiNamespace getVariable ["ACME_IV_InsEJSide",""];
private _gauge = uiNamespace getVariable ["ACME_IV_InsGauge",0];
private _session = uiNamespace getVariable ["ACME_IV_Session",[]];
// Keep the actual skin puncture, frame and tilt. The tip's position in the
// ultrasound image is not a coordinate on the patient artwork.
private _pose = [uiNamespace getVariable ["ACME_IV_InsU",-1],uiNamespace getVariable ["ACME_IV_InsV",-1],
    uiNamespace getVariable ["ACME_IV_InsSuffix",""],uiNamespace getVariable ["ACME_IV_InsAngle",0]];
private _site = uiNamespace getVariable ["ACME_IV_InsSite",""];
private _miss = _site == "pijmiss";
private _valid = _site in ["pij","pijmiss"]
    && {(uiNamespace getVariable ["ACME_IV_BodyPart",""]) == "ej"}
    && {(uiNamespace getVariable ["ACME_IV_InsStage",""]) == "retract"}
    && {uiNamespace getVariable ["ACME_IV_InsFunded",false]}
    && {(uiNamespace getVariable ["ACME_IV_InsHit",_miss]) isEqualTo (!_miss)}
    && {_side in ["left","right"]} && {_gauge in [14,16,18,20]}
    && {[] call ACME_fnc_ivUiValid} && {[_d] call ACME_fnc_ivUSAllowed};
[_d] call ACME_fnc_ivUSCancel;
[] call ACME_fnc_ivMinigameSaveState;
if (!_valid) exitWith {["Peripheral IJ unavailable.",3,_medic] call ace_common_fnc_displayTextStructured;};
private _epoch = _session select 1;
private _uid = format ["pij:%1:%2:%3:%4",clientOwner,netId _patient,diag_tickTime,diag_frameNo];
private _request = [_medic,_side,_gauge,_epoch,_uid,_pose];
if (_miss) then {_request pushBack true;};
[_patient,"pijInstall",_request] call ACME_fnc_ownerDispatch;
[{
    params ["_patient","_uid"];
    (([_patient] call ACME_fnc_pijLine) param [0,""]) == _uid
        && {((_patient getVariable ["ACME_IV_Marks",[]]) findIf {
            (_x param [14,""]) == _uid && {(_x param [4,""]) == "hub"} && {(_x param [10,""]) == "pij"}
        }) >= 0}
},{
    disableSerialization;
    params ["_patient","_uid","_medic","_side","_gauge","_session","_miss"];
    private _message = format [[
        "%1G %2 IJ seated. Connect the extension, check with saline, then secure it.",
        "%1G %2 IJ catheter threaded. Connect the extension and check patency."
    ] select _miss,_gauge,_side];
    private _current = uiNamespace getVariable ["ACME_IV_DLG",displayNull];
    if (!isNull _current && {[_session] call ACME_fnc_ivUiValid}
        && {(uiNamespace getVariable ["ACME_IV_BodyPart",""]) == "ej"}
        && {(uiNamespace getVariable ["ACME_IV_InsStage",""]) == ""}
        && {(uiNamespace getVariable ["ACME_IV_PullIdx",-1]) < 0}) then {
        [] call ACME_fnc_ivMinigameRenderMarks;
        (_current displayCtrl 86503) ctrlSetText _message;
    };
    [_message,4,_medic] call ace_common_fnc_displayTextStructured;
    playSound "ACE_Sound_Click";
},[_patient,_uid,_medic,_side,_gauge,_session,_miss],5,{
    params ["_patient","_uid","_medic"];
    ["Peripheral IJ unconfirmed. Check the body map.",4,_medic] call ace_common_fnc_displayTextStructured;
}] call CBA_fnc_waitUntilAndExecute;
