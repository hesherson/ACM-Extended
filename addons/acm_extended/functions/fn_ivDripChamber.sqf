// The spike seats in the container port. The flexible line starts at the distal barb.
params ["_bag","_model","_fluid",["_patient",objNull],["_uid",""],["_part",""],["_line",[]],["_coil",objNull],["_stagedBranch",[]],["_branchOnly",false]];
private _port = getArray (configFile >> "CfgVehicles" >> _model >> "ACME_lineOutlet");
if (!isNull _bag && {_model != "ACME_PropofolBottle"}) then {
    _port = _bag selectionPosition ["iv_port","Memory"];
};
if (count _port != 3) exitWith {_port};
private _chamberClass = ["ACME_IVBagDripChamber","ACME_IVDripChamber"] select (_model == "ACME_PropofolBottle");
private _out = _port vectorAdd getArray (configFile >> "CfgVehicles" >> _chamberClass >> "ACME_tubeOutlet");
if (!hasInterface || {isNull _bag}) exitWith {_out};
private _fluidKind = switch (true) do {
    case (_model == "ACME_PropofolBottle"): {"propofol"};
    case (_fluid in ["blood","ACME_IVLine_Rope_Blood"]): {"blood"};
    case (_fluid in ["plasma","ACME_IVLine_Rope_Plasma"]): {"plasma"};
    default {"clear"};
};
_bag setVariable ["ACME_ivTubeFluid",_fluidKind];
private _fitting = createSimpleObject [_chamberClass,getPosWorld _bag,true];
private _color = switch (true) do {
    case (_model == "ACME_PropofolBottle"): {"#(argb,8,8,3)color(0.79,0.765,0.68,1,co)"};
    case (_fluid in ["blood","ACME_IVLine_Rope_Blood"]): {"#(argb,8,8,3)color(0.32,0.012,0.018,0.95,ca)"};
    case (_fluid in ["plasma","ACME_IVLine_Rope_Plasma"]): {"#(argb,8,8,3)color(0.78,0.55,0.16,0.58,ca)"};
    default {"#(argb,8,8,3)color(0.57,0.69,0.73,0.30,ca)"};
};
{_fitting setObjectTexture [_x,_color];} forEach [0,1,2];
_fitting animateSource ["hideDrop",1,true];
_fitting animateSource ["hideJet",1,true];
_bag setVariable ["ACME_dripChamber",_fitting];
if (_branchOnly) then {
    _fitting attachTo [_bag,_port];
} else {
    [_bag,_model,_patient,_part,_line,_port,_stagedBranch] call ACME_fnc_ivSetHardware;
};
[{
    params ["_state","_handler"];
    _state params ["_bag","_fitting","_patient","_uid","_part","_line","_last","_phase","_mode","_coil"];
    if (isNull _bag || {isNull _fitting}) exitWith {
        deleteVehicle _fitting;
        deleteVehicle _coil;
        [_handler] call CBA_fnc_removePerFrameHandler;
    };

    if (isNull _patient) exitWith {
        if (_mode != 0) then {
            _fitting animateSource ["hideDrop",1,true];
            _fitting animateSource ["hideJet",1,true];
            _state set [8,0];
        };
    };
    // Older holds can start just before the first owner tick assigns a physical bag ID.
    if (_uid == "" && {_line isNotEqualTo []} && {!(_state select 10)}) then {
        private _match = [_patient,_part,_line] call ACME_fnc_ivRunningBag;
        if (_match isNotEqualTo []) then {_uid = (_match#1) param [8,""]; _state set [3,_uid];};
    };
    private _rates = _patient getVariable "ACME_ivDropRates";
    private _branchUID = _bag getVariable ["ACME_ivBranchUID",""];
    private _hz = 0;
    if (!isNil "_rates" && {alive _patient}) then {
        _hz = _rates getOrDefault [_uid,0];
        if (_branchUID != "" && {_branchUID != _uid}) then {
            private _otherRate = _rates getOrDefault [_branchUID,0];
            if (_hz > 0 || {_otherRate > 0}) then {
                private _tint = if (_hz > 0) then {_state#11} else {
                    ["#(argb,8,8,3)color(0.32,0.012,0.018,0.95,ca)","#(argb,8,8,3)color(0.57,0.69,0.73,0.30,ca)"] select ((_bag getVariable ["ACME_ivBranchFluid",""]) == "fluid")
                };
                private _flowKind = if (_hz > 0) then {_state#13} else {
                    private _branchKind = _bag getVariable ["ACME_ivBranchFluid","fluid"];
                    if (_branchKind in ["blood","plasma","propofol"]) then {_branchKind} else {"clear"}
                };
                if (_flowKind != (_bag getVariable ["ACME_ivTubeFluid",""])) then {_bag setVariable ["ACME_ivTubeFluid",_flowKind]};
                if (_tint != (_state#12)) then {
                    {_fitting setObjectTexture [_x,_tint]} forEach [0,1,2];
                    _state set [12,_tint];
                };
            };
            _hz = _hz + _otherRate;
        } else {
            _bag setVariable ["ACME_ivTubeFluid",_state#13];
            if ((_state#12) != (_state#11)) then {
                {_fitting setObjectTexture [_x,_state#11]} forEach [0,1,2];
                _state set [12,_state#11];
            };
        };
    };
    // At wide-open rates successive drops merge into a visible column.
    private _next = if (_hz <= 0) then {0} else {if (_hz >= 16) then {2} else {1}};
    if (_next != _mode) then {
        _fitting animateSource ["hideDrop",[1,0] select (_next == 1),true];
        _fitting animateSource ["hideJet",[1,0] select (_next == 2),true];
        _phase = 0;
        _state set [8,_next];
    };
    private _now = CBA_missionTime;
    if (_next == 1) then {
        _phase = (_phase + ((_now - _last) max 0) * _hz) mod 1;
        private _release = 1 - ((.054 * _hz) min .90);
        private _fall = linearConversion [_release,1,_phase,0,1,true];
        _fitting animateSource ["dropFall",.12 * ((_phase / _release) min 1) + .88 * _fall^2,true];
    };
    _state set [6,_now];
    _state set [7,_phase];
},0,[_bag,_fitting,_patient,_uid,_part,_line,CBA_missionTime,0,0,_coil,_branchOnly,_color,_color,_fluidKind]] call CBA_fnc_addPerFrameHandler;
_bag getVariable ["ACME_ivFlexibleOutlet",_out]
