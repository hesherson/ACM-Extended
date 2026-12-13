// ACME eFAST (dev only): multiplayer sync, set-up. Called once from ACME_fnc_efastInit (preInit).
// NOT TESTED in this round: the multiplayer part is written against the contract only and has never run in the
// game, with or without a second machine (its logic alone was stepped through offline in SQF-VM, with stand-ins
// for every engine command). It is kept small and every entry point returns quietly on bad or missing input, so
// that it cannot break the single-player scan.
//
// How the four files work together:
//   the scanning machine   ACME_fnc_efastSyncSend ["begin" | "tick" | "end"] -> CBA global event "ACME_efast_sync"
//   every other machine    ACME_fnc_efastSyncRecv (the event body) keeps one entry per scanning medic in
//                          ACME_EFAST_syncMap, and ACME_fnc_efastSyncFrame (one EachFrame mission handler, there only
//                          while the map holds something) places that medic's local probe every frame.
// Packet: [medic, casualty, mode, counter, posModel, dirModel, upModel, psi, reachIndex]
//   posModel = the skin point under the probe, dirModel / upModel = the probe model's own y and z axes, all three in
//   the casualty's model space, so that a receiver's probe follows its own copy of the casualty.
// Nothing here runs on a dedicated server or a headless client. Players who join during a scan are not told about
// it (no JIP queue); they pick it up from the next "tick" as any other receiver does.
//
// Returns true when the event is registered on this machine.

// the sending side (isNil guards: a second call during a scan must not reset the counter the receivers follow)
if (isNil "ACME_EFAST_syncInterval") then {ACME_EFAST_syncInterval = 0.1;};    // s between "tick" packets
if (isNil "ACME_EFAST_syncNext") then {ACME_EFAST_syncNext = 0;};              // diag_tickTime of the next "tick"
if (isNil "ACME_EFAST_syncCount") then {ACME_EFAST_syncCount = 0;};            // packet counter of this scan
if (isNil "ACME_EFAST_syncOut") then {ACME_EFAST_syncOut = false;};            // true while this machine's own event runs
if (isNil "ACME_EFAST_syncSelf") then {ACME_EFAST_syncSelf = [];};             // [medic, casualty] announced by "begin" / "tick"
// test hook: true = this machine also sends in single player and shows its own packets (a second probe on top of
// the real one), so that the receive path can be run on one machine. Leave it false.
if (isNil "ACME_EFAST_syncLoop") then {ACME_EFAST_syncLoop = false;};
// the receiving side
if (isNil "ACME_EFAST_syncMap") then {ACME_EFAST_syncMap = createHashMap;};    // hashValue of the medic -> entry (see fn_efastSyncRecv.sqf)
if (isNil "ACME_EFAST_syncFrameEH") then {ACME_EFAST_syncFrameEH = -1;};       // id of the EachFrame handler, -1 = none

// a machine without a screen shows nothing: no handler there at all
if (!hasInterface) exitWith {false};
if (isNil "CBA_fnc_addEventHandler") exitWith {false};
// once per mission, as the mod registers its own events (fn_initHangBagRuntime.sqf)
if (isNil "ACME_EFAST_syncEH") then {
    ACME_EFAST_syncEH = ["ACME_efast_sync", {_this call ACME_fnc_efastSyncRecv}] call CBA_fnc_addEventHandler;
};
!isNil "ACME_EFAST_syncEH"
