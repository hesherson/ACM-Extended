// ACME torso zones (dev only): a world point on the casualty -> its place on the eFAST chest map.
//   [unit, posASL, (frame)] call ACME_fnc_tzLocate -> [th, dcm, face] or []
//   th  = degrees round the trunk (0 = front midline, + = the casualty's right, beyond +/-90 = the back)
//   dcm = cm below the sternal notch (eFAST: notch 0.11 m above spine3, axis offsets 0.014 m right, 0.025 m out)
params [["_u", objNull, [objNull]], ["_pos", [0, 0, 0], [[]]], ["_fr", [], [[]]]];
if (_fr isEqualTo []) then {_fr = [_u] call ACME_fnc_tzFrame;};
if (count _fr != 4) exitWith {[]};
_fr params ["_o", "_r", "_up", "_n"];
private _d = _pos vectorDiff _o;
private _lat = (_d vectorDotProduct _r) - 0.014;
private _out = (_d vectorDotProduct _n) - 0.025;
private _th = if ((abs _lat) < 0.000001 && {(abs _out) < 0.000001}) then {0} else {_lat atan2 _out};
[_th, (0.11 - (_d vectorDotProduct _up)) * 100, ["back", "front"] select ((abs _th) <= 90)]
