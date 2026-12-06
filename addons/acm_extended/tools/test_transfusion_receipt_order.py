from test_menu_death_lifecycle import execute


def test_recent_receipts_survive_pressure_and_replay():
    execute(r"""
        private _cache = createHashMap;
        for "_i" from 0 to 127 do {
            private _id = format ["remove:qa:%1", _i];
            [_patient, "receipts", _cache, _id, _i, 32] call ACME_fnc_rememberTransfusionReceipt;
            [_id in _cache && {(_cache get _id) == _i}, "latest receipt missing"] call _check;
        };
        [_patient, "receipts", _cache, "remove:qa:96", 96, 32] call ACME_fnc_rememberTransfusionReceipt;
        [_patient, "receipts", _cache, "next", 128, 32] call ACME_fnc_rememberTransfusionReceipt;
        [count _cache == 32 && {!("remove:qa:96" in _cache)}, "oldest receipt must retire first"] call _check;
        for "_i" from 97 to 127 do {
            [(format ["remove:qa:%1", _i]) in _cache, "recent receipt missing"] call _check;
        };
    """)
