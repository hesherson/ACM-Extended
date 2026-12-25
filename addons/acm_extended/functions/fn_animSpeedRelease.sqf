/*
 * Ends the faster animation speed (ACME_fnc_choreographyRate) a provider was given on every machine for a move into
 * or out of a pose. Called where he is local.
 *
 * A frozen hold (speed 0) belongs to whoever froze him and is left alone. Otherwise only that rate is taken back on
 * his own machine, never another one (a litter bearer's pace), and the other machines are told in any case: ACE's
 * fatigue puts his speed back to 1 once a second, on his machine alone. The code before took that for a new owner of
 * the speed and told nobody, so everyone else saw him move 1.5 times too fast until his next treatment (test
 * "misuse", 2026-12-24).
 *
 * Arguments: 0: provider, 1: the rate he was given.
 */
params [["_medic", objNull, [objNull]], ["_rate", 1.5, [0]]];
if (isNull _medic || {!local _medic} || {[_medic] call ACME_fnc_providerAnimSpeedOwned}) exitWith {};
private _current = getAnimSpeedCoef _medic;
if (_current < 0.01) exitWith {};
if (abs (_current - _rate) < 0.01) then {_medic setAnimSpeedCoef 1;};
["ace_common_setAnimSpeedCoef", [_medic, 1]] call CBA_fnc_remoteEvent;
