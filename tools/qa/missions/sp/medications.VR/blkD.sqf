/* Block D: every vial of the Narc Box pushed into muscle. The box allows every injectable drug on this route. */
private _res = ["im"] call compile preprocessFileLineNumbers "boxrun.sqf";
_res params ["_jobs", "_ctrl", "_times"];
player setPosATL [3996, 3996, 0];
[(((MED_blockEnd - diag_tickTime - 25) max 10) * 3.6) min 620, 4] call MED_elapse;
call MED_evaluate;
{private _t = _times getOrDefault [_x select 0, -1]; if (_t >= 0) then {["D " + (_x select 0), _x select 0, _x select 3, _ctrl get (_x select 4), _t] call MED_special}} forEach _jobs;
["D controls got no drug", ((values _ctrl) select {(_x getVariable ["ace_medical_medications", []]) isNotEqualTo []}) isEqualTo [], "untreated casualties have an empty medication list"] call MED_check;
MED_finished = true;
