/*
    Destroys a rope returned by ACME_fnc_ivLineCreate.

    Arguments:
    0: Rope object <OBJECT>

    Returns:
    true when a rope was destroyed; otherwise false.
*/
params [["_rope", objNull, [objNull]]];

if (isNull _rope) exitWith {false};

private _handler = _rope getVariable ["ACME_ivLineHandler", -1];
if (_handler >= 0) then {[_handler] call CBA_fnc_removePerFrameHandler;};
ropeDestroy _rope;
true
