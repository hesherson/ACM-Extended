/*
    Creates the line record for an IV line or an oxygen hose between two endpoint objects.

    B438 (performance): there is no engine rope any more. Both callers (ACME_fnc_ivSetLine, ACME_fnc_bvmTubeDraw)
    draw their line with ACME_fnc_pinnedCord, which hid the rope and only ever read its length. The rope itself was
    still a 63-piece PhysX rope on every machine that showed a line, attached to helpers that ride a moving bag or
    a casualty's head, with a recovery handler polling it three times a second and rebuilding it when PhysX left it
    behind. Players reported it as frame time, desync and server crashes ("Option to turn off physics on tubing",
    2026-12-12). The line is now a local, invisible, model-less object that only carries the line's length and
    class; nothing about it is simulated or sent over the network.

    Arguments:
    0: Start object  <OBJECT>
    1: Start attachment point: model-space offset or selection/memory-point name <ARRAY or STRING>
    2: End object    <OBJECT>
    3: End attachment point: model-space offset or selection/memory-point name <ARRAY or STRING>
    4: Line length in meters; use -1 to calculate distance plus 0.12 m of slack <NUMBER>
    5: Segment count (unused; kept for back-compat) <NUMBER>
    6: Line class (kept on the record for reference) <STRING>
    7: Unused (the old rope's stale-end recovery; a line record cannot be left behind) <BOOL>

    Returns:
    Line record object (local), or objNull on failure. Destroy it with ACME_fnc_ivLineDestroy.
*/
params [
    ["_fromObject", objNull, [objNull]],
    ["_fromPoint", [0, 0, 0], [[], ""]],
    ["_toObject", objNull, [objNull]],
    ["_toPoint", [0, 0, 0], [[], ""]],
    ["_length", -1, [0]],
    ["_segments", 32, [0]],
    ["_ropeClass", "", [""]],
    ["_recover", true, [true]]
];

if (isNull _fromObject || {isNull _toObject}) exitWith {objNull};

if (_length < 0) then {
    private _resolve = {
        params ["_object", "_point"];
        if (_point isEqualType "") exitWith {_object modelToWorldVisualWorld (_object selectionPosition _point)};
        _object modelToWorldVisualWorld _point
    };
    _length = 0.05 max ((([_fromObject, _fromPoint] call _resolve) vectorDistance ([_toObject, _toPoint] call _resolve)) + 0.12);
};

private _line = createSimpleObject ["\A3\Weapons_F\empty.p3d", getPosWorld _fromObject, true];
if (isNull _line) exitWith {objNull};
_line hideObject true;
_line setVariable ["ACME_lineVirtual", true];
_line setVariable ["ACME_lineLength", _length];
_line setVariable ["ACME_lineClass", _ropeClass];
_line
