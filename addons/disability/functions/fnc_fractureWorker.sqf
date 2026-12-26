#include "..\script_component.hpp"
/*
 * Author: Blue
 * Watches the limbs of a casualty whose fracture hurts or can break again under its splint (every 30 s, on the machine that
 * has them). Started by the fracture itself and by the machine that takes them over (ACME_fnc_ownerResumeWorkers).
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_disability_fnc_fractureWorker;
 *
 * Public: No
 */

params ["_patient"];

if ((_patient getVariable [QGVAR(Fracture_PFH), -1]) != -1) exitWith {};

private _PFH = [{
    params ["_args", "_idPFH"];
    _args params ["_patient"];

    private _fractureArray = _patient getVariable [QGVAR(Fracture_State), [0,0,0,0,0,0]];

    if (!local _patient || {!alive _patient} || {_fractureArray isEqualTo [0,0,0,0,0,0]}) exitWith {
        _patient setVariable [QGVAR(Fracture_PFH), -1];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _fractures = GET_FRACTURES(_patient);

    private _givePain = false;
    private _updateDamage = false;

    private _givePainArray = _patient getVariable [QGVAR(Fracture_Pain), [false,false,false,false,false,false]];
    private _reFractureArray = _patient getVariable [QGVAR(Fracture_ReFracture), [false,false,false,false,false,false]];

    for "_i" from 2 to 5 do {
        if (!_givePain && _givePainArray select _i) then {
            _givePain = true;
        };

        if ((_fractures select _i) == -1 && _reFractureArray select _i) then {
            private _reFractureChance = 0.25;

            if (_i in [2,3]) then {
                _reFractureChance = 0.1;
            };

            if (random 1 < _reFractureChance) then {
                _updateDamage = true;
                _fractures set [_i, 1];
            };
        };
    };

    if (_givePain) then {
        [_patient, 1] call ACEFUNC(medical,adjustPainLevel);
    };

    if (_updateDamage) then {
        _patient setVariable [VAR_FRACTURES, _fractures, true];
        [_patient] call ACEFUNC(medical_engine,updateDamageEffects);
    };
}, 30, [_patient]] call CBA_fnc_addPerFrameHandler;

_patient setVariable [QGVAR(Fracture_PFH), _PFH];
