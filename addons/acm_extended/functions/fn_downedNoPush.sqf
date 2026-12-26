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
 *
 * B453, Enhanced Movement ("Forced Walkable Surface", on by default): on every player's machine, every frame, it
 * points whatever lies under or stands over that machine's player at its own helper object (babe_helper), with the
 * same command. On the machine of a downed player that took the reference of whoever ran over the middle of him,
 * and this code then left that walker alone as "held by another feature": he pushed the casualty, 3 to 34 cm a
 * pass in 12 of 12 passes (three players, 2026-12-26; 6.6 to 12.1 cm with four, 2026-12-25). An AI casualty was not
 * moved: the server has no such helper. Now that helper counts as nobody's holder, and on a downed player's own
 * machine his own reference, which the helper cannot take, is kept every frame on the person nearest to him.
 * Someone this machine pointed at another casualty (a hosted or single-player game, a player who leads AI) comes over
 * to the player once the player is the nearer of the two, as in the slower pass, and his list entry goes with him.
 * That every-frame pass is called right after the helper's own pass in each frame (see below), so when the helper
 * takes someone who is not the nearest (a medic kneels at the casualty, someone else runs over him), that person has
 * his own reference back before the game moves anyone. The Rework of Enhanced Movement keeps a helper of the same
 * class in a variable of its own and is handled the same way (read from its files, not measured with it).
 */
