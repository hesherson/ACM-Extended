/*
 * Can he take hold of a long side of a SKED (side 0: its left handles' side, 1: its right), to lift it with a second
 * person on the other side ("allow lifting a sked on each side of the sked. this action requires 2 people", mavis
 * 2026-12-11)? Not while anybody holds its ends (fn_canTakeHandle.sqf), nor on a Talon (its sides have no handles).
 */
params ["_player", "_litter", ["_side", 0]];
private _bearers = _litter getVariable ["acme_sked_bearers", [objNull, objNull, objNull, objNull]];
!isNull _litter
&& {!(_litter isKindOf "ACME_Talon_Occupied")}
&& {count getArray (configOf _litter >> "acmeLitterHandles") == 4}
&& {!isNull (_litter getVariable ["acme_sked_patient", objNull])}
// (B443c: and not while the casualty still hangs on anything but this litter: just strapped in, he hangs a moment on the
// open litter he was laid out on, and a lift then left him behind, 2026-12-13)
&& {private _pt = _litter getVariable ["acme_sked_patient", objNull]; !(_pt getVariable ["acme_sked_loading", false]) && {isNull attachedTo _pt || {(attachedTo _pt) isEqualTo _litter}}}
&& {isNull (_player getVariable ["acme_frontObject", objNull])}
&& {!(_litter getVariable ["acme_hoistRigged", false])}
&& {isNull attachedTo _litter}
&& {isNull (_litter getVariable ["ace_common_owner", objNull])}
&& {isNull (_litter getVariable ["acme_drag_by", objNull])}
&& {!(_litter getVariable ["acme_sked_lifted", false])}
&& {isNull (_player getVariable ["acme_sked_bearing", objNull])}
&& {isNull objectParent _player}
&& {isNull attachedTo _player}
&& {!(_player getVariable ["ace_dragging_isDragging", false])}
&& {!(_player getVariable ["ace_dragging_isCarrying", false])}
&& {(_bearers findIf {!isNull _x}) < 0 || {_litter getVariable ["acme_sked_side", false]}}
&& {isNull (_bearers param [_side, objNull])}
&& {([_player, _litter] call acme_sked_fnc_reach) <= 3}
