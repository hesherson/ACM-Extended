// ACME torso zones (dev only): tag a torso hit with its place. Called on the casualty's owner by ACM's
// HandleDamage override on the last hitpoint pass, just BEFORE ace_medical_woundReceived, while ACE's per-hitpoint
// damages (ace_medical_engine_$HitChest, ...) still exist. ACE itself keeps treating the wound as "Body".
//   Vertical: the torso hitpoint that took the most damage (chest, diaphragm, abdomen, pelvis), refined by the exact
//   HitPart point when it has arrived. Side and front/back: the HitPart point, else an estimate from where the
//   shooter stood (the entry faces the shooter). A late HitPart corrects the estimate (ACME_fnc_tzRefine).
params [["_unit", objNull, [objNull]], ["_shooter", objNull, [objNull]], ["_instigator", objNull, [objNull]], ["_ammo", "", [""]]];
if (isNull _unit || {!local _unit}) exitWith {};
_unit setVariable ["ACME_tz_cur", []];
if !(missionNamespace getVariable ["ACME_tz_enabled", true]) exitWith {};
// Projectiles and blasts only: falls, collisions, fire, drowning and gas have no entry point.
if (_ammo in ["", "falling", "collision", "fire", "chemicalexposure", "drowning", "burning"]) exitWith {};

private _bands = [["HitChest", 3, 16], ["HitDiaphragm", 14, 27], ["HitAbdomen", 26, 38], ["HitPelvis", 38, 48]];
private _best = -1;
private _dmg = 0;
{
    private _v = _unit getVariable [format ["ace_medical_engine_$%1", _x select 0], [0, 0]];
    private _d = if (_v isEqualType []) then {_v param [0, 0]} else {0};
    if (_d isEqualType 0 && {finite _d} && {_d > _dmg}) then {_dmg = _d; _best = _forEachIndex;};
} forEach _bands;
if (_best < 0 || {_dmg <= 0.001}) exitWith {};
(_bands select _best) params ["", "_lo", "_hi"];

private _th = 0;
private _dcm = _lo + random (_hi - _lo);
private _exact = false;
private _part = _unit getVariable ["ACME_tz_part", []];
if (_part isEqualType [] && {count _part == 4} && {(diag_tickTime - (_part select 0)) <= 0.35}) then {
    _th = _part select 1;
    // The exact point wins inside the engine's own hitpoint band (with slack for vests and poses).
    _dcm = ((_part select 2) max (_lo - 8)) min (_hi + 8);
    _exact = true;
    _unit setVariable ["ACME_tz_part", []];
} else {
    private _src = [_instigator, _shooter] select (isNull _instigator);
    private _fr = [_unit] call ACME_fnc_tzFrame;
    private _tb = (random 120) - 60;
    if (!isNull _src && {_src != _unit} && {count _fr == 4}) then {
        private _d = (getPosWorldVisual _src) vectorDiff (_fr select 0);
        _tb = (_d vectorDotProduct (_fr select 1)) atan2 (_d vectorDotProduct (_fr select 3));
    };
    // Entry faces the shooter, spread across the face of the trunk that is turned toward him.
    private _back = (abs _tb) > 90;
    private _fe = if (_back) then {([-1, 1] select (_tb >= 0)) * (180 - abs _tb)} else {_tb};
    _fe = (((_fe * 0.6) + (random 70) - 35) max -100) min 100;
    _th = if (_back) then {([-1, 1] select (_fe >= 0)) * (180 - abs _fe)} else {_fe};
};

([_th, _dcm] call ACME_fnc_tzZone) params ["_zone", "_side"];
private _stamp = CBA_missionTime;
// [zone, side, th, dcm, face, damage, time, ammo, exact, pleural air added, hemothorax sources added]
private _tag = [_zone, _side, (round (_th * 10)) / 10, (round (_dcm * 10)) / 10, ["back", "front"] select ((abs _th) <= 90),
    (round ((_dmg min 10) * 1000)) / 1000, _stamp, _ammo, _exact, 0, 0];
private _hits = +(_unit getVariable ["ACME_tz_hits", []]);
if !(_hits isEqualType []) then {_hits = [];};
_hits pushBack _tag;
if (count _hits > 8) then {_hits deleteRange [0, (count _hits) - 8];};
_unit setVariable ["ACME_tz_hits", _hits, true];
_unit setVariable ["ACME_tz_cur", +_tag];
_unit setVariable ["ACME_tz_curTick", diag_tickTime];
