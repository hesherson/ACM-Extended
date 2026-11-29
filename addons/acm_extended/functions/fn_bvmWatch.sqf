/* The wristwatch on the provider's screen while he gives breaths with the Pocket BVM (B410, 2026-11-28: "i want the
 * watch to automatically pull up when we are giving breaths"), so that he can time them: one breath every six
 * seconds. It is the game's own watch, as Feel Pulse and the breath count show it (a control on a title layer of
 * its own: no dialog, nothing to close with Escape). On this machine only.
 * [true]: show it (ACM_breathing_fnc_useBVM, at the start). [false]: take it away (when the bagging ends).
 * While shown it is looked after once a second: gone as soon as no bagging is running here, whatever ended it.
 * Setting: ACME_bvmWatch (CBA, each player for himself; on by default).
 */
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
        if (isNull (missionNamespace getVariable ["ACM_breathing_BVMTarget", objNull])
            || {!(missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false])}
            || {!(missionNamespace getVariable ["ACME_bvmWatch", true])}) then {
            [false] call ACME_fnc_bvmWatch;
        };
    }, 1, []] call CBA_fnc_addPerFrameHandler;
};
