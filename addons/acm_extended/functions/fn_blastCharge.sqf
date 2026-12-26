/* B452: how much explosive went off, in kg of TNT. One answer for the search around a blast and for its pressure.
 * The weight was worked out from the game's damage number alone (indirectHit x 0.005): a hand grenade came out as
 * 40 g, and the real one holds about 185 g. ACE's fragmentation data holds the real weight of the filler for most
 * weapons (ace_frag_charge, in grams: hand grenade 185, 40 mm grenade 32, 82 mm mortar 420, 155 mm shell 9979,
 * 500 lb bomb 87000). That weight is used where it is the larger one, so no weapon is weaker than it was and a
 * value that a mod gave in another unit does no harm.
 *   ACME_blast_tntOverride       class name -> kg, set by a mission or a mod: always wins
 *   ACME_blast_useFillerWeight   false: the weights as they were
 *   ACME_blast_tntPerFillerKg    kg of TNT that 1 kg of filler counts as (1)
 * Argument: the ammo's class name. Returns 0 for an unknown one; the caller then takes a hand grenade.
 * Cost: one more config read per blast on every machine, and one per man solved there (fn_blastDetonated.sqf,
 * fn_blastSolve.sqf). And a heavier charge is searched for farther out: the radius in which every
 * man is solved grows with the cube root of the weight (hand grenade 5.1 m to 8.5 m, 155 mm shell 12.8 m to 32.3 m,
 * 500 lb bomb 26.5 m to 66 m). Each man in the wider ring is solved as the others are: up to six ray casts on his own
 * machine and three values sent, most of them for a dose too small to do anything. Measured in a game (b452.VR: ten
 * 155 mm shells among 30 men at 6 to 35 m, all on one machine): 7 men solved in about 1 ms a shell with the old
 * weight, 27 men in about 3 ms with the real one. The option is beta and off. */
params [["_ammo", "", [""]]];
if (_ammo == "") exitWith {0};
private _cfg = configFile >> "CfgAmmo" >> _ammo;
if (!isClass _cfg) exitWith {0};
private _override = missionNamespace getVariable ["ACME_blast_tntOverride", createHashMap];
private _wKg = if (_ammo in _override) then {_override get _ammo} else {0};
if (_wKg isEqualType 0 && {_wKg > 0}) exitWith {_wKg};
_wKg = (getNumber (_cfg >> "indirectHit")) * (missionNamespace getVariable ["ACME_blast_tntPerIndirectHit", 0.005]);
if (missionNamespace getVariable ["ACME_blast_useFillerWeight", true]) then {
    _wKg = _wKg max ((getNumber (_cfg >> "ace_frag_charge")) / 1000 * (missionNamespace getVariable ["ACME_blast_tntPerFillerKg", 1]));
};
_wKg
