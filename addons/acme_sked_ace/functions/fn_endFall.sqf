/*
 * Where the casualty is local: a strapped casualty the game still holds as "incapacitated" is taken out of that state
 * for as long as the straps hold him. ACE's own unconscious flag, and so everything medical, stays as it is, and
 * "acme_sked_deferredFall" (as for one who passes out while strapped) gives the state back when he comes off the litter
 * (fn_resumeFall.sqf).
 * Asked by a player who joins in progress (fn_joinCasualties.sqf). The game starts a fall of its own there for every
 * incapacitated man, and once he is fixed on something that fall never ends: his body stays where it dropped, under the
 * carrier, and is left behind when the litter is moved. No pose, detach or physics command there takes him out of it;
 * the end of the state does, within about a second, and nobody else sees him move (measured with four machines,
 * 2026-12-24, eight casualties, one way each).
 * Arguments: 0: casualty.
 */
params [["_patient", objNull, [objNull]]];
if (isNull _patient || {!local _patient} || {!alive _patient} || {!(_patient getVariable ["ACE_isUnconscious", false])}
    || {lifeState _patient != "INCAPACITATED"} || {isNull attachedTo _patient}
    || {([_patient] call acme_sked_fnc_securedPose) == ""}) exitWith {};
// (the animation he is in: the litter's pose, or that of a treatment somebody is giving him)
private _anim = animationState _patient;
_patient setVariable ["acme_sked_deferredFall", true, true];
_patient setUnconscious false;
[_patient, _anim, 2, true] call ace_common_fnc_doAnimation;
