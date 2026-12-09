// Play the nitrile gloves' hand gesture on a medic, where the medic is local: "on" (one hand touching the other's
// cuff, then the other, as pulling gloves on) or "off" (each glove ripped off at the cuff). Upper body only, so the
// medic keeps moving; a crouching medic gets the set made against the crouch's torso (..K). None while prone, in a
// vehicle, or unconscious. The gesture is seen by everyone (playActionNow's effect is global).
// Setting ACME_examGloves_gestures turns them off.
params [["_unit", objNull, [objNull]], ["_which", "on", [""]]];
if (isNull _unit || {!local _unit} || {!alive _unit}) exitWith {false};
// a treatment too short to show both the donning and its own animation starts with the gloves simply on
// (ACME_fnc_examGlovesDonFirst sets this for the one call)
if (_which == "on" && {_unit getVariable ["ACME_examGloves_quiet", false]}) exitWith {false};
if !(missionNamespace getVariable ["ACME_examGloves_gestures", true]) exitWith {false};
if (!isNull objectParent _unit || {stance _unit == "PRONE"} || {_unit getVariable ["ACE_isUnconscious", false]}) exitWith {false};
private _action = ["ACME_GlovesOn", "ACME_GlovesOff"] select (_which == "off");
if (stance _unit == "CROUCH") then {_action = _action + "K";};
// Right after spawn (or a switchMove) the gesture layer can still hold the unit's standing move instead of a
// gesture: the first glove gesture then blends from it and the medic pops up to standing for one frame (seen in
// game 2026-12-08). Blending to an empty gesture pops the same way, so the layer is switched to it at once (no blend)
// and the gesture starts a frame later.
private _layer = toLowerANSI (gestureState _unit);
if (_layer != "<none>" && {_layer != ""} && {_layer find "gesture" != 0} && {_layer find "acme_gloves" != 0}) then {
    _unit switchGesture ["GestureEmpty", 0, 1, false];
    [{(_this select 0) playActionNow (_this select 1)}, [_unit, _action]] call CBA_fnc_execNextFrame;
} else {
    _unit playActionNow _action;
};
true
