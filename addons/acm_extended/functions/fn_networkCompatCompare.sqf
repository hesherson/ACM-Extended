/* Diagnostic comparison only. A manifest is an installation claim, not authentication.
   B451: the third argument, if given, is filled with what is worth a line in the log but no warning. */
params [["_reference", [], [[]]], ["_candidate", [], [[]]], ["_notes", [], [[]]]];
private _issues = [];
private _expected = [
    "ACM_main", "ACM_core", "ACM_airway", "ACM_breathing", "ACM_circulation", "ACM_cbrn",
    "ACM_damage", "ACM_disability", "ACM_evacuation", "ACM_gui", "ACM_mission", "ACM_zeus",
    "ACM_Extended", "ACM_itemtext", "ACM_burns", "ACM_infection", "ACM_ophthalmology",
    "DD1380_main", "DD1380_card"
];
// B451: of these only another build is a mismatch. Without one of them the rest works, and it may be left out on purpose.
private _optional = [
    "acme_accuvac", "acme_atak", "acme_bloodcooler", "acme_equipment", "acme_gloves", "acme_hpmk",
    "acme_sked", "acme_sked_ace", "acme_talon", "acme_tempus", "acme_tempusls", "acme_torso", "acme_ventway"
];
private _rowsOf = {
    params ["_m", "_component"];
    (_m select 5) select {_x isEqualType [] && {count _x == 5} && {(_x select 0) isEqualTo _component}}
};
private _valid = {
    params ["_m"];
    private _protocol = _m param [3, -1];
    count _m == 6 && {(_m select 0) isEqualType 0} && {(_m select 0) == 1}
        && {(_m select 1) isEqualType ""} && {(_m select 1) != ""}
        && {(_m select 2) isEqualType ""} && {(_m select 2) != ""}
        && {_protocol isEqualType 0} && {finite _protocol} && {_protocol >= 1}
        && {_protocol == floor _protocol} && {(_m select 4) isEqualType ""}
        && {(_m select 4) in ["server", "client", "HC"]} && {(_m select 5) isEqualType []}
};
if !([_reference] call _valid) exitWith {["Server manifest missing or unsupported schema"]};
if !([_candidate] call _valid) exitWith {["Peer manifest missing or unsupported schema"]};
if ((_reference select 1) != (_candidate select 1)) then {_issues pushBack format ["Public version differs: server %1 / peer %2", _reference select 1, _candidate select 1];};
if ((_reference select 2) != (_candidate select 2)) then {_issues pushBack format ["Build differs: server %1 / peer %2", _reference select 2, _candidate select 2];};
if ((_reference select 3) != (_candidate select 3)) then {_issues pushBack format ["Protocol differs: server %1 / peer %2", _reference select 3, _candidate select 3];};
private _endpoints = if (_reference isEqualTo _candidate) then {[["Local", _reference]]} else {[["Server", _reference], ["Peer", _candidate]]};
{
    _x params ["_label", "_manifest"];
    private _rows = _manifest select 5;
    private _count = count _expected + count _optional;
    if (count _rows != _count) then {_issues pushBack format ["%1 component count %2 (expected %3)", _label, count _rows, _count];};
    {
        private _component = _x;
        private _identity = switch (_component) do {
            case "DD1380_main": {"card_main"};
            case "DD1380_card": {"card"};
            default {toLower (_component select [4, 100])};
        };
        private _matches = [_manifest, _component] call _rowsOf;
        if (count _matches != 1) then {
            _issues pushBack format ["%1 component %2 missing/duplicated", _label, _component];
        } else {
            private _row = _matches select 0;
            if !((_row select 1) isEqualTo true) then {
                _issues pushBack format ["%1 PBO %2 missing", _label, _component];
            } else {
                if !((_row select 2) isEqualTo (_manifest select 2)
                    && {(_row select 3) isEqualTo (_manifest select 3)}
                    && {(_row select 4) isEqualTo _identity}) then {
                    _issues pushBack format ["%1 PBO %2 stale/unmarked (%3, protocol %4, identity %5)",
                        _label, _component, _row select 2, _row select 3, _row select 4];
                };
            };
        };
    } forEach _expected;
    {
        private _component = _x;
        {
            _x params ["", "_loaded", "_build", "_protocol"];
            if (_loaded isEqualTo true && {!(_build isEqualTo (_manifest select 2)) || {!(_protocol isEqualTo (_manifest select 3))}}) then {
                _issues pushBack format ["%1 PBO %2 stale/unmarked (%3, protocol %4)", _label, _component, _build, _protocol];
            };
        } forEach ([_manifest, _component] call _rowsOf);
    } forEach _optional;
} forEach _endpoints;
if (count _endpoints == 2) then {
    {
        // (no row at all: an older build, which does not say)
        private _server = ([_reference, _x] call _rowsOf) param [0, []];
        private _peer = ([_candidate, _x] call _rowsOf) param [0, []];
        if (count _server == 5 && {count _peer == 5} && {!((_server select 1) isEqualTo (_peer select 1))}) then {
            _notes pushBack format ["%1 only on the %2", _x, ["peer", "server"] select ((_server select 1) isEqualTo true)];
        };
    } forEach _optional;
};
_issues
