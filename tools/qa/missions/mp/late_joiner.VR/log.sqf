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
        } forEach [missionNamespace getVariable ["MPX_pat", objNull], missionNamespace getVariable ["MPX_pat2", objNull]];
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
