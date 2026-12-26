// Wear on a gloved medic's pair from the work done with it on the present casualty (2026-12-09, mavis: tears
// "scaling to the amount of actions actually done in the medical menu, not just time"): each treatment finished counts
// one, a check (pulse, breathing, a look) or a treatment cut short a half, and each hold begun (direct pressure, CPR,
// bagging, another continuous maneuver) one. Every ACME_examGloves_tearActions of them tear the pair one stage more:
// small nicks, then splits, then torn open and stripped back. A fresh pair for a new casualty starts whole. Where the medic is local.
params ["_unit", ["_amount", 1, [0]]];
if (!local _unit || {_amount <= 0}) exitWith {};
private _state = _unit getVariable ["ACME_examGloves_state", []];
if (_state isEqualTo []) exitWith {};
private _worn = (_state param [10, 0]) + _amount;
_state set [10, _worn];
private _per = missionNamespace getVariable ["ACME_examGloves_tearActions", 6];
if (_per > 0) then {
    private _tear = (floor ((_worn + 0.001) / _per)) min 6;
    if (_tear > (_state param [9, 0])) then {
        _state set [9, _tear];
        private _class = [_state select 3, _state select 5, _tear] call ACME_fnc_examGlovesClass;
        // over the worn pair (no removeGoggles first): no frame of bare hands
        if (goggles _unit isNotEqualTo _class && {getNumber (configFile >> "CfgGlasses" >> goggles _unit >> "ACME_examGloves") == 1}) then {
            _unit addGoggles _class;
            if (goggles _unit isNotEqualTo _class) then {removeGoggles _unit; _unit addGoggles _class;};
        };
    };
};
_unit setVariable ["ACME_examGloves_state", _state];
