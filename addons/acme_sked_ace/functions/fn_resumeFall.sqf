// Resume only the native incapacitation deferred while the straps held the body.
params ["_patient"];
if (!local _patient || {!(_patient getVariable ["acme_sked_deferredFall", false])}) exitWith {};
_patient setVariable ["acme_sked_deferredFall", nil, true];
if (alive _patient && {_patient getVariable ["ACE_isUnconscious", false]}) then {
    _patient setUnconscious true;
};
