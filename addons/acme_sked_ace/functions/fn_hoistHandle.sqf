// The server reserves both ends while the rescuer's hand moves between them.
params ["_actor","_action","_litter","_hook"];
if (!isServer || {typeOf _litter != "ACME_SKED_Wrapped"}) exitWith {};
private _now = [time,serverTime] select isMultiplayer;
private _job = _litter getVariable ["acme_slingWork",[]];
if (_action == "hookSlings") exitWith {
    if (_job isNotEqualTo [] || {!isNull (_actor getVariable ["acme_slingWorkLitter",objNull])} || {isNull _hook} || {!isNull (_hook getVariable ["acme_slingReserved",objNull])}
        || {!(_litter getVariable ["acme_hoistRigged",false])} || {!isNull attachedTo _litter}
        || {([_litter] call acme_sked_fnc_hoistNear) != _hook}
        || {(_litter getVariable ["acme_hoistVisual",""]) != "staged"}) exitWith {};
    private _pin = _litter modelToWorld (getArray (configFile >> "ACME_HoistPaths" >> "restPin"));
    // (B445: from up to 2.5 m of the carabiner and 3.5 m of the hook, was 0.95 m and 1.5 m)
    if (_actor distance2D _pin > 2.5 || {_actor distance _hook > 3.5}) exitWith {
        ["ace_common_displayTextStructured",["Move closer to the SKED's carabiner and the lowered hook.",2],_actor] call CBA_fnc_targetEvent;
    };
    // (both hands go to the hook: the IV bag or the handle he held went down to it with them)
    if ([_actor] call acme_sked_fnc_holding) exitWith {
        ["ace_common_displayTextStructured",["Your hands are full. Let go of what you are holding first.",2.5],_actor] call CBA_fnc_targetEvent;
    };
    _job = [_actor,_hook,_now];
    _litter setVariable ["acme_slingWork",_job,true];
    _actor setVariable ["acme_slingWorkLitter",_litter,true];
    _hook setVariable ["acme_slingReserved",_litter,true];
    ["acme_sked_slingReach",[_actor,_litter,_hook,_job#2,stance _actor == "STAND"]] call CBA_fnc_globalEvent;
    [{
        params ["_args","_id"];
        _args params ["_litter","_job"];
        private _now = [time,serverTime] select isMultiplayer;
        _job params ["_actor","_hook","_start"];
        if (isNull _litter || {(_litter getVariable ["acme_slingWork",[]]) isNotEqualTo _job}) exitWith {
            if (isNull _litter && {!isNull _hook} && {(_hook getVariable ["acme_slingReserved",objNull]) isEqualTo _litter}) then {
                _hook setVariable ["acme_slingReserved",nil,true];
            };
            [_id] call CBA_fnc_removePerFrameHandler;
        };
        if (isNull _hook || {([_litter] call acme_sked_fnc_hoistNear) != _hook} || {!alive _actor} || {_actor distance _litter > 4} || {!isNull objectParent _actor}
            || {_actor getVariable ["ACE_isUnconscious",false]} || {[_actor] call acme_sked_fnc_isCaptive} || {_now-_start > 10}
            || {!(_litter getVariable ["acme_hoistRigged",false])} || {!isNull attachedTo _litter}) then {
            if (isPlayer _actor && {_now-_start > 10}) then {
                ["ace_common_displayTextStructured",["Bring the hook within reach of the staged carabiner.",2],_actor] call CBA_fnc_targetEvent;
            };
            [_actor,"slingAbort",_litter,_hook] call acme_sked_fnc_hoistHandle;
        };
    },.2,[_litter,_job]] call CBA_fnc_addPerFrameHandler;
};
// (not with !=: a hook that is gone is never "the same" to it, and the job stayed on the litter and on him: stowed by the
// helicopter's crew while he clipped the slings on, he could take hold of nothing any more, 2026-12-24)
if (_job isEqualTo [] || {(_job#0) isNotEqualTo _actor} || {(_job#1) isNotEqualTo _hook}) exitWith {};
if (_action == "slingBrace") exitWith {
    if (isNil {_litter getVariable "acme_slingBraceTime"} && {([_litter] call acme_sked_fnc_hoistNear) == _hook}) then {
        _litter setVariable ["acme_slingBraceTime",_now,true];
        ["acme_sked_seatHook",[_hook,_litter,getDir _litter],_hook] call CBA_fnc_targetEvent;
    };
};
if (_action == "slingGrip") exitWith {
    if (!isNil {_litter getVariable "acme_slingBraceTime"} && {(_litter getVariable ["acme_hoistVisual",""]) == "staged"}) then {
        _litter setVariable ["acme_slingGripTime",_now,true];
        [_litter,"held"] call acme_sked_fnc_hoistVisual;
    };
};
if (_action == "slingLatch" && {(_litter getVariable ["acme_hoistVisual",""]) == "held"}
    && {!isNull _hook} && {([_litter] call acme_sked_fnc_hoistNear) == _hook}
    && {_actor distance _hook < 3.5} && {isNull attachedTo _litter}) then {
    [_litter,_hook] call acme_sked_fnc_hoistLink;
} else {
    if (_litter getVariable ["acme_hoistRigged",false]) then {[_litter,"staged"] call acme_sked_fnc_hoistVisual};
};
_litter setVariable ["acme_slingBraceTime",nil,true];
_litter setVariable ["acme_slingWork",nil,true];
if (!isNull _actor) then {_actor setVariable ["acme_slingWorkLitter",nil,true]};
if (!isNull _hook) then {_hook setVariable ["acme_slingReserved",nil,true]};
