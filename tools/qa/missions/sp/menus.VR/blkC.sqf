// Block C: windows of devices, Zeus and tuners; held actions; screen overlays; and the list of every window class.
disableSerialization;

// Control: what a player can not open must stay closed.
MNU_ctx = "control: nothing opens without the item";
{private _c = _x; while {_c in items player} do {player removeItem _c}} forEach ["ACME_TempusPro_Item", "ACME_Ventilator"];
private _n0 = count allDisplays;
[{[] call ACME_fnc_ventPanelOpen}] call MNU_un;
sleep 1;
["control: the ventilator panel does not open without a ventilator", count allDisplays == _n0 && {isNull (findDisplay 87700)}, format ["windows %1 -> %2", _n0, count allDisplays]] call MNU_check;
call MNU_closeAll;
[{call ACME_fnc_hangBagTuneOpen}] call MNU_un;
sleep 0.5;
["control: the bag tuner does not open with the debug setting off", isNull (findDisplay 87100), "ACME_HangBag_Tuner"] call MNU_check;
call MNU_closeAll;

// Every window class of the mod: which ones does no row open?
private _classList = {
private _all = ("isNumber (_x >> 'idd')" configClasses configFile) select {_x call MNU_ours};
private _rows = (values MNU_rows) apply {toLowerANSI (_x get "class")};
(format ["window classes of the mod: %1", count _all]) call MNU_info;
["window classes were found", count _all > 25, format ["%1 classes", count _all]] call MNU_check;
{
    private _cls = configName _x;
    if (toLowerANSI _cls in _rows) then {continue};
    switch (toLowerANSI _cls) do {
        case "dd1380_card2_dlg": {("window class " + _cls + ": opened by turning the TCCC card over, in block B") call MNU_info};
        case "acme_mainmenuhelperdumpdebug": {
            // The pause menu's debug button. It writes a report and closes itself.
            MNU_ctx = "debug report window";
            private _e = count MNU_errs;
            (findDisplay 46) createDisplay _cls;
            private _shut = [{(allDisplays findIf {ctrlIDD _x == getNumber (configFile >> "ACME_MainMenuHelperDumpDebug" >> "idd") && {ctrlIDD _x > 0}}) < 0}, 4] call MNU_wait;
            sleep 0.5;
            ["debug report window: closes itself without an error", _shut && {count MNU_errs == _e}, [_e] call MNU_errText] call MNU_check;
        };
        default {["window class " + _cls, "no row in the table opens it"] call MNU_skip};
    };
} forEach _all;
};

// Screen overlays. Players see them through other actions (block C's held actions, monitors); here each class is shown
// directly, to see that its own code runs with nothing prepared.
private _overlays = {
private _titles = ("isNumber (_x >> 'idd')" configClasses (configFile >> "RscTitles")) select {_x call MNU_ours};
(format ["overlay classes of the mod: %1", _titles apply {configName _x}]) call MNU_info;
["overlay classes were found", count _titles > 8, format ["%1 classes", count _titles]] call MNU_check;
private _layer = "MNU_overlay" call BIS_fnc_rscLayer;
{
    private _cls = configName _x;
    if ("atak" in toLowerANSI _cls) then {["overlay " + _cls, "needs the BCE ATAK mod, which is not loaded"] call MNU_skip; continue};
    MNU_ctx = "overlay " + _cls;
    private _e = count MNU_errs;
    _layer cutRsc [_cls, "PLAIN", 0, true];
    sleep 0.35;
    _layer cutText ["", "PLAIN"];
    sleep 0.1;
    ["overlay " + _cls + " shown directly: no script error", count MNU_errs == _e, [_e] call MNU_errText] call MNU_check;
} forEach _titles;
};
// The two short parts come first.
([["list of every window class", _classList], ["screen overlays", _overlays]]
    + (MNU_blockC apply {[_x, MNU_runRow]}) + (MNU_holds apply {[_x, MNU_runHold]})) call MNU_each;
["version notice on a wrong version", "needs a server with another version of the mod"] call MNU_skip;
