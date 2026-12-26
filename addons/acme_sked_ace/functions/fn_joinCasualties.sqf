/*
 * On a machine that joined in progress (a player's, a headless client), for its first half minute in the game: the
 * casualties who already lie strapped on a litter, and whom the game would leave here where its own fall dropped them,
 * are each asked of the machine they are local to (fn_endFall.sqf, which says why; that can be this one: an AI of the
 * group he now leads). Asked again after five seconds for one whose state has not come yet.
 * The ones who lie free fall here too, for three to six seconds, and end in a bare pose of the game's. While that lasts
 * animationState still gives the pose everybody else sees (ACE's own, or flat on his back once he was treated): the last
 * one read is given back at the end. ACE's own wait for the end of a fall (ace_medical_engine XEH_preInit.sqf) was only
 * started on the machines that were there when he passed out; its mark, "waitForAnim", is set here as it does, so that
 * the two never run together, and ACE takes it off when he wakes.
 * One who is dragged or carried now may be strapped next, and his fall does not end here before that either: as long
 * as there is one, the half minute does not run (a quarter of an hour at most).
 */
if (!didJIP) exitWith {};
[{
    params ["_args", "_handle"];
    _args params ["_left", "_most"];
    private _down = allUnits select {lifeState _x == "INCAPACITATED" && {isNull objectParent _x}};
    private _hanging = false;
    {
        private _held = !isNull attachedTo _x;
        if (!isNull (_x getVariable ["acme_sked_litter", objNull])) then {
            if (_held && {diag_tickTime - (_x getVariable ["acme_sked_fallAsked", -10]) > 5}) then {
                _x setVariable ["acme_sked_fallAsked", diag_tickTime];
                ["acme_sked_endFall", [_x], _x] call CBA_fnc_targetEvent;
            };
        } else {
            if (_held) exitWith {_hanging = true;};
            if (!local _x && {_x getVariable ["ACE_isUnconscious", false]}
                && {(_x getVariable ["ace_medical_engine_waitForAnim", objNull]) isNotEqualTo _x}) then {
                _x setVariable ["ace_medical_engine_waitForAnim", _x];
                [{
                    private _shown = toLowerANSI animationState (_this select 0);
                    if ((_shown find "ace_medical_engine_uncon_anim_face") == 0) exitWith {true};
                    // (dragged or carried off meanwhile: he is let go in another pose)
                    if (!isNull attachedTo (_this select 0)) then {_this set [1, ""];};
                    // ("unconscious" is the pose of one who was unstrapped, but also what the game shows in any fresh fall)
                    if (_shown in ["acm_lyingstate", "acm_recoveryposition", "ainjppnemstpsnonwrfldnon"] || {(_shown find "ace_medical_engine_uncon_anim_") == 0}
                        || {_shown == "unconscious" && {(_this select 1) == ""}}) then {_this set [1, _shown];};
                    false
                }, {
                    params ["_unit", "_pose"];
                    [_unit, animationState _unit, _pose] call ace_medical_engine_fnc_applyAnimAfterRagdoll;
                }, [_x, ""], 20, {
                    // (his fall has not ended: carried all the time. Looked at again once he lies free)
                    (_this select 0) setVariable ["ace_medical_engine_waitForAnim", nil];
                }] call CBA_fnc_waitUntilAndExecute;
            };
        };
    } forEach _down;
    // (counted in the game, not on the loading screen or in the briefing)
    if (time > 0) then {
        _args set [0, _left - ([1, 0] select _hanging)];
        _args set [1, _most - 1];
    };
    if ((_args select 0) <= 0 || {(_args select 1) <= 0}) then {[_handle] call CBA_fnc_removePerFrameHandler;};
}, 1, [30, 900]] call CBA_fnc_addPerFrameHandler;
