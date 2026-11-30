// Both ends of the simulated rope need a local PhysX helper. Follow an animated selection on the patient.
params ["_parent", "_offset", ["_bone", ""]];
if (isNull _parent || {count _offset != 3}) exitWith {objNull};
private _class = missionNamespace getVariable ["ACME_hang_anchorClass", "ace_fastroping_helper"];
private _anchor = _class createVehicleLocal [0, 0, 0];
if (!isNull _anchor) then {
    _anchor allowDamage false;
    _anchor hideObject true;
    if (_bone == "") then {
        _anchor attachTo [_parent, _offset];
    } else {
        _anchor attachTo [_parent, _offset, _bone, true];
    };
    _anchor disableCollisionWith _parent;
};
_anchor
