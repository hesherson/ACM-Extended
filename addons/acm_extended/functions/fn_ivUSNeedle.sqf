// The scan and the bevel use the same coordinates. Only the resulting accuracy
// and angle travel with a partial catheter. The probe belongs to this display.
params ["_action", "_display"];
if (_action == "entry") exitWith {
    _this params ["", "", "_site", "_u", "_v", "", "_radius"];
    private _ordinary = [_radius, []];
    private _scan = [_display, _site, _u, _v] call ACME_fnc_ivUSGuidance;
    if (_scan isEqualTo []) exitWith {
        if ((_display getVariable ["ACME_IV_USVariant",1]) == 1) then {
            [_radius, [], "Keep the puncture near the locked probe at the same site."]
        } else {_ordinary}
    };
    _scan params ["_mode", "_probeU", "", "_span", "_vessels"];
    if (_span <= 0) exitWith {_ordinary};
    private _delta = (_v - (_scan select 2)) * tan (_scan param [7,0]);
    private _entry = 0.5 + (_u - _probeU - _delta) / _span;
    if (_entry < 0 || {_entry > 1}) exitWith {_ordinary};
    private _veins = _vessels select {
        _x params ["_cx", "_cy", "_rx", "_ry", "_kind"];
        _kind == 0 && {_cx+_rx >= 0} && {_cx-_rx <= 1} && {_cy > 0} && {_cy < 1} && {_rx > 0} && {_ry > 0}
    };
    // In Simple mode the probe sets the horizontal position. Resolve
    // the same live lumen at both planes before using a catheter.
    private _aligned = -1;
    private _feedback = "";
    if (_mode == "A") then {
        private _shapes = [_display,_veins,[],_scan select 5,_scan select 6,_site,_probeU,_span,true] call ACME_fnc_ivUSWall;
        _aligned = [_shapes] call ACME_fnc_ivUSCenterVein;
        _feedback = call {
            if (_aligned < 0) exitWith {"Reposition the probe before puncturing."};
            if (abs (_entry - 0.5) > 0.16) exitWith {"Keep the puncture in line with the probe."};
            private _vessel = _veins select _aligned;
            if !((_vessel select 5) in (_scan select 9)) exitWith {"Move the puncture closer to the probe."};
            private _part = uiNamespace getVariable ["ACME_IV_BodyPart",""];
            if !([_part,_site,(_vessel param [6,6]) == 7] call ACME_fnc_ivUSSlotFree) exitWith {"That access is already in use."};
            ""
        };
        _entry = 0.5;
    };
    if (_feedback != "") exitWith {[_radius, [], _feedback]};
    _display setVariable ["ACME_IV_USPerf",[_scan param [5,0],_scan param [6,false],_span]];

    // The same depth range allows overshoot and withdrawal in both modes.
    _display setVariable ["ACME_IV_USRisk",_scan param [8,[]]];
    [_radius, [+(_display getVariable ["ACME_IV_USLock", []]), _entry, 0.72, _veins, _aligned]]
};

_this params ["", "", "_progress", "_sideDelta"];
private _guide = _display getVariable ["ACME_IV_USNeedle", []];
if (_guide isEqualTo [] || {_display getVariable ["ACME_IV_USSeated",false]}) exitWith {""};
_guide params ["_lock", "_entry", "_depth", "_veins", "_startAngle", ["_aligned",-1]];
if (count _lock != 5 || {(_display getVariable ["ACME_IV_USLock", []]) isNotEqualTo _lock}
    || {(_lock select 2) != (uiNamespace getVariable ["ACME_IV_BodyPart",""])}
    || {(_lock select 3) != (uiNamespace getVariable ["ACME_IV_View",""])}
    || {!(_display getVariable ["ACME_IV_USReady",false])}
    || {!([_display] call ACME_fnc_ivUSAllowed)}) exitWith {
    [_display] call ACME_fnc_ivUSCancel;
    ""
};

// The skin puncture is the fulcrum. Moving the handle right moves the bevel
// left below the skin. The existing sprite rotates around the same puncture.
private _angle = uiNamespace getVariable ["ACME_IV_InsAngle", 0];
private _pivot = if (_aligned >= 0) then {0} else {((_angle - _startAngle - 30 * _sideDelta) max -30) min 30};
if (_aligned < 0 && {_sideDelta != 0}) then {
    _angle = _startAngle + _pivot;
    uiNamespace setVariable ["ACME_IV_InsAngle", _angle];
    (uiNamespace getVariable ["ACME_IV_BodyRect", []]) params ["_bx", "_by", "_bw", "_bh"];
    [uiNamespace getVariable ["ACME_IV_CathCtrl", controlNull],
        _bx + _bw * (uiNamespace getVariable ["ACME_IV_InsU", 0.5]),
        _by + _bh * (uiNamespace getVariable ["ACME_IV_InsV", 0.5]),
        uiNamespace getVariable ["ACME_IV_InsSuffix", ""], _angle] call ACME_fnc_ivCathPose;
};

// Depth follows the handle throughout advance. Only the wheel seats the tip.
private _travel = _progress / 0.9 min 1;
// The EJ catheter points down the screen, reversing the angular convention.
private _direction = [1, -1] select (uiNamespace getVariable ["ACME_IV_EJMode", false]);
private _offset = _direction * (_depth - 0.04) * tan _pivot;
private _tip = [_entry + _offset * _travel, 0.04 + (_depth - 0.04) * _travel, 1];
_display setVariable ["ACME_IV_USTip",_tip];
private _perf = _display getVariable ["ACME_IV_USPerf",[]];
_perf params ["_loss","_arrest","_span"];
private _moving = [_display,_veins,_tip,_loss,_arrest,_lock param [4,""],_lock select 0,_span,true] call ACME_fnc_ivUSWall;
_display setVariable ["ACME_IV_USShape",_moving];
// Render all branches, but score only the one centered at puncture in
// Simple mode. Overshooting it cannot switch to a neighboring vessel.
if (_aligned >= 0) exitWith {
    [_display,_tip,[_veins select _aligned],[_moving select _aligned],_entry,_lock,true] call ACME_fnc_ivUSAim
};
[_display,_tip,_veins,_moving,_entry,_lock] call ACME_fnc_ivUSAim
