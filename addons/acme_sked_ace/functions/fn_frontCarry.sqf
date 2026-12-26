// The server owns the claim from pickup until release, including a disconnect.
params ["_actor","_object"];
if (!isServer || {!([_actor,_object] call acme_sked_fnc_frontCan)}) exitWith {};
[_object, "front"] call acme_sked_fnc_moveStart;
private _bounds = boundingBoxReal _object;
private _litter = _object isKindOf "ACME_SKED_Open" || {_object isKindOf "ACME_SKED_Wrapped"};
private _halfWidth = if (_litter) then {.32} else {abs ((_bounds#0)#1) max abs ((_bounds#1)#1)};
_object setVariable ["acme_frontHolder",_actor,true];
_object setVariable ["ace_common_owner",_actor,true];
_actor setVariable ["acme_frontObject",_object,true];
[_actor,"forceWalk","acme_frontCarry",true] call ace_common_fnc_statusEffect_set;
// B437: it comes up into his arms over 0.45 s on every machine (fn_glide.sqf, run on his machine; until B436 it was there
// in one frame, 1.1 m up and turned a quarter: measured on a dedicated server), the casualty riding it; he is fixed on
// the rescuer once it is up.
private _time = missionNamespace getVariable ["acme_sked_liftTime", 0.45];
_object setVariable ["acme_glideUntil", serverTime + _time + 1.5, true];
// (B439: a litter held across his front, turned a quarter on him, sits on a seat point made on him and turned there as it
// comes up: fn_glide.sqf, fn_seatMake.sqf; nothing turns it once it is there)
// (B442: on the server, the seat point too: fn_glideServer.sqf)
[_actor, _object, ["attach", _actor, [0,.32+_halfWidth,.99-((_bounds#0)#2)], [[0,1,0],[1,0,0]] select _litter, [0,0,1]], _time, objNull, true] call acme_sked_fnc_glideServer;
if (isPlayer _actor) then {[_actor,"frontControls",[_actor,_object]] call acme_sked_fnc_sendLocal};
private _patient = _object getVariable ["acme_sked_patient",objNull];
if (!isNull _patient) then {
    [{
        [{params ["_patient", "_object"]; isNull _object || {(_object getVariable ["acme_glideUntil", -1]) < serverTime}}, {
            params ["_patient", "_object"];
            if (!isNull _object && {!isNull _patient}) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
        }, _this, 4, {
            params ["_patient", "_object"];
            if (!isNull _object && {!isNull _patient}) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
        }] call CBA_fnc_waitUntilAndExecute;
    }, [_patient, _object], _time + 0.3] call CBA_fnc_waitAndExecute;
};
// B434: where it was held the last second while he walked on the ground: [his feet's height, its place, its direction],
// four times a second. He climbs (Enhanced Movement, the game's step over: fn_dragClimbing.sqf, or 0.6 m up in a
// quarter of a second) or gets into a vehicle: it is set down where it was before, not on the wall or in the vehicle
// with him.
[{
    params ["_args","_id"];
    _args params ["_actor","_object","_wasPlayer","_history"];
    private _climbing = !isNull _actor && {[_actor] call acme_sked_fnc_dragClimbing
        || {_history isNotEqualTo [] && {((getPosASL _actor) select 2) - ((_history select (count _history - 1)) select 0) > 0.6}}};
    // (against the last sample only, a quarter of a second ago: walking up stairs rises about 1 m in the second the
    // history spans, and must not set it down)
    if (!isNull _object && {!isNull _actor} && {_object isEqualTo (_actor getVariable ["acme_frontObject",objNull])}
        && {([_object] call acme_sked_fnc_holder) isEqualTo _actor || {(_object getVariable ["acme_glideUntil", -1]) > serverTime}} && {alive _actor} && {isNull objectParent _actor} && {!_climbing}
        && {!(_actor getVariable ["ACE_isUnconscious",false])} && {!_wasPlayer || {isPlayer _actor}}
        // (B451: nor into water too deep to wade, fn_tooDeep.sqf: it is set down where he stands)
        && {!([_actor] call acme_sked_fnc_tooDeep)}) exitWith {
        _history pushBack [(getPosASL _actor) select 2, getPosWorld _object, vectorDir _object];
        if (count _history > 4) then {_history deleteAt 0;};
    };
    [_id] call CBA_fnc_removePerFrameHandler;
    private _before = [];
    if ((_climbing || {!isNull _actor && {!isNull objectParent _actor}}) && {_history isNotEqualTo []}) then {
        private _low = selectMin (_history apply {_x select 0});
        {if ((_x select 0) <= _low + 0.15) then {_before = [_x select 1, _x select 2];};} forEach _history;
    };
    if ((!isNull _actor && {(_actor getVariable ["acme_frontObject",objNull]) isEqualTo _object}) ||
        {!isNull _object && {(_object getVariable ["acme_frontHolder",objNull]) isEqualTo _actor} && {!isNil {_object getVariable "acme_frontHolder"}}}) then {
        [_actor,_object,false,true,_before] call acme_sked_fnc_frontRelease;
    };
},.25,[_actor,_object,isPlayer _actor,[]]] call CBA_fnc_addPerFrameHandler;
