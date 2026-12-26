/* May the window a medic has open on a casualty (or on a thing, like the blood fridge) stay open?
 * One rule for all of them, asked by the tick each window already runs. It goes by the distance the medical menu
 * opens at (nothing at all inside one vehicle), with 2 m to spare: a medic riding with him, or walking beside a litter
 * others carry, keeps the window.
 * On false the caller closes its own display, so the window's own unload gives everything back. The medic is told
 * why here, once.
 * Arguments: 0: medic, 1: casualty or thing, 2: the window, 3: metres it can be opened from (default: the medical
 *            menu's), 4: what the hint calls him or it.
 * Returns: BOOL
 */
params [["_medic", objNull, [objNull]], ["_target", objNull, [objNull]], ["_display", displayNull, [displayNull]],
    ["_openFrom", -1, [0]], ["_name", "casualty", [""]]];
// (in handcuffs or with his hands up he treats nobody either, as with every hold: ACE leaves the window open)
if (isNull _medic || {!alive _medic} || {_medic getVariable ["ACE_isUnconscious", false]}
    || {isNull findDisplay 312 && {_medic getVariable ["ace_captives_isHandcuffed", false] || {_medic getVariable ["ace_captives_isSurrendering", false]}}}) exitWith {false};
private _lost = call {
    if (isNull _target) exitWith {"gone"};
    // Zeus opens these windows on anyone, from anywhere.
    if (!isNull findDisplay 312) exitWith {""};
    if (_openFrom < 0) then {_openFrom = missionNamespace getVariable ["ace_medical_gui_maxDistance", 3];};
    private _vehicle = objectParent _target;
    private _distance = [_medic, _target] call ACME_fnc_patientInteractionDistance;
    // How it was when the window opened: the vehicle he sat in, and how far off that was. A vehicle's own list of
    // patients shows a monitor from farther away than the medical menu reaches.
    private _opened = _display getVariable ["ACME_windowOpened", []];
    if (_opened isEqualTo []) then {
        _opened = [_vehicle, _distance, objectParent _medic];
        _display setVariable ["ACME_windowOpened", _opened];
    };
    _opened params ["_openedIn", "_openedAt", ["_openedFrom", objNull]];
    private _reach = 2 + (if (isNull _openedIn) then {_openFrom} else {_openFrom max _openedAt});
    // Loaded into a vehicle since then: he is out of reach for whoever stays outside it, however near it stands.
    private _loaded = !isNull _vehicle && {_vehicle isNotEqualTo _openedIn};
    // Nor does a medic who was put into a vehicle since then (pulled in, moved by Zeus) work on somebody outside it, unless
    // that one lies on its floor.
    private _seat = objectParent _medic;
    private _boarded = !isNull _seat && {_seat isNotEqualTo _vehicle} && {_seat isNotEqualTo _openedFrom} && {(attachedTo _target) isNotEqualTo _seat};
    if (!_loaded && {!_boarded} && {_distance <= _reach}) exitWith {""};
    if ([_medic, _target, _reach] call ACME_fnc_patientInteractionContact) exitWith {""};
    "out of reach"
};
if (_lost == "") exitWith {true};
if !(_display getVariable ["ACME_windowLost", false]) then {
    _display setVariable ["ACME_windowLost", true];
    // On the next frame, or a note the window shows as it closes (how much was suctioned) would cover the reason.
    [{_this call ace_common_fnc_displayTextStructured;}, [format ["Closed: the %1 is %2.", _name, _lost], 2, _medic]] call CBA_fnc_execNextFrame;
};
false
