/*
 * Does this rescuer have something in his hands? The one list of it:
 * - what he moves: a litter, a thing or a casualty, dragged, towed, pushed, carried in front of him or by a handle (this
 *   mod's way or ACE's);
 * - care that takes his hands: an IV bag he holds up, a casualty he compresses or bags (paused too), a rescue hoist's hook.
 * (2026-12-24: with a bag held up he could take a litter's handle, lift a litter in front or carry with ACE, the arm with
 * the bag still up; with a litter carried in front he could drag a second casualty with ACE and compress a third.)
 * Arguments: 0: rescuer, 1: which (default: "all"): "all"; "moves": only what he moves; "stays": only what he does not let
 * go of by himself when ACE's Carry or Drag begins (a tow and a handle he does: fn_dragLocal.sqf, fn_bearerLocal.sqf,
 * fn_carryRearLocal.sqf, so one who tows can go over to ACE's Carry with one click). Returns: <BOOL>.
 */
params [["_unit", objNull], ["_which", "all"]];
if (isNull _unit) exitWith {false};
if (!isNull (_unit getVariable ["acme_frontObject", objNull])) exitWith {true};
if (_which != "stays" && {
    (["acme_drag_target", "acme_cartInHand", "acme_sked_bearing", "acme_carry_litter"]
        findIf {!isNull (_unit getVariable [_x, objNull])}) >= 0
    || {_unit getVariable ["ace_dragging_isDragging", false]} || {_unit getVariable ["ace_dragging_isCarrying", false]}
}) exitWith {true};
if (_which == "moves") exitWith {false};
_unit getVariable ["ACME_hang_Active", false]
|| {_unit getVariable ["ACM_circulation_isPerformingCPR", false]} || {_unit getVariable ["ACM_breathing_isUsingBVM", false]}
// (the marks above are off while he pauses: his own machine knows that he is still at it)
|| {(["ACM_circulation_CPR_LocalSession", "ACM_breathing_BVM_LocalSession"]
    findIf {((missionNamespace getVariable [_x, []]) param [0, objNull]) isEqualTo _unit}) >= 0}
// (he clips the slings to the hook: as long as the litter says that it is him, fn_hoistHandle.sqf)
|| {!isNull (_unit getVariable ["acme_slingWorkLitter", objNull])
    && {(((_unit getVariable ["acme_slingWorkLitter", objNull]) getVariable ["acme_slingWork", []]) param [0, objNull]) isEqualTo _unit}}
