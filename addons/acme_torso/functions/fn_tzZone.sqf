// ACME torso zones (dev only): [th, dcm] -> [zone, side]
// zone: "chestUpper" (notch to ~11 cm, 4th rib), "chestLower" (down to the costal margin, eFAST's margin table),
//       "abdomenUpper" (margin to 31 cm), "abdomenLower" (to 40 cm), "pelvis"
// side: "right" | "left" | "center" (within 6 degrees of the front or back midline)
params [["_th", 0, [0]], ["_dcm", 0, [0]]];
private _a = abs _th;
private _tab = [[0, 17], [8, 17.5], [25, 21], [45, 24.5], [65, 27.5], [80, 29], [90, 29], [105, 27.5], [180, 27.5]];
private _m = 27.5;
private _found = false;
for "_i" from 1 to ((count _tab) - 1) do {
    if (!_found) then {
        (_tab select _i) params ["_t1", "_d1"];
        if (_a <= _t1) then {
            (_tab select (_i - 1)) params ["_t0", "_d0"];
            _m = _d0 + (_d1 - _d0) * (_a - _t0) / ((_t1 - _t0) max 0.001);
            _found = true;
        };
    };
};
private _zone = switch (true) do {
    case (_dcm < 11): {"chestUpper"};
    case (_dcm < _m): {"chestLower"};
    case (_dcm < 31): {"abdomenUpper"};
    case (_dcm < 40): {"abdomenLower"};
    default {"pelvis"};
};
private _side = if (_a < 6 || {_a > 174}) then {"center"} else {["left", "right"] select (_th > 0)};
[_zone, _side]
