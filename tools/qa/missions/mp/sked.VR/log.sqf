// Shared per-frame logger (actor and watcher): what this machine DRAWS for the tracked things.
// MPS|F|phase|serverTime|tickTime|then per object: px,py,pz,dx,dy,dz,ux,uy,uz  or  -
MPS_log = {diag_log text ("MPS|" + _this)};
MPS_fmt = {
    params ["_o"];
    if (isNull _o) exitWith {"-"};
    // B437: a wheeled carrier being pulled is drawn by its local stand-in (fn_cartShown.sqf): log what is drawn
    private _sh = _o getVariable ["acme_cart_shown", objNull];
    if (!isNull _sh) then {_o = _sh};
    private _p = getPosWorldVisual _o; private _d = vectorDirVisual _o; private _u = vectorUpVisual _o;
    format ["%1,%2,%3,%4,%5,%6,%7,%8,%9", (_p#0) toFixed 4, (_p#1) toFixed 4, (_p#2) toFixed 4, (_d#0) toFixed 4, (_d#1) toFixed 4, (_d#2) toFixed 4, (_u#0) toFixed 4, (_u#1) toFixed 4, (_u#2) toFixed 4]
};
if (isNil "MPS_phase") then {MPS_phase = ["", 0]};
if (isNil "MPS_objs") then {MPS_objs = []};
if (isNil "MPS_eh") then {MPS_eh = addMissionEventHandler ["EachFrame", {
    private _ph = MPS_phase select 0;
    if (_ph == "") exitWith {};
    if (_ph != (missionNamespace getVariable ["MPS_lastPh", ""])) then {
        MPS_lastPh = _ph;
        ("PH|" + _ph + "|" + ((MPS_objs apply {if (isNull _x) then {"-"} else {private _sh = _x getVariable ["acme_cart_shown", objNull]; [typeOf _x, typeOf _sh + "(stand-in)"] select !isNull _sh}}) joinString ",")) call MPS_log;
    };
    private _parts = MPS_objs apply {[_x] call MPS_fmt};
    // (B439: last column, the seat point the first tracked thing that sits on one sits on, as drawn here)
    private _i = MPS_objs findIf {!isNull _x && {typeOf (attachedTo _x) == "ACME_SeatPoint"}};
    _parts pushBack (if (_i < 0) then {"-"} else {[attachedTo (MPS_objs select _i)] call MPS_fmt});
    ("F|" + _ph + "|" + (serverTime toFixed 4) + "|" + (diag_tickTime toFixed 4) + "|" + (_parts joinString "|")) call MPS_log;
}];};
// B439 treatment checks: the actor's animation as drawn here (at each change, with his feet over the ground), the
// casualty's HPMK state as known here (at each change), and the move-start event as it arrives here.
if (isNil "MPS_eh2") then {
    MPS_eh2 = addMissionEventHandler ["EachFrame", {
        private _a = missionNamespace getVariable ["MPX_actor", objNull];
        if (!isNull _a) then {
            private _s = toLowerANSI animationState _a;
            if (_s != (missionNamespace getVariable ["MPS_lastAnim", ""])) then {
                MPS_lastAnim = _s;
                (format ["ANIM|%1|%2|%3|%4|%5", diag_frameNo, diag_tickTime toFixed 4, MPS_phase select 0, _s, ((getPosATLVisual _a) select 2) toFixed 3]) call MPS_log;
            };
        };
        {
            if (!isNil "_x" && {!isNull _x}) then {
                private _k = format ["%1|%2|%3|%4|%5", toLowerANSI animationState _x, attachedTo _x, isObjectHidden _x, vest _x, uniform _x];
                private _v = format ["MPS_lastP%1", _forEachIndex];
                if (_k != (missionNamespace getVariable [_v, ""])) then {
                    missionNamespace setVariable [_v, _k];
                    (format ["PANIM|%1|%2|%3|%4|%5|%6|hidden %7|%8|%9", diag_frameNo, diag_tickTime toFixed 4, MPS_phase select 0, _forEachIndex, toLowerANSI animationState _x, typeOf attachedTo _x, isObjectHidden _x, vest _x, uniform _x]) call MPS_log;
                };
            };
        } forEach [missionNamespace getVariable ["MPX_pat", objNull], missionNamespace getVariable ["MPX_pat2", objNull], missionNamespace getVariable ["MPX_pat3", objNull]];
        private _p = missionNamespace getVariable ["MPX_pat", objNull];
        if (!isNull _p) then {
            private _h = _p getVariable ["ACME_hpmk_state", ""];
            if (_h != (missionNamespace getVariable ["MPS_lastHpmk", ""])) then {
                MPS_lastHpmk = _h;
                (format ["HPMK|%1|%2|%3|%4", diag_frameNo, diag_tickTime toFixed 4, MPS_phase select 0, _h]) call MPS_log;
            };
        };
    }];
    ["acme_patient_moving", {
        params ["_p", "_k"];
        (format ["MOVE|%1|%2|%3|%4", diag_frameNo, diag_tickTime toFixed 4, MPS_phase select 0, _k]) call MPS_log;
    }] call CBA_fnc_addEventHandler;
};

// B443c: the wheeled carrier's sound on this machine (fn_cartSoundLocal.sqf debug), four times a second, while H runs
[] spawn {
    waitUntil {sleep 0.5; !isNil "MPX_cart"};
    while {!isNull MPX_cart} do {
        private _d = MPX_cart getVariable ["acme_cartSound_dbg", []];
        (format ["SND|%1|%2|shown %3|hidden %4|grains %5|scrapes %6|last %7", diag_tickTime toFixed 3, _d apply {if (_x isEqualType 0) then {_x toFixed 3} else {_x}},
            typeOf (MPX_cart getVariable ["acme_cart_shown", objNull]), isObjectHidden MPX_cart,
            missionNamespace getVariable ["acme_cartSound_grains", 0], missionNamespace getVariable ["acme_drag_sounds", 0],
            missionNamespace getVariable ["acme_drag_soundLast", ""]]) call MPS_log;
        sleep 0.25;
    };
};
// v1.4.1.2: where the units mounted on a litter are drawn here, in the litter's own axes, every 2 s (B6 drift)
if (isNil "MPS_devLoop") then {MPS_devLoop = [] spawn {
    while {true} do {
        private _d = missionNamespace getVariable ["MPS_devs", []];
        if (count _d > 1 && {!isNull (_d select 0)}) then {
            private _l = _d select 0;
            (format ["DEV|%1|%2|%3", diag_tickTime toFixed 2, MPS_phase select 0, ((_d select [1, 9]) apply {if (isNull _x) then {"-"} else {
                ((_l worldToModelVisual (ASLToAGL getPosWorldVisual _x)) apply {_x toFixed 3}) joinString ","}}) joinString "|"]) call MPS_log;
        };
        sleep 2;
    };
}};
// v1.4.1.2 A1: the tow strap and handle this machine draws for a SKED (local simple objects near it), when asked
MPS_towLast = -1;
if (isNil "MPS_towEh") then {MPS_towEh = addMissionEventHandler ["EachFrame", {
    private _q = missionNamespace getVariable ["MPS_towCheck", []];
    if (_q isEqualTo [] || {(_q select 0) == MPS_towLast}) exitWith {};
    MPS_towLast = _q select 0;
    private _s = _q select 1;
    private _near = (allSimpleObjects []) select {_x distance _s < 6};
    private _cnt = createHashMap;
    {private _m = toLowerANSI ((getModelInfo _x) select 0); _cnt set [_m, (_cnt getOrDefault [_m, 0]) + 1]} forEach _near;
    (format ["TOW|%1|%2|%3|%4|towActive %5|tow_in_hand %6|hidden %7|counts %8", profileName, _q select 0, _q select 2, typeOf _s,
        _s getVariable ["acme_sked_towActive", false], _s animationPhase "tow_in_hand", isObjectHidden _s, (keys _cnt) apply {[_x, _cnt get _x]}]) call MPS_log;
}]};
