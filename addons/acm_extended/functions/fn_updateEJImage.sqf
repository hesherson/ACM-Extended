// Neck catheters on the medical menu. Sites 0/1 are the left/right EJ.
// Site 2 has one IJ catheter whose side is stored on the verified line.

params ["_ctrlGroup", "_target"];
if (isNull _ctrlGroup) exitWith {};

private _ref = _ctrlGroup controlsGroupCtrl 70113;  // idc_body_torso_io, the full body-image rect all the icons clone.
if (isNull _ref) exitWith {};
private _refPos = ctrlPosition _ref;

private _leftEJ = false;
private _rightEJ = false;
private _ijSide = "";
if (!isNull _target) then {
    private _ivArr = _target getVariable ["ACM_circulation_IV_Placement", []];
    if ((_ivArr isEqualType []) && {count _ivArr > 0}) then {
        private _head = _ivArr select 0;
        if (_head isEqualType []) then {
            private _l = _head param [0, 0];
            private _r = _head param [1, 0];
            _leftEJ  = (_l isEqualType 0) && {_l > 0};
            _rightEJ = (_r isEqualType 0) && {_r > 0};
            if ((_head param [2,0]) in [1,2,5,6]) then {
                _ijSide = ([_target] call ACME_fnc_pijLine) param [1,""];
            };
        };
    };
};

// Full-body textures, in 1024 reference pixels. The painted left and right
// hubs are slightly asymmetric. Keep the IJ clear of the midline and move
// only a same-side EJ down and out while the two markers share the neck.
private _leftIJ = _ijSide == "left";
private _rightIJ = _ijSide == "right";
_refPos params ["_left", "_top", "_w", "_h"];
{
    _x params ["_idc", "_side", "_show", "_offset"];
    private _c = _ctrlGroup controlsGroupCtrl _idc;
    if (isNull _c && {_show}) then {
        _c = (ctrlParent _ctrlGroup) ctrlCreate ["RscPicture", _idc, _ctrlGroup];
        _c ctrlSetText ([_side] call ACME_fnc_ejTexturePath);
        _c ctrlSetTextColor (["success2", 1] call ACME_fnc_a11yColor);
    };
    if (_show) then {
        _offset params ["_dx", "_dy"];
        private _pos = [_left + _dx * _w / 1024, _top + _dy * _h / 1024, _w, _h];
        if ((ctrlPosition _c) isNotEqualTo _pos) then {
            _c ctrlSetPosition _pos;
            _c ctrlCommit 0;
        };
    };
    if (!isNull _c) then {_c ctrlShow _show;};
} forEach [
    [7290020, 0, _leftEJ, [[0,0],[7,16]] select _leftIJ],
    [7290021, 1, _rightEJ, [[0,0],[-9,16]] select _rightIJ],
    [7290022, 0, _leftIJ, [3,-12]],
    [7290023, 1, _rightIJ, [-5,-12]]
];
