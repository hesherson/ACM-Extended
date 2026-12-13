// One visible tube pinned to the patient and chamber on holders, observers, poles and cord rigs.
params ["_anchor","_helper","_bag","_outlet","_length","_segments","_class"];
private _rope = [_anchor,[0,0,0],_helper,[0,0,0],_length,_segments,_class,false] call ACME_fnc_ivLineCreate;
if (isNull _rope) exitWith {objNull};
private _mesh = switch (_class) do {
    case "ACME_IVLine_Rope_Propofol": {"acm_extended\models\acme_iv_link_propofol.p3d"};
    case "ACME_IVLine_Rope_Blood": {"acm_extended\models\acme_iv_link_blood.p3d"};
    case "ACME_IVLine_Rope_Plasma": {"acm_extended\models\acme_iv_link_plasma.p3d"};
    default {"acm_extended\models\acme_iv_link.p3d"};
};
[_rope,_anchor,_bag,_rope getVariable ["ACME_lineLength",_length],false,[0,0,0],_outlet,-1,_mesh] call ACME_fnc_pinnedCord;
_rope
