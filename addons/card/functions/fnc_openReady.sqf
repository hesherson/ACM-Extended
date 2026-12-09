/* Owner snapshot arrived. A local casualty answers inside the action's own
 * progress-bar callback; a casualty on another machine answers frames later,
 * after ACE has closed the bar and may have reopened the medical menu. Both
 * open the card unless the medic has since moved on to something else. */
params ["_medic", "_patient", "_epoch", "_id", "_document"];
private _request = uiNamespace getVariable ["DD1380_openRequest", []];
if (!hasInterface || {count _request != 4} || {!(_request isEqualTo [_medic, _patient, _epoch, _id])}
    || {isNull _medic} || {isNull _patient} || {!local _medic} || {!(_medic isEqualTo ACE_player)}) exitWith {false};
// Let a closing progress bar finish first; this request stays current meanwhile.
if (!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])) exitWith {
    [
        {isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])},
        {_this call DD1380_card_fnc_openReady},
        _this,
        3
    ] call CBA_fnc_waitUntilAndExecute;
    false
};
uiNamespace setVariable ["DD1380_openRequest", nil];
private _menu = findDisplay 38580;
if (!isNull _menu && {!((missionNamespace getVariable ["ace_medical_gui_target", objNull]) isEqualTo _patient)}) exitWith {false};
if (isNull _menu && {dialog}) exitWith {false};
if (!alive _medic || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}
    || {!(_document isEqualType [])} || {count _document != 2}) exitWith {false};
private _sameVehicle = !isNull objectParent _medic && {objectParent _medic isEqualTo objectParent _patient};
if (!_sameVehicle && {_medic distance _patient > 6}) exitWith {false};
ace_medical_gui_pendingReopen = false;
call ACM_GUI_fnc_pauseMedicalMenuPFH;
if (dialog) then {closeDialog 0;};
_document params ["_revision", "_data"];
uiNamespace setVariable ["DD1380_context", [_medic, _patient, _epoch, _id, _revision, _data, +_data]];
uiNamespace setVariable ["DD1380_lastOpen", [_patient, diag_tickTime]];
createDialog "DD1380_Card1_dlg"
