/* The native probe follows the cursor every frame. Send only a numeric slice to
   the browser at 15 Hz. No extra per-frame handler lives beyond the IV display. */
disableSerialization;
params ["_d","_u","_v"];
private _now = diag_tickTime;
if (_now >= (_d getVariable ["ACME_IV_USCheckAt",0])) then {
    _d setVariable ["ACME_IV_USCheckAt",_now + 0.25];
    private _allow = [_d] call ACME_fnc_ivUSAllowed;
    if (_allow isNotEqualTo (_d getVariable ["ACME_IV_USEligible",false])) then {
        _d setVariable ["ACME_IV_USEligible",_allow];
        if (_allow && {isNil {_d getVariable "ACME_IV_USTile"}}) then {[_d] call ACME_fnc_ivUSInit;};
        {if (!isNull _x) then {_x ctrlShow _allow;};} forEach (_d getVariable ["ACME_IV_USTile",[]]);
        if (!_allow) then {[_d] call ACME_fnc_ivUSReset;};
    };
};
if !(_d getVariable ["ACME_IV_USEligible",false]) exitWith {};
private _lock = _d getVariable ["ACME_IV_USLock",[]];
private _locked = _lock isNotEqualTo [];
private _moving = _d getVariable ["ACME_IV_USMoving",false];
private _free = (uiNamespace getVariable ["ACME_IV_Held","none"]) == "none" &&
    {(uiNamespace getVariable ["ACME_IV_InsStage",""]) == ""} &&
    {!(_d getVariable ["ACME_IV_FinishBusy",false])} &&
    {(uiNamespace getVariable ["ACME_IV_PullIdx",-1]) < 0};
