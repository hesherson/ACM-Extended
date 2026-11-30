// Single debug entrypoint; no page state or navigation.
if (!hasInterface) exitWith {};
private _worker = missionNamespace getVariable ["ACME_debug_worker", scriptNull];
if (!(call ACME_fnc_debugEnabled)) exitWith {
    if (!scriptDone _worker) then {terminate _worker;};
    if (!isNull (uiNamespace getVariable ["ACME_DebugMenuBackdrop", controlNull])) then {
        call ACME_fnc_debugMenuClinical;
    };
    missionNamespace setVariable ["ACME_debug_refreshAfter", 0];
};
// Share one scheduled draw between the setting, primary tick and watchdog.
// The scheduler can spread formatting across frames even for heavily treated patients.
if (!scriptDone _worker || {diag_tickTime < (missionNamespace getVariable ["ACME_debug_refreshAfter", 0])}) exitWith {};
ACME_debug_worker = [] spawn {
    call ACME_fnc_debugMenuClinical;
    ACME_debug_refreshAfter = diag_tickTime + 0.5;
};
