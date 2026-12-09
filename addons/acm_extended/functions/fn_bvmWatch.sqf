// Provider-local timing watch shared by the CPR and manual bagging sessions.
params [["_show", false, [false]]];
if (!hasInterface) exitWith {};
private _watch = uiNamespace getVariable ["ACME_bvmWatchCtrl", controlNull];
if (!_show) exitWith {
    if (!isNull _watch) then {ctrlDelete _watch;};
    uiNamespace setVariable ["ACME_bvmWatchCtrl", controlNull];
    "ACME_bvmWatch" cutText ["", "PLAIN"];
    private _pfh = missionNamespace getVariable ["ACME_bvmWatchPFH", -1];
    if (_pfh >= 0) then {
        [_pfh] call CBA_fnc_removePerFrameHandler;
        ACME_bvmWatchPFH = -1;
    };
};
if !(missionNamespace getVariable ["ACME_bvmWatch", true]) exitWith {};
if (!isNull _watch) exitWith {};
"ACME_bvmWatch" cutRsc ["RscTitleDisplayEmpty", "PLAIN", 0, false];
private _display = uiNamespace getVariable ["RscTitleDisplayEmpty", displayNull];
if (isNull _display) exitWith {};
_watch = _display ctrlCreate ["RscWatch", 71597];
if (isNull _watch) exitWith {"ACME_bvmWatch" cutText ["", "PLAIN"];};
_watch ctrlShow true;
uiNamespace setVariable ["ACME_bvmWatchCtrl", _watch];
if ((missionNamespace getVariable ["ACME_bvmWatchPFH", -1]) < 0) then {
    ACME_bvmWatchPFH = [{
        private _bagEnded = isNull (missionNamespace getVariable ["ACM_breathing_BVMTarget", objNull])
            || {!(missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false])};
        private _session = missionNamespace getVariable ["ACM_circulation_CPR_LocalSession", []];
        private _cpr = count _session == 3 && {(_session select 0) isEqualTo (call ACME_fnc_controlledProvider)}
            && {!isNull (_session select 1)} && {alive (_session select 0)} && {((_session select 0) getVariable ["ACM_circulation_CPR_StartedEpoch", -1]) == (_session select 2)};
        if ((_bagEnded && {!_cpr})
            || {!(missionNamespace getVariable ["ACME_bvmWatch", true])}) then {
            [false] call ACME_fnc_bvmWatch;
        };
    }, 1, []] call CBA_fnc_addPerFrameHandler;
};
