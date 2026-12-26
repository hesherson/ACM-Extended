/* Medical menu readout for a connected Tempus Pro and Tempus LS, laid out like the LifePak (AED) row and
 * placed right after it. A value shows only while its sensor is attached and the monitor is powered on.
 * Everything else reads "--". NIBP is the last completed cuff cycle (acme_tempus_bp, written by
 * fn_tempusFeed), never a live pressure. _entries is the injury list's entry array, edited in place.
 * The Tempus Pro rows are labeled "Tempus" and the temperature has a row of its own: measured in the open
 * menu (B433), the list is 0.37 wide and "Tempus Pro [...]" with every value at three digits is 0.379 wide
 * without the temperature and 0.47 with it, while the AED row is 0.332.
 * _this is [_target, _selectionN, _entries]. Body parts: 0 head, 1 torso, 3 right arm. */
params ["_target", "_selectionN", "_entries"];
if (isNull _target) exitWith {};
private _color = [0.18, 0.6, 0.96, 1];
private _show = { if (_this < 0) then {"--"} else {str _this} };
private _labelHR = localize "STR_ACM_Circulation_AED_Monitor_HR";

private _o = _target getVariable ["ACME_eq_pro", objNull];
if (!isNull _o && {(_o getVariable ["acme_tempus_pat", objNull]) isEqualTo _target}) then {
    (_o getVariable ["acme_tempus_sensors", [true, false, false, false, false]])
        params [["_ecg", false], ["_ox", false], ["_cuff", false], ["_capno", false], ["_probe", false]];
    // Torso always. The right arm and the head only while a Tempus sensor sits there.
    if !(_selectionN == 1 || {_selectionN == 3 && {_ox || {_cuff}}} || {_selectionN == 0 && {_capno}}) exitWith {};
    (_o getVariable ["acme_tempus_pw", [false, 0, false]]) params [["_on", false], ["_t0", 0], ["_admitted", false]];
    if (!_on) exitWith { _entries pushBack ["Tempus [Off]", _color] };
    // Backlight, splash and self test take 10.8 s on the screen before it can show a reading.
    if (!_admitted && {CBA_missionTime - _t0 < 10.8}) exitWith { _entries pushBack ["Tempus [Starting up]", _color] };

    private _v = _o getVariable ["acme_tempus_v", []];
    if (count _v != 9) then { _v = [-1, -1, 0, -1, -1, -1, -1, -1, -1] };
    _v params ["_hr", "_ehr", "", "", "", "_spo2", "_rr", "_co2", "_tc"];

    // ECG leads give the electrical heart rate. Without them the SpO2 sensor still gives a pulse rate.
    private _entry = if (_ecg) then {
        format ["Tempus [%1: %2", _labelHR, _ehr call _show]
    } else {
        format ["Tempus [%1: %2", localize "STR_ACM_Circulation_AED_Monitor_PR", ([-1, _hr] select (_ox && {_spo2 >= 0})) call _show]
    };
    _entry = _entry + format [" %1: %2", localize "STR_ACM_Circulation_AED_Monitor_SpO2", ([-1, _spo2] select _ox) call _show];

    private _bp = _o getVariable ["acme_tempus_bp", []];
    private _bpText = "--/--";
    if (_cuff && {count _bp == 4} && {(_bp select 3) isEqualTo _target} && {(_bp select 2) >= _t0} && {(_bp select 1) >= 1}) then {
        _bpText = format ["%1/%2", _bp select 0, _bp select 1];
    };
    _entry = _entry + format [" %1: %2", localize "STR_ACM_Circulation_AED_Monitor_BP", _bpText];

    _entry = _entry + format [" %1: %2 %3: %4",
        localize "STR_ACM_Circulation_AED_Monitor_RR", ([-1, _rr] select (_ecg || {_capno})) call _show,
        localize "STR_ACM_Circulation_AED_Monitor_CO2", ([-1, _co2] select _capno) call _show];

    _entries pushBack [_entry + "]", _color];

    // Temperature has its own row right below, on the torso only, while the probe is attached, in the unit
    // picked on the Tempus screen.
    if (_selectionN == 1 && {_probe} && {_tc >= 0}) then {
        private _degree = toString [176];
        private _celsius = (format ["""temperatureUnit"":""%1C""", _degree]) in (_o getVariable ["acme_tempus_st", ""]);
        private _temp = if (_celsius) then { _tc } else { _tc * 9 / 5 + 32 };
        _entries pushBack [format ["Tempus [Temp: %1%2%3]", _temp toFixed 1, _degree, ["F", "C"] select _celsius], _color];
    };
};

// The Tempus LS only measures a heart rate, through its pads or ECG leads, and only sits on the torso.
if (_selectionN != 1) exitWith {};
private _ls = _target getVariable ["ACME_eq_ls", objNull];
if (isNull _ls || {(_ls getVariable ["acme_tempusls_pat", objNull]) isNotEqualTo _target}) exitWith {};
if !((_ls getVariable ["acme_tempusls_pw", [false]]) select 0) exitWith { _entries pushBack ["Tempus LS [Off]", _color] };
private _lsHR = -1;
if ((_ls getVariable ["acme_tempusls_pads", true]) || {_ls getVariable ["acme_tempusls_ecg", false]}) then {
    _lsHR = (_ls getVariable ["acme_tempusls_v", []]) param [0, -1];
};
_entries pushBack [format ["Tempus LS [%1: %2]", _labelHR, _lsHR call _show], _color];