private _text = if (_locked) then {"Probe locked"} else {
    if (_moving) then {"Return probe"} else {["Free a hand","Pick up probe"] select _free}
};
if (_text != (_d getVariable ["ACME_IV_USButtonText",""])) then {
    (_d getVariable ["ACME_IV_USStatus",controlNull]) ctrlSetText _text;
    _d setVariable ["ACME_IV_USButtonText",_text];
};
if (!_moving && {!_locked}) exitWith {};
if ((_moving && {!_free}) || {(_d getVariable ["ACME_IV_USFace",""]) != (uiNamespace getVariable ["ACME_IV_View",""])}) exitWith {
    [_d] call ACME_fnc_ivUSReset;
};
if (_locked) then {_u = _lock select 0; _v = _lock select 1;};
private _body = uiNamespace getVariable ["ACME_IV_BodyRect",[]];
_body params ["_bx","_by","_bw","_bh"];
private _probe = _d getVariable ["ACME_IV_USProbe",controlNull];
private _width = (0.154 * _bh) min (0.175 * safeZoneH);
private _pw = _width * pixelW / (pixelH max 1e-9);
private _onPanel = !_locked && {(_bx+_u*_bw) <= safeZoneX + safeZoneW*0.25};
_probe ctrlShow !_onPanel;
// Both renders pivot on the blue index at the lens. The EJ grip runs down
// toward the torso, leaving the approach from above the index unobstructed.
private _neck = uiNamespace getVariable ["ACME_IV_EJMode",false];
private _ax = [0.484375,0.515625] select _neck;
private _ay = [0.90625,0.09375] select _neck;
_probe ctrlSetPosition [_bx+_u*_bw-_ax*_pw,_by+_v*_bh-_ay*_width,_pw,_width];
_probe ctrlSetAngle [_d getVariable ["ACME_IV_USYaw",0],_ax,_ay,false];
_probe ctrlCommit 0;
if (_now < (_d getVariable ["ACME_IV_USFrameAt",0])) exitWith {};
_d setVariable ["ACME_IV_USFrameAt",_now+1/15];
private _hint = _d getVariable ["ACME_IV_USHint",controlNull];
private _web = _d getVariable ["ACME_IV_USWeb",controlNull];
if !(_d getVariable ["ACME_IV_USReady",false]) exitWith {
    if (isNull _web || {_now - (_d getVariable ["ACME_IV_USLoadedAt",0]) > 6}) then {
        if (!isNull _web) then {_web ctrlShow false; _web ctrlEnable false;};
        (_d getVariable ["ACME_IV_USScreen",controlNull]) ctrlSetText "Scan unavailable";
        _hint ctrlSetText "Standard IV controls available";
    };
};
if (!ctrlShown _web) then {_web ctrlShow true;};
private _scan = if (_onPanel) then {[]} else {[_u,_v] call ACME_fnc_ivUSScan};
private _yaw = -(_scan param [15,0]);
if (_yaw != (_d getVariable ["ACME_IV_USYaw",0])) then {
    _d setVariable ["ACME_IV_USYaw",_yaw];
    _probe ctrlSetAngle [_yaw,_ax,_ay,false];
    _probe ctrlCommit 0;
};
private _contact = _scan isNotEqualTo [];
private _region = _scan param [4,0];
private _span = _scan param [1,0.092];
private _veins = _scan param [2,[]];
private _tip = [];
private _stage = uiNamespace getVariable ["ACME_IV_InsStage",""];
private _mode = _d getVariable ["ACME_IV_USVariant",1];
private _deficit = _scan param [7,0];
private _arrest = _scan param [8,false];
private _caption = "Move probe over skin";
if (_contact) then {
    _caption = "Click to lock";
    if (_locked) then {
        _caption = "Right-click probe to remove";
        if (_neck && {_mode == 2}) then {
            _caption = ["EJ only. Sweep the neck","EJ or IJ   /   Steer the tip"] select ((_veins findIf {(_x param [6,6]) == 7 && {(_x select 0) >= 0} && {(_x select 0) <= 1}}) >= 0);
        };
        if (_stage in ["advance","thread"]) then {
            private _guide = _d getVariable ["ACME_IV_USNeedle",[]];
            if (count _guide >= 5 && {(_guide select 0) isEqualTo _lock}) then {
                // Refresh the patient's circulation even with a stationary
                // needle. Freeze the last geometry once threading has begun.
                _d setVariable ["ACME_IV_USPerf",[_deficit,_arrest,_span]];
                if (_stage == "advance") then {
                    ["advance",_d,uiNamespace getVariable ["ACME_IV_InsProg",0],0] call ACME_fnc_ivUSNeedle;
                };
                _tip = _d getVariable ["ACME_IV_USTip",[]];
                _veins = _d getVariable ["ACME_IV_USShape",[]];
                _caption = if (_stage == "advance") then {
                    _d getVariable ["ACME_IV_USAimText","Steer the tip"]
                } else {
                    ["Scroll to thread","Right-click to withdraw"] select ((uiNamespace getVariable ["ACME_IV_InsFrame",0]) >= 11)
                };
            };
    // Anatomical context can still be visible outside an ACME access strip.
    if (_mode == 2 && {_veins isEqualTo []} && {_stage == ""}) then {
        _caption = ["No PIV target   /   Sweep","No PIV target   /   Reposition"] select _locked;
    };
        };
    };
    if (_tip isEqualTo []) then {
        _veins = [_d,_veins,[],_deficit,_arrest,_scan select 0,_u,_span,_locked] call ACME_fnc_ivUSWall;
    };
};
_hint ctrlSetText _caption;
private _line = [0,1] select (_d getVariable ["ACME_IV_USCenter",false]);
private _frame = [[0,1] select _contact,_mode,_line,431+_region*211,_scan param [5,0],
    _u/_span,_v/_span,_veins+(_scan param [3,[]]),_tip,[0,1] select _locked,_region,_deficit,[0,1] select _arrest];
_frame append (if (_contact) then {_scan select [9,6]} else {[[],0,0,-1,3.5,0]});
private _js = format ["(function(a){if(window.ivus){window.ivus.set(a);return;}var f=document.getElementsByTagName('iframe');for(var i=0;i<f.length;i++){f[i].contentWindow.postMessage({ivus:a},'*');}})(%1)",str _frame];
_web ctrlWebBrowserAction ["ExecJS",_js];
