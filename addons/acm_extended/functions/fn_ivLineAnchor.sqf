// Both ends of the simulated rope need a local PhysX helper. Follow an animated selection on the patient.
params ["_parent", "_offset", ["_bone", ""]];
if (isNull _parent || {count _offset != 3}) exitWith {objNull};
private _class = missionNamespace getVariable ["ACME_hang_anchorClass", "ace_fastroping_helper"];
private _anchor = _class createVehicleLocal [0, 0, 0];
if (!isNull _anchor) then {
    _anchor allowDamage false;
    _anchor hideObject true;
    // B417: put it by its parent before it is attached (as fn_megacodeCableBuild.sqf does with its helpers).
    // In the frame it is made, an attached helper can still be where it was made, at the map's corner, and
    // the rope and the tube that are made in that same frame started from there.
    private _spot = if (_bone == "") then {_offset} else {(_parent selectionPosition _bone) vectorAdd _offset};
    _anchor setPosWorld (_parent modelToWorldVisualWorld _spot);
    if (_bone == "") then {
        _anchor attachTo [_parent, _offset];
    } else {
        _anchor attachTo [_parent, _offset, _bone, true];
    };
    _anchor disableCollisionWith _parent;
};
_anchor
