
// Resume only the native incapacitation deferred while the straps held the body.
params ["_patient"];
if (!local _patient || {!(_patient getVariable ["acme_sked_deferredFall", false])}) exitWith {};
_patient setVariable ["acme_sked_deferredFall", nil, true];
if (!alive _patient || {!(_patient getVariable ["ACE_isUnconscious", false])}) exitWith {};
if (isNull objectParent _patient) exitWith {
    // (he falls anew, on every machine, for three to four seconds: he is not fixed on another litter before that is
    // over, fn_placeLocal.sqf and fn_attachLocal.sqf, or a machine that is slower keeps him where he fell)
    _patient setVariable ["acme_sked_fallUntil", serverTime + 5, true];
    _patient setUnconscious true;
};
// In a seat. ACE looked at him as he got in, before this ran, and took him for a man who is awake: he sat upright, and
// his seat was not locked. Both are done now as ACE does them, the seat where the vehicle is local, once his state is known there.
[_patient, true] call ace_medical_engine_fnc_setUnconsciousAnim;
["acme_sked_lockSeat", [_patient], objectParent _patient] call CBA_fnc_targetEvent;
