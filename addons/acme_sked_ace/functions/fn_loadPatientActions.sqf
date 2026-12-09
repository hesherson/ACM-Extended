params ["_patient","_medic"];
([_patient,false,true] call acme_sked_fnc_findLitter) apply {
    private _name = format ["%1 (%2 m)",getText (configOf _x >> "displayName"),(_patient distance _x) toFixed 1];
    private _action = [str _x,_name,"\acm_extended\ui\actions\select_patient_ca.paa",{
        params ["_patient","_medic","_litter"];
        [_medic,_litter,_patient] call acme_sked_fnc_strapNearest;
    },{true},{},_x] call ace_interact_menu_fnc_createAction;
    [_action,[],_patient]
}
