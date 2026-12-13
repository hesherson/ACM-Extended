/*
 * Draw the cable between a Megacode Kelly manikin and its laptop on this machine (B441).
 *
 * mavis 2026-12-13: "fix the megacode kelly so the cable attaches to the actual dummy and make sure the iv line fixes
 * transfer to these as well". The cable used to be three server-side engine (PhysX) ropes between hidden helpers.
 * A rope whose ends hang on attached objects stays where it was made, so once the manikin settled into its lying
 * pose the manikin end was left at a fixed spot in model space ([0, 0.32, 0.12] from the feet), on the floor beside
 * the body instead of on it, and every rope was simulated by the server and sent to every client.
 *
 * Now the cable is drawn the way IV lines and oxygen hoses are since B438 (ACME_fnc_ivLineCreate and
 * ACME_fnc_pinnedCord): a local line record with no engine rope, local links, sleep when still, off-screen skip,
 * hidden past ACME_tubeFarDistance, query and frame budgets, and the Tubing physics setting (Full, Simple, Static,
 * Off). Nothing of it is simulated on a dedicated server or sent over the network: the server only sends this call
 * once (and again after a cable-tuner change), with the end points.
 *
 * Manikin end: on the manikin's shoulder nearer the laptop, on the surface facing the laptop (see _chestSpot below),
 * read from the live pose, so it stays on the body whatever pose the manikin is in. Laptop end: inside the plug's tail.
 *
 * Arguments: 0 manikin, 1 laptop, 2 laptop end (laptop model space), 3 chest offset from spine3 (manikin model
 * space), 4 slack (m). Runs on every machine with a player; a dedicated server or headless client returns at once.
 */
params [["_u", objNull, [objNull]], ["_laptop", objNull, [objNull]], ["_tip", [0.10, 0.188, -0.143], [[]]],
    ["_chest", [0, 0, 0.11], [[]]], ["_slack", 0.2, [0]]];
if (!hasInterface || {isNull _u}) exitWith {};

// this machine's previous cable for this manikin goes first (a tuner change redraws it).
(_u getVariable ["ACME_MC_cableLocal", []]) params [["_oldLine", objNull], ["_oldLap", objNull], ["_oldChest", objNull]];
if (!isNull _oldLine) then {[_oldLine] call ACME_fnc_ivLineDestroy;};
{if (!isNull _x) then {deleteVehicle _x;};} forEach [_oldLap, _oldChest];
_u setVariable ["ACME_MC_cableLocal", []];
if (isNull _laptop) exitWith {};

private _bone = missionNamespace getVariable ["ACME_megacode_cableBone", ""];
// where the cable plugs into the manikin, found on the live pose (manikin model space). Measured in game (B441
// test): a fixed height over spine3 ended inside the lying manikin, and even an end on the chest surface left the
// cable running through the neck, because the laptop lies beyond the head and the cable hangs down from its end.
// So the end goes on the shoulder nearer the laptop (ACME_megacode_cableBone names another bone if set), on the
// face of the shoulder that looks toward the laptop and 30 degrees up: a ray from there onto the bone finds the
// manikin's own surface, and the end sits 1 cm out from it (the cable's radius plus the fire geometry lying up to
// 8 mm inside the visible mesh). The cable then leaves the body outward and hangs clear of it. The x and y of
// ACME_megacode_dummyHoseOffset shift the spot; its z is used only when the ray finds nothing.
private _chestSpot = {
    params ["_u", "_bone", "_chest", "_lapW"];
    private _lapM = _u worldToModelVisual (ASLToAGL _lapW);
    if (_bone == "") then {
        private _l = _u selectionPosition "leftshoulder";
        private _r = _u selectionPosition "rightshoulder";
        _bone = ["rightshoulder", "leftshoulder"] select ((_l vectorDistance _lapM) <= (_r vectorDistance _lapM));
    };
    private _b = _u selectionPosition _bone;
    if (_b isEqualTo [0, 0, 0]) then {_b = _u selectionPosition "spine3";};
    private _p = _b vectorAdd [_chest select 0, _chest select 1, 0];
    private _out = _lapM vectorDiff _p;
    _out set [2, 0];
    _out = (vectorNormalized _out) vectorMultiply 0.866;
    _out set [2, 0.5];
    // ignore objNull: an ignore object attached to the manikin makes the engine skip the manikin too.
    private _hits = lineIntersectsSurfaces [_u modelToWorldVisualWorld (_p vectorAdd (_out vectorMultiply 0.45)),
        _u modelToWorldVisualWorld _p, objNull, objNull, true, 6, "FIRE", "GEOM"];
    private _i = _hits findIf {(_x select 2) isEqualTo _u};
    if (_i < 0) exitWith {_p vectorAdd [0, 0, _chest select 2]};
    (_u worldToModelVisual (ASLToAGL ((_hits select _i) select 0))) vectorAdd (_out vectorMultiply 0.01)
};
private _mkEnd = {
    params ["_parent", "_spot"];
    private _h = "ACME_TubeLink_Parent" createVehicleLocal [0, 0, 0];
    _h enableSimulation false;
    _h hideObject true;
    _h setPosWorld (_parent modelToWorldVisualWorld _spot);
    _h attachTo [_parent, _spot];
    _h
};
private _lapEnd = [_laptop, _tip] call _mkEnd;
private _spot = [_u, _bone, _chest, _lapEnd modelToWorldVisualWorld [0, 0, 0]] call _chestSpot;
private _chestEnd = [_u, _spot] call _mkEnd;

