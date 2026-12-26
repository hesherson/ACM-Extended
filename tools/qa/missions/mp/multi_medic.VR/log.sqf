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

// Block G: what this machine draws of each casualty's HPMK and gear, logged at each change (HPV), once a second:
// HPMK state, vest, uniform, animation, what he is fixed on, dropped HPMK anchors near him, local HPMK visuals,
// simple objects within 2.5 m, hidden, IV placement, Tempus Pro sensors.
if (hasInterface) then {
    [] spawn {
        waitUntil {sleep 0.5; !isNil "MPX_pat4"};
        MPS_hpv = ["", "", "", ""];
        while {true} do {
            {
                private _u = _x;
                private _lit = _u getVariable ["acme_sked_litter", objNull];
                private _pro = _u getVariable ["ACME_eq_pro", objNull];
                private _s = format ["%1|vest %2|uni %3|anim %4|on %5|drops %6|vis %7|simple %8|hidden %9|iv %10|sensors %11|pro on %12",
                    _u getVariable ["ACME_hpmk_state", ""], vest _u, uniform _u, toLowerANSI animationState _u, typeOf attachedTo _u,
                    count ((_u nearObjects ["Land_HelipadEmpty_F", 4]) select {_x getVariable ["ACME_hpmk_isBlanket", false]}),
                    count (missionNamespace getVariable ["ACME_hpmk_visuals", createHashMap]),
                    count ((allSimpleObjects []) select {_x distance _u < 2.5}), isObjectHidden _u,
                    ((_u getVariable ["ACM_circulation_IV_Placement", []]) param [2, []]) param [0, -1],
                    if (isNull _pro) then {"-"} else {_pro getVariable ["acme_tempus_sensors", []]}, if (isNull _pro) then {"-"} else {typeOf attachedTo _pro}];
                if (_s != (MPS_hpv select _forEachIndex)) then {
                    MPS_hpv set [_forEachIndex, _s];
                    (format ["HPV|%1|%2|%3|%4", profileName, MPS_phase select 0, _forEachIndex, _s]) call MPS_log;
                };
            } forEach [MPX_pat, MPX_pat2, MPX_pat3, MPX_pat4];
            sleep 1;
        };
    };
};
