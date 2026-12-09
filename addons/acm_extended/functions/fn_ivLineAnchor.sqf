// Both ends of the simulated rope need a local PhysX helper. Follow an animated selection on the patient.
// A fourth argument re-seats an existing helper (the placement tuner) instead of making one.
params ["_parent", "_offset", ["_bone", ""], ["_anchor", objNull]];
if (isNull _parent || {count _offset != 3}) exitWith {objNull};
if (isNull _anchor) then {
    private _class = missionNamespace getVariable ["ACME_hang_anchorClass", "ace_fastroping_helper"];
    _anchor = _class createVehicleLocal [0, 0, 0];
    if (!isNull _anchor) then {
        _anchor allowDamage false;
        _anchor hideObject true;
    };
} else {
    detach _anchor;
};
if (!isNull _anchor) then {
    // B417: put it by its parent before it is attached (as fn_megacodeCableBuild.sqf does with its helpers).
    // In the frame it is made, an attached helper can still be where it was made, at the map's corner, and
    // the rope and the tube that are made in that same frame started from there.
    private _spot = if (_bone == "") then {_offset} else {(_parent selectionPosition _bone) vectorAdd _offset};
    _anchor setPosWorld (_parent modelToWorldVisualWorld _spot);
    _anchor setVariable ["ACME_ivAnchorSeat", [_parent, _offset, _bone]];
    if (_bone == "") then {
        _anchor attachTo [_parent, _offset];
    } else {
        // B430: attachTo follows a bone only where the model has that name as a memory point. The upper arm bones
        // ("LeftArm", "RightArm" and the two "...ArmRoll") are not memory points on the character models: the
        // engine logged "Invalid memory point 'RightArm' provided to attachTo" and left the helper at the model's
        // origin, on the ground under the casualty, so an arm IO line or an upper-arm IV line ended there. Such a
        // name still gives the bone's place in the pose (selectionPosition), so the helper is kept on that place by
        // attaching it there again whenever the limb has moved.
        private _key = format ["%1|%2", (getModelInfo _parent) select 1, toLowerANSI _bone];
        if (isNil "ACME_ivAnchorBones") then {ACME_ivAnchorBones = createHashMap;};
        private _isPoint = ACME_ivAnchorBones get _key;
        if (isNil "_isPoint") then {
            _isPoint = (toLowerANSI _bone) in ((_parent selectionNames "Memory") apply {toLowerANSI _x});
            ACME_ivAnchorBones set [_key, _isPoint];
        };
        if (_isPoint) then {
            _anchor attachTo [_parent, _offset, _bone, true];
        } else {
            _anchor attachTo [_parent, _spot];
            if !(_anchor getVariable ["ACME_ivAnchorFollows", false]) then {
                _anchor setVariable ["ACME_ivAnchorFollows", true];
                [{
                    params ["_args", "_handler"];
                    _args params ["_anchor", "_last"];
                    if (isNull _anchor) exitWith {[_handler] call CBA_fnc_removePerFrameHandler;};
                    (_anchor getVariable ["ACME_ivAnchorSeat", [objNull, [0, 0, 0], ""]]) params ["_parent", "_offset", "_bone"];
                    if (isNull _parent || {(attachedTo _anchor) isNotEqualTo _parent}) exitWith {
                        _anchor setVariable ["ACME_ivAnchorFollows", false];
                        [_handler] call CBA_fnc_removePerFrameHandler;
                    };
                    private _spot = (_parent selectionPosition _bone) vectorAdd _offset;
                    if ((_spot vectorDistance _last) > 0.004) then {
                        _anchor attachTo [_parent, _spot];
                        _args set [1, _spot];
                    };
                }, 0, [_anchor, _spot]] call CBA_fnc_addPerFrameHandler;
            };
        };
    };
    _anchor disableCollisionWith _parent;
};
_anchor
