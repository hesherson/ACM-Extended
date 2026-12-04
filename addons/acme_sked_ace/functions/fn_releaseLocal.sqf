/*
 * Where the casualty is local: detach them from the SKED, put them in the ACE pose for their state, and
 * give back the unsqueezed HPMK-I shell (dead or alive).
 * Arguments: 0: casualty.
 */
params ["_patient", "_released", ["_gear", []], ["_getUp",false],["_beside",[]]];
private _current = _patient getVariable ["acme_sked_litter", objNull];
if (!local _patient || {!isNull _current && {_current isNotEqualTo _released}}) exitWith {};
detach _patient;
if (_beside isNotEqualTo []) then {_patient setPosASL _beside};
[_patient] call acme_sked_fnc_resumeFall;
if (_patient getVariable ["acme_sked_diedSecured", false]) then {
    _patient setVariable ["acme_sked_diedSecured", nil, true];
    _patient awake true;
};
_patient setVariable ["acme_sked_loading", nil];
if (alive _patient) then {
    private _unconscious = _patient getVariable ["ACE_isUnconscious", false];
    private _anim = "unconscious";
    if (!_unconscious) then {
        _anim = "AmovPpneMstpSnonWnonDnon";
        if (!isNil "ACM_core_fnc_setLyingState") then {
            [_patient, true, true] call ACM_core_fnc_setLyingState;
            _anim = "ACM_LyingState";
        };
    };
    // (one wrapped in the HPMK stays in the one wrapped pose: any other pulls the shell out of shape)
    if ((_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]) then {_anim = "ACME_Litter_Side";};
    [_patient, _anim, 2] call ace_common_fnc_doAnimation;
};
// (a casualty who is still wrapped in the HPMK-I stays undressed: his gear comes back when the shell comes off,
// ACME_fnc_hpmkDress)
if !((_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]
    && {(vest _patient) in ["ACME_HPMK_Worn", "ACME_HPMK_Worn_Sked", "ACME_HPMK_Worn_Open", "ACME_HPMK_Worn_Open_Sked"]}) then {
    [_patient, _gear] call acme_sked_fnc_gearShow;
};
[_patient, false] call acme_sked_fnc_hpmkSwap;
["ACME_headElev_transportUp", [_patient]] call CBA_fnc_localEvent;

if (_getUp && {alive _patient} && {!(_patient getVariable ["ACE_isUnconscious",false])} && {isNull objectParent _patient}) then {
    [_patient,true,_patient] call ACM_core_fnc_getUp;
};
