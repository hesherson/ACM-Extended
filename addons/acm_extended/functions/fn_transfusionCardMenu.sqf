/* The menu button on a bag or infusion card: select that card through the unchanged selection
   path, then open the existing action menu for it. The button of the card whose menu is already
   open closes it; another card's button moves the menu to that card. No action is run here. */
disableSerialization;
params ["_button"];
private _display = ctrlParent _button;
if (isNull _display || {!isNull (findDisplay 86200)} || {!isNull (findDisplay 84000)}) exitWith {true};
private _hit = (ctrlParentControlsGroup _button) controlsGroupCtrl 9;
private _idc = _hit getVariable ["ACME_txListIDC",-1];
if !(_idc in [86004,86129]) exitWith {true};
private _name = ["bag","infusion"] select (_idc == 86129);
uiNamespace setVariable ["ACME_lineWarmerConfirm",[]];
private _list = _display displayCtrl _idc;
private _row = [_list,_hit getVariable ["ACME_txIdentity",[]]] call ACME_fnc_transfusionCardResolve;
if ((_display getVariable ["ACME_txActionMenu",""]) == _name && {_row < 0 || {(lbCurSel _list) == _row}}) exitWith {
    _display setVariable ["ACME_txActionMenu",""];
    [_display] call ACME_fnc_layoutTransfusionMenu;
    true
};
[_hit] call ACME_fnc_transfusionCardSelect;
// Open only when the selection really landed on this card (custody may have moved meanwhile).
if (_row >= 0 && {(lbCurSel _list) == _row}) then {
    _display setVariable ["ACME_txActivePane",["transfusion","infusion"] select (_idc == 86129)];
    _display setVariable ["ACME_txActionMenu",_name];
};
[_display] call ACME_fnc_layoutTransfusionMenu;
true
