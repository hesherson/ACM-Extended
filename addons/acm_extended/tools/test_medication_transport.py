"""Run the actual transport worker against controlled cardiac output and compressions."""
from test_b286_native_coagulation_performance import execute
from test_menu_death_lifecycle import ROOT, adapt


def test_arrest_compressions_pause_and_rosc():
    functions = ROOT / "addons/acm_extended/functions"
    flow = (functions / "fn_medicationTransportFlow.sqf").read_text()
    tick = adapt((functions / "fn_medicationTransportTick.sqf").read_text())
    code = "ACME_fnc_medicationTransportFlow={" + flow + "};\n"
    code += "ACME_fnc_medicationTransportTick={" + tick + "};\n"
    execute(code + """
        private _ok = true;
        private _patient = profileNamespace;
        private _time = 100;
        private _compressing = false;
        private _output = 0;
        private _arrived = [0,0];
        private _classes = ["TXA_IV","Morphine"];
        ACME_fnc_clinicalClock = {_time};
        ACM_core_fnc_cprActive = {_compressing};
        ace_medical_status_fnc_getCardiacOutput = {_output};
        ace_medical_treatment_fnc_medicationLocal = {
            _this params ["","","_class","_amount"];
            private _idx = _classes find _class;
            _arrived set [_idx,(_arrived select _idx) + _amount];
        };
        private _step = {
            _time = _time + 1;
            [_patient,_patient getVariable ["ACME_medicationPendingFlow",[]],1] call ACME_fnc_medicationTransportTick;
        };
        private _check = {
            if !(_arrived isEqualTo _this) then {
                _ok = false;
                diag_log format ["B286_COAG_FAIL got %1 wanted %2",_arrived,_this];
            };
        };
        _patient setVariable ["ACME_medicationPendingFlow",[
            ["LeftArm","TXA_IV",1000,true,[],1,_time],
            ["LeftArm","Morphine",5,false,[],1,_time]
        ]];
        _patient setVariable ["ace_medical_inCardiacArrest",true];
        for "_i" from 1 to 60 do {call _step};
        [0,0] call _check;
        _compressing = true;
        for "_i" from 1 to 4 do {call _step};
        [250,1.25] call _check;
        for "_i" from 1 to 4 do {call _step};
        [500,2.5] call _check;
        _compressing = false;
        for "_i" from 1 to 60 do {call _step};
        [500,2.5] call _check;
        _patient setVariable ["ace_medical_inCardiacArrest",false];
        call _step;
        [500,2.5] call _check;
        _output = 0.1;
        for "_i" from 1 to 10 do {call _step};
        [1000,5] call _check;
        if ((_patient getVariable "ACME_medicationPendingFlow") isNotEqualTo []) then {_ok = false};
    """)
