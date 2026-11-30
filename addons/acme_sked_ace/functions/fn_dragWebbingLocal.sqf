// Cosmetic segments on each rendering client. No networked props or collision.
params ["_medic","_carrier","_body","_target"];
if (_carrier getVariable ["acme_drag_webbingActive",false]) exitWith {};
_carrier setVariable ["acme_drag_webbingActive",true];
[{
    params ["_args","_handle"];
    _args params ["_medic","_carrier","_body","_target","_parts","_sked"];
    if (isNull _carrier || {isNull _medic} || {isNull _target} || {isNull _body}) exitWith {
        {deleteVehicle _x} forEach _parts;
        [_handle] call CBA_fnc_removePerFrameHandler;
    };
    if (attachedTo _body != _carrier || {positionCameraToWorld [0,0,0] distance _medic > 50}) exitWith {
        {deleteVehicle _x} forEach _parts;
        _parts resize 0;
    };
    // Across the curled fingers, rather than across the rescuer's torso.
    private _index = _medic selectionPosition ["lefthandindex2",1];
    private _pinky = _medic selectionPosition ["lefthandpinky2",1];
    private _axis = (vectorDirVisual _medic) vectorCrossProduct (vectorUpVisual _medic);
    private _hold = _medic selectionPosition "lefthand";
    if (_index isNotEqualTo [0,0,0] && {_pinky isNotEqualTo [0,0,0]} && {_index distance _pinky > 0.02}) then {
        _axis = vectorNormalized (_medic vectorModelToWorldVisual (_pinky vectorDiff _index));
        _hold = (_index vectorAdd _pinky) vectorMultiply 0.5;
    } else {
        // Vanilla uniforms expose the hand marker but no individual fingers.
        // Offsets are in the marker's bind axes, fitted to the curled RTM hand.
        (_medic selectionVectorDirAndUp ["lefthand","Memory"]) params ["_forward","_up"];
        private _side = _forward vectorCrossProduct _up;
        if (vectorMagnitude _side > 0.5) then {
            _hold = ((_hold vectorAdd (_side vectorMultiply 0.038)) vectorDiff (_forward vectorMultiply 0.007)) vectorAdd (_up vectorMultiply 0.018);
            private _across = ((_forward vectorMultiply 0.966) vectorDiff (_side vectorMultiply 0.245)) vectorAdd (_up vectorMultiply 0.078);
            _axis = vectorNormalized (_medic vectorModelToWorldVisual _across);
        };
    };
    private _hand = _medic modelToWorldVisualWorld _hold;
    private _paths = [];
    private _right = (vectorDirVisual _body) vectorCrossProduct (vectorUpVisual _body);
    if (!_sked) then {
        _right = vectorNormalized (_body vectorModelToWorldVisual ((_body selectionPosition "rightarm") vectorDiff (_body selectionPosition "leftarm")));
    };
    if ((_axis vectorDotProduct _right) < 0) then {_axis = _axis vectorMultiply -1;};
    private _offset = _axis vectorMultiply 0.055;
    private _leftGrip = _hand vectorDiff _offset;
    private _rightGrip = _hand vectorAdd _offset;
    // Slot zero is the rigid handle; both tow legs terminate inside its end collars.
    _paths pushBack [_leftGrip,_rightGrip,2];
    if (_sked) then {
        // The sewn roots sit aft of head_end, lower on the curled occupied shell.
        private _head = _body selectionPosition [getText (configOf _body >> "acmeDragStrapFrom"),"Memory"];
        private _drop = [0.062,0.098] select (_body isKindOf "ACME_SKED_Wrapped");
        private _root = _head vectorAdd [0,-0.047,-_drop];
        _paths append [[_body modelToWorldVisualWorld (_root vectorAdd [-0.08,0,0]),_leftGrip,1],
            [_body modelToWorldVisualWorld (_root vectorAdd [0.08,0,0]),_rightGrip,1]];
    } else {
        private _point = {_body modelToWorldVisualWorld (_body selectionPosition _this)};
        private _neck = "neck" call _point;
        private _chest = "spine3" call _point;
        private _footward = vectorNormalized (_chest vectorDiff _neck);
        private _left = "leftarm" call _point;
        private _rightArm = "rightarm" call _point;
        private _back = (vectorUpVisual _body) vectorMultiply -0.055;
        private _nape = _neck vectorAdd _back;
        {
            _x params ["_arm","_sign"];
            private _rim = _right vectorMultiply (0.045 * _sign);
            private _under = (_arm vectorAdd (_footward vectorMultiply 0.105)) vectorAdd _rim;
            private _behind = (_arm vectorAdd _back) vectorAdd _rim;
            private _front = (_arm vectorAdd _rim) vectorAdd ((vectorUpVisual _body) vectorMultiply 0.065);
            _paths append [[_nape,_behind,0],[_behind,_under,0],[_under,_front,0],
                [_front,[_leftGrip,_rightGrip] select (_sign > 0),1]];
        } forEach [[_left,-1],[_rightArm,1]];
    };
    {
        _x params ["_a","_b","_kind"];
        private _part = _parts param [_forEachIndex,objNull];
        if (isNull _part) then {
            _part = createSimpleObject [["\acme_sked_ace\anim\drag_web_short.p3d","\acme_sked_ace\anim\drag_web_long.p3d","\acme_sked_ace\anim\drag_tow_handle.p3d"] select _kind,_a,true];
            _parts set [_forEachIndex,_part];
        };
        private _v = _b vectorDiff _a;
        private _len = vectorMagnitude _v max 0.001;
        private _dir = _v vectorMultiply (1/_len);
        private _normal = _right vectorCrossProduct _dir;
        if (vectorMagnitude _normal < 0.01) then {_normal = (vectorUpVisual _body) vectorCrossProduct _dir;};
        if (vectorMagnitude _normal < 0.01) then {_normal = (vectorDirVisual _body) vectorCrossProduct _dir;};
        _part setVectorDirAndUp [_dir,vectorNormalized _normal];
        _part setPosWorld (_a vectorAdd (_v vectorMultiply 0.5));
        // Orientation resets simple-object scale. Size the closed strip last.
        // Extend 3 mm into the adjacent strip at each bend to hide the mitre.
        if (_kind != 2) then {_part setObjectScale ((_len + 0.006) / ([0.22,1] select _kind));};
    } forEach _paths;
},0,[_medic,_carrier,_body,_target,[],!(_body isKindOf "CAManBase")]] call CBA_fnc_addPerFrameHandler;
