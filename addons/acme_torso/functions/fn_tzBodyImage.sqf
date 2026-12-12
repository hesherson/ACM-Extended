// ACME torso zones (dev only): split ACE's torso in the medical menu into two selectable regions built on ACE's own
// selection outline (torso_s.paa), cut along an approximate diaphragm: Chest above, Abdomen/groin below.
// Left and right stay underneath; sided procedures (stethoscope, needle, thoracostomy, chest tube) take their side where they are placed.
// Handler of ace_medical_gui_updateBodyImage [_ctrlGroup, _target, _selectionN], raised after ACE/ACM colored the parts.
// - The torso is one click target over ACE's torso button that picks the region under the cursor. Both regions
//   select ACE's "Body"; the region only filters which torso procedures are listed and which wound sites the
//   injury list names.
// - Torso selected: the picked region carries ACE's white outline (ACE's whole torso outline when none is picked,
//   e.g. after the S key), the cut between the regions shows dimmer.
// - While the torso has located wounds, each region carries ACE's color scale on its own (worst region = the
//   torso's full bleeding or damage color, the other scales down, unhurt = neutral).
params ["_ctrlGroup", "_target", ["_selectionN", -1]];
if (isNull _ctrlGroup) exitWith {};
private _ref = _ctrlGroup controlsGroupCtrl 6010;              // ACE torso picture (full body-image rect)
if (isNull _ref) then {_ref = _ctrlGroup controlsGroupCtrl 70113;};
if (isNull _ref) exitWith {};
private _display = ctrlParent _ctrlGroup;
private _isMenu = ctrlIDD _display == 38580;                  // the medical menu (the peek overlay has no clicks)
// Displays can't be stored in mission variables (Arma shows a "does not support serialization" box), so the last
// menu display is kept in uiNamespace.
if (_isMenu && {!((uiNamespace getVariable ["ACME_tz_regionDisplay", displayNull]) isEqualTo _display)}) then {
    uiNamespace setVariable ["ACME_tz_regionDisplay", _display];
    ACME_tz_region = -1;
    call ACME_fnc_tzRegionActions;
};
if (_isMenu && {_selectionN != 1}) then {ACME_tz_region = -1;};
private _base = 7296000;
(ctrlPosition _ref) params ["_rx", "_ry", "_rw", "_rh"];
// The art is a 128x256 crop (x 192..320, y 64..320) of ACE's 512x512 body frame.
private _sub = [_rx + _rw * 0.375, _ry + _rh * 0.125, _rw * 0.25, _rh * 0.5];
private _fnc_pic = {
    params ["_idc", "_path"];
    private _c = _ctrlGroup controlsGroupCtrl _idc;
    if (isNull _c) then {
        _c = _display ctrlCreate ["RscPicture", _idc, _ctrlGroup];
        _c ctrlSetText _path;
        _c ctrlEnable false;
    };
    _c ctrlSetPosition _sub;
    _c ctrlCommit 0;
    _c
};
private _fills = [[_base, "\acme_torso\ui\region_chest_ca.paa"] call _fnc_pic, [_base + 1, "\acme_torso\ui\region_abdomen_ca.paa"] call _fnc_pic];
private _cut = [_base + 2, "\acme_torso\ui\region_cut_s_ca.paa"] call _fnc_pic;
private _outlines = [[_base + 3, "\acme_torso\ui\region_chest_s_ca.paa"] call _fnc_pic, [_base + 4, "\acme_torso\ui\region_abdomen_s_ca.paa"] call _fnc_pic];

