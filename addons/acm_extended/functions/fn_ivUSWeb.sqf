/* Same disabled, local-only browser control as eFAST. A dedicated channel keeps
   the IV display independent of the chest scan and all of its camera state. */
disableSerialization;
params ["_d"];
private _screen = _d getVariable ["ACME_IV_USScreen",controlNull];
private _web = _d ctrlCreate ["ACME_EFAST_Web",-1];
if (isNull _web) exitWith {_screen ctrlSetText "Scan unavailable";};
_web ctrlSetPosition (ctrlPosition _screen);
_web ctrlSetBackgroundColor [0,0,0,0];
_web ctrlCommit 0;
_web ctrlEnable true;
_web ctrlShow true;
_d setVariable ["ACME_IV_USWeb",_web];
_d setVariable ["ACME_IV_USLoadedAt",diag_tickTime];
private _controls = _d getVariable ["ACME_IV_USPanel",[]];
_controls pushBack _web;
_d setVariable ["ACME_IV_USPanel",_controls];
private _dialogEvent = "JSDialog";
_web ctrlAddEventHandler [_dialogEvent,{
    params ["_ctrl","","_msg"];
    if (_msg isEqualTo "ivus:ready") then {
        _ctrl ctrlEnable false;
        private _d = ctrlParent _ctrl;
        (_d getVariable ["ACME_IV_USScreen",controlNull]) ctrlSetText "";
        _d setVariable ["ACME_IV_USReady",true];
        _d setVariable ["ACME_IV_USFrameAt",0];
    };
    true
}];
[{
    disableSerialization;
    params ["_d","_web"];
    if (isNull _d || {isNull _web} || {!(_d isEqualTo (uiNamespace getVariable ["ACME_IV_DLG",displayNull]))}) exitWith {};
    private _page = loadFile "\acm_extended\ui\iv_ultrasound.html";
    if (_page != "") then {_web ctrlWebBrowserAction ["OpenDataAsURL",_page];};
},[_d,_web]] call CBA_fnc_execNextFrame;
