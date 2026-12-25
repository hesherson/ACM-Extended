/* Give a medic his stance back (setUnitPos "AUTO"), unless something still needs it: another treatment or pose of his, a
 * fall from a blast, or the legs an abdominal tourniquet has taken. "AUTO" moves nobody, it only lets him choose again.
 * Argument: 0: medic. Returns: is he free now <BOOL>. */
params [["_medic", objNull]];
if (isNull _medic || {!local _medic} || {!alive _medic} || {!isNull objectParent _medic}
    || {_medic getVariable ["ACE_isUnconscious", false]}) exitWith {false};
if (_medic getVariable ["ACME_AAJT_zone3", false] || {(_medic getVariable ["ACME_blast_stanceToken", []]) isNotEqualTo []}) exitWith {false};
if ([_medic, false, false, true] call ACME_fnc_providerStanceOwned) exitWith {false};
_medic setUnitPos "AUTO";
true
