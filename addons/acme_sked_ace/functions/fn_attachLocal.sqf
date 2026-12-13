/*
 * Where the casualty is local: pose them (lying on the back, from the setting) and place them in the SKED.
 * Placement is measured from the casualty's own body (pelvis, head, shoulders, chest), so it does not
 * depend on how the pose sits in the unit's model space; a second pass corrects what is left over.
 * Arguments: 0: casualty, 1: SKED.
 */
params ["_patient", "_litter", ["_posing", false]];
if (!local _patient || {isNull _litter}) exitWith {};
if ((_patient getVariable ["acme_sked_litter", objNull]) isNotEqualTo _litter) exitWith {
    // The owner RPC may arrive before either public link. A superseded request must never move the patient.
    [{
        params ["_patient","_litter"];
        local _patient && {!isNull _litter} && {(_patient getVariable ["acme_sked_litter",objNull]) == _litter}
            && {(_litter getVariable ["acme_sked_patient",objNull]) == _patient}
    },{_this call acme_sked_fnc_attachLocal;},[_patient,_litter],5] call CBA_fnc_waitUntilAndExecute;
};
if (!isNull objectParent _patient || {_patient getVariable ["acme_sked_loading", false]}) exitWith {};
private _settle = (_patient getVariable ["acme_sked_fallUntil", 0]) - serverTime;
if (alive _patient && {_settle > 0}) exitWith {
    [acme_sked_fnc_attachLocal, [_patient,_litter], _settle] call CBA_fnc_waitAndExecute;
};
// Lower supported Semi-Fowler first, including its existing carrier custody and collision cleanup.
if (_patient getVariable ["ACME_headElevated", false]) then {
    ["ACME_headElev_transportDown", [_patient]] call CBA_fnc_localEvent;
};
// A casualty who was laid on the litter during the timer is in the pose already and only changes litter.
private _pose = [_patient, _litter] call acme_sked_fnc_patientPose;
private _posed = (toLowerANSI animationState _patient) == (toLowerANSI _pose);
// The pose goes on first, and he is put on the new litter from his body in that pose, the frame after it is on him: his
// first place there is his last. (Until B435 he was put there from his body in the pose he had before, the first time
// on a machine, and put right 0.8 s later: from one litter's pose to another's, or from the ground, he lay the wrong way
// round for that long and then turned, mavis 2026-12-11: "the patient initially gets put on with the head facing one
// way and immediately flips around right after". He stays where he was, on the old litter or the ground, meanwhile.)
if (alive _patient && {!_posed} && {!_posing}) exitWith {
    [_patient, _pose, 2, true] call ace_common_fnc_doAnimation;
    [{
        params ["_patient", "_litter", "_pose"];
        isNull _patient || {(toLowerANSI animationState _patient) == (toLowerANSI _pose)}
    }, {
        params ["_patient", "_litter"];
        [{[_this select 0, _this select 1, true] call acme_sked_fnc_attachLocal}, [_patient, _litter]] call CBA_fnc_execNextFrame;
    }, [_patient, _litter, _pose], 1, {
        params ["_patient", "_litter"];
        [_patient, _litter, true] call acme_sked_fnc_attachLocal;
    }] call CBA_fnc_waitUntilAndExecute;
};
if (alive _patient && {!_posed}) then {
    [_patient, _pose, 2, true] call ace_common_fnc_doAnimation;
};
_patient setVariable ["acme_sked_placeToken", (_patient getVariable ["acme_sked_placeToken", 0]) + 1];
[_patient, _litter] call acme_sked_fnc_gearHide;
// (B434: the place a pose takes on a kind of litter is kept on this machine once it was measured with the body in
// that pose, fn_align.sqf: the next casualty put on such a litter in that pose goes there from the first moment)
private _cacheKey = format ["%1|%2", typeOf _litter, toLowerANSI _pose];
if (_posed || {!alive _patient}) exitWith {
    [_patient, _litter, false] call acme_sked_fnc_align;
    if (_posed && {alive _patient}) then {
        if (isNil "acme_sked_alignCache") then {acme_sked_alignCache = createHashMap;};
        acme_sked_alignCache set [_cacheKey, +(_litter getVariable ["acme_sked_attach", []])];
    };
    ["patient aligned", _litter, _patient, [attachedTo _patient]] call acme_sked_fnc_traceTransport;
    [_patient] call acme_sked_fnc_poseGuard;
};
// B434: he hangs on the new litter from the first moment, at the place this pose takes on it (or, the first time on
// this machine, the place his body gives now), and is only put exactly in place once the pose is on him. Until B433
// he lay free for the 0.8 s the pose takes, on the litter's spot, and the game pushed him up out of the litter and
// let him sink back in, as it does a man who stands inside something (mavis 2026-12-11: "when transferring a patient
// to a litter, sometimes the patient will glitch out and they will float up and down while adjusting into the
// correct spot").
if (isNil "acme_sked_alignCache") then {acme_sked_alignCache = createHashMap;};
private _known = acme_sked_alignCache getOrDefault [_cacheKey, []];
if (count _known == 3) then {
    _litter setVariable ["acme_sked_attach", +_known, true];
    [_patient, _litter] call acme_sked_fnc_reattach;
} else {
    [_patient, _litter, false] call acme_sked_fnc_align;
};
[{
    params ["_patient", "_litter", "_cacheKey", "_pose"];
    if (!local _patient || {isNull _litter} || {!isNull objectParent _patient}
        || {_patient getVariable ["acme_sked_loading", false]}
        || {!((_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter)}) exitWith {};
    [_patient, _litter, false] call acme_sked_fnc_align;
    if (alive _patient && {(toLowerANSI animationState _patient) == toLowerANSI _pose}) then {
        acme_sked_alignCache set [_cacheKey, +(_litter getVariable ["acme_sked_attach", []])];
    };
    [{
        params ["_patient", "_litter"];
        if (!local _patient || {isNull _litter} || {!isNull objectParent _patient} || {_patient getVariable ["acme_sked_loading", false]} || {!((_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter)}) exitWith {};
        [_patient, _litter, true] call acme_sked_fnc_align;
        ["patient aligned", _litter, _patient, [attachedTo _patient]] call acme_sked_fnc_traceTransport;
        [_patient] call acme_sked_fnc_poseGuard;
    }, [_patient, _litter], 0.3] call CBA_fnc_waitAndExecute;
}, [_patient, _litter, _cacheKey, _pose], 0.8] call CBA_fnc_waitAndExecute;