#define NOPUSH_RANGE 4
// another mod's walk helper: the object Enhanced Movement keeps under each player (one a machine, local to it)
#define NOPUSH_WALK_HELPER "babe_helper"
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
    // (someone else has set his partner since: not ours any more; a walk helper that took it is no such someone)
    private _wp = (collisionDisabledWith _w) param [0, objNull];
    if !(_wp isEqualTo _p || {(typeOf _wp) == NOPUSH_WALK_HELPER}) then {continue};
    if (!_on || {!([_p] call _fnc_downed)}) then {
        // (a provider still held at him for CPR or bagging: when he is let go, or the two push each other apart)
        if ((_w getVariable ["ACME_poseFree", []]) isNotEqualTo [] || {(_w getVariable ["ACME_poseFreePair", []]) isNotEqualTo []}) then {
            _keep pushBack _x;
        } else {
            // (the walk helper has his reference, and the casualty's own may still point at him: pair them first)
            if !(_wp isEqualTo _p) then {_p disableCollisionWith _w;};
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

// ---- this machine's own player lies downed and a walk helper is here: every frame, until he is up
// The helper takes the reference of the one person standing over the middle of him, in any frame. The casualty's own
// reference is out of its reach and one of the two is enough, so that one is kept on the nearest person, before he
// gets there. Everyone else near keeps his own reference on the casualty, and gets it back when the helper took it.
// It is an "EachFrame" mission event handler of its own, and so is the helper's loop (Enhanced Movement adds its loop
// with BIS_fnc_addStackedEventHandler, which makes one such handler for each name; the Rework adds one directly; CBA's
// per-frame loop is one more). The game calls them in the order they were added (measured 2026-12-26: the helper's
// loop had number 4, this pass 10, and this pass ran after it in every frame). This one is added anew each time the
// player goes down (whenever he lies downed and free and it is not at work), which puts it behind a helper's loop
// added before that moment: what is left when the game moves people is then this pass's work, whoever the helper took.
// It ends itself when he is up or dead or the setting is off. While he is carried or in a vehicle it stays and waits,
// so that it works from the first frame he is set down, with the people who carried him standing over him. (It is not
// added anew then: a helper's loop added while he was carried would come after it. Neither mod does that.)
if (hasInterface && {player in _downed} && {diag_frameNo - (missionNamespace getVariable ["ACME_noPushNearOn", -99]) >= 3}
    && {!isNull (missionNamespace getVariable ["babe_em_help", objNull]) || {!isNull (missionNamespace getVariable ["emr_main_walkableSurface", objNull])}}) then {
    if (!isNil "ACME_noPushNearEH") then {removeMissionEventHandler ["EachFrame", ACME_noPushNearEH];};
    ACME_noPushNearEH = addMissionEventHandler ["EachFrame", {
        private _p = player;
        if (!(missionNamespace getVariable ["ACME_downedNoPush", true]) || {!alive _p}
            || {!((_p getVariable ["ACE_isUnconscious", false]) || {(lifeState _p) isEqualTo "INCAPACITATED"})}) exitWith {
            removeMissionEventHandler ["EachFrame", ACME_noPushNearEH];
            ACME_noPushNearEH = nil;
            ACME_noPushNearOn = nil;
        };
        if (!isNull objectParent _p || {!isNull attachedTo _p}) exitWith {ACME_noPushNearOn = nil;};
        // (the slower pass leaves this casualty alone while this one is at work: the frame it last was)
        ACME_noPushNearOn = diag_frameNo;
        // (his own partner is a thing another feature fixed to him: left alone, as below)
        private _pc = (collisionDisabledWith _p) param [0, objNull];
        if (!isNull _pc && {!(_pc isKindOf "CAManBase")} && {(typeOf _pc) != NOPUSH_WALK_HELPER}
            && {!(missionNamespace getVariable ["ACME_noPushOverThings", NOPUSH_OVER_THINGS])}) exitWith {};
        private _list = missionNamespace getVariable ["ACME_noPushList", []];
        private _near = [];
        private _nearest = -1;
        private _least = 1e9;
        {
            if (!(_x isEqualTo _p) && {alive _x} && {isNull objectParent _x}
                && {!((_x getVariable ["ACE_isUnconscious", false]) || {(lifeState _x) isEqualTo "INCAPACITATED"})}) then {
                private _w = _x;
                private _cur = (collisionDisabledWith _w) param [0, objNull];
                // (in three dimensions: someone on the floor above is not the nearest)
                private _d = _w distance _p;
                // (not someone held by another feature: a carrier, a prop. Someone this code pointed at another casualty
                // comes over once this one is the nearer of the two, or the other one no longer lies free (he is carried,
                // on a litter, in a vehicle), as in the pass below)
                if (isNull _cur || {_cur isEqualTo _p} || {(typeOf _cur) == NOPUSH_WALK_HELPER}
                    || {(_d <= (_w distance _cur) || {!isNull attachedTo _cur} || {!isNull objectParent _cur})
                        && {(_list findIf {(_x select 0) isEqualTo _w && {(_x select 1) isEqualTo _cur}}) >= 0}}) then {
                    if (_d < _least) then {_least = _d; _nearest = count _near;};
                    _near pushBack [_w, _cur];
                };
            };
        } forEach (_p nearEntities ["CAManBase", NOPUSH_RANGE]);
        if (_nearest < 0) exitWith {};
        private _fnc_pair = {
            params ["_w"];
            _p disableCollisionWith _w;
            // (in the list of the pass below, which gives collision back when he is up; an entry that names another
            // casualty is replaced, as that pass does, or this pair would be in no list)
            private _entry = [_w, _p, local _w, true];
            private _i = _list findIf {(_x select 0) isEqualTo _w};
            if (_i < 0) then {_list pushBack _entry; ACME_noPushList = _list;} else {_list set [_i, _entry];};
        };
        // everyone but the nearest: his own reference points at the casualty
        {
            _x params ["_w", "_cur"];
            if (_forEachIndex != _nearest && {!(_cur isEqualTo _p)}) then {[_w] call _fnc_pair;};
        } forEach _near;
        // the nearest, last: the casualty's own reference
        private _w = (_near select _nearest) select 0;
        if !(((collisionDisabledWith _p) param [0, objNull]) isEqualTo _w) then {[_w] call _fnc_pair;};
    }];
};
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
    // (this machine's own downed player with a walk helper about: every frame, above, as long as that pass is called)
    if (_p isEqualTo player && {diag_frameNo - (missionNamespace getVariable ["ACME_noPushNearOn", -99]) < 3}) then {continue};
    private _cur = (collisionDisabledWith _w) param [0, objNull];
    if (_cur isEqualTo _p) then {continue};
    // a provider held free at a casualty during CPR or bagging: ACME_fnc_poseFreeWatch owns his partner
    if ((_w getVariable ["ACME_poseFree", []]) isNotEqualTo [] || {(_w getVariable ["ACME_poseFreePair", []]) isNotEqualTo []}) then {continue};
    private _i = _list findIf {(_x select 0) isEqualTo _w};
    // his partner is something another feature set (a carrier he holds, a prop): leave it. A walk helper is no feature
    // that holds him.
    if (!isNull _cur && {(typeOf _cur) != NOPUSH_WALK_HELPER} && {_i < 0 || {!((_list select _i select 1) isEqualTo _cur)}}) then {continue};
    // the casualty's own partner is a thing, not a person (see NOPUSH_OVER_THINGS)
    private _pc = (collisionDisabledWith _p) param [0, objNull];
    if (!isNull _pc && {!(_pc isKindOf "CAManBase")} && {(typeOf _pc) != NOPUSH_WALK_HELPER}
        && {!(missionNamespace getVariable ["ACME_noPushOverThings", NOPUSH_OVER_THINGS])}) then {continue};
    _p disableCollisionWith _w;
    private _entry = [_w, _p, local _w, local _p];
    if (_i < 0) then {_list pushBack _entry} else {_list set [_i, _entry]};
} forEach _walkers;
