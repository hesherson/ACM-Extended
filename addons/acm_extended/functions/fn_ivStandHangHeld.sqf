/* B433: "Hang IV Bag" on an IV pole or a clip of a 550 cord: what the player is holding up goes onto the stand
 * ("Hang Bag should allow us to hang the currently held bag in our hands", 2026-12-09). With a bag in each hand both
 * go up when the stand has hooks for both; when it has a hook for one only, that hand lowers and the other bag stays
 * up (fn_hangBagSecondDrop.sqf). The hold ends quietly, as fn_ivStandRequest.sqf hands a held bag over; the server
 * decides and draws (fn_ivStandServer.sqf).
 * [stand] call ACME_fnc_ivStandHangHeld; returns how many bags were handed over. */
params [["_stand", objNull, [objNull]]];
private _player = call ACME_fnc_controlledProvider;
if (isNull _stand || {isNull _player}) exitWith {0};
private _rows = [_stand, _player, "held"] call ACME_fnc_ivStandCandidates;
if (_rows isEqualTo []) exitWith {0};
if ((_player getVariable ["ACME_hang2_Active", false]) && {count _rows == 1}) then {
    [_player, (_rows select 0) select 5] call ACME_fnc_hangBagSecondDrop;
} else {
    [true, _player] call ACME_fnc_hangBagStop;
};
{
    _x params ["_patient", "", "", "_part", "_line"];
    ["ACME_ivStandRequest", [_stand, _patient, true, _player, _part, _line, ""]] call CBA_fnc_serverEvent;
} forEach _rows;
count _rows
