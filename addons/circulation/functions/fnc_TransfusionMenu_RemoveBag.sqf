#include "..\script_component.hpp"
#include "..\TransfusionMenu_defines.hpp"
/*
 * Author: Blue
 * Handle remove bag button.
 *
 * Arguments:
 * None
 *
 * Return Value:
 * None
 *
 * Example:
 * [] call ACM_circulation_fnc_TransfusionMenu_RemoveBag;
 *
 * Public: No
 */

private _medic = missionNamespace getVariable [QGVAR(TransfusionMenu_Medic), objNull];
if (isNull _medic) then {_medic = call ACME_fnc_controlledProvider;};
if (isNull _medic || {!local _medic} || {_medic isNotEqualTo (call ACME_fnc_controlledProvider)}) exitWith {};
private _display = uiNamespace getVariable [QGVAR(TransfusionMenu_DLG), displayNull];
private _ctrlBagPanel = _display displayCtrl IDC_TRANSFUSIONMENU_LEFTLISTPANEL;
private _selectionIndex = lbCurSel _ctrlBagPanel;
if (_selectionIndex < 0) exitWith {};

private _patient = GVAR(TransfusionMenu_Target);
private _part = GVAR(TransfusionMenu_Selected_BodyPart);
private _context = ["transfusion"] call ACME_fnc_getSelectedActiveBagContext;
if (_context isEqualTo []) exitWith {};
if ((_context select 3) != "FBTK" && {[_patient,_part,_context select 6,_context select 5] call ACME_fnc_isYLineAccess}) exitWith {call ACME_fnc_transfusionPullBag;};
private _targetIndex = _context select 2;
private _map = _patient getVariable [QGVAR(IV_Bags), createHashMap];
private _arr = _map getOrDefault [_part, []];
if (_targetIndex < 0 || {_targetIndex >= count _arr}) exitWith {};
private _bag = +(_arr select _targetIndex);
_bag params ["_type", "_remainingVolume", "_accessType", "_accessSite", "_iv", "_bloodType", "_volume"];
private _bagUid = _bag param [8, "", [""]];
private _expectedSig = +(_bag select [0, 8]);

// Progress text is presentation-only. Inventory return happens only after the patient owner accepts the exact bag.
private _returnVolume = [_remainingVolume] call FUNC(getReturnVolume);
if (_type == "FBTK") then {
    private _tol = missionNamespace getVariable ["ACME_fbtk_fullToleranceMl", 1];
    if (!(_tol isEqualType 0) || {!finite _tol}) then {_tol = 1;};
    _tol = (_tol max 0) min 5;
    if (_remainingVolume >= ((_volume - _tol) max 0)) then {_returnVolume = _volume;};
};
private _itemClass = if (_type == "FBTK" && {_returnVolume <= 0}) then {format ["ACME_FieldBloodTransfusionKit_%1", _volume]} else {[_type, _returnVolume, _bloodType] call FUNC(formatFluidBagName)};
private _itemName = getText (configFile >> "CfgWeapons" >> _itemClass >> "displayName");
private _epoch = [_patient] call ACME_fnc_clinicalEpoch;
private _serial = 1 + (missionNamespace getVariable ["ACME_resourceReturnRequestSerial",0]);
missionNamespace setVariable ["ACME_resourceReturnRequestSerial",_serial];
private _requestId = format ["txrm:%1:%2",missionNamespace getVariable ["ACME_syringeDeliveryMachineNonce",""],_serial];

[[_medic, _patient, _part, _bagUid, _targetIndex, _expectedSig, _epoch, _requestId], {
    params ["_medic", "_patient", "_part", "_bagUid", "_targetIndex", "_expectedSig", "_epoch", "_requestId"];
    if (!local _medic || {_medic isNotEqualTo (call ACME_fnc_controlledProvider)}) exitWith {};
    if (_medic getVariable ["ACME_persistenceFrozen",false] || {_patient getVariable ["ACME_persistenceFrozen",false]}) exitWith {};
    private _contexts = uiNamespace getVariable ["ACME_txRemoveContexts",createHashMap];
    _contexts set [_requestId,[_medic,_patient,_part,_medic getVariable ["ACME_providerLocalityEpoch",0]]];
    uiNamespace setVariable ["ACME_txRemoveContexts",_contexts];
    uiNamespace setVariable ["ACME_txRemovePending", _requestId];
    // (Closed first: for a casualty on this machine the answer comes inside the request, and opens the menu again.)
    closeDialog 0;
    [_patient, "transfusionRemoveBag", [_patient, _medic, _part, _bagUid, _targetIndex, _expectedSig, _epoch, _requestId]] call ACME_fnc_ownerDispatch;
}, {
    params ["_medic", "_patient", "_part"];
    closeDialog 0;
    [_medic, _patient, _part] call FUNC(openTransfusionMenu);
}, (format [LLSTRING(TransfusionMenu_RemoveBag_Progress), _itemName]), 2.5] call EFUNC(core,progressBarAction);
