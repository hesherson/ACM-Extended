/* Downed casualties can't be pushed around (v1.4.1.2; mavis 2026-12-14: "people can constantly push them around and
 * displace them. this is especially frustrating in confined spaces").
 *
 * Every 0.25 s on every machine (server, headless clients, players; ACME_noPushPFH, fn_postInit.sqf). Nothing is
 * sent over the network, nothing is created: only disableCollisionWith / enableCollisionWith, whose effect is on
 * the machine that runs them. A casualty is shoved on the machine that simulates him (his owner) by the people
 * walking into him there, and a walker is stopped on his own machine by the casualty, so each machine handles the
 * pairs where one of the two is its own: its casualties against everyone near them, its own people against the
 * casualties near them. The reference is moved to the new machine when either changes owner.
 *
 * The engine keeps ONE collision partner per object, and one of the two pointing at the other is enough. So the
 * walker's own reference points at the downed casualty nearest to him (within NOPUSH_RANGE), and any number of
 * people can walk through one casualty. The casualty is always the first argument: what was fixed to him before (a
 * parked vest, a prop) keeps its own reference to him.
 *
 * Left alone: casualties that are attached (litter, drag, carry, pose) or in a vehicle, which cannot be pushed;
 * people whose collision partner is not a casualty this code set (the wheeled carrier operator, a provider held
 * free during CPR or bagging, ACME_fnc_poseFreeWatch); ragdolls (PhysX, the command has no effect on them).
 * When a casualty wakes up (or the setting is turned off), collision with him comes back.
 * Only collision between the two people changes: bullets, ACE interactions and treatment are not affected.
 * Switch: ACME_downedNoPush (CBA setting, ACME: Systems > General).
 */
#define NOPUSH_RANGE 4
// A casualty whose own partner is a thing (a parked vest, a prop fixed to him by another feature) is left alone
// unless this is true. The wiki says a second disableCollisionWith on an object can take away the reference the
// first partner held; whether that is the second argument's old partner only (then the casualty-first order keeps
// the prop's reference) is checked in game before this is switched on.
#define NOPUSH_OVER_THINGS false

private _on = missionNamespace getVariable ["ACME_downedNoPush", true];
private _list = missionNamespace getVariable ["ACME_noPushList", []];
if (!_on && {_list isEqualTo []}) exitWith {};

private _fnc_downed = {
    params ["_u"];
    alive _u && {(_u getVariable ["ACE_isUnconscious", false]) || {(lifeState _u) isEqualTo "INCAPACITATED"}}
};

// ---- the pairs set before: kept, moved to a new owner, or let go
private _keep = [];
{
    _x params ["_w", "_p", "_lw", "_lp"];
    if (isNull _w || {isNull _p} || {!alive _w} || {!alive _p}) then {continue};
    // (someone else has set his partner since: not ours any more)
    if !(((collisionDisabledWith _w) param [0, objNull]) isEqualTo _p) then {continue};
    if (!_on || {!([_p] call _fnc_downed)}) then {
        // (a provider still held at him for CPR or bagging: when he is let go, or the two push each other apart)
        if ((_w getVariable ["ACME_poseFree", []]) isNotEqualTo [] || {(_w getVariable ["ACME_poseFreePair", []]) isNotEqualTo []}) then {
            _keep pushBack _x;
        } else {
            _w enableCollisionWith _p;
        };
        continue;
    };
    if (!(local _w isEqualTo _lw) || {!(local _p isEqualTo _lp)}) then {
        if (local _w || {local _p}) then {
            _p disableCollisionWith _w;
            _x set [2, local _w];
            _x set [3, local _p];
        } else {
            // (neither is this machine's any more: nothing it simulates can push or be pushed)
            continue;
        };
    };
    _keep pushBack _x;
} forEach _list;
_list = _keep;
ACME_noPushList = _list;
if (!_on) exitWith {};

// ---- downed casualties lying free, and for each person near one of them, the nearest
private _downed = allUnits select {
    isNull objectParent _x && {isNull attachedTo _x} && {[_x] call _fnc_downed}
};
if (_downed isEqualTo []) exitWith {};
// A pair counts only when one of the two is this machine's own. On a player's machine that is himself and few others: a
// casualty of another machine who is not near one of them needs no search around him.
private _mine = if (hasInterface) then {allUnits select {local _x && {isNull objectParent _x}}} else {[]};
private _few = hasInterface && {count _mine <= 10};
private _walkers = [];
private _best = [];
{
    private _p = _x;
    private _lp = local _p;
    if (_few && {!_lp} && {(_mine findIf {_x distance2D _p < NOPUSH_RANGE + 1}) < 0}) then {continue};
    {
        if (_x isEqualTo _p || {!(_lp || {local _x})} || {!alive _x} || {!isNull objectParent _x}
            || {[_x] call _fnc_downed}) then {continue};
        private _d = _x distance _p;
        private _i = _walkers find _x;
        if (_i < 0) then {
            _walkers pushBack _x;
            _best pushBack [_d, _p];
        } else {
            if (_d < ((_best select _i) select 0)) then {_best set [_i, [_d, _p]];};
        };
    } forEach (_p nearEntities ["CAManBase", NOPUSH_RANGE]);
} forEach _downed;

{
    private _w = _x;
    private _p = (_best select _forEachIndex) select 1;
    private _cur = (collisionDisabledWith _w) param [0, objNull];
    if (_cur isEqualTo _p) then {continue};
    // a provider held free at a casualty during CPR or bagging: ACME_fnc_poseFreeWatch owns his partner
    if ((_w getVariable ["ACME_poseFree", []]) isNotEqualTo [] || {(_w getVariable ["ACME_poseFreePair", []]) isNotEqualTo []}) then {continue};
    private _i = _list findIf {(_x select 0) isEqualTo _w};
    // his partner is something another feature set (a carrier he holds, a prop): leave it
    if (!isNull _cur && {_i < 0 || {!((_list select _i select 1) isEqualTo _cur)}}) then {continue};
    // the casualty's own partner is a thing, not a person (see NOPUSH_OVER_THINGS)
    private _pc = (collisionDisabledWith _p) param [0, objNull];
    if (!isNull _pc && {!(_pc isKindOf "CAManBase")} && {!(missionNamespace getVariable ["ACME_noPushOverThings", NOPUSH_OVER_THINGS])}) then {continue};
    _p disableCollisionWith _w;
    private _entry = [_w, _p, local _w, local _p];
    if (_i < 0) then {_list pushBack _entry} else {_list set [_i, _entry]};
} forEach _walkers;
