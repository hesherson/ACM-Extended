// Block C: Talon r7b sag + tpb CPR/BVM poses. Bare casualty strapped; deck stills; CPR (hand gap), BVM (mask, knee vs
// pole), 6 s BVM smoothness per frame on the Talon and on the ground. Helpers from R7B.VR.
TR_m = {params ["_o", "_p"]; _o modelToWorldVisual ([_p select 0, _p select 2, _p select 1] vectorDiff (boundingCenter _o))};
TR_p3dW = {params ["_o", "_asl"]; private _m = (_o worldToModelVisual (ASLToAGL _asl)) vectorAdd (boundingCenter _o); [_m select 0, _m select 2, _m select 1]};
TR_root = {private _a = _this; while {!isNull attachedTo _a} do {_a = attachedTo _a}; _a};
TR_bed = {
    params ["_pat", "_occ"];
    private _pv = [_pat, "pelvis"] call TQ_bp; private _hd = [_pat, "head"] call TQ_bp;
    private _all = nearestObjects [ASLToAGL _pv, ["ACME_Talon_Occupied", "ACME_Talon_Open"], 4];
    private _vis = _all select {!isObjectHidden _x && {_x isKindOf "ACME_Talon_Occupied"}};
    private _bed = if (_vis isEqualTo []) then {_occ} else {_vis select 0};
    private _s = if (((([_bed, _hd] call TR_p3dW) select 2) - (([_bed, _pv] call TR_p3dW) select 2)) >= 0) then {1} else {-1};
    (format ["C bed %1 head to p3d %2z occupied phase %3", typeOf _bed, ["-", "+"] select (_s > 0), (_bed animationSourcePhase "occupied") toFixed 3]) call TQ_log;
    [_bed, _s]
};
CB_anim = {toLowerANSI animationState player};
CB_breathOn = false;
CB_breather = [] spawn {while {true} do {if (CB_breathOn) then {missionNamespace setVariable ["ACM_breathing_BVM_BreathRequest", true]}; sleep 6;}};
CB_stopAll = {
    CB_breathOn = false;
    player setVariable ["ACM_circulation_CPR_Loop", false];
    player setVariable ["ACM_circulation_CPR_Cancel", true];
    missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false];
    [{!("acme_cpr" in (call CB_anim)) && {!("acme_bvm" in (call CB_anim))}}, 12] call TQ_wait;
    sleep 3;
    player setVariable ["ACM_circulation_CPR_Cancel", false];
    if (!isNull attachedTo player) then {detach player;};
    player setVariable ["ACME_poseFree", [], false];
};
// casualty axes: [chest ASL, head ASL, along (to head), across (X)]
CB_axes = {
    params ["_c"];
    private _pv = [_c, "pelvis"] call TQ_bp; private _hd = [_c, "head"] call TQ_bp; private _ch = [_c, "spine3"] call TQ_bp;
    private _ax = _hd vectorDiff _pv; _ax set [2, 0]; _ax = vectorNormalized _ax;
    [_ch, _hd, _ax, [_ax select 1, -(_ax select 0), 0]]
};
// R7B oblique: from the side away from the medic, toward the feet, raised
CB_shot = {
    params ["_name", "_c", "_focus"];
    ([_c] call CB_axes) params ["_ch", "_hd", "_ax", "_X"];
    private _side = if ((((getPosASLVisual player) vectorDiff _ch) vectorDotProduct _X) >= 0) then {1} else {-1};
    private _aim = if (_focus == "head") then {(_ch vectorAdd _hd) vectorMultiply 0.5} else {_ch};
    private _eye = ((_aim vectorAdd (_X vectorMultiply (-1.5 * _side))) vectorAdd (_ax vectorMultiply -0.6)) vectorAdd [0, 0, 1.0];
    [ASLToAGL _eye, ASLToAGL (_aim vectorAdd [0, 0, 0.1]), 0.65, _name] call TQ_at;
};
// the casualty's chest surface under a hand: [hand ASL, surface z or -1]
CB_handGap = {
    params ["_c", "_hand"];
    private _h = player modelToWorldVisualWorld (player selectionPosition [_hand, "FireGeometry", "AveragePoint"]);
    private _hits = lineIntersectsSurfaces [_h vectorAdd [0, 0, 0.25], _h vectorAdd [0, 0, -0.5], player, objNull, true, 6, "FIRE", "GEOM"];
    private _i = _hits findIf {((_x select 2) isEqualTo _c) || {(_x select 3) isEqualTo _c}};
    if (_i < 0) exitWith {[_h, -99]};
    [_h, (_h select 2) - ((_hits select _i) select 0 select 2)]
};
CB_cpr = {
    params ["_tag", "_c", "_close"];
    ([_c] call CB_axes) params ["_st", "", "", "_X"];
    private _at = _st vectorAdd (_X vectorMultiply 1.0);
    _at set [2, getTerrainHeightASL _at];
    player switchMove "AmovPercMstpSnonWnonDnon";
    player setPosASL _at; player setDir (_at getDir _st); player setVelocity [0, 0, 0];
    sleep 1;
    [player, _c] call ACM_circulation_fnc_beginCPR;
    private _ok = [{"acme_cpr" in (call CB_anim) && {!("_in" in (call CB_anim))}}, 20] call TQ_wait;
    (format ["C CPR %1 loop %2 anim %3 attached %4", _tag, _ok, call CB_anim, typeOf attachedTo player]) call TQ_log;
    sleep 2;
    // hand gap over 3 s of compressions, every frame
    TQ_samples = [];
    TQ_sampCode = compile format ["private _c = %1; [diag_tickTime, ([_c, 'lefthand'] call CB_handGap) select 1, ([_c, 'righthand'] call CB_handGap) select 1]", "TQ_cprCas"];
    TQ_cprCas = _c;
    TQ_sampOn = true; sleep 3; TQ_sampOn = false;
    private _g = TQ_samples select {(_x select 1) > -90 && {(_x select 2) > -90}};
    private _mid = _g apply {((_x select 1) + (_x select 2)) / 2};
    (format ["C CPRGAP %1 frames %2 (with surface %3): hand centre above chest surface min %4 max %5 mean %6 (FireGeometry hand points, Fire LOD chest)", _tag, count TQ_samples, count _g,
        if (_mid isEqualTo []) then {"n/a"} else {(selectMin _mid) toFixed 3}, if (_mid isEqualTo []) then {"n/a"} else {(selectMax _mid) toFixed 3},
        if (_mid isEqualTo []) then {"n/a"} else {((_mid call {private _s = 0; {_s = _s + _x} forEach _this; _s}) / count _mid) toFixed 3}]) call TQ_log;
    if (_close) then {
        ([_c] call CB_axes) params ["_ch", "", "_ax", "_X2"];
        private _side = if ((((getPosASLVisual player) vectorDiff _ch) vectorDotProduct _X2) >= 0) then {1} else {-1};
        // side view at chest height, from the casualty's other side
        [ASLToAGL ((_ch vectorAdd (_X2 vectorMultiply (-1.3 * _side))) vectorAdd [0, 0, 0.05]), ASLToAGL (_ch vectorAdd [0, 0, 0.12]), 0.45, "c_" + _tag + "_cpr_side_chest"] call TQ_at;
        ["c_" + _tag + "_cpr_oblique", _c, "chest"] call CB_shot;
    };
    call CB_stopAll;
};
CB_bvm = {
    params ["_tag", "_c", "_bed"];
    player switchMove "AmovPercMstpSnonWnonDnon";
    sleep 0.5;
    [player, _c, false, false] call ACM_breathing_fnc_useBVM;
    private _ok = [{"acme_bvm_head" in (call CB_anim) && {!("_in" in (call CB_anim))}}, 25] call TQ_wait;
    (format ["C BVM %1 loop %2 anim %3 attached %4", _tag, _ok, call CB_anim, typeOf attachedTo player]) call TQ_log;
    CB_breathOn = true;
    sleep 3;
    // 6 s at every frame: casualty head and the medic's right hand
    TQ_samples = [];
    TQ_bvmCas = _c;
    TQ_sampCode = {[diag_tickTime, TQ_bvmCas modelToWorldVisualWorld (TQ_bvmCas selectionPosition ["head", "FireGeometry", "AveragePoint"]),
        player modelToWorldVisualWorld (player selectionPosition ["righthand", "FireGeometry", "AveragePoint"])]};
    TQ_sampOn = true; sleep 6; TQ_sampOn = false;
    private _s = +TQ_samples;
    {
        private _k = _x;
        private _mx = 0; private _big = []; private _t0 = (_s select 0) select 0;
        for "_i" from 1 to (count _s - 1) do {
            private _j = ((_s select _i) select _k) distance ((_s select (_i - 1)) select _k);
            _mx = _mx max _j;
            if (_j > 0.02) then {_big pushBack [(((_s select _i) select 0) - _t0) toFixed 3, _j toFixed 3]};
        };
        (format ["C BVMSMOOTH %1 %2: frames %3 over %4 s, max frame-to-frame jump %5 m, jumps > 2 cm (t, m): %6", _tag, ["", "", "casualty head", "medic right hand"] select (_k + 1),
            count _s, ((((_s select (count _s - 1)) select 0)) - _t0) toFixed 2, _mx toFixed 4, _big]) call TQ_log;
    } forEach [1, 2];
    ([_c] call CB_axes) params ["_ch", "_hd", "_ax", "_X"];
    // mask close-up from beside the head, and a low still from the medic's side at knee height
    [ASLToAGL ((_hd vectorAdd (_X vectorMultiply 0.75)) vectorAdd (_ax vectorMultiply -0.25) vectorAdd [0, 0, 0.25]), ASLToAGL (_hd vectorAdd [0, 0, 0.05]), 0.4, "c_" + _tag + "_bvm_mask"] call TQ_at;
    private _kn = [player, "leftleg"] call TQ_bp;
    private _out = (getPosASLVisual player) vectorDiff _hd; _out set [2, 0]; _out = vectorNormalized _out;
    private _sideV = [_out select 1, -(_out select 0), 0];
    [ASLToAGL ((_kn vectorAdd (_sideV vectorMultiply 1.2)) vectorAdd [0, 0, 0.05 - ((_kn select 2) - getTerrainHeightASL _kn) + 0.30]), ASLToAGL _kn, 0.6, "c_" + _tag + "_bvm_knee_low"] call TQ_at;
    ["c_" + _tag + "_bvm_oblique", _c, "head"] call CB_shot;
    // medic's knees/shins vs the Talon poles (p3d x +-0.257, y 0.119, along z)
    if (!isNull _bed) then {
        private _bb = boundingBoxReal _bed; private _bc = boundingCenter _bed;
        private _z0 = (_bb#0#1) + (_bc#1); private _z1 = (_bb#1#1) + (_bc#1);
        private _best = [99, ""];
        {
            private _sel = _x;
            private _pts = [player selectionPosition [_sel, "FireGeometry", "AveragePoint"]] + ((player selectionPosition [_sel, "FireGeometry", "BoundingBox"]) call {
                params ["_a", "_b"]; [[_a#0,_a#1,_a#2],[_b#0,_a#1,_a#2],[_a#0,_b#1,_a#2],[_b#0,_b#1,_a#2],[_a#0,_a#1,_b#2],[_b#0,_a#1,_b#2],[_a#0,_b#1,_b#2],[_b#0,_b#1,_b#2]]});
            {
                private _q = [_bed, player modelToWorldVisualWorld _x] call TR_p3dW;
                private _zc = ((_q select 2) max _z0) min _z1;
                {
                    private _dd = ([(_q select 0) - _x, (_q select 1) - 0.119, (_q select 2) - _zc] call {vectorMagnitude _this}) - 0.0125;
                    if (_dd < (_best select 0)) then {_best = [_dd, format ["%1 pt %2 p3d %3", _sel, _forEachIndex, _q call TQ_f3]]};
                } forEach [0.257, -0.257];
            } forEach _pts;
        } forEach ["leftleg", "rightleg", "leftupleg", "rightupleg"];
        (format ["C KNEEPOLE %1: min distance medic leg points (avg + FireGeometry box corners) to a Talon pole surface %2 m at %3 (negative = inside the pole)", _tag, (_best select 0) toFixed 3, _best select 1]) call TQ_log;
    };
    call CB_stopAll;
};

private _base = [5030, 5000, 0];
(format ["C clear spot: %1 objects within 12 m", [_base] call TQ_clear]) call TQ_log;
removeAllWeapons player;
player addItem "ACME_PocketBVM";
[_base vectorAdd [-1, -5, 0], 0] call TQ_place;
private _g = createGroup [west, true];
private _pat = _g createUnit ["B_Soldier_F", _base vectorAdd [1.7, 0, 0], [], 0, "CAN_COLLIDE"];
_pat setDir 0; _pat allowDamage false; _pat disableAI "ALL"; removeAllWeapons _pat; removeBackpack _pat;
TR_pat = _pat;
private _t = createVehicle ["ACME_Talon_Open", _base, [], 0, "CAN_COLLIDE"];
_t setDir 0; _t setPosATL _base;
sleep 3;
[_pat, true, 1e6, true] call ace_medical_fnc_setUnconscious;
sleep 11;
[_base vectorAdd [-1.4, 0, 0], 90] call TQ_place; sleep 0.5;
[player, "strap", _pat, _t] call acme_sked_fnc_request;
private _ok = [{!isNull (TR_pat getVariable ["acme_sked_litter", objNull])}, 15] call TQ_wait;
sleep 5;
private _occ = _pat getVariable ["acme_sked_litter", objNull];
(format ["C strap ok %1 on %2", _ok, typeOf _occ]) call TQ_log;
([_pat, _occ] call TR_bed) params ["_bed", "_s"];
[_base vectorAdd [-4, -5, 0], 0] call TQ_place; sleep 0.5;
// sag: side at deck level, foot end at deck level, low 3/4 under the middle hinge
[[_bed, [1.7 * _s, 0.09, 0.0]] call TR_m, [_bed, [0, 0.09, 0.0]] call TR_m, 0.75, "c1_sag_side_deck"] call TQ_at;
[[_bed, [0.0, 0.05, -1.7 * _s]] call TR_m, [_bed, [0, 0.05, 0.0]] call TR_m, 0.4, "c2_sag_foot_end_deck"] call TQ_at;
[[_bed, [0.75, 0.03, -0.55 * _s]] call TR_m, [_bed, [0, 0.07, 0.0]] call TR_m, 0.55, "c3_low34_middle_hinge"] call TQ_at;
// raised underside at the head spreader (litter on a Logic, casualty attached comes along)
private _w0 = getPosWorld _bed; private _p0 = getPosASL _bed; private _v0 = [vectorDir _bed, vectorUp _bed];
private _h = (createGroup [sideLogic, true]) createUnit ["Logic", ASLToAGL _p0, [], 0, "CAN_COLLIDE"];
_h setPosWorld _w0; _h setVectorDirAndUp _v0;
_bed attachTo [_h, [0, 0, 0]]; _bed setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
sleep 0.5;
_h setPosWorld (_w0 vectorAdd [0, 0, 0.8]);
sleep 2;
[[_bed, [0.85, -0.32, (0.61 - 0.30) * _s]] call TR_m, [_bed, [0, 0.07, 0.61 * _s]] call TR_m, 0.6, "c4_raised_head_spreader_below"] call TQ_at;
_h setPosWorld _w0; sleep 1;
detach _bed; _bed setPosASL _p0; _bed setVectorDirAndUp _v0; deleteVehicle _h;
sleep 1.5;
// CPR and BVM on the Talon
["talon", _pat, true] call CB_cpr;
["talon", _pat, _bed] call CB_bvm;
// unstrap: ground comparison
[_base vectorAdd [-1.4, 0, 0], 90] call TQ_place; sleep 0.5;
[player, "unstrap", _occ] call acme_sked_fnc_request;
_ok = [{isNull (TR_pat getVariable ["acme_sked_litter", objNull])}, 15] call TQ_wait;
sleep 3;
_pat setPosATL (_base vectorAdd [3.5, 0, 0]); sleep 3;
(format ["C unstrapped %1; casualty moved to the ground", _ok]) call TQ_log;
["ground", _pat, false] call CB_cpr;
["ground", _pat, objNull] call CB_bvm;
terminate CB_breather;
{deleteVehicle _x} forEach ([_pat] + (nearestObjects [_base, ["ACME_Talon_Open", "ACME_Talon_Occupied"], 6]));
