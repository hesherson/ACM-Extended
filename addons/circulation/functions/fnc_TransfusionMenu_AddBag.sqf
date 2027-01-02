#include "..\script_component.hpp"
#include "..\TransfusionMenu_defines.hpp"
/*
 * Author: Blue
 * Handle add bag button.
 *
 * Arguments:
 * None
 *
 * Return Value:
 * None
 *
 * Example:
 * [] call ACM_circulation_fnc_TransfusionMenu_AddBag;
 *
 * Public: No
 */

private _medic = missionNamespace getVariable [QGVAR(TransfusionMenu_Medic), objNull];
if (isNull _medic) then {_medic = call ACME_fnc_controlledProvider;};
if (isNull _medic || {!local _medic} || {_medic isNotEqualTo (call ACME_fnc_controlledProvider)}) exitWith {};
// Two clicks that the game handles in one frame (it does when it runs slowly) hung two bags.
if ((uiNamespace getVariable [QGVAR(AddBagFrame), -1]) == diag_frameNo) exitWith {};
uiNamespace setVariable [QGVAR(AddBagFrame), diag_frameNo];
private _display = uiNamespace getVariable [QGVAR(TransfusionMenu_DLG), displayNull];

private _ctrlInventoryPanel = _display displayCtrl IDC_TRANSFUSIONMENU_RIGHTLISTPANEL;

// ACME Y-refill claims are optional. Ordinary Add Bag calls carry an empty context and remain native behavior.
private _yRefill = +(uiNamespace getVariable ["ACME_yRefillActive", []]);
// B446: an Add Bag that stops before its progress bar hands an accepted Y refill claim back. These exits used to
// leave the claim pending on this client for good; enough of them blocked every later Y refill.
private _yAbort = {
    if !(_yRefill isEqualType [] && {count _yRefill >= 9}) exitWith {};
    _yRefill params ["_yPatient", "_yRequest", "_yMode", "_yPart", "_yIV", "_ySite", "_yEpoch", "_yCooler", "_yWarmer"];
    uiNamespace setVariable ["ACME_yRefillActive", []];
    private _pending = uiNamespace getVariable ["ACME_yRefillPending", createHashMap];
    _pending deleteAt _yRequest;
    uiNamespace setVariable ["ACME_yRefillPending", _pending];
    if (!isNull _yPatient) then {
        [_yPatient,"yRefill",[_yPatient,_medic,"cancel",_yRequest,_yMode,_yPart,_yIV,_ySite,_yEpoch,_yCooler,_yWarmer]] call ACME_fnc_ownerDispatch;
    };
};

private _targetIndex = lbCurSel _ctrlInventoryPanel;

if (_targetIndex < 0) exitWith {call _yAbort;};

((_ctrlInventoryPanel lbData _targetIndex) splitString "|") params ["_itemClassname", "_actionClassname"];

private _patient = GVAR(TransfusionMenu_Target);

// FBTK is a donor-collection circuit, not an infusion product. The circulation model deliberately
// refuses to draw donor blood through IO. Reject it before inventory consumption so the kit can never
// be hung on a line that will sit at 0 mL forever and look broken to the provider.
private _isFBTK = (_itemClassname in FBTK_ARRAY) || {_actionClassname in FBTK_ARRAY_DATA};
if (_isFBTK && {!GVAR(TransfusionMenu_SelectIV)}) exitWith {
    call _yAbort;
    ["FBTK blood collection requires IV access. It cannot collect through IO.", 3, _medic, 13] call ACEFUNC(common,displayTextStructured);
};

if (_isFBTK) exitWith {call _yAbort; [] call ACME_fnc_fbtkHang;};

// Retain the exact selection through the progress callback and the menu return.
// A replacement IJ can occupy the same site before a bag finishes hanging.
private _selection = [
    GVAR(TransfusionMenu_Selected_BodyPart),
    GVAR(TransfusionMenu_SelectIV),
    GVAR(TransfusionMenu_Selected_AccessSite)
];
private _isYRefill = _yRefill isEqualType [] && {count _yRefill >= 11} && {(_yRefill select 0) isEqualTo _patient}
    && {(_yRefill select 1) != ""} && {(_yRefill select 9) == _itemClassname} && {(_yRefill select 10) == _actionClassname};
if (_isYRefill) then {_selection = _yRefill select [3,3];};
private _validAccess = ([_patient] + _selection) call ACME_fnc_transfusionAccessValid;
if (!_validAccess) exitWith {
    call _yAbort;
    ["Establish and select an IV or IO before hanging fluid.",2.5,_medic,13] call ACEFUNC(common,displayTextStructured);
};

private _pij = _selection isEqualTo ["head",true,2];
private _line = if (_pij) then {[_patient] call ACME_fnc_pijLine} else {[]};
if (_pij && {_line isEqualTo []}) exitWith {call _yAbort;};
private _vehicle = objectParent _medic;

private _target = [_medic, _patient, _vehicle] select GVAR(TransfusionMenu_Selected_Inventory);
private _clockRow=[["native-add",_itemClassname,_actionClassname,"","","","",false,""],_target,_itemClassname] call ACME_fnc_bloodUseSeed;
private _useClock=[_clockRow,"prepared","get"] call ACME_fnc_bloodUseRow;

