/* Consume only the ultrasound instrument, its panel and a probe in hand.
   The display and a native button can both receive the same physical press. */
disableSerialization;
params ["_d","_button",["_p",[]]];
if !(_button in [0,1]) exitWith {false};
private _signature = [diag_frameNo,_button];
if ((_d getVariable ["ACME_IV_USPress",[]]) isEqualTo _signature) exitWith {true};
private _slot = _d getVariable ["ACME_IV_USSlot",controlNull];
if (isNull _slot || {!ctrlShown _slot}) exitWith {false};
if (_p isEqualTo []) then {_p = [] call ACME_fnc_ivMinigameCursor;};
if (count _p != 2) exitWith {false};
_p params ["_mx","_my"];
private _over = {
    params ["_c"];
    if (isNull _c || {!ctrlShown _c}) exitWith {false};
    (ctrlPosition _c) params ["_x0","_y0","_w","_h"];
    _mx >= _x0 && {_mx <= _x0+_w} && {_my >= _y0} && {_my <= _y0+_h}
};
private _moving = _d getVariable ["ACME_IV_USMoving",false];
private _locked = (_d getVariable ["ACME_IV_USLock",[]]) isNotEqualTo [];
private _used = {
    _d setVariable ["ACME_IV_USPress",_signature];
    true
};
private _canUse = {[_d] call ACME_fnc_ivUSAllowed};
if (_button == 1) exitWith {
    if ((uiNamespace getVariable ["ACME_IV_InsStage",""]) == "thread"
        && {(uiNamespace getVariable ["ACME_IV_InsFrame",0]) >= 11}) exitWith {false};
    // The angled grip occupies only part of the square texture. The empty
    // corners must still allow a catheter retraction or band removal.
    private _onGrip = {
        private _probe = _d getVariable ["ACME_IV_USProbe",controlNull];
        if (isNull _probe || {!ctrlShown _probe}) exitWith {false};
        (ctrlPosition _probe) params ["_px","_py","_pw","_ph"];
        private _neck = uiNamespace getVariable ["ACME_IV_EJMode",false];
        private _ax = [0.484375,0.515625] select _neck;
        private _ay = [0.90625,0.09375] select _neck;
        private _yaw = _d getVariable ["ACME_IV_USYaw",0];
        private _dx = (_mx-_px)/_pw-_ax;
        private _dy = (_my-_py)/_ph-_ay;
        private _a = _ax + _dx*cos _yaw + _dy*sin _yaw;
        private _b = _ay - _dx*sin _yaw + _dy*cos _yaw;
        if (uiNamespace getVariable ["ACME_IV_EJMode",false]) then {_a=1-_a; _b=1-_b;};
        _b >= 0.16 && {_b <= 0.95} && {abs (_a - (0.67-0.20*_b)) <= ([0.14,0.20] select (_b>0.68))}
    };
    if (_moving || {_locked && {call _onGrip}}) exitWith {
        [_d] call ACME_fnc_ivUSReset;
        playSound "ACE_Sound_Click";
        call _used
    };
    false
};
if ([_slot] call _over) exitWith {
    if (_moving) exitWith {[_d] call ACME_fnc_ivUSReset; call _used};
    if (_locked || {!(call _canUse)} || {_d getVariable ["ACME_IV_FinishBusy",false]}
        || {(uiNamespace getVariable ["ACME_IV_InsStage",""]) != ""}
        || {(uiNamespace getVariable ["ACME_IV_PullIdx",-1]) >= 0}
        || {(uiNamespace getVariable ["ACME_IV_Held","none"]) != "none"}) exitWith {call _used};
    uiNamespace setVariable ["ACME_IV_Dragging",false];
    _d setVariable ["ACME_IV_USMoving",true];
    _d setVariable ["ACME_IV_USFace",uiNamespace getVariable ["ACME_IV_View",""]];
    {if (!isNull _x) then {_x ctrlShow true;};} forEach (_d getVariable ["ACME_IV_USPanel",[]]);
    if (isNull (_d getVariable ["ACME_IV_USWeb",controlNull])) then {
        [_d] call ACME_fnc_ivUSWeb;
    };
    playSound "ACE_Sound_Click";
    call _used
};
if (!_moving && {!_locked}) exitWith {false};
if ([_d getVariable ["ACME_IV_USToggle",controlNull]] call _over) exitWith {
    private _on = !(_d getVariable ["ACME_IV_USCenter",false]);
    _d setVariable ["ACME_IV_USCenter",_on];
    (_d getVariable ["ACME_IV_USLine",controlNull]) ctrlSetText (["CENTERLINE    OFF","CENTERLINE    ON"] select _on);
    _d setVariable ["ACME_IV_USFrameAt",0];
    playSound "ACE_Sound_Click";
    call _used
};
if ([_d getVariable ["ACME_IV_USScreen",controlNull]] call _over ||
    {[_d getVariable ["ACME_IV_USHint",controlNull]] call _over}) exitWith {call _used};
if (!_moving) exitWith {false};
if !(call _canUse) exitWith {[_d] call ACME_fnc_ivUSReset; call _used};
private _body = uiNamespace getVariable ["ACME_IV_BodyRect",[]];
if (count _body < 4) exitWith {call _used};
_body params ["_bx","_by","_bw","_bh"];
private _u = (_mx-_bx)/_bw;
private _v = (_my-_by)/_bh;
private _scan = [_u,_v] call ACME_fnc_ivUSScan;
if (_scan isNotEqualTo []) then {
    _d setVariable ["ACME_IV_USLock",[_u,_v,uiNamespace getVariable ["ACME_IV_BodyPart",""],uiNamespace getVariable ["ACME_IV_View",""],_scan select 0]];
    _d setVariable ["ACME_IV_USMoving",false];
    _d setVariable ["ACME_IV_USFrameAt",0];
    playSound "ACE_Sound_Click";
};
call _used
