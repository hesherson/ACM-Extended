/* B452: the line at the top of the Narc Box's preparation page. It names the drug of the highlighted row and the
   syringe it goes into, or says that none is picked. ACM's own loop wrote this line only when it noticed a new row
   itself; since the visible rows tell ACM about the choice (fn_skMedicationSelect), it never notices one, and the line
   went on saying "No Medication Selected". Local, and only written when it changes. */
disableSerialization;
params [["_d", displayNull, [displayNull]]];
if (isNull _d) exitWith {};
// the Body Map leaves this line empty, and filling an infusion bag has a text of its own (fn_patchDrawDialog)
if ((uiNamespace getVariable ["ACME_SK_View", "syringe"]) == "body") exitWith {};
if ((_d getVariable ["ACME_SK_Return", []]) isNotEqualTo []) exitWith {};
private _list = _d displayCtrl 84006;
private _row = lbCurSel _list;
private _med = if (_row < 0) then {""} else {_list lbData _row};
private _text = if (_med == "") then {
    if ((uiNamespace getVariable ["ACME_SK_WasteStage", ""]) in ["waste", "draw"]) then {"Saline flush (10 mL)"}
        else {localize "STR_ACM_Circulation_Syringe_NoMedicationSelected"}
} else {
    // the row's own words, "Fentanyl (500mcg/10ml)": its name, and the strength in the last brackets
    private _name = _list lbText _row;
    private _dose = getText (configFile >> "ACM_Medication" >> "Concentration" >> _med >> "dose");
    private _open = _name find " (";
    if (_open > 0 && {(_name select [count _name - 1]) == ")"}) then {
        _dose = _name select [_open + 2, count _name - _open - 3];
        _name = _name select [0, _open];
    };
    if (_name == "") then {_name = _med};
    format [localize "STR_ACM_Circulation_Syringe_DrawingInto", _name, _dose, uiNamespace getVariable ["ACME_SK_CurSize", 10]]
};
private _title = _d displayCtrl 84001;
if (ctrlText _title != _text) then {_title ctrlSetText _text};
