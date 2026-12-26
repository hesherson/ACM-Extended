/* Client-local Tempus leads from each monitor's rear ports to the patient's animated anchor (or the USB link).
 *
 * B446: mavis 2026-12-13: "when carrying someone and trying to ace interact, and having tempus pro lines attached to
 * them, they started flying away straight up into the air". Each lead was a PhysX engine rope (ropeCreate) between
 * two ace_fastroping_helper vehicles, one of them attached to the patient's bone. Carried, the patient is attached
 * to the carrier, so a simulated helper and a rope tied to an attached object were pressed into the carrier's body,
 * and the engine pushed them apart: the casualty was flung upward. A lead is now drawn the way IV lines, oxygen
 * hoses and the Megacode Kelly cable are since B438/B441 (ACME_fnc_ivLineCreate and ACME_fnc_pinnedCord): a local
 * line record with no engine rope, hidden local end objects with simulation off (ACME_TubeLink_Parent, no geometry),
 * local links, sleep when still, query and frame budgets, and the Tubing physics setting (Off hides the leads too).
 * Nothing is simulated or sent over the network, so nothing can push the patient or the carrier.
 */
if (!hasInterface) exitWith {};
private _cache = missionNamespace getVariable ["ACME_eqCableCache",createHashMap];
private _desired = [];
// B452: the thing at the top of what something hangs on (a monitor on its mount on a litter on a carrier: the carrier)
private _top = {
    private _thing = _this;
    for "_i" from 1 to 8 do {
        private _parent = attachedTo _thing;
        if (isNull _parent) exitWith {};
        _thing = _parent;
    };
    _thing
};
if (missionNamespace getVariable ["ACME_equipmentCableVisuals",true]) then {
    if (diag_tickTime >= (missionNamespace getVariable ["ACME_eqCableScanAt",0])) then {
        missionNamespace setVariable ["ACME_eqCableScanAt",diag_tickTime+0.5];
        private _near = nearestObjects [positionCameraToWorld [0,0,0],["ACME_TempusPro","ACME_TempusLS"],20];
        missionNamespace setVariable ["ACME_eqCableDevices",_near select [0,8]];
    };
    {
        private _device = _x;
        if (isNull _device || {isObjectHidden _device}) then {continue;};
        {
            if (count _desired >= 16) exitWith {};
            _x params ["_kind","_target","_patient"];
            private _from = [_device,_kind] call ACME_fnc_equipmentCableAnchor;
            private _to = [_target,_kind,_patient] call ACME_fnc_equipmentCableAnchor;
            private _span = (_device modelToWorldVisualWorld _from) distance (_target modelToWorldVisualWorld _to);
            if (_span > 0.05 && {_span < 8}) then {
                // B452: a monitor that rides on the casualty's own litter (both hang on the same thing)
                private _deviceTop = _device call _top;
                private _riding = _patient && {_deviceTop isNotEqualTo _device} && {_deviceTop isEqualTo (_target call _top)};
                _desired pushBack [format ["%1:%2:%3",netId _device,_kind,netId _target],_device,_from,_target,_to,_span,_kind,_patient,_riding];
            };
        } forEach ([_device] call ACME_fnc_equipmentCableSpecs);
    } forEach (missionNamespace getVariable ["ACME_eqCableDevices",[]]);
};
private _destroy = {
    params ["_fromHelper","_toHelper","_rope", "", ["_parts", []]];
    {deleteVehicle _x;} forEach _parts;
    if (!isNull _rope) then {[_rope] call ACME_fnc_ivLineDestroy;};
    if (!isNull _fromHelper) then {deleteVehicle _fromHelper;};
    if (!isNull _toHelper) then {deleteVehicle _toHelper;};
};
private _want = _desired apply {_x select 0};
{
    if !(_x in _want) then {
        (_cache get _x) call _destroy;
        _cache deleteAt _x;
    };
} forEach keys _cache;
{
    _x params ["_key","_device","_from","_target","_to","_span","_kind","_patient",["_riding",false]];
    // B452: a monitor on the casualty's own litter had the slack of one that stands on the ground some steps away
    // (45 cm and 16 %): every lead fell over the litter's edge and lay beside it in a wide loop. On the same litter the
    // two ends never move apart, so 4 cm and 5 % are enough. Seen in the game: nothing hangs beside the litter, and the
    // lead lies flat on the litter's bed, under the casualty (with 10 % and 22 cm a loop still hung under the edge).
    private _length = if (_riding) then {_span * (1 + (missionNamespace getVariable ["ACME_eqCableRidingSlack",0.05])) + 0.04} else {_span + 0.45 + _span*0.16};
    private _record = _cache getOrDefault [_key,[]];
    _record params [["_fromHelper",objNull],["_toHelper",objNull],["_rope",objNull],["_oldLength",0],["_parts",[]],["_pending",false],["_made",0]];
    // A lead has the links for the length it was made with: much longer, and it is made anew. Much shorter too, when it
    // rides (B452: a lead made while the monitor stood on the ground, which then rides on the litter): its links were
    // drawn at half size, thinner than the leads beside it. Not a lead between two things that only come closer (a
    // casualty carried to the monitor): made anew at every quarter, it was missing for two ticks each time.
    if (_made > 0 && {_length > 1.6 * _made || {_riding && {_length < 0.75 * _made}}}) then {_record call _destroy; _cache deleteAt _key; continue;};
    if (!isNull _fromHelper && {!isNull _toHelper} && {!isNull _rope}) then {
        if (_oldLength < _span + ([0.2,0.02] select _riding) || {abs (_oldLength-_length) > ([0.25,0.06] select _riding)}) then {
            // B446: pinnedCord reads the line's length every pass (no engine rope to unwind).
            _rope setVariable ["ACME_lineLength",_length];
            _record set [3,_length];
        };
        continue;
    };
    if (diag_tickTime < (missionNamespace getVariable ["ACME_eqCableRetryAt",0])) then {continue;};
    if (!_pending || {isNull _fromHelper} || {isNull _toHelper}) then {
        if (_record isNotEqualTo []) then {_record call _destroy;};
        // B446: hidden local end objects with no geometry and simulation off (not simulated rope helpers).
        _fromHelper = "ACME_TubeLink_Parent" createVehicleLocal [0,0,0];
        _toHelper = "ACME_TubeLink_Parent" createVehicleLocal [0,0,0];
        _parts = [];
        if (!isNull _fromHelper && {!isNull _toHelper}) then {
            {
                _x enableSimulation false;
                _x hideObject true;
            } forEach [_fromHelper,_toHelper];
            _fromHelper setPosWorld (_device modelToWorldVisualWorld _from);
            _toHelper setPosWorld (_target modelToWorldVisualWorld _to);
            _fromHelper attachTo [_device,_from];
            if (_patient) then {
                private _bone = switch (_kind) do {
                    case "spo2": {"righthand"};
                    case "nibp": {""};
                    case "capno": {"pilot"};
                    case "temp": {"spine3"};
                    default {"spine3"};
                };
                if (_bone == "") then {
                    [_toHelper,_target] call ACME_fnc_equipmentCuffFrame;
                } else {
                    _toHelper attachTo [_target,[0,0,0],_bone,true];
                };
            } else {
                _toHelper attachTo [_target,_to];
            };
        };
        _record = [_fromHelper,_toHelper,objNull,0,[],true];
        _cache set [_key,_record];
        // The engine commits the bone transform on the following animation frame.
        if (_patient && {!isNull _fromHelper} && {!isNull _toHelper}) then {continue;};
    };
    if (!isNull _fromHelper && {!isNull _toHelper}) then {
        private _exit = [0,0,0];
        if (_patient) then {
            private _route = [_target,_kind,_toHelper,_device] call ACME_fnc_equipmentCablePatientRoute;
            _exit = _route select 0;
            _parts = _route select 1;
        };
        // B446: a local line record (no engine rope), drawn as the Megacode Kelly cable is: a gravity-solved bow
        // of the thin dark cable link, solved between the monitor port and the patient-side exit.
        _rope = [_fromHelper,[0,0,0],_toHelper,_exit,_length,0,"ACME_TempusCable",false] call ACME_fnc_ivLineCreate;
        if (!isNull _rope) then {
            [_rope,_fromHelper,_toHelper,_length,true,[0,0,0],_exit,-1,"",[],[],
                "acm_extended\models\acme_cable_link.p3d"] call ACME_fnc_pinnedCord;
        };
    };
    _record = [_fromHelper,_toHelper,_rope,_length,_parts,false,_length];
    if (isNull _rope) then {
        _record call _destroy;
        _cache deleteAt _key;
        missionNamespace setVariable ["ACME_eqCableRetryAt",diag_tickTime+2];
    } else {
        _cache set [_key,_record];
    };
} forEach _desired;
missionNamespace setVariable ["ACME_eqCableCache",_cache];
