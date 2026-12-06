/* B59: normalize prepared-syringe records and give every physical/virtual syringe a stable identity.
   Store indexes are presentation order only. The ID at slot 11 is the identity used by the carousel,
   Body Map preview and ACE self interactions. Existing B58 records are upgraded in place on first use.
   B405: one normalisation per frame and owner. The cache is keyed by diag_frameNo, the owner and an exact copy of the
   raw store, and fn_narcStoreCommit / fn_skInventoryReconcile clear it on every write. Callers always receive their
   own deep copy. The native inventory import runs at most at 2 Hz while the Narc Box is open (immediately on open
   and right after a public store commit). An untagged row asks for inventory backing a bounded number of times
   instead of publishing the whole store on every read. */
params [["_owner", ACE_player, [objNull]]];
if (isNull _owner) exitWith {[]};

private _raw = _owner getVariable ["ACME_narcStore", []];
private _cache = uiNamespace getVariable ["ACME_SK_StoreCache", []];
if (_cache isEqualType [] && {count _cache == 4} && {(_cache select 0) == diag_frameNo}
    && {(_cache select 1) isEqualTo _owner} && {(_cache select 2) isEqualTo _raw}) exitWith {+(_cache select 3)};

private _debug = missionNamespace getVariable ["ACME_SK_DebugCounters", false];
if (_debug) then {missionNamespace setVariable ["ACME_SK_DbgStoreNormalize", (missionNamespace getVariable ["ACME_SK_DbgStoreNormalize", 0]) + 1];};

private _store = +_raw;
private _changed = false;
private _now = diag_tickTime;
if (local _owner && {!isNil "ACME_fnc_inventoryLedgerCommit"}) then {
    private _uiOpen = !isNull (findDisplay 84000);
    if (!_uiOpen || {_now >= (_owner getVariable ["ACME_SK_NextNativeImport", 0])}) then {
        if (_uiOpen) then {_owner setVariable ["ACME_SK_NextNativeImport", _now + 0.5];};
        if (_debug) then {missionNamespace setVariable ["ACME_SK_DbgNativeImports", (missionNamespace getVariable ["ACME_SK_DbgNativeImports", 0]) + 1];};
        private _imported = [_owner,_store] call ACME_fnc_skInventoryImportNative;
        _changed = !(_imported isEqualTo _store);
        _store = _imported;
    };
    // A row that is not inventory-backed yet asks the commit to back it at most three times (now, +2 s, +8 s).
    // A row that cannot be backed therefore never turns every read into a public store/ledger publication.
    private _tries = _owner getVariable ["ACME_SK_BackingTries", createHashMap];
    if !(_tries isEqualType createHashMap) then {_tries = createHashMap;};
    {
        if (count _x >= 3 && {(_x param [13,"",[""]]) != "inventoryB279"}) then {
            private _sid = _x param [11, "", [""]];
            if (_sid != "") then {
                private _t = _tries getOrDefault [_sid, [0, 0]];
                if ((_t select 0) < 3 && {_now >= (_t select 1)}) then {
                    _changed = true;
                    _tries set [_sid, [(_t select 0) + 1, _now + 2 * (4 ^ (_t select 0))]];
                };
            };
        };
    } forEach _store;
    _owner setVariable ["ACME_SK_BackingTries", _tries];
};
private _seen = [];
private _serial = _owner getVariable ["ACME_narcStoreSerial", 0];

for "_i" from 0 to ((count _store) - 1) do {
    private _row = +(_store select _i);
    if ((count _row) < 12) then {
        // (B405: each field padded with a value of its own type, as fn_skInventoryCommit does. Padded with "" the
        // saline slot became text; that was repaired only by the commit every read used to force, and with reads
        // no longer forcing one the carousel drew such a row and errored on its fill level, seen in game.)
        private _defaults = ["", 0, 0, "", 0, [], "", "", "", "", "", ""];
        while {(count _row) < 12} do {_row pushBack (_defaults select (count _row));};
        _changed = true;
    };
    if !((_row select 4) isEqualType 0) then {_row set [4, 0]; _changed = true;};
    if !((_row select 5) isEqualType []) then {_row set [5, []]; _changed = true;};

    private _id = _row param [11, "", [""]];
    if (_id == "" || {_id in _seen}) then {
        _serial = _serial + 1;
        _id = format ["ACME_SYR_%1_%2_%3", clientOwner, floor (diag_tickTime * 1000), _serial];
        while {_id in _seen} do {
            _serial = _serial + 1;
            _id = format ["ACME_SYR_%1_%2_%3", clientOwner, floor (diag_tickTime * 1000), _serial];
        };
        _row set [11, _id];
        _changed = true;
    };
    _seen pushBack _id;
    _store set [_i, _row];
};

_owner setVariable ["ACME_narcStoreSerial", _serial, false];
if (_changed) then {[_owner, _store] call ACME_fnc_narcStoreCommit;};
// Cache key is the value now stored (after any commit), so the next same-frame read is a copy, not a re-scan.
uiNamespace setVariable ["ACME_SK_StoreCache", [diag_frameNo, _owner, +(_owner getVariable ["ACME_narcStore", []]), +_store]];
_store
