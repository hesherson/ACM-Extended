// Pick up a dropped HPMK blanket, the one shed when a wrapped patient got up ("Take HPMK", registered per client in
// fn_registerHpmkVisualRuntime.sqf and gated on ACME_hpmk_dropped). The server gives it to one player only and removes it
// from the world; it goes into his kit, or to his feet when nothing he wears has room.
// (Until 2026-12-24 it was gone for good when his kit was full, and two who took it at one moment both got one.)
// Arguments: 0: blanket, 1: player.
params [["_blanket", objNull, [objNull]], ["_player", objNull, [objNull]]];
if (isNull _blanket || {isNull _player} || {!alive _player}) exitWith {};
if !(_blanket getVariable ["ACME_hpmk_dropped", false]) exitWith {};
["ACME_hpmkPickUp", [_blanket, _player]] call CBA_fnc_serverEvent;
