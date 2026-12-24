/*
 * Can this rescuer drag this thing or this casualty behind them (ACME drag)?
 * The rescuer: on foot, awake, hands free (not dragging already, not on a litter handle).
 * The target: on the ground, not attached to anything, not claimed by anyone. A person has to be down or dead, and not strapped into a litter (drag the litter). A thing must not be heavier than the setting, and
 * a litter must not have anybody on its handles.
 * Arguments: 0: rescuer, 1: target. Returns: bool.
 */
params ["_unit", "_target", ["_front",false]];
isNull (_unit getVariable ["acme_cartInHand",objNull]) && {typeOf _target != "ACME_WheeledLitterCarrier"}
&& {typeOf _target != "ACME_WheelCase" || {!(_target getVariable ["acme_caseOpen",false])}}
&& {isNull (_unit getVariable ["acme_frontObject",objNull])}
// (B448: a tow web stowed at the waist no longer blocks the tow handle; only staged hoist slings do, the line above.
// "i also can't grab the tow handle on the sked anymore", mavis 2026-12-15. fn_dragSrvBegin.sqf takes a stale one off.)
&& {!(_target getVariable ["acme_hoistRigged",false])}
&& alive _unit && {!isNull _target} && {simulationEnabled _target} && {_target isNotEqualTo _unit}
&& {isNull objectParent _unit} && {!(_unit getVariable ["ACE_isUnconscious", false])}
&& {isNull (_unit getVariable ["acme_drag_target", objNull])}
&& {!(_unit getVariable ["ace_dragging_isDragging", false])} && {!(_unit getVariable ["ace_dragging_isCarrying", false])}
&& {isNull (_unit getVariable ["acme_sked_bearing", objNull])}
&& {isNull (_unit getVariable ["acme_carry_litter", objNull])}
&& {isNull objectParent _target} && {isNull attachedTo _target}
&& {isNull (_target getVariable ["acme_drag_by", objNull])}
&& {isNull (_target getVariable ["ace_common_owner", objNull])}
&& {!(_target getVariable ["acme_talon_busy", false])}
&& {
    if (_target isKindOf "CAManBase") then {
        [_unit,_target] call acme_sked_fnc_dragEquipment
        // A living ragdoll still falls independently of its attachment.
        && {!alive _target || {isAwake _target}}
        && {isNull (_target getVariable ["acme_sked_litter", objNull])}
        && {!(_target getVariable ["acme_sked_stowed", false])}
        && {[_target] call acme_sked_fnc_dragCasualtyDown}
        && {isNil "ACM_breathing_fnc_bvmSessionValid" || {!([_target getVariable ["ACM_breathing_BVM_Medic",objNull],_target] call ACM_breathing_fnc_bvmSessionValid)}}
        && {isNil "ACM_circulation_fnc_cprSessionValid" || {!([_target getVariable ["ACM_circulation_CPR_Medic",objNull],_target] call ACM_circulation_fnc_cprSessionValid)}}
    } else {
        alive _target
        // (B443c: and not while the casualty still hangs on anything but this litter: just strapped in, he hangs a moment on the
        // open litter he was laid out on, and a lift then left him behind, 2026-12-13)
        && {private _pt = _target getVariable ["acme_sked_patient", objNull]; isNull _pt || {!(_pt getVariable ["acme_sked_loading", false]) && {isNull attachedTo _pt || {(attachedTo _pt) isEqualTo _target}}}}
        && {_front || {getNumber (configOf _target >> "acmeDragStrap") <= 0 || {
            // (the same reach as every other litter action, from the strap's end where its menu point is: config.cpp)
            private _reach = 3;
            _unit distance (_target modelToWorld ([_target] call acme_sked_fnc_towRest)) <= _reach
        }}}
        // A medical chest only while it is shut: open, its drawer unit, lid and hidden cargo are separate
        // things that would be left behind. (A shut chest that was moved seats itself where it is put down:
        // acm_extended, fn_medicalChestInit.sqf.)
        && {!(_target isKindOf "ACME_MedicalChestCargo")}
        && {
            !(_target isKindOf "ACME_MedicalChestVisual") || {
                _target isKindOf "ACME_MedicalChest"
                && {!((_target getVariable ["ACME_medicalChestState", [0, false]]) param [1, false])}
                && {!(_target getVariable ["ACME_medicalChestTransition", false])}
            }
        }
        // not a monitor on its mount, and no device that is being worked on
        && {!(_target getVariable ["ACME_eq_mounted", false])} && {!(_target getVariable ["ACME_eq_busy", false])}
        && {((_target getVariable ["acme_sked_bearers", []]) findIf {!isNull _x}) < 0}
        && {!(_target getVariable ["acme_sked_lifted", false])}
        && {(crew _target) isEqualTo []}
        && {(getMass _target) <= (missionNamespace getVariable ["acme_drag_maxMass", 1500])}
        && {getNumber (configOf _target >> "acmeDragLift") <= 0 || {([_unit, _target] call acme_sked_fnc_reach) <= 3}}
    }
}
