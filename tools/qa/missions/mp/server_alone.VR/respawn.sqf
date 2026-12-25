// A new life starts clean (ACME_fnc_respawnClinicalReset). It is skipped when something has already begun to treat the new body: a value
// that the mod's own reset leaves on it must not count as that.
ALO_back = [];
addMissionEventHandler ["EntityRespawned", {params ["_new", "_old"]; ALO_back pushBack [_old, _new];}];
private _how = [
    ["never knocked out before", {}],
    ["dies unconscious", {[_this, true, 60, true] call ace_medical_fnc_setUnconscious; sleep 2}],
    ["dies unconscious with a rhythm, a drawn vomiting and morphine", {
        [_this, true, 60, true] call ace_medical_fnc_setUnconscious; sleep 1;
        _this setVariable ["ACME_rhythm_targetHR", 170, true];
        _this setVariable ["ACME_vomitDrawn", true, true]; _this setVariable ["ACME_vomitPending", true, true];
        _this setVariable ["ace_medical_medications", [["Morphine", CBA_missionTime, 60, 600, 20, 0, 0, 0, 60, 0, 0, 0, 1, "Opioid", 2]], true];
        sleep 1
    }]
];
{
    private _u = ALO_slots param [_forEachIndex, objNull];
    _x params ["_name", "_make"];
    if (isNull _u) then {[_name, false, "no AI in this slot"] call ALO_case; continue};
    _u call _make;
    private _was = [_u getVariable ["ACME_vomitDrawn", "none"], [_u] call ACME_fnc_clinicalEpoch];
    _u setDamage 1;
    private _i = -1;
    [{_i = ALO_back findIf {(_x select 0) isEqualTo _u}; _i >= 0}, 20] call ALO_wait;
    if (_i < 0) then {[_name, false, "did not come back"] call ALO_case; continue};
    private _n = (ALO_back select _i) select 1;
    // (the second try of the clean start comes 2 s after the first)
    sleep 2.5;
    private _epoch = [_n] call ACME_fnc_clinicalEpoch;
    private _left = ["ACME_vomitDrawn", "ACME_vomitPending"] select {!isNil {_n getVariable _x}};
    [_name, _epoch > 0, format ["clean start %1 (epoch %2); at his death: vomiting drawn %3, epoch %4",
        ["skipped", "done"] select (_epoch > 0), _epoch, _was select 0, _was select 1]] call ALO_case;
    [_name + ": nothing of the old life", alive _n && {!(_n getVariable ["ACE_isUnconscious", false])}
        && {(_n getVariable ["ace_medical_medications", []]) isEqualTo []} && {_left isEqualTo []},
        format ["alive %1, unconscious %2, medications %3, left over %4", alive _n, _n getVariable ["ACE_isUnconscious", false],
            count (_n getVariable ["ace_medical_medications", []]), _left]] call ALO_case;
} forEach _how;
