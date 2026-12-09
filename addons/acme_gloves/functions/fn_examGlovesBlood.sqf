// Put blood on a gloved medic's gloves: an amount (fn_examGlovesBloodFor), more the more the casualty bleeds. The
// gloves change to the next stage's class when the blood passes its mark. Where the medic is local.
params ["_unit", "_patient", ["_amount", 0, [0]]];
if (!local _unit || {_amount <= 0}) exitWith {};
private _state = _unit getVariable ["ACME_examGloves_state", []];
if (_state isEqualTo []) exitWith {};
private _rate = missionNamespace getVariable ["ACME_examGloves_bloodRate", 1];
if (_rate <= 0) exitWith {};
// the casualty's bleeding: ACE keeps the sum of its open wounds' bleeding, about 0.01 (a graze) to 0.3 and more
private _bleeding = if (isNull _patient) then {0} else {_patient getVariable ["ace_medical_woundBleeding", 0]};
private _wounds = if (isNull _patient) then {0} else {count (_patient getVariable ["ace_medical_openWounds", createHashMap])};
private _scale = if (_bleeding <= 0 && {_wounds == 0}) then {0.35} else {0.6 + ((_bleeding * 12) min 2)};
private _blood = ((_state select 4) + _amount * _scale * _rate) min 1;
_state set [4, _blood];
// below 0.12 clean, then spotted, then soiled, and from 0.75 soaked
private _stage = if (_blood < 0.12) then {0} else {if (_blood < 0.40) then {1} else {if (_blood < 0.75) then {2} else {3}}};
if (_stage > (_state select 5)) then {
    _state set [5, _stage];
    private _class = [_state select 3, _stage, _state param [9, 0]] call ACME_fnc_examGlovesClass;
    if (goggles _unit isNotEqualTo _class && {getNumber (configFile >> "CfgGlasses" >> goggles _unit >> "ACME_examGloves") == 1}) then {
        _unit addGoggles _class;   // over the worn pair: no frame of bare hands
        if (goggles _unit isNotEqualTo _class) then {removeGoggles _unit; _unit addGoggles _class;};
    };
};
_unit setVariable ["ACME_examGloves_state", _state];
