// ACME torso zones (dev only): which medical-menu region a torso point belongs to, split along an approximate
// diaphragm (the thorax/abdomen boundary), set at the lower edge of the rib cage as mavis picked (2026-12-12). [th, dcm] -> 0 chest, 1 abdomen/groin.
// th = degrees round the trunk (+ = casualty's right, |th| > 90 = back), dcm = cm below the sternal notch.
// Front: two domes, the right one higher, a shallow dip at the midline, sloping to the lower ribs at the sides.
// Back: the diaphragm reaches lower behind (about T11-T12). Same curve as tools/build_torso_zone_art.py.
params [["_th", 0], ["_dcm", 0]];
private _a = abs _th;
private _tab = if (_th >= 0) then {
    [[0, 26], [10, 25], [30, 24], [50, 25.5], [70, 29], [90, 34], [180, 35]]
} else {
    [[0, 26], [10, 25.5], [30, 25], [50, 26.5], [70, 29.5], [90, 34], [180, 35]]
};
private _lim = 35;
for "_i" from 1 to (count _tab - 1) do {
    (_tab select (_i - 1)) params ["_a0", "_d0"];
    (_tab select _i) params ["_a1", "_d1"];
    if (_a <= _a1) exitWith {_lim = linearConversion [_a0, _a1, _a, _d0, _d1, true];};
};
[0, 1] select (_dcm >= _lim)
