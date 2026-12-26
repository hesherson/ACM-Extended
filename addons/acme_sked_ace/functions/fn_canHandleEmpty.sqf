/*
 * Can the player handle an empty SKED or its pack (pick up, lay out, roll up)? Nobody is dragging,
 * carrying or holding it, and no other medic is strapping a casualty into it (v1.4.1.2: it could be rolled up or folded
 * away under the casualty while the first medic's timer ran, and his work was lost).
 * Arguments: 0: player, 1: object. Returns: bool.
 */
params ["_player", "_obj",["_bed",false]];
// (who straps, and since when: fn_request.sqf strapBegin; a hold older than 30 s is from a medic who left the game)
(_obj getVariable ["acme_sked_placer", []]) params [["_strapper", objNull], ["_since", -100]];
alive _player
&& {isNull objectParent _player}
// (not with both arms round a load in front of him: it runs its own progress bar, so fnc_treatment.sqf never sees it)
&& {isNull (_player getVariable ["acme_frontObject", objNull])}
&& {isNull attachedTo _obj || {_bed && {[_obj] call acme_sked_fnc_carrierParked}}}
&& {!(_obj getVariable ["acme_talon_busy", false])}
&& {isNull (_obj getVariable ["ace_common_owner", objNull])}
&& {isNull (_obj getVariable ["acme_sked_patient", objNull])}
&& {_strapper isEqualTo _player || {serverTime - _since >= 30}}
