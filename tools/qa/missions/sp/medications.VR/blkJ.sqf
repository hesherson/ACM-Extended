// Block J: the breath sound of a chest with too many needle holes, and the casualties of the training computer.

// 1. the sound of a leaking chest: even breaths without a pause, until a drain is in
private _u = ["J1", "none"] call MED_newCas;
[_u, true, 600, true] call ace_medical_fnc_setUnconscious;
[{_u getVariable ["ACE_isUnconscious", false]}, 10] call MED_wait;
uiSleep 4;
_u setVariable ["ACME_ncd_total", 4, true];
_u setVariable ["ACME_ncd_leak", 0.5, true];
private _began = [{(_u getVariable ["ACME_bs_mode", ""]) == "steady"}, 25] call MED_wait;
private _state = {format ["mode '%1', worker %2, leak %3, breaths a minute %4", _u getVariable ["ACME_bs_mode", ""], _u getVariable ["ACME_bs_pfh", -1], _u getVariable ["ACME_ncd_leak", 0], round (_u getVariable ["ACM_breathing_RespirationRate", -1])]};
["leaking chest: the even breath sound begins", _began, call _state] call MED_check;
private _in = []; private _was = "";
private _end = CBA_missionTime + 45;
waitUntil {
    uiSleep 0.05;
    private _now = _u getVariable ["ACME_bs_stage", ""];
    if (_now != _was && {_now == "out"}) then {_in pushBack CBA_missionTime};   // (he has breathed in)
    _was = _now;
    CBA_missionTime > _end || {(_u getVariable ["ACME_bs_mode", ""]) == ""}
};
private _gaps = [];
for "_i" from 1 to (count _in - 1) do {_gaps pushBack ((_in select _i) - (_in select (_i - 1)))};
["leaking chest: no pause between the breaths", count _gaps >= 6 && {selectMax _gaps < 7} && {selectMin _gaps > 2},
    format ["%1 breaths in 45 s, %2 to %3 s apart; %4", count _in, (selectMin (_gaps + [99])) toFixed 1, (selectMax (_gaps + [0])) toFixed 1, call _state]] call MED_check;
_u setVariable ["ACME_ncd_total", 0, true];
_u setVariable ["ACME_ncd_leak", 0, true];
private _ended = [{(_u getVariable ["ACME_bs_mode", ""]) == "" && {(_u getVariable ["ACME_bs_pfh", -1]) == -1}}, 6] call MED_wait;
["leaking chest: the sound ends once it is drained", _ended, call _state] call MED_check;
deleteVehicle _u;

// 2. the training computer: the group of its casualties goes with the last of them, and the next one still comes
private _pc = createVehicle ["Land_Laptop_unfolded_F", player getPos [2, 90], [], 0, "CAN_COLLIDE"];
private _spot = createVehicle ["VR_Area_01_circle_4_grey_F", player getPos [7, 90], [], 0, "CAN_COLLIDE"];
{
    _x params ["_name", "_code", ["_vest", true]];
    uiSleep 6;   // (an empty group is deleted by the game some seconds later)
    private _group = missionNamespace getVariable ["ACM_mission_TrainingCasualtyGroup", grpNull];
    private _before = entities [["CAManBase"], [], true, false];
    isNil _code;
    private _new = objNull;
    [{private _l = entities [["CAManBase"], [], true, false] - _before; if (_l isNotEqualTo []) then {_new = _l select 0}; !isNull _new}, 8] call MED_wait;
    uiSleep 1.5;
    [format ["training casualty: %1", _name], !isNull _new && {alive _new} && {!isNull group _new} && {!_vest || {vest _new != ""}} && {(_new distance _spot) < 6},
        format ["%1, vest '%2', group %3, the group before %4, %5 m from the mark", typeOf _new, vest _new, group _new, _group, (_new distance _spot) toFixed 1]] call MED_check;
    if (!isNull _new) then {deleteVehicle _new};
} forEach [
    ["made for the first time", {[_pc, _spot, player, 1, 2, 1] call ACM_mission_fnc_requestTrainingPatient}],
    ["after the last one was deleted", {[_pc, _spot, player, 1, 2, 1] call ACM_mission_fnc_requestTrainingPatient}],
    ["a civilian", {[_pc, _spot, player, 1, 2, 1, "Civilian"] call ACM_mission_fnc_requestTrainingPatient}, false],
    ["with wounds chosen by the mission", {[_spot, [["Avulsion", 2, 1, true, "body"]], [false, false, false, false], [6, 0, 0, 3], [0, 0], [0, 0, 0]] call ACM_mission_fnc_spawnCustomPatient}]
];
{deleteVehicle _x} forEach [_pc, _spot];
MED_finished = true;
