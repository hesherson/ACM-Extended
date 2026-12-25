/* Reserve a single token before any provider-local solution debit.
 * B451: every caller is a medic who presses a button (push, inject, discard). While the last change of that syringe (a new
 * label, a part already pushed) is still on its way to the server and back, it cannot be reserved. The push then ran its
 * animation and gave nothing, without a word. Now he is told. */
params ["_owner","_row",["_quiet",false]]; // quiet: he is asked again in a moment (fn_skInventoryReserveSoon.sqf)
private _notReady = {
    if (!_quiet && {hasInterface} && {_owner isEqualTo ACE_player}) then {
        ["That syringe is not ready yet. Try again in a moment.",2.5,_owner,13] call ace_common_fnc_displayTextStructured;
    };
    ""
};
if (isNull _owner || {!local _owner} || {(_row param [13,"",[""]]) != "inventoryB279"}) exitWith {""};
private _sid = _row param [11,"",[""]];
if (_sid == "" || {!([_owner,"syringe",_sid] call ACME_fnc_inventoryLedgerPossessed)}) exitWith {call _notReady};
private _serial = (_owner getVariable ["ACME_syringeInventoryRequestSerial",0]) + 1;
_owner setVariable ["ACME_syringeInventoryRequestSerial",_serial,false];
private _request = format ["syringeB279:%1:%2:%3",clientOwner,floor (diag_tickTime * 1000),_serial];
private _receipt = [_owner,"syringe",_sid,_request] call ACME_fnc_inventoryLedgerReserve;
if (_receipt isEqualTo []) exitWith {call _notReady};
_request
