/*
 * Where the casualty is local: attach them to whatever the SKED is attached to now (dragger, lead rescuer),
 * at the same place relative to the SKED, or onto the SKED itself if it is free. The root is read when this
 * runs, so a late call can never leave a chain of attachments.
 * Arguments: 0: casualty, 1: SKED, 2: do not write it to the log <BOOL> (default: false).
 */
params ["_patient", "_litter", ["_quiet", false, [false]]];
if (!local _patient || {isNull _litter} || {!isNull objectParent _patient}
    || {_patient getVariable ["acme_sked_loading", false]}) exitWith {};
if !((_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter) exitWith {};
(_litter getVariable ["acme_sked_attach", []]) params [["_off", []], ["_dir", [0, 1, 0]], ["_up", [0, 0, 1]]];
if (_off isEqualTo []) exitWith {};
private _root = [_litter] call acme_sked_fnc_patientRoot;
// (the pose guard sends the turn again every few seconds: that is not written to the log)
if (!_quiet) then {["patient reattach", _litter, _patient, [attachedTo _patient, _root]] call acme_sked_fnc_traceTransport;};
private _hoistRoot = _litter getVariable ["acme_hoistRoot",objNull];
private _bag = _litter getVariable ["acme_sked_bag",objNull];
private _bagRoot = if (isNull _hoistRoot) then {_litter} else {_hoistRoot};
if (!isNull _bag && {attachedTo _bag != _bagRoot}) then {
    private _offset = _bag getVariable ["acme_sked_bagOffset",[]];
    if (_offset isNotEqualTo []) then {[_bag,_litter,_offset,[0,0,1],[0,1,0]] call acme_sked_fnc_attachInLitterFrame};
};
// B437: already lying there on the litter itself: not attached anew. (Attaching him again where he lay drew him 14 cm
// off the litter for a tenth of a second on the other machines, at the end of every lift: measured on a dedicated server.)
// B443: the same on a litter that is itself on something (a Talon docked on the wheeled carrier: there he is attached
// to the carrier, and each check of his pose attached him anew, a jut forward for a frame every four to five seconds
// on the other machines), as long as he also lies turned as he should.
if ((_root isEqualTo _litter || {!(_root isEqualTo (_litter getVariable ["acme_sked_inVehicle",objNull]))})
    && {isNull _hoistRoot} && {(attachedTo _patient) isEqualTo _root}
    && {((_litter worldToModelVisual (ASLToAGL getPosWorldVisual _patient)) distance _off) < 0.02}
    && {((_litter vectorWorldToModel (vectorDirVisual _patient)) vectorDotProduct _dir) > 0.998}) exitWith {
    if (!_quiet) then {["acme_sked_laidTurn", [_patient, _litter, _dir, _up]] call CBA_fnc_globalEvent;};
};
if (_root isEqualTo _litter || {_root isEqualTo _hoistRoot}) exitWith {
    [_patient,_litter,_off,_dir,_up] call acme_sked_fnc_attachInLitterFrame;
    // (B434: every machine turns him so itself, at once: the turn of an attached unit does not reliably reach them,
    // and until fn_orientLocal.sqf came round, up to half a second, he lay there as attaching leaves him)
    if (!_quiet) then {["acme_sked_laidTurn", [_patient, attachedTo _patient, _dir, _up]] call CBA_fnc_globalEvent;};
};
// A parked or distant litter can retain its pre-load visual transform. Compose the
// server's installed station with the saved patient pose, entirely in vehicle axes.
private _station = _litter getVariable ["acme_sked_vehicleFrame", []];
if (_station isNotEqualTo [] && {_root isEqualTo (_litter getVariable ["acme_sked_inVehicle",objNull])}) exitWith {
    _station params ["_origin","_heading"];
    private _rotate = {
        params ["_x","_y","_z"];
        [_x * cos _heading + _y * sin _heading, _y * cos _heading - _x * sin _heading, _z]
    };
    _patient attachTo [_root, _origin vectorAdd (_off call _rotate)];
    _patient setVectorDirAndUp [_dir call _rotate, _up call _rotate];
};
private _offR = _root worldToModelVisual (_litter modelToWorldVisual _off);
private _dirR = _root vectorWorldToModelVisual (_litter vectorModelToWorldVisual _dir);
private _upR = _root vectorWorldToModelVisual (_litter vectorModelToWorldVisual _up);
_patient attachTo [_root, _offR];
_patient setVectorDirAndUp [_dirR, _upR];
if (!_quiet) then {["acme_sked_laidTurn", [_patient, _root, _dirR, _upR]] call CBA_fnc_globalEvent;};
