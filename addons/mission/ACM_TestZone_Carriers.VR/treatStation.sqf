// Evaluated on the server at the Eden trigger interval. Each patient owns their dwell time.
params ["_zone", "_detected", "_medic"];
private _patients = [];
{
    {if (_x isKindOf "CAManBase") then {_patients pushBackUnique _x;};} forEach crew _x;
} forEach _detected;
// Trigger lists can omit attached units, including both objects when a rescuer drags the litter.
(triggerArea _zone) params ["_width", "_length", "", "", "_height"];
private _radius = sqrt (_width^2 + _length^2 + (_height max 0)^2) + 2;
{
    private _patient = _x getVariable ["acme_sked_patient", objNull];
    if (!isNull _patient && {_x inArea _zone || {_patient inArea _zone}}) then {
        _patients pushBackUnique _patient;
    };
} forEach (_zone nearObjects ["ACME_SKED_Wrapped", _radius]);
private _previous = _zone getVariable ["ACME_stationVisits", []];
private _visits = [];
private _healed = false;
{
    private _patient = _x;
    if (alive _patient && {damage _patient > 0 || {lifeState _patient == "INCAPACITATED"}
        || {_patient getVariable ["ACE_isUnconscious", false]}
        || {_patient getVariable ["ace_medical_bloodVolume", 6] < 5.99}
        || {(values (_patient getVariable ["ace_medical_openWounds", createHashMap])) findIf {_x isNotEqualTo []} >= 0}}) then {
        private _index = _previous findIf {(_x select 0) isEqualTo _patient};
        private _since = if (_index < 0) then {time} else {(_previous select _index) select 1};
        if (_since >= 0 && {time - _since >= ((triggerTimeout _zone) select 1)}) then {
            ["ace_medical_treatment_fullHealLocal", [_patient], _patient] call CBA_fnc_targetEvent;
            _since = -1;
            _healed = true;
        };
        _visits pushBack [_patient, _since];
    };
} forEach _patients;
_zone setVariable ["ACME_stationVisits", _visits];
if (_healed) then {
    if (!isNull _medic) then {
        // hospitalWard.sqf turns him back to his mission facing once the heal animation is over.
        _medic setVariable ["ACME_wardBusyUntil", time + 8];
        _medic doWatch _zone;
        _medic playMove "ainvpknlmstpslaywrfldnon_healed2";
    };
    if (hasInterface) then {hint "Full heal administered";};
};
// The per-patient visit timers above replace the editor's single shared countdown.
false
