/* How much of a pressor's effect the casualty's volume lets through: 0 (none) to 1 (all of it).
 *
 * B452. Before, a pressor did nothing at all below 5.1 L of red cell volume, also in a casualty whom plasma and
 * saline had filled up again. Now everything in the vessels counts (blood, plasma and saline: what ACE calls the
 * blood volume), and the effect fades between two volumes instead of switching off:
 *   at or above ACME_tbi_volumeAdequateFloor (5.1 L)   all of it
 *   at or below ACME_tbi_volumeEmptyFloor (3.6 L)      none
 * Read on the machine that simulates the casualty: the three volumes are kept there.
 */
params ["_patient"];
if (isNull _patient) exitWith {0};

private _full = missionNamespace getVariable ["ACME_tbi_defaultBloodVolume", 6];
private _red = _patient getVariable "ACM_circulation_Blood_Volume";
// (before the first volume step of a casualty there are no compartments yet: what ACE holds)
private _volume = if (isNil "_red") then {
    _patient getVariable ["ace_medical_bloodVolume", _full]
} else {
    (_red + (_patient getVariable ["ACM_circulation_Plasma_Volume", 0]) + (_patient getVariable ["ACM_circulation_Saline_Volume", 0])) min _full
};
if (isNil "_volume" || {!(_volume isEqualType 0)}) then {_volume = _full};

private _top = missionNamespace getVariable ["ACME_tbi_volumeAdequateFloor", 5.1];
private _bottom = (missionNamespace getVariable ["ACME_tbi_volumeEmptyFloor", 3.6]) min _top;
if (_volume >= _top) exitWith {1};
if (_volume <= _bottom) exitWith {0};
(_volume - _bottom) / (_top - _bottom)
