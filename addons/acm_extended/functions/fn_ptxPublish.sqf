/* Sole continuous canonical projection. Never disclose model state to providers. */
params ["_patient","_state",["_tension",false]];
if (isNull _patient || {!local _patient} || {count _state!=9}) exitWith {};
_state=+_state;
_state set [1,(_state select 1) max 0 min 32];
_state set [2,(_state select 2) max 0 min 1];
_state set [3,(_state select 3) max 0 min 86400];
_state set [4,(_state select 4) max 0 min 1];
_state set [5,(_state select 5) max 0 min 1];
_state set [8,(_state select 8) max 0 min (_state select 1)];
private _native=if (_tension) then {4} else {(_state select 1) min 4};
_state set [7,_native];
private _wasTension=_patient getVariable ["ACM_breathing_TensionPneumothorax_State",false];
private _oldAir=_patient getVariable ["ACM_breathing_Pneumothorax_State",0];
// Exact on his own machine. The others get it when something happens (tension, a patent needle, a new injury, a jump, or a
// value that reaches or leaves nothing) and every 3 s: its timers run, so it went out four times a second. State and native value always go together, or a new
// owner takes the difference for a new injury.
private _old=_patient getVariable ["ACME_ptx_state",[]];
private _due=count _old!=9 || {!(_tension isEqualTo _wasTension)} || {(_state select [5,2]) isNotEqualTo (_old select [5,2])}
    || {([1,2,4,8] findIf {((_state select _x)==0) isNotEqualTo ((_old select _x)==0)})>=0}
    || {abs (_native-_oldAir)>=0.25}
    || {CBA_missionTime-(_patient getVariable ["ACME_ptx_sentAt",-1000])>=3};
if (_due) then {
    _patient setVariable ["ACME_ptx_sentAt",CBA_missionTime,false];
    [_patient,"ACME_ptx_state",_state] call ACME_fnc_setVarNet;
    [_patient, [["pneumothorax", _native], ["tensionPneumothorax", _tension]], true] call ACM_breathing_fnc_setRuntimeState;
} else {
    if !(_state isEqualTo _old) then {_patient setVariable ["ACME_ptx_state",_state,false];};
    if (_native!=_oldAir) then {[_patient, [["pneumothorax", _native]], false] call ACM_breathing_fnc_setRuntimeState;};
};
if (_tension && {!_wasTension || {isNil {_patient getVariable "ACM_breathing_TensionPneumothorax_Time"}}}) then {
    [_patient, [["tensionTime", CBA_missionTime]], true] call ACM_breathing_fnc_setRuntimeState;
};
if (!_tension) then {
    if (!isNil {_patient getVariable "ACM_breathing_TensionPneumothorax_Time"}) then {
        [_patient, [["clearTensionTime", true]], true] call ACM_breathing_fnc_setRuntimeState;
    };
    [_patient,"ACME_ptx_tensionSeverity",0] call ACME_fnc_setVarNet;
    // Native hardcore injury otherwise stays latched until full heal.
    [_patient, [["hardcorePneumothorax", false]], true] call ACM_breathing_fnc_setRuntimeState;
};
if (_native!=_oldAir || {_tension!=_wasTension}) then {[_patient] call ACM_breathing_fnc_updateLungState;};
