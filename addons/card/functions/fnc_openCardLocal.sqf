/* Request one owner snapshot before opening. A delayed reply cannot steal
 * focus after another patient or form has superseded this request. */
private _acmeReconcile = "B291:DD1380OwnerSnapshot";
params ["_medic", "_patient"];
if (!hasInterface || {isNull _medic} || {isNull _patient}
    || {!local _medic} || {!(_medic isEqualTo ACE_player)} || {!alive _medic}) exitWith {false};
private _sameVehicle = !isNull objectParent _medic && {objectParent _medic isEqualTo objectParent _patient};
if (!_sameVehicle && {_medic distance _patient > 6}) exitWith {false};
// The medical-menu action calls this from its own progress bar, while ACE is
// closing that bar and closing or reopening the medical menu. Those two are
// part of opening the card; any other dialog is unrelated and is left alone.
if (dialog && {isNull findDisplay 38580}
    && {isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}) exitWith {false};
// One click opens one card. A repeat click while this casualty's card is still
// loading, or was opened a moment ago, would close it mid-load and leave two
// saves racing for one revision.
private _pending = uiNamespace getVariable ["DD1380_openRequest", []];
if (count _pending == 4 && {(_pending select 0) isEqualTo _medic} && {(_pending select 1) isEqualTo _patient}) exitWith {true};
private _card = findDisplay 1380;
if (isNull _card) then {_card = findDisplay 13802;};
private _last = uiNamespace getVariable ["DD1380_lastOpen", []];
if (!isNull _card && {((_card getVariable ["DD1380_context", []]) param [1, objNull]) isEqualTo _patient}
    && {count _last == 2} && {(_last select 0) isEqualTo _patient} && {diag_tickTime - (_last select 1) < 3}) exitWith {true};
private _epoch = [_patient] call ACME_fnc_clinicalEpoch;
private _generation = (uiNamespace getVariable ["DD1380_generation", 0]) + 1;
uiNamespace setVariable ["DD1380_generation", _generation];
private _id = format ["DD1380:%1:%2:%3", clientOwner, _generation, serverTime];
private _request = [_medic, _patient, _epoch, _id];
uiNamespace setVariable ["DD1380_openRequest", _request];
["LNX_DD1380_DocumentRequest", _request, _patient] call CBA_fnc_targetEvent;
[{
    params ["_medic", "_patient", "_epoch", "_id"];
    if (((uiNamespace getVariable ["DD1380_openRequest", []]) param [3, ""]) isEqualTo _id) then {
        uiNamespace setVariable ["DD1380_openRequest", nil];
        if (_medic isEqualTo ACE_player) then {["The card could not be loaded. Try opening it again."] call ace_common_fnc_displayTextStructured;};
    };
}, _request, 10] call CBA_fnc_waitAndExecute;
true
