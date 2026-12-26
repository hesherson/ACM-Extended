/* Tells the people at a casualty that his pressor does little, because he lacks volume (B452).
 * Before, a pressor did nothing in such a casualty and nobody was told.
 *
 * Called with every circulation step on the machine that simulates the casualty. One notice each time a pressor is
 * held back, to the players within 6 m of him who are awake (not to himself). The next one comes only after the volume was enough or
 * the pressor was off in between, and never sooner than two minutes after the last. Otherwise nothing is sent, and
 * what is remembered stays on this machine.
 * Switch for mission makers: ACME_pressorVolumeTell = false.
 * [casualty, mmHg the pressor would add with enough volume, share of it the volume lets through (0..1)]
 * Returns true when somebody was told.
 */
params ["_patient", ["_requested", 0], ["_fraction", 1]];
if (isNull _patient) exitWith {false};

private _range = 6;
private _pause = 120;
(_patient getVariable ["ACME_pressorVolumeTold", [false, -1e6]]) params ["_held", "_at"];
// no pressor to speak of, or all of it gets through: the next time counts as new
if (_requested < 2 || {_fraction >= 1}) exitWith {
    if (_held) then {_patient setVariable ["ACME_pressorVolumeTold", [false, _at]];};
    false
};
// told already, less than a quarter of it lost, or told a moment ago
if (_held || {_fraction > 0.75} || {CBA_missionTime - _at < _pause}) exitWith {false};
_patient setVariable ["ACME_pressorVolumeTold", [true, CBA_missionTime]];
if !(missionNamespace getVariable ["ACME_pressorVolumeTell", true]) exitWith {false};

private _text = if (_fraction <= 0) then {
    "The pressor does nothing: the casualty has too little volume. Give blood or fluid first."
} else {
    "The pressor does little: the casualty is low on volume. Give blood or fluid."
};
private _told = false;
{
    if (alive _x && {_x isNotEqualTo _patient} && {(_x distance _patient) < _range} && {!(_x getVariable ["ACE_isUnconscious", false])}) then {
        [_x, _text] call ACME_fnc_clinicalNotice;
        _told = true;
    };
} forEach allPlayers;
_told
