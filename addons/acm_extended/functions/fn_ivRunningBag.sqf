// Return [part, native bag row]. A captured line restricts the lookup across row reordering and drainage.
params ["_patient", ["_part", ""], ["_line", []]];
private _bags = _patient getVariable ["ACM_circulation_IV_Bags", createHashMap];
if !(_bags isEqualType createHashMap) exitWith {[]};
if (_line isNotEqualTo [] && {count _line < 2}) exitWith {[]};
private _gone = _patient getVariable ["ACME_IV_DisconnectedBagUIDs", []];
_part = toLowerANSI _part;
private _parts = if (_part == "") then {keys _bags} else {
    // Current native keys are lowercase. Older saves can carry mixed-case limb names.
    if (_part in _bags) then {[_part]} else {(keys _bags) select {toLowerANSI _x == _part}}
};
private _match = [];
{
    private _rows = _bags get _x;
    private _index = _rows findIf {
        private _uid = _x param [8, ""];
        (_x param [1, 0]) > 0.5 && {!((_x param [0, ""]) in ["ACME_Empty", "ACME_EmptySaline", "ACME_SalineY"])}
            && {!(_uid in _gone)} && {_line isEqualTo [] || {
                (_x param [3, -1]) == (_line select 0) && {(_x param [4, true]) isEqualTo (_line select 1)}
                    && {(_line param [2, ""]) == "" || {_uid == (_line select 2)}}
            }}
    };
    if (_index >= 0) exitWith {_match = [toLowerANSI _x, _rows select _index];};
} forEach _parts;
_match
