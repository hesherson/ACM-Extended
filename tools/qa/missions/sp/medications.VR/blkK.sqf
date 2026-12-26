// Block K: a plain filled syringe in the medic's bag (from a crate, a loadout, another mod). ACE's list of what he carries, which every
// treatment button asks, must follow his bag within a frame or two. Once a second the mod moves such a syringe into the Narc Box:
// it must come out there exactly once with the same drug, size and amount, and must never be lost.
private _cls = "ACME_Syringe_3_Morphine"; private _ammo = 166;
MED_kSeen = {
    // [plain syringe in his bag, on ACE's list]
    params ["_cls"];
    [_cls in magazines player, _cls in ([player, 1] call ace_common_fnc_uniqueItems)]
};
MED_kRows = {(player getVariable ["ACME_narcStore", []]) select {(_x param [0, ""]) == "Morphine" && {(_x param [1, 0]) == 3} && {abs ((_x param [2, 0]) - 1.66) < 0.0005}}};
MED_kTokens = {([player, "syringe"] call ACME_fnc_inventoryLedgerNative) apply {_x select 0}};
private _ways = [
    ["put into the bag", {params ["_cls", "_ammo"]; (backpackContainer player) addMagazineAmmoCargo [_cls, 1, _ammo]}],
    ["given to the man", {params ["_cls", "_ammo"]; player addMagazine [_cls, _ammo]}],
    ["given by ACE", {params ["_cls", "_ammo"]; [player, _cls, "", _ammo] call ace_common_fnc_addToInventory}]
];
{
    _x params ["_way", "_give"];
    call MED_resetMedic;
    uiSleep 1.5;
    private _late = 0; private _lost = 0; private _slow = 0; private _worst = 0; private _odd = []; private _n = 30;
    for "_i" from 1 to _n do {
        private _r0 = count (call MED_kRows); private _t0 = count (call MED_kTokens);
        uiSleep random 1;   // (at every part of the second between two moves)
        MED_kTrace = []; MED_kFrame = diag_frameNo; MED_kFrom = diag_tickTime;
        private _h = -1;
        isNil {
            [_cls, _ammo] call _give;
            _h = addMissionEventHandler ["EachFrame", {MED_kTrace pushBack ([diag_frameNo - MED_kFrame] + ([_thisArgs select 0] call MED_kSeen))}, [_cls]];
        };
        private _moved = [{!(_cls in magazines player)}, 3] call MED_wait;
        private _took = diag_tickTime - MED_kFrom;
        uiSleep 0.15;
        removeMissionEventHandler ["EachFrame", _h];
        // the list may be behind by two frames, no more
        private _behind = 0; private _run = 0;
        {if ((_x select 1) isEqualTo (_x select 2)) then {_run = 0} else {_run = _run + 1; _behind = _behind max _run}} forEach MED_kTrace;
        if (_behind > 2) then {_late = _late + 1};
        if (!_moved) then {_slow = _slow + 1};
        _worst = _worst max _took;
        private _in = [{count (call MED_kRows) == _r0 + 1 && {count (call MED_kTokens) == _t0 + 1}}, 3] call MED_wait;
        if (!_in || {count (call MED_kRows) != _r0 + 1}) then {
            _lost = _lost + 1;
            if (count _odd < 3) then {_odd pushBack [_i, _r0, count (call MED_kRows), _t0, count (call MED_kTokens)]};
        };
    };
    [format ["K a syringe %1: ACE's list follows the bag", _way], _late == 0, format ["%1 of %2 times more than two frames behind", _late, _n]] call MED_check;
    [format ["K a syringe %1 comes into the Narc Box once, none lost", _way], _lost == 0 && {_slow == 0} && {count (call MED_kRows) == _n},
        format ["%1 put in, %2 in the Narc Box, %3 in the bag; wrong %4 (try, rows before and after, in the bag before and after: %5); not moved in 3 s %6; longest %7 s",
            _n, count (call MED_kRows), count (call MED_kTokens), _lost, _odd, _slow, _worst toFixed 2]] call MED_check;
} forEach _ways;
MED_finished = true;