// One click target on the display, above ACE's torso button and over its rect (frame x 210..302, y 94..252, so the
// arm and leg buttons stay reachable). The click picks Chest or Abdomen/groin from where the cursor is, against
// the same diaphragm curve the art is cut along (frame: midline x 255.5, curve half width 46, xiphoid row 147,
// 37 px per 12 cm; screen left = casualty's right).
if (_isMenu) then {
    (ctrlPosition _ctrlGroup) params ["_gx", "_gy"];
    private _ox = _gx + _rx;
    private _oy = _gy + _ry;
    private _b = _display displayCtrl (_base + 10);
    if (isNull _b) then {
        _b = _display ctrlCreate ["ACME_tz_RegionButton", _base + 10];
        _b ctrlSetTooltip "Select Chest / Abdomen";
        _b ctrlAddEventHandler ["ButtonClick", {
            params ["_b"];
            (_b getVariable ["ACME_tz_frame", [0, 0, 1, 1]]) params ["_ox", "_oy", "_rw", "_rh"];
            getMousePosition params ["_mx", "_my"];
            private _fx = (_mx - _ox) / _rw * 512;
            private _fy = (_my - _oy) / _rh * 512;
            private _dx = _fx - 255.5;
            private _th = (asin (((abs _dx) / 46) min 1)) * ([1, -1] select (_dx > 0));
            private _dcm = 17 + (_fy - 147) * 12 / 37;
            ace_medical_gui_selectedBodyPart = 1;
            ACME_tz_region = [_th, _dcm] call ACME_fnc_tzRegionOf;
        }];
    };
    _b setVariable ["ACME_tz_frame", [_ox, _oy, _rw, _rh]];
    _b ctrlSetPosition [_ox + _rw * 210 / 512, _oy + _rh * 94 / 512, _rw * 92 / 512, _rh * 158 / 512];
    _b ctrlCommit 0;
};

private _torsoSel = _selectionN == 1;
private _region = [-1, missionNamespace getVariable ["ACME_tz_region", -1]] select (_isMenu && _torsoSel);
private _outlineColor = missionNamespace getVariable ["ace_medical_gui_bodypartOutlineColor", [1, 1, 1, 1]];
private _dim = +_outlineColor;
_dim set [3, (_outlineColor select 3) * 0.45];
if (_region >= 0) then {(_ctrlGroup controlsGroupCtrl 6085) ctrlShow false;};   // ACE's whole torso outline
{
    _x ctrlSetTextColor _outlineColor;
    _x ctrlShow (_forEachIndex == _region);
} forEach _outlines;

private _hits = if (isNull _target || {!(missionNamespace getVariable ["ACME_tz_enabled", true])}) then {[]} else {[_target] call ACME_fnc_tzActive};
// Damage per region, each hit placed above or below the diaphragm.
private _rd = [0, 0];
{
    _x params ["", "", "_th", "_dcm", "", ["_dmg", 0.1]];
    private _i = [_th, _dcm] call ACME_fnc_tzRegionOf;
    _rd set [_i, (_rd select _i) + (_dmg max 0.05)];
} forEach _hits;
private _max = selectMax _rd;
_cut ctrlSetTextColor _dim;
_cut ctrlShow (_region < 0 && {_torsoSel || {_max > 0}});   // a picked region's own outline closes the cut
if (_max <= 0) exitWith {{_x ctrlShow false;} forEach _fills;};

// The torso's own value on ACE's scale, as ACM's updateBodyImage computes it.
private _bleed = 0;
{
    if (_x isEqualType [] && {count _x >= 3}) then {_bleed = _bleed + ((_x select 1) * (_x select 2));};
} forEach ((_target getVariable ["ace_medical_openWounds", createHashMap]) getOrDefault ["body", []]);
private _damageN = 0;
if (_bleed <= 0) then {
    private _dmg = (_target getVariable ["ace_medical_bodyPartDamage", [0, 0, 0, 0, 0, 0]]) param [1, 0];
    private _thr = if (missionNamespace getVariable ["ACM_damage_enable", false]) then {
        [missionNamespace getVariable ["ACM_damage_bodyTraumaDeathThresholdAI", 1],
         missionNamespace getVariable ["ACM_damage_bodyTraumaDeathThreshold", 1]] select (isPlayer _target)
    } else {
        (_target getVariable ["ace_medical_damageThreshold",
            [missionNamespace getVariable ["ace_medical_AIDamageThreshold", 1],
             missionNamespace getVariable ["ace_medical_playerDamageThreshold", 1]] select (isPlayer _target)]) * 1.5
    };
    _damageN = ((_dmg / (0.01 max _thr)) min 1) max 0;
};
private _neutral = [0] call ace_medical_gui_fnc_damageToRGBA;
_ref ctrlSetTextColor [1, 1, 1, 0];
{
    private _c = _fills select _forEachIndex;
    private _rel = _x / _max;
    private _col = if (_x <= 0) then {_neutral} else {
        if (_bleed > 0) then {[_bleed * _rel] call ace_medical_gui_fnc_bloodLossToRGBA} else {[_damageN * _rel] call ace_medical_gui_fnc_damageToRGBA}
    };
    _c ctrlSetTextColor _col;
    _c ctrlShow true;
} forEach _rd;
