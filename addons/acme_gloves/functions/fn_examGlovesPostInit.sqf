// Exam gloves: on when any treatment starts (ACE raises ace_treatmentStarted where the medic is local), blood when it
// ends (a share when it is cut short), off again later (ACME_fnc_examGlovesTick), and off at once when the medic
// dies, so that the body and a respawn's saved loadout keep the own facewear and uniform.
ACME_examGloves_units = [];
ACME_examGloves_pfh = -1;

["ace_treatmentStarted", {
    params ["_medic", "_patient", "", ["_classname", ""]];
    if (isNull _medic || {!local _medic} || {_classname isEqualTo "ACM_ContinuousAction"}) exitWith {};
    [_medic, _patient] call ACME_fnc_examGlovesOn;
}] call CBA_fnc_addEventHandler;

["ace_treatmentSucceded", {
    params ["_medic", "_patient", "", ["_classname", ""]];
    if (isNull _medic || {!local _medic}) exitWith {};
    [_medic, _patient, [_classname] call ACME_fnc_examGlovesBloodFor] call ACME_fnc_examGlovesBlood;
    // a check wears the pair half as much as a treatment
    private _c = toLowerANSI _classname;
    [_medic, [1, 0.5] select ((_c find "check") == 0 || {_c in ["acme_feelskin", "acme_readcoretemp", "usestethoscope"]})] call ACME_fnc_examGlovesWear;
}] call CBA_fnc_addEventHandler;

["ace_treatmentFailed", {
    params ["_medic", "_patient", "", ["_classname", ""]];
    if (isNull _medic || {!local _medic} || {_classname isEqualTo "ACM_ContinuousAction"}) exitWith {};
    [_medic, _patient, 0.4 * ([_classname] call ACME_fnc_examGlovesBloodFor)] call ACME_fnc_examGlovesBlood;
    [_medic, 0.5] call ACME_fnc_examGlovesWear;
}] call CBA_fnc_addEventHandler;

["CAManBase", "Killed", {
    params ["_unit"];
    if (local _unit && {(_unit getVariable ["ACME_examGloves_state", []]) isNotEqualTo []}) then {[_unit, false, true] call ACME_fnc_examGlovesOff;};
}] call CBA_fnc_addClassEventHandler;

// the arsenal must see (and save) the own gear, not the gloves
["ace_arsenal_displayOpened", {
    if ((ACE_player getVariable ["ACME_examGloves_state", []]) isNotEqualTo []) then {[ACE_player, false, true] call ACME_fnc_examGlovesOff;};
}] call CBA_fnc_addEventHandler;

// The first time a glove class is worn in a session it drew flat and untextured for one to three frames while its
// textures loaded (seen in game 2026-12-08). Loading the models did not help, nor did a stand-in 30 m underground
// (never drawn), nor drawing the textures in a tiny picture, nor a stand-in wearing each class for only two frames;
// wearing each class for 0.3 s where it is drawn did. So on clients, a few seconds in, a stand-in (a local agent with
// simulation off, hidden from everybody else) stands 60 m behind the player, where the game draws it but the player does not look, and wears
// every class of the color this client uses (all five on Random) in turn; then it is deleted.
// ACME_examGloves_warmMode ("agent", "none") is for tests.
["ACME_examGloves_warmStandIn", {
    params ["_dummy", "_owner"];
    if (isNull _dummy || {typeOf _dummy != "C_man_1"} || {isPlayer _dummy}) exitWith {};
    if (_owner != clientOwner) then {_dummy hideObject true;};
    if (isServer) then {[{if (!isNull _this) then {deleteVehicle _this;};}, _dummy, 90] call CBA_fnc_waitAndExecute;};
}] call CBA_fnc_addEventHandler;
if (hasInterface) then {
    [{!isNull player && {alive player}}, {
        [{
            if ((missionNamespace getVariable ["ACME_examGloves_warmMode", "agent"]) == "none") exitWith {};
            private _c = missionNamespace getVariable ["ACME_examGloves_color", 0];
            if (_c isEqualType "") then {_c = parseNumber _c};
            private _colors = [[_c], [0, 1, 2, 3, 4]] select (_c > 4);
            private _classes = [];
            {
                private _color = _x;
                // (one class for each torn model: every class carries the textures of all the stages of blood)
                for "_tear" from 0 to 6 do {_classes pushBack ([_color, 0, _tear] call ACME_fnc_examGlovesClass);};
            } forEach _colors;
            private _pos = (getPosATL player) getPos [60, (getDir player) + 180];
            _pos set [2, 0];
            private _dummy = createAgent ["C_man_1", _pos, [], 0, "CAN_COLLIDE"];
            if (isNull _dummy) exitWith {};
            _dummy enableSimulation false;
            _dummy allowDamage false;
            // (an agent exists on every machine: the others do not draw it, and the server takes it away if we leave)
            ["ACME_examGloves_warmStandIn", [_dummy, clientOwner]] call CBA_fnc_globalEvent;
            // and asks the game to load everything it needs to draw the stand-in up close (preloadObject), class by
            // class, before the next one goes on (at most 3 s each)
            [{
                params ["_args", "_handle"];
                _args params ["_dummy", "_classes", "_since"];
                if (isNull _dummy) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
                if (_since >= 0 && {!(1 preloadObject _dummy)} && {diag_tickTime - _since < 3}) exitWith {};
                if (_classes isEqualTo []) exitWith {
                    [_handle] call CBA_fnc_removePerFrameHandler;
                    deleteVehicle _dummy;
                };
                _dummy addGoggles (_classes deleteAt 0);
                _args set [2, diag_tickTime];
            }, 0.25, [_dummy, _classes, -1]] call CBA_fnc_addPerFrameHandler;
        }, [], 8] call CBA_fnc_waitAndExecute;
    }] call CBA_fnc_waitUntilAndExecute;
};
