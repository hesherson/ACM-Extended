// Direct attachment avoids chaining the casualty through a moving litter.
params ["_litter"];
// A litter dragged with ACME's drag hangs on the rescuer and its place on them changes all the time: the casualty
// stays attached to the litter itself and goes where it goes.
if (!isNull (_litter getVariable ["acme_drag_by", objNull])) exitWith {_litter};
// (B437: nor while it glides up into the hands or down to the ground, fn_glide.sqf: he rides the litter)
if ((_litter getVariable ["acme_glideUntil", -1]) > serverTime) exitWith {_litter};
// (B437: nor while it is held up by its bearers or in front of one: moving him from the litter to the rescuer when it
// came up, and back when it went down, drew him 14 cm off it and turned a quarter for a third of a second on the other
// machines, measured on a dedicated server. He rides the litter, as he does on a drag; the face follows the longer
// attach chain itself, acm_extended fn_casualtyVisualTick.sqf)
if ((_litter getVariable ["acme_sked_lifted", false]) || {!isNull (_litter getVariable ["acme_frontHolder", objNull])}) exitWith {_litter};
private _hoistRoot = _litter getVariable ["acme_hoistRoot",objNull];
if (!isNull _hoistRoot) exitWith {_hoistRoot};
if (!isNull (_litter getVariable ["acme_hoistHook",objNull])) exitWith {_litter};
// (B439: through a seat point, to the carrier or the rescuer it sits on: fn_holder.sqf)
private _root = [_litter] call acme_sked_fnc_holder;
// (B437: a Talon let go from ACE's Carry may still hang on him here for a moment: he goes onto it, not onto the man who
// let go of it, who would hold him in the air while it is lowered into a carrier's clamps)
if (_root isKindOf "CAManBase" && {typeOf _litter in ["ACME_Talon_Open", "ACME_Talon_Occupied"]}
    && {!(_root getVariable ["ace_dragging_isCarrying", false])} && {!(_root getVariable ["ace_dragging_isDragging", false])}) exitWith {_litter};
if (typeOf _root == "ACME_WheeledLitterCarrier") exitWith {_litter};
if (isNull _root) exitWith {_litter};
_root
