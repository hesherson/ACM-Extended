// ACME torso zones (dev only): the share of the pleural air or blood that sits on one side.
//   [patient, "right" | "left", "air" | "blood"] call ACME_fnc_tzSideShare -> 0..1
// With an empty pool the source weights decide; with nothing known at all both sides count as 0.5.
params [["_p", objNull, [objNull]], ["_side", "right", [""]], ["_kind", "air", [""]]];
private _i = ["right", "left"] find _side;
if (isNull _p || {_i < 0}) exitWith {0.5};
private _r = [_p] call ACME_fnc_tzPleuraRead;
private _o = [0, 2] select (_kind == "blood");
private _a = _r select _o;
private _b = _r select (_o + 1);
private _t = _a + _b;
if (_t > 0.0001) exitWith {([_a, _b] select _i) / _t};
private _wa = _r select (4 + 2 * (_o / 2));
private _wb = _r select (5 + 2 * (_o / 2));
if ((_wa + _wb) > 0) exitWith {([_wa, _wb] select _i) / (_wa + _wb)};
0.5
