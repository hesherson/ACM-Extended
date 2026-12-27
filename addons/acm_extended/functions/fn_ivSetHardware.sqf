// All rigid pieces share the primary bag's transform. The patient tube always starts at
// the same downstream socket, including while an inline warmer is being fitted or removed.
params ["_bag","_model","_patient","_part","_line","_port","_stagedBranch"];
private _cfg = configFile >> "CfgVehicles" >> _model;
private _size = getText (_cfg >> "ACME_setSize");
private _mount = {
    params ["_path","_offset",["_parent",_bag]];
    private _object = createSimpleObject [_path,getPosWorld _bag,true];
    _object attachTo [_parent,_offset];
    _object
};
private _tick = {
    params ["_state","_handler"];
    _state params ["_bag","_model","_patient","_part","_line","_port","_stagedBranch","_size","_mount","_tail","_branchProps","_tailModel","_lastBranch","_warmerProps","_lumen","_lumenName"];
    if (isNull _bag) exitWith {
        {deleteVehicle _x} forEach ([_tail,_lumen]+_branchProps+_warmerProps);
        [_handler] call CBA_fnc_removePerFrameHandler;
    };
    private _branch = _stagedBranch;
    private _warm = _bag getVariable ["ACME_ivStagedWarm",false];
    // The warmer runs, with its green lamps lit, on a patient's line. A staged set's lamps are dark.
    private _running = false;
    if (!isNull _patient && {count _line >= 2}) then {
        _line params ["_site","_iv",["_uid",""]];
        private _key = toLowerANSI format ["%1#%2#%3",_part,_iv,_site];
        _warm = (_patient getVariable ["ACME_lineWarmers",createHashMap]) getOrDefault [_key,false];
        _running = _warm;
        _branch = [_patient,_part,_line] call ACME_fnc_ivCompanionBag;
    };
    private _clip = _bag getVariable ["ACME_ivPoleHead",attachedTo _bag];
    private _onCord = _clip isKindOf "ACME_IVCarabiner";
    private _poleSlot = _bag getVariable ["ACME_ivPoleSlot",-1];
    private _mate = if (_onCord) then {_clip getVariable ["ACME_ivRigMate",objNull]} else {objNull};
    private _paired = _branch isNotEqualTo [];
    _bag setVariable ["ACME_ivThermalTube",_warm || _paired];
    private _key = [_branch,_mate];
    private _file = if (_warm) then {(["qtts_clip_warmed","qtts_clip_pair_warmed"] select _paired)+(["_idle",""] select _running)} else {["iv_clear_tail","qtts_cold_tail"] select _paired};
    if (_file != _tailModel) then {
        private _new = ["\acm_extended\models\"+_file+".p3d",_port] call _mount;
        // Attach the chamber and fluid core to the same rigid assembly before retiring its predecessor.
        private _seat = [[0,0,0],[.05,0,.20]] select _paired;
        _bag setVariable ["ACME_ivChamberSeat",_port vectorAdd _seat];
        private _chamber = _bag getVariable ["ACME_dripChamber",objNull];
        if (!isNull _chamber) then {
            if (!_paired && {_model != "ACME_PropofolBottle"}) then {
                _chamber attachTo [_bag,[0,0,0],"iv_port"];
            } else {
                _chamber attachTo [_new,_seat];
            };
            _chamber setVectorDirAndUp [[0,1,0],[0,0,1]];
            _chamber animateSource ["hideSingleHead",[0,1] select _paired,true];
            _chamber setObjectTexture [3,["#(argb,8,8,3)color(0.028,0.13,0.42,1,co)","#(argb,8,8,3)color(0.70,0.035,0.018,1,co)"] select _paired];
        };
        if (!isNull _lumen) then {_lumen attachTo [_new,[0,0,0]]};
        deleteVehicle _tail;
        _tail = _new;
        {deleteVehicle _x} forEach _warmerProps;
        _warmerProps resize 0;
        if (_warm) then {
            _warmerProps append ([[objNull,_clip] select (_onCord || {_poleSlot >= 0}),_new,_bag,_size,_port,_poleSlot,_running] call ACME_fnc_ivRigWarmer);
        };
        private _outlet = if (_warm || _paired) then {_new selectionPosition ["fluid_out","Memory"]} else {[0,0,.136]};
        _new setVariable ["ACME_ivTailOutlet",_outlet];
        _bag setVariable ["ACME_ivFlexibleOutlet",_port vectorAdd _outlet];
        _bag setVariable ["ACME_ivRigBattery",_warmerProps param [0,objNull]];
        _state set [9,_new];
        _state set [11,_file];
        _bag setVariable ["ACME_ivInlineTail",_new];
        _bag setVariable ["ACME_ivTailSeat",_port];
    };
    private _wanted = if (_warm || _paired) then {
        "qtts_lumen_" + (["single","pair"] select _paired) + "_" + (_bag getVariable ["ACME_ivTubeFluid","clear"])
    } else {""};
    if (_wanted != _lumenName) then {
        deleteVehicle _lumen;
        _lumen = if (_wanted == "") then {objNull} else {["\acm_extended\models\"+_wanted+".p3d",[0,0,0],_tail] call _mount};
        _state set [14,_lumen];
        _bag setVariable ["ACME_ivLumen",_lumen];
        _state set [15,_wanted];
    };
    if (_key isEqualTo _lastBranch) exitWith {};
    {deleteVehicle _x} forEach _branchProps;
    _branchProps resize 0;
    _state set [12,_key];
    _bag setVariable ["ACME_ivBranchUID",_branch param [2,""]];
    _bag setVariable ["ACME_ivBranchFluid",_branch param [0,""]];
    _bag setVariable ["ACME_ivSecondaryBag",objNull];
    if (!_paired || {_onCord && {isNull _mate}}) exitWith {};
    _branch params ["_fluid","_volume",["_uid",""]];
    ([_fluid,_volume] call ACME_fnc_ivBagAppearance) params ["_secondModel","_tex"];
    private _secondCfg = configFile >> "CfgVehicles" >> _secondModel;
    private _secondPort = getArray (_secondCfg >> "ACME_lineOutlet");
    private _primaryHeight = getNumber (configFile >> "CfgVehicles" >> _model >> "ACME_hangerHeight");
    private _secondHeight = getNumber (_secondCfg >> "ACME_hangerHeight");
    private _offset = [0.210+(_port#0)-(_secondPort#0),(_port#1)-(_secondPort#1),_secondHeight-_primaryHeight+.035];
    private _second = [_secondModel,_offset] call _mount;
    if (_secondModel != "ACME_PropofolBottle") then {_secondPort = _second selectionPosition ["iv_port","Memory"]};
    if (_tex != "") then {_second setObjectTexture [0,_tex]};
    _bag setVariable ["ACME_ivSecondaryBag",_second];
    _branchProps pushBack _second;
    switch (true) do {
        case _onCord: {[_mate,_second,_secondModel] call ACME_fnc_ivRigBag};
        case (_poleSlot >= 0): {[_clip,_second,_secondModel,1-_poleSlot] call ACME_fnc_ivPoleBag};
        default {
            private _left = [0,0,-_primaryHeight];
            private _right = _offset vectorAdd [0,0,-_secondHeight];
            private _delta = _right vectorDiff _left;
            private _sling = ["\acm_extended\models\iv_double_hanger.p3d",_left] call _mount;
            private _dir = vectorNormalized _delta;
            _sling setVectorDirAndUp [_dir,vectorNormalized ((_dir vectorCrossProduct [0,0,1]) vectorCrossProduct _dir)];
            // B417: the sling is 19 cm between two bags hung 21 cm apart; kept within half to twice its size
            _sling setObjectScale ((vectorMagnitude _delta / .19) max 0.5 min 2);
            _branchProps pushBack _sling;
        };
    };
    [_bag,_second,_port,_secondPort,_branchProps] call ACME_fnc_ivYLeads;
};
private _state = [_bag,_model,_patient,_part,_line,_port,_stagedBranch,_size,_mount,objNull,[],"",[],[],objNull,""];
[_state,-1] call _tick;
[_tick,.2,_state] call CBA_fnc_addPerFrameHandler;
