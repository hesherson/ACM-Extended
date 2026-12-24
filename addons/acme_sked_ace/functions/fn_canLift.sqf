/*
 * Self action: can this rescuer lift the SKED? Enough rescuers stand at a handle (setting), it is on the
 * ground and not being dragged. The one who lifts leads: they walk, the others follow.
 * Arguments: 0: player. Returns: bool.
 */
params ["_player"];
private _litter = _player getVariable ["acme_sked_bearing", objNull];
!isNull _litter
&& {!(_litter getVariable ["acme_sked_lifted", false])}
&& {isNull attachedTo _litter}
&& {isNull (_litter getVariable ["ace_common_owner", objNull])}
// (B443c: and not while the casualty still hangs on anything but this litter: just strapped in, he hangs a moment on the
// open litter he was laid out on, and a lift then left him behind, 2026-12-13)
&& {private _pt = _litter getVariable ["acme_sked_patient", objNull]; isNull _pt || {!(_pt getVariable ["acme_sked_loading", false]) && {isNull attachedTo _pt || {(attachedTo _pt) isEqualTo _litter}}}}
&& {_player distance _litter <= 3.5}
&& {({!isNull _x && {alive _x} && {!(_x getVariable ["ACE_isUnconscious", false])}
    && {isNull attachedTo _x} && {isNull objectParent _x} && {_x distance _litter <= 3.5}}
    count (_litter getVariable ["acme_sked_bearers", []])) >= (([_litter] call acme_sked_fnc_bearerLimits) select 0)}
