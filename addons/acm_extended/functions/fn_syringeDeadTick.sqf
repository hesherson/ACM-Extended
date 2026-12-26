/* B452: a "Prepared Syringe" is a number, and what is in it stands in a record of this mission. A kit that was saved as a
   plain loadout brings the item back after a mission restart without its record: an empty shell that can be neither
   pushed nor emptied, and that spoils the medic's own saves. It is taken out of the kit, and he is told.
   Only when the record is really gone: the item has been there without one for a minute, nothing is being restored (also
   not by ACME Persistence, which may wait five minutes for the rest of his kit before it brings the contents back), and
   the server, which writes every record, has none either. Syringes only; never an IV set or a cooler.
   A mission that brings the contents back later than that sets ACME_syringeDeadRemove to false.
   Asked by the ledger's own loop (fn_inventoryLedgerInit.sqf), looks once in ten seconds.
   [owner] call ACME_fnc_syringeDeadTick            on his own machine
   [owner, "ask", rows] call ...                    the server: which of these have no record
   [owner, "gone", rows] call ...                   on his own machine: out with them
   [owner, "log", [count]] call ...                 the server: one line in its log for the admin
   A row is [class, number]. */
params [["_owner",objNull,[objNull]],["_mode","tick",[""]],["_rows",[],[[]]]];
if (isNull _owner) exitWith {};
private _recorded = {count (missionNamespace getVariable [format ["ACME_inventoryToken_%1",_this],[]]) >= 7};
if (_mode == "log") exitWith {
    if (isServer) then {diag_log text format ["[ACME] %1 prepared syringe(s) without a record taken out of the kit of %2.",_rows param [0,0],name _owner];};
};
if (_mode == "ask") exitWith {
    if (!isServer) exitWith {};
    private _gone = _rows select {!((_x select 1) call _recorded)};
    if (_gone isNotEqualTo []) then {["ACME_syringeDead",[_owner,"gone",_gone],_owner] call CBA_fnc_targetEvent;};
};
if (!local _owner || {!(missionNamespace getVariable ["ACME_syringeDeadRemove",true])}) exitWith {};
private _held = {
    private _found = [];
    {
        if (!isNull _x) then {
            _found append ((magazinesAmmoCargo _x) select {getText (configFile >> "CfgMagazines" >> (_x select 0) >> "ACME_inventoryKind") == "syringe"});
        };
    } forEach [uniformContainer _owner,vestContainer _owner,backpackContainer _owner];
    _found select {!((_x select 1) call _recorded)}
};
// a restore, a transfer or a push under way brings its record with it: the minute begins again after that
private _journal = _owner getVariable ["ACME_inventoryRestoreJournal",[]];
private _busy = !alive _owner || {_owner getVariable ["ACME_persistenceFrozen",false]}
    || {(_owner getVariable ["ACME_persistenceRestorePending",[]]) isNotEqualTo []}
    || {_owner isEqualTo player && {!(missionNamespace getVariable ["ACME_persistItemsReady",true])}}
    || {count _journal == 6 && {!(_journal select 3)}}
    || {(["ACME_inventoryPending","ACME_inventoryEscrow","ACME_inventoryRequests"] findIf {count (_owner getVariable [_x,createHashMap]) > 0}) >= 0};
if (_mode == "gone") exitWith {
    if (_busy) exitWith {};
    private _count = 0;
    // (picked up or taken over, it still waits there for a record that never comes)
    private _incoming = _owner getVariable ["ACME_inventoryIncoming",createHashMap];
    private _waited = count _incoming;
    {
        if (_x in _rows && {[_owner,_x select 0,_x select 1] call ace_common_fnc_removeSpecificMagazine}) then {
            _count = _count + 1;
            _incoming deleteAt (str (_x select 1));
        };
    } forEach (call _held);
    if (_count == 0) exitWith {};
    if (count _incoming < _waited) then {_owner setVariable ["ACME_inventoryIncoming",_incoming,true];};
    ["ACME_syringeDead",[_owner,"log",[_count]]] call CBA_fnc_serverEvent;
    private _text = [format ["%1 old prepared syringes were taken out of your kit. Their contents were lost with the mission they were drawn in.",_count],
        "An old prepared syringe was taken out of your kit. Its contents were lost with the mission it was drawn in."] select (_count == 1);
    ["ace_common_displayTextStructured",[_text,5,_owner,16],_owner] call CBA_fnc_targetEvent;
};
if (diag_tickTime < (_owner getVariable ["ACME_syringeDeadNext",-1])) exitWith {};
_owner setVariable ["ACME_syringeDeadNext",diag_tickTime + 10];
private _now = if (_busy) then {[]} else {call _held};
private _seen = (_owner getVariable ["ACME_syringeDeadSeen",[]]) select {(_x select 0) in _now};
{
    private _row = _x;
    if ((_seen findIf {(_x select 0) isEqualTo _row}) < 0) then {_seen pushBack [_row,diag_tickTime];};
} forEach _now;
_owner setVariable ["ACME_syringeDeadSeen",_seen];
private _old = (_seen select {diag_tickTime - (_x select 1) >= 60}) apply {_x select 0};
if (_old isNotEqualTo []) then {["ACME_syringeDead",[_owner,"ask",_old]] call CBA_fnc_serverEvent;};
