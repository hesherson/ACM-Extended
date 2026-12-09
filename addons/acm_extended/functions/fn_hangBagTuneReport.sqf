private _medic = call ACME_fnc_controlledProvider;
private _context = _medic getVariable ["ACME_hang_TuneContext", []];
if (_context isEqualTo []) exitWith {};
_context params ["_vol", "_bone", "_offsetKey", "_defaultOffset"];
private _text = format ["%1 ml | %2 %3 | BAG EULER %4 | %5 SITE OFFSET %6", _vol, ACME_hang_handSel,
    missionNamespace getVariable [format ["ACME_hang_handOffset_%1", _vol], ACME_hang_handOffset],
    ACME_hang_bagEuler, _bone, missionNamespace getVariable [_offsetKey, _defaultOffset]];
[_text, 12, _medic] call ace_common_fnc_displayTextStructured;