// A fresh whole-blood item is only safe to consume once its donor metadata is present locally. JIP/MP registry
// synchronization can trail the physical inventory item briefly. Never remove the bag first and discover that its
// ABO/time metadata is missing afterward. Ask the server to resync and leave the item untouched.
private _itemCfg = configFile >> "CfgWeapons" >> _itemClassname;
private _freshMetadataReady = true;
if ((getNumber (_itemCfg >> "uniqueBag")) > 0) then {
    private _parts = _itemClassname splitString "_";
    private _freshID = parseNumber (_parts param [3, "-1"]);
    private _freshEntry = [_freshID] call FUNC(getFreshBloodEntry);
    _freshMetadataReady = _freshEntry isEqualType [] && {count _freshEntry >= 3};
};
if (!_freshMetadataReady) exitWith {
    call _yAbort;
    [QGVAR(requestFreshBloodRegistry), [_medic]] call CBA_fnc_serverEvent;
    ["Donor blood bag data is still synchronizing. Reopen the transfusion menu in a moment.", 2.5] call ACEFUNC(common,displayTextStructured);
};

// Take one real bag, or hang nothing. A bag that is gone must not be hung for free, nor come back as a new one when the
// bar is stopped. The caller may have looked for it too, but only a bag that was really taken counts.
private _mode = GVAR(TransfusionMenu_Selected_Inventory);
private _taken = if (_mode == 2) then {
    private _present = !isNull _vehicle && {_itemClassname in itemCargo _vehicle};
    if (_present) then {_vehicle addItemCargoGlobal [_itemClassname, -1];};
    _present
} else {
    // The count of a casualty on another machine may only follow a moment later: for him the look before decides.
    !isNull _target && {([_target, _itemClassname] call ACME_fnc_itemCount) > 0}
        && {([_target, _itemClassname] call ACME_fnc_itemTake) || {!local _target}}
};
if (!_taken) exitWith {
    call _yAbort;
    ["The selected bag is no longer in that inventory.", 3, _medic, 13] call ACEFUNC(common,displayTextStructured);
    [false] call FUNC(TransfusionMenu_SwitchTargetInventory);
};

// The bag goes back where it came from, also when the menu shows another inventory by then.
private _fnc_giveBack = {
    params ["_medic", "_patient", "_target", "_itemClassname", "", "_vehicle", "_yRefill", "", "_mode","","_selection"];

    if (_mode == 2) then {
        _vehicle addItemCargoGlobal [_itemClassname, 1];
    } else {
        [_target, _itemClassname] call ACEFUNC(common,addToInventory);
    };
    _selection params ["_bodyPart","_iv","_site"];
    if (_yRefill isEqualType [] && {count _yRefill >= 9} && {(_yRefill select 0) isEqualTo _patient}) then {
        _yRefill params ["", "_yRequest", "_yMode", "_yPart", "_yIV", "_ySite", "_yEpoch", "_yCooler", "_yWarmer"];
        _bodyPart = _yPart;
        [_patient,"yRefill",[_patient,_medic,"cancel",_yRequest,_yMode,_yPart,_yIV,_ySite,_yEpoch,_yCooler,_yWarmer]] call ACME_fnc_ownerDispatch;
        private _active = uiNamespace getVariable ["ACME_yRefillActive",[]];
        if (_active isEqualType [] && {(_active param [1,""]) == _yRequest}) then {uiNamespace setVariable ["ACME_yRefillActive",[]];};
    };
    closeDialog 0;

    [_medic, _patient, _bodyPart, [_iv,_site]] call FUNC(openTransfusionMenu);
};

private _itemClassNameString = getText (configFile >> "CfgWeapons" >> _itemClassname >> "displayName");

[[_medic, _patient, _target, _itemClassname, _actionClassname, _vehicle, _yRefill,_useClock,_mode,_fnc_giveBack,_selection,_line,_isYRefill], {
    params ["_medic", "_patient", "_target", "_itemClassname", "_actionClassname", "_vehicle", "_yRefill",["_useClock",[]],"_mode","_fnc_giveBack","_selection","_line","_isYRefill"];
    _selection params ["_bodyPart","_iv","_site"];
    // The line can be pulled out while the bag is being hung. On no line the bag would be lost, so it goes back.
    if (!([_patient, _bodyPart, _iv, _site] call ACME_fnc_transfusionAccessValid)
        || {_line isNotEqualTo [] && {_line isNotEqualTo ([_patient] call ACME_fnc_pijLine)}}) exitWith {
        _this call _fnc_giveBack;
        ["That IV/IO access is no longer available.", 2.5, _medic, 13] call ACEFUNC(common,displayTextStructured);
    };

    [_medic, _patient, _bodyPart, _actionClassname, objNull, _itemClassname, _iv, _site,_useClock] call ACEFUNC(medical_treatment,ivBag);
    if (_isYRefill) then {
        _yRefill params ["", "_yRequest", "_yMode", "", "", "", "_yEpoch", "_yCooler", "_yWarmer"];
        [_patient,"yRefill",[_patient,_medic,"finalize",_yRequest,_yMode,_bodyPart,_iv,_site,_yEpoch,_yCooler,_yWarmer]] call ACME_fnc_ownerDispatch;
        private _active = uiNamespace getVariable ["ACME_yRefillActive",[]];
        if (_active isEqualType [] && {(_active param [1,""]) == _yRequest}) then {uiNamespace setVariable ["ACME_yRefillActive",[]];};
    };
    closeDialog 0;

    [{
        params ["_medic", "_patient", "_bodyPart", "_returnAccess"];
        [_medic, _patient, _bodyPart, _returnAccess] call FUNC(openTransfusionMenu);
    }, [_medic, _patient, _bodyPart, [_iv,_site]], 0.05] call CBA_fnc_waitAndExecute;
}, _fnc_giveBack, (format [LLSTRING(TransfusionMenu_AddBag_Progress), _itemClassNameString]), 5] call EFUNC(core,progressBarAction);
