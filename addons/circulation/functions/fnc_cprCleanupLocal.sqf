#include "..\script_component.hpp"
// Retire animation re-entry and public ownership before any input/UI operation can fail.
params ["_medic", "_patient", "_epoch", ["_capturedGrant",[]]];
private _localGrant = missionNamespace getVariable [QGVAR(CPR_LocalGrant),[]];
if (isMultiplayer && {_capturedGrant isEqualTo []}) then {_capturedGrant = +_localGrant;};
private _sameGrant = !isMultiplayer || {count _capturedGrant == 6 && {_capturedGrant isEqualTo _localGrant}};
private _ownsMedic = _sameGrant && {!isNull _medic} && {(_medic getVariable [QGVAR(CPR_Epoch), -1]) == _epoch};
// B373: the provider was attached to the casualty for the compressions.
if (!isNull _medic && {local _medic}) then {
    private _held = _medic getVariable [QGVAR(CPR_Attached), objNull];
    private _anchor = _medic getVariable [QGVAR(CPR_Anchor), objNull];
    // (Review 2026-11-27: a casualty deleted while he lay on a litter reads as null here, and the provider was left
    // fixed to the litter for good. So what he is fixed to counts as well as whom he treated.)
    private _onAnchor = !isNull _anchor && {(attachedTo _medic) isEqualTo _anchor};
    if ((!isNull _held && {_held isEqualTo _patient || {isNull _patient}}) || {isNull _held && {_onAnchor}}) then {
        if (_onAnchor || {!isNull _held && {(attachedTo _medic) isEqualTo _held}}) then {detach _medic;};
        // Stopped on his walk to the place (fnc_beginCPR, 2026-11-27): out of the walk loop into a plain unarmed
        // stand, so he does not walk on in place; the caller then kneels him as after any stop. (Before the walk
        // started, and once he was asked to kneel, his own animation is already a normal one.)
        private _walk = _medic getVariable [QGVAR(CPR_Align), []];
        if ((_walk param [7, ""]) isEqualTo "walk" && {(_walk param [5, -1]) >= 0} && {!(_walk param [11, false])}
            && {alive _medic} && {[_medic] call ACEFUNC(common,isAwake)} && {isNull objectParent _medic}) then {
            // (he went there crouched: into the kneel, not up to a stand)
            [QACEGVAR(common,switchMove), [_medic, ["AmovPercMstpSnonWnonDnon", "AmovPknlMstpSnonWnonDnon"] select (_walk param [12, false])]] call CBA_fnc_globalEvent;
        };
        _medic setVariable [QGVAR(CPR_Attached), objNull, false];
        _medic setVariable [QGVAR(CPR_Anchor), objNull, false];
        _medic setVariable [QGVAR(CPR_Align), [], false];
    };
};
private _ownsLocal = _sameGrant && {(missionNamespace getVariable [QGVAR(CPR_LocalSession), []]) isEqualTo [_medic, _patient, _epoch]};
if (_ownsMedic || {_ownsLocal && {!isNull _medic} && {local _medic}
    && {(_medic getVariable [QGVAR(CPR_Epoch), -1]) == -1}}) then {
    // The server may already have invalidated this epoch. Its local animation handler still needs removal.
    _medic setVariable [QGVAR(CPR_Loop), false];
    private _animEH = _medic getVariable [QGVAR(CPR_AnimEH), -1];
    _medic setVariable [QGVAR(CPR_AnimEH), -1];
    if (_animEH >= 0) then {_medic removeEventHandler ["AnimDone", _animEH];};
    _medic setVariable [QGVAR(CPR_StartedEpoch), -1];
};
[_medic, _patient, _epoch, _capturedGrant] call FUNC(cprRelease);
if (!_ownsLocal) exitWith {false};
GVAR(CPR_LocalSession) = [];
// What says on his unit that he compresses goes with his session here, as after bagging (fnc_bvmCleanupLocal.sqf): cprRelease
// clears it only when the tokens match, and a full heal of the medic himself had taken his token. Left set, it kept every
// ACE action from him until he respawned.
if (!isNull _medic && {local _medic} && {(_medic getVariable [QGVAR(CPR_Patient), objNull]) isEqualTo _patient}) then {
    _medic setVariable [QGVAR(isPerformingCPR), false, true];
    _medic setVariable [QGVAR(CPR_Patient), objNull, true];
    _medic setVariable [QGVAR(CPR_Epoch), -1, true];
};
if (isNull (missionNamespace getVariable ["ACM_breathing_BVMTarget", objNull])) then {[false] call ACME_fnc_bvmWatch;};
GVAR(CPR_LocalGrant) = [];
GVAR(loopCPR) = false;
GVAR(CPRActive) = false;
GVAR(CPRTarget) = objNull;
GVAR(SwapToBVM) = false;
GVAR(BVMActive) = false;
private _pfh = missionNamespace getVariable [QGVAR(CPR_ControllerPFH), -1];
GVAR(CPR_ControllerPFH) = -1;
if (_pfh >= 0) then {[_pfh] call CBA_fnc_removePerFrameHandler;};
{
    private _id = missionNamespace getVariable [_x, -1];
    missionNamespace setVariable [_x, -1];
    // CBA key handler IDs are strings; numeric comparisons abort cancellation.
    if (!(_id isEqualTo -1) && {!(_id isEqualTo "")}) then {[_id, "keydown"] call CBA_fnc_removeKeyHandler;};
} forEach [QGVAR(CPRCancel_EscapeID), QGVAR(CPRCancel_MouseID), QGVAR(CPRToggle_MouseID), QGVAR(CPRSwap_MouseID)];
[] call ACEFUNC(interaction,hideMouseHint);
true
