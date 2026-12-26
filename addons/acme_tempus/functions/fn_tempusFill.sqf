/* "Update from patient" on the TC3 card of the Tempus Pro (B452): what the game knows of the casualty on this monitor.
 * [casualty] -> [name, tourniquets, what was done, drugs and fluids], all texts as character codes, so that a name can
 * hold any sign and the answer is still a list of numbers for the page:
 *   tourniquets: [limb (2 left arm, 3 right arm, 4 left leg, 5 right leg), seconds since it went on]
 *   what was done: [key of the card's button, time as BATDOK logged it]
 *   drugs and fluids: [number of the log entry, 0 drug or 1 fluid, name, dose, unit, route, time]
 * Read on the machine of the medic who pressed, out of values that every machine has. Nothing is written or sent.
 * The page adds only what its card does not have yet (tp.fill in tempus.html). */
params [["_u", objNull]];
if (isNull _u) exitWith {[[], [], [], []]};
private _name = toArray (([_u, false, true] call ace_common_fnc_getName) select [0, 60]);
private _tq = [];
{
	if (_forEachIndex > 1 && {_x > 0}) then {_tq pushBack [_forEachIndex, round (((CBA_missionTime - _x) max 0) min 86400)];};
} forEach (_u getVariable ["ace_medical_tourniquets", [0, 0, 0, 0, 0, 0]]);
// The names that ACME_fnc_batdokClassify gives a treatment, and the button of the card that stands for it.
private _keys = [["chest seal", "seal"], ["needle decompression", "ncd"], ["chest tube", "tube"], ["surgical airway", "cric"],
	["intubation", "ett"], ["splint", "splint"], ["hypothermia prevention", "hpmk"], ["oxygen", "o2"], ["field dressing", "dressing"],
	["pressure dressing", "dressing"], ["hemostatic dressing", "dressing"]];
private _done = [];
private _given = [];
{
	_x params [["_id", ""], ["_kind", ""], "", ["_pairs", []], ["_at", []]];
	private _get = {
		private _i = _pairs find _this;
		if (_i < 0 || {_i % 2 == 1}) then {""} else {_pairs param [_i + 1, ""]}
	};
	if (_kind == "treatment") then {
		private _what = toLowerANSI ("name" call _get);
		private _key = "";
		private _i = _keys findIf {(_x select 0) == _what};
		if (_i >= 0) then {_key = (_keys select _i) select 1;};
		if (_what == "airway adjunct") then {
			private _note = toLowerANSI ("note" call _get);
			if ((_note find "npa") >= 0 || {(_note find "nasop") >= 0}) then {_key = "npa";};
			if ((_note find "gel") >= 0 || {(_note find "sga") >= 0} || {(_note find "supraglottic") >= 0}) then {_key = "sga";};
		};
		if (_key != "" && {(_done findIf {(_x select 0) isEqualTo (toArray _key)}) < 0}) then {_done pushBack [toArray _key, _at];};
	};
	if (_kind in ["medication", "fluid"]) then {
		private _fluid = _kind == "fluid";
		private _dose = (["dose", "volume"] select _fluid) call _get;
		private _unit = if (_fluid) then {"mL"} else {"unit" call _get};
		_given pushBack [toArray _id, [0, 1] select _fluid, toArray (("name" call _get) select [0, 60]), toArray (_dose select [0, 12]),
			toArray (_unit select [0, 12]), toArray (("route" call _get) select [0, 12]), _at];
	};
} forEach (_u getVariable ["acme_batdok_log", []]);
// (the page keeps 200 records; the newest count)
if (count _given > 60) then {_given = _given select [count _given - 60, 60];};
[_name, _tq, _done, _given]
