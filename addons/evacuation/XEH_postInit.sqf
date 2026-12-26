#include "script_component.hpp"

if (isServer) then {
    [QGVAR(evacuateCasualties), {_this call FUNC(evacuatePoint)}] call CBA_fnc_addEventHandler;
};

if !(isMultiplayer) exitWith {};

["CBA_settingsInitialized", {
    if !(GVAR(enable)) exitWith {};

    if (isServer) then {
        {
            _x params ["_side", "_ticketCountNamespace"];

            if ((round GVAR(ticketCountRespawn)) > ([_side, 0] call BIS_fnc_respawnTickets)) then {
                private _missingTickets = (round GVAR(ticketCountRespawn)) - ([_side, 0] call BIS_fnc_respawnTickets);
                [_side, _missingTickets] call BIS_fnc_respawnTickets;
            };

            missionNamespace setVariable [_ticketCountNamespace, (round GVAR(ticketCountCasualty)), true];
        } forEach [
            [west, QGVAR(CasualtyTicket_Count_BLUFOR)],
            [east, QGVAR(CasualtyTicket_Count_REDFOR)],
            [resistance, QGVAR(CasualtyTicket_Count_GREENFOR)]
        ];
    };

    [QACEGVAR(medical,death), {
        params ["_unit"];

        if (_unit getVariable [QGVAR(casualtyTicketClaimed), false]) then {
            private _casualtySide = _unit getVariable [QGVAR(CasualtySide), 0];

            [true, _casualtySide] call FUNC(setCasualtyTicket);
            [GET_SIDE(_casualtySide), -(round GVAR(convertedCasualtyDeathPenalty))] call BIS_fnc_respawnTickets;
        };
    }] call CBA_fnc_addEventHandler;

    if (isServer) then {
        [QGVAR(createCurator), {
            params ["_unit"];

            if !(isPlayer _unit) exitWith {};

            private _unitID = getPlayerUID _unit;
            private _group = createGroup [sideLogic, true];
            private _module = _group createUnit ["ModuleCurator_F", [0, 0, 0], [], 0, "NONE"];

            _module setVariable ["owner", _unitID, true];
            _module setVariable ["Addons", 3, true];
            _module setVariable ["BIS_fnc_initModules_disableAutoActivation", false];

            _module setCuratorCoef ["place", 0];
            _module setCuratorCoef ["delete", 0];
        }] call CBA_fnc_addEventHandler;
    };

    [QGVAR(createReinforcementAndSwitch), {
        params ["_originalUnit"];

        if !(hasInterface) exitWith {};

        private _casualtySide = _originalUnit getVariable [QGVAR(CasualtySide), 0];

        private _unit = (createGroup [GET_SIDE(_casualtySide), true]) createUnit [(typeOf _originalUnit), (getPosATL GET_REINFORCE_POINT(_casualtySide)), [], 0, "FORM"];

        // What he owns, not what he has on: strapped on a litter or wrapped in the HPMK-I he is undressed. Without this
        // the reinforcement arrived naked. (Where the litter addon is left out nobody is undressed: CBA's loadout is enough.)
        private _loadout = if (isNil "acme_sked_fnc_ownLoadout") then {[_originalUnit] call CBA_fnc_getLoadout} else {
            [_originalUnit] call acme_sked_fnc_ownLoadout
        };
        private _goggles = (_loadout select 0) select 7;

        [_unit, _loadout] call CBA_fnc_setLoadout;

        [{
            params ["_unit", "_originalUnit", "_goggles"];

            private _saved = (ACE_player getVariable ["ENH_savedLoadout", -1] isNotEqualTo -1);

            selectPlayer _unit;

            removeGoggles _unit;
            if (_goggles != "") then {_unit addGoggles _goggles;};

            if (_saved) then { // Prevent restore loadout from breaking
                _unit setVariable ["ENH_savedLoadout", getUnitLoadout _unit];
                // (and again once his plate carrier is back on, if it lay beside the casualty: ACME_fnc_persistenceRestoreExtended)
                [{(_this getVariable ["ACME_persistenceRestorePending", []]) isEqualTo []}, {
                    _this setVariable ["ENH_savedLoadout", getUnitLoadout _this];
                }, _unit, 32, {_this setVariable ["ENH_savedLoadout", getUnitLoadout _this];}] call CBA_fnc_waitUntilAndExecute;
            };

            _originalUnit setVariable [QGVAR(TreatmentText_Providers), []];

            if (GVAR(clearCasualtyLoadout)) then {
                removeAllWeapons _originalUnit;
                // (and out of a plate carrier that lies beside him, and what is in there)
                private _empty = {
                    params ["_container"];
                    {[_x select 1] call _empty;} forEach everyContainer _container;
                    clearWeaponCargoGlobal _container; clearMagazineCargoGlobal _container;
                };
                private _carrier = [_originalUnit] call ACME_fnc_carrierInventoryGet;
                if (!isNull _carrier) then {[_carrier] call _empty;};
                // the weapons and magazines of the kit that is kept for him go too, or they would come back with it
                private _kept = +(_originalUnit getVariable ["acme_sked_gear", []]);
                if (_kept isNotEqualTo []) then {
                    {
                        private _loadout = _x;
                        {_loadout set [_x, []];} forEach [0, 1, 2, 8];
                        {
                            private _container = _loadout select _x;
                            if (count _container > 1) then {
                                // (a magazine is [class, count, rounds], a weapon [[class, its parts], count])
                                _container set [1, (_container select 1) select {count _x < 3 && {!((_x select 0) isEqualType [])}}];
                            };
                        } forEach [3, 4, 5];
                    } forEach ([_kept select 0] + ([[], [(_kept param [1, []]) param [0, []]]] select (count (_kept param [1, []]) == 2)));
                    _originalUnit setVariable ["acme_sked_gear", _kept, true];
                    ["acme_sked_gearKeep", [_originalUnit, _kept]] call CBA_fnc_serverEvent;
                };
            };

            [{
                params ["_unit", "_originalUnit"];

                // ace_common_fnc_setName
                _originalUnit setVariable ["ACE_Name", ([name _unit, true] call ACEFUNC(common,sanitizeString)), true];
                _originalUnit setVariable ["ACE_NameRaw", ([name _unit, false] call ACEFUNC(common,sanitizeString)), true];

                private _engineerLevel = _originalUnit getVariable ["ACE_isEngineer", _originalUnit getUnitTrait "engineer"];
                _unit setVariable ["ACE_isEngineer", ([0,1,2] select _engineerLevel), true];

                private _medicLevel = _originalUnit getVariable [QACEGVAR(medical,medicClass), parseNumber (_originalUnit getUnitTrait "medic")];
                _unit setVariable [QACEGVAR(medical,medicClass), _medicLevel, true];

                private _targetGroup = _originalUnit getVariable [QGVAR(TargetGroup), grpNull];
                _unit setVariable [QGVAR(TargetGroup), _targetGroup, true];
                [_unit] joinSilent _targetGroup;

                private _persistentVariableArray = _originalUnit getVariable ["ACM_PersistentVariables", []];

                if (count _persistentVariableArray > 0) then {
                    {
                        _x params ["_variableName", "_variableValue"];

                        _unit setVariable [_variableName, _variableValue, true];
                    } forEach _persistentVariableArray;
                };

                private _persistentFunctionArray = _originalUnit getVariable ["ACM_PersistentFunctions", []];

                if (count _persistentFunctionArray > 0) then {
                    {
                        _x params ["_functionName", ["_functionArguments", []]];

                        _functionArguments call _functionName;
                    } forEach _persistentFunctionArray;
                };

                if !(isNull (getAssignedCuratorLogic _originalUnit)) then {
                    [QGVAR(createCurator), _unit] call CBA_fnc_serverEvent;
                };

                [LLSTRING(ConvertCasualty_ReinforceHint), 1.5, _unit, 15] call ACEFUNC(common,displayTextStructured);

                [_unit] call EFUNC(core,handleRespawn);

                ["ACM_casualtyEvacuated", [_unit, _originalUnit], _unit] call CBA_fnc_targetEvent;
            }, [_unit, _originalUnit], 1] call CBA_fnc_waitAndExecute;
        }, [_unit, _originalUnit, _goggles], 1] call CBA_fnc_waitAndExecute;
    }] call CBA_fnc_addEventHandler;
}] call CBA_fnc_addEventHandler;
