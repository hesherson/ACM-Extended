/*
 * Are this rescuer's hands free to take hold of a litter, a thing or a casualty? Not while he drags, carries, pushes or
 * bears something already (this mod's way or ACE's), nor in handcuffs, with his hands up or swimming. The one list for
 * every start condition, asked on his machine (the action is not shown) and by the server (it is refused): each
 * condition had a list of its own, and one who towed a SKED could still take a handle of a second one.
 * Arguments: 0: rescuer. Returns: <BOOL>.
 */
params [["_unit", objNull]];
!isNull _unit
&& {(["acme_drag_target", "acme_cartInHand", "acme_frontObject", "acme_sked_bearing", "acme_carry_litter"]
    findIf {!isNull (_unit getVariable [_x, objNull])}) < 0}
&& {!(_unit getVariable ["ace_dragging_isDragging", false])} && {!(_unit getVariable ["ace_dragging_isCarrying", false])}
&& {!([_unit] call acme_sked_fnc_isCaptive)}
&& {!([_unit] call ace_common_fnc_isSwimming)}