private _len = ((_lapEnd modelToWorldVisualWorld [0, 0, 0]) vectorDistance (_chestEnd modelToWorldVisualWorld [0, 0, 0])) + (_slack max 0.05);
private _line = [_lapEnd, [0, 0, 0], _chestEnd, [0, 0, 0], _len, 0, "ACME_MegacodeCable", false] call ACME_fnc_ivLineCreate;
if (isNull _line) exitWith {deleteVehicle _lapEnd; deleteVehicle _chestEnd;};
// drawn as the oxygen hose's line (laid in a sideways bow, gravity solved), with the thin dark cable link.
[_line, _lapEnd, _chestEnd, _len, true, [0, 0, 0], [0, 0, 0], -1, "", [], [],
    "acm_extended\models\acme_cable_link.p3d"] call ACME_fnc_pinnedCord;
_u setVariable ["ACME_MC_cableLocal", [_line, _lapEnd, _chestEnd]];

// keeper, 5 times a second: keeps the chest end on the chest bone as the pose changes, and takes the cable away when
// the manikin or the laptop is gone (deleted, or replaced by a respawn) or the cable was redrawn.
[{
    params ["_args", "_handler"];
    _args params ["_u", "_laptop", "_line", "_lapEnd", "_chestEnd", "_bone", "_chest", "_last", "_chestSpot", "_slack"];
    if (isNull _u || {isNull _laptop} || {isNull _line}
        || {((_u getVariable ["ACME_MC_cableLocal", []]) param [0, objNull]) isNotEqualTo _line}) exitWith {
        if (!isNull _line && {((_u getVariable ["ACME_MC_cableLocal", []]) param [0, objNull]) isEqualTo _line}) then {
            _u setVariable ["ACME_MC_cableLocal", []];
        };
        if (!isNull _line) then {[_line] call ACME_fnc_ivLineDestroy;};
        {if (!isNull _x) then {deleteVehicle _x;};} forEach [_lapEnd, _chestEnd];
        [_handler] call CBA_fnc_removePerFrameHandler;
    };
    private _spot = [_u, _bone, _chest, _lapEnd modelToWorldVisualWorld [0, 0, 0]] call _chestSpot;
    if ((_spot vectorDistance _last) > 0.005) then {
        _chestEnd attachTo [_u, _spot];
        _args set [7, _spot];
        // the cable keeps its slack when the pose moves the chest (the manikin can still be standing when this is
        // first drawn, before its lying pose has reached this machine). pinnedCord reads the length every pass.
        _line setVariable ["ACME_lineLength", ((_lapEnd modelToWorldVisualWorld [0, 0, 0]) vectorDistance (_u modelToWorldVisualWorld _spot)) + (_slack max 0.05)];
    };
}, 0.2, [_u, _laptop, _line, _lapEnd, _chestEnd, _bone, _chest, _spot, _chestSpot, _slack]] call CBA_fnc_addPerFrameHandler;
