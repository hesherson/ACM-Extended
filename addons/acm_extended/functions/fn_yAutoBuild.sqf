/* B443: picking the flush saline for a pending Y set builds the set at once. Called from the bag list (86005) after
 * the medic clicks or keys a row. It only acts while blood is armed and no saline is paired yet, and the build
 * itself repeats every check, so a second call for the same pick does nothing. */
private _display = findDisplay 86000;
if (isNull _display || {uiNamespace getVariable ["ACME_preparedListMode", false]}) exitWith {};
if ((missionNamespace getVariable ["ACME_yPending", ""]) == "" || {(missionNamespace getVariable ["ACME_yPendingSaline", ""]) != ""}) exitWith {};
if ((missionNamespace getVariable ["ACME_yBuildPending", []]) isNotEqualTo []
    || {(missionNamespace getVariable ["ACME_yCoolerDrawPending", []]) isNotEqualTo []}) exitWith {};
private _list = _display displayCtrl 86005;
if (isNull _list) exitWith {};
private _row = lbCurSel _list;
if (_row < 0) exitWith {};
private _parts = (_list lbData _row) splitString "|";
private _class = _parts param [0, ""];
if (_class == "" || {!([_class, _parts param [1, ""]] call ACME_fnc_isSalineItem)}) exitWith {};
[] call ACME_fnc_transfusionYTubing;
