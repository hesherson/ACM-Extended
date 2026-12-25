/* v1.4.1.2: the player is knocked out, so every window he has open really closes.
 * ACE closes them and opens its own window, which blocks the input, in the same frame. The engine then keeps the last of
 * them open underneath that one until he wakes up, and with it all it holds: the casualty's chest, an IV site, the
 * suction. Nobody else could go on there meanwhile. Here ACE's window goes for two frames, they close, and it comes back.
 * Arguments: 0: the unit, 1: frames waited for ACE's window so far.
 */
params [["_unit", objNull, [objNull]], ["_tries", 0, [0]]];
if (!hasInterface || {isNull _unit} || {_unit isNotEqualTo (missionNamespace getVariable ["ACE_player", player])}
    || {!alive _unit} || {!(_unit getVariable ["ACE_isUnconscious", false])}) exitWith {};
private _block = uiNamespace getVariable ["ace_common_dlgDisableMouse", displayNull];
private _under = displayParent _block;
// (nothing but the game's own displays under it: main display, map, briefing, Zeus)
if (isNull _block || {isNull _under} || {ctrlIDD _under in [0, 8, 12, 18, 37, 46, 52, 53, 70, 312]}) exitWith {
    if (_tries < 20) then {[{_this call ACME_fnc_windowsDown}, [_unit, _tries + 1]] call CBA_fnc_execNextFrame;};
};
[false] call ace_common_fnc_disableUserInput;
[{
    params ["_unit"];
    for "_i" from 1 to 10 do {if (dialog) then {closeDialog 0;};};
    [{
        // (only while ACE still wants the input blocked: he may have woken up in between)
        if ((missionNamespace getVariable ["ace_common_DISABLE_USER_INPUT_COLLECTION", []]) isNotEqualTo []) then {
            [true] call ace_common_fnc_disableUserInput;
        };
    }] call CBA_fnc_execNextFrame;
}, [_unit]] call CBA_fnc_execNextFrame;
