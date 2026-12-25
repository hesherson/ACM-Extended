// Once a second for the gloved medics local here: blood while holding direct pressure, and the gloves off when the
// medic has been done with the casualty for the linger time, has walked away from it, or has died.
private _units = missionNamespace getVariable ["ACME_examGloves_units", []];
private _linger = missionNamespace getVariable ["ACME_examGloves_linger", 60];
{
    private _unit = _x;
    private _state = _unit getVariable ["ACME_examGloves_state", []];
    call {
        if (isNull _unit || {_state isEqualTo []}) exitWith {ACME_examGloves_units = ACME_examGloves_units - [_unit];};
        if (!local _unit) exitWith {ACME_examGloves_units = ACME_examGloves_units - [_unit];};
        if (_unit getVariable ["ACME_examGloves_ripping", false]) exitWith {};
        if (!alive _unit || {!(missionNamespace getVariable ["ACME_examGloves_enabled", true])}) exitWith {[_unit] call ACME_fnc_examGlovesOff;};
        // something else was put in the facewear slot (a gas mask, the arsenal): the gloves are gone already
        if (getNumber (configFile >> "CfgGlasses" >> goggles _unit >> "ACME_examGloves") != 1) exitWith {[_unit, false, true] call ACME_fnc_examGlovesOff;};
        private _patient = _state select 6;
        // each hold begun (direct pressure, CPR, bagging, a continuous maneuver) wears the pair (ACME_fnc_examGlovesWear).
        // Kept up to date between holds too, or the second hold would look like the first one going on.
        private _session = _unit getVariable ["ACM_core_ContinuousAction_Session", []];
        private _holds = [_unit getVariable ["ACME_DP_Active", false], _unit getVariable ["ACM_circulation_isPerformingCPR", false],
            _unit getVariable ["ACM_breathing_isUsingBVM", false],
            // (bagging is such a maneuver too, and counts once)
            !(_unit getVariable ["ACM_breathing_isUsingBVM", false]) && {_session isNotEqualTo []} && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}];
        private _was = _unit getVariable ["ACME_examGloves_holds", [false, false, false, false]];
        private _begun = 0;
        {if (_x && {!(_was param [_forEachIndex, false])}) then {_begun = _begun + 1;};} forEach _holds;
        _unit setVariable ["ACME_examGloves_holds", _holds];
        if ([_unit, _patient] call ACME_fnc_examGlovesEngaged) then {
            _state set [7, CBA_missionTime];
            if (_begun > 0) then {[_unit, _begun] call ACME_fnc_examGlovesWear;};
            if (_unit getVariable ["ACME_DP_Active", false]) then {
                [_unit, _unit getVariable ["ACME_DP_Patient", _patient], 0.008] call ACME_fnc_examGlovesBlood;
            };
        };
        // walked off as far as an IV line reaches (ACME_hang_lineLength, 3 m): the gloves are pulled off at once;
        // otherwise after the linger time (both with the quick doffing gesture, ACME_fnc_examGlovesOff)
        private _reach = (missionNamespace getVariable ["ACME_hang_lineLength", 3]) max 1;
        private _far = !isNull _patient && {_patient isNotEqualTo _unit} && {_unit distance _patient > _reach};
        if (_far && {CBA_missionTime - (_state select 7) > 1.5}) exitWith {
            if (_state param [8, false]) then {[_unit] call ACME_fnc_examGlovesOff;} else {[_unit, true] call ACME_fnc_examGlovesOff;};
        };
        if (CBA_missionTime - (_state select 7) > _linger) then {[_unit] call ACME_fnc_examGlovesOff;};
    };
} forEach +_units;
if (ACME_examGloves_units isEqualTo []) then {
    [ACME_examGloves_pfh] call CBA_fnc_removePerFrameHandler;
    ACME_examGloves_pfh = -1;
};
