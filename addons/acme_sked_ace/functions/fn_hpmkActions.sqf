// Use the medical treatment pipeline for supply, timing and permission checks.
params ["_litter","_medic"];
private _patient = _litter getVariable ["acme_sked_patient",objNull];
if (isNull _patient || {!(missionNamespace getVariable ["ACME_sys_hpmk",true])}) exitWith {[]};
private _out = [];
{
    if ([_medic,_patient,"Body",_x] call ace_medical_treatment_fnc_canTreatCached) then {
        private _title = getText (configFile >> "ace_medical_treatment_actions" >> _x >> "displayName");
        private _action = [_x,_title,"\acm_extended\ui\items\HPMK_ca.paa",{
            params ["_target","_player","_args"];
            _args params ["_patient","_treatment"];
            if ((_target getVariable ["acme_sked_patient",objNull]) == _patient && {[_player,_target] call acme_sked_fnc_canUnstrapLitter}) then {
                [_player,_patient,"Body",_treatment] call ace_medical_treatment_fnc_treatment;
            };
        },{true},{},[_patient,_x]] call ace_interact_menu_fnc_createAction;
        _out pushBack [_action,[],_litter];
    };
} forEach ["ACME_PrepHPMK","ACME_WrapHPMK","ACME_CoverChestHPMK","ACME_ExposeChestHPMK","ACME_UnwrapHPMK","ACME_RemoveHPMK"];
_out
