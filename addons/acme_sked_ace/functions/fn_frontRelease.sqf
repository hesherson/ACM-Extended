// Arguments: 0: who holds it, 1: what he holds, 2: it goes into a carrier's clamps <BOOL>, 3: (no longer used),
// 4: where it was held before he climbed or got into a vehicle <ARRAY: [place (getPosWorld), direction]> (B434,
// fn_frontCarry.sqf).
params ["_actor","_object",["_docking",false],["_forced",false],["_before",[]]];
if (!isServer) exitWith {};
private _at = getPosWorld _object;
private _up = [0,0,1];
private _dir = vectorDir _object;
if (count _before == 2) then {
    _at = +(_before select 0);
    _dir = _before select 1;
};
if (!isNull _object && {!_docking}) then {
    private _box = boundingBoxReal _object;
    private _bottom = (_box#0)#2;
    private _ceiling = (_at#2)+_bottom+.10;
    ([_at,_ceiling,_object,_actor] call acme_sked_fnc_dragSupport) params ["_z","_normal"];
    _up = _normal;
    private _litter = _object isKindOf "ACME_SKED_Open" || {_object isKindOf "ACME_SKED_Wrapped"};
    private _length = if (_litter) then {.55} else {(((_box#1)#1)-((_box#0)#1))*.30};
    private _width = if (_litter) then {.15} else {(((_box#1)#0)-((_box#0)#0))*.30};
    // B434: it is always set down (mavis 2026-12-11: "Lift in Front on the SKED traps you and you can't place the SKED
    // back down"). Until B433 it was refused, with a short "Move the load fully over the surface", wherever one of
    // four points under it lay 13 cm off the ground under its middle: on rough ground, a kerb or a step there was no
    // place to put it and nothing else let him go. Now it is put as high as the highest of those points needs, so
    // nothing under it is inside it; where the ground falls away under one end it settles onto it by itself.
    private _flat = [(_dir select 0) - (_up select 0) * (_dir vectorDotProduct _up), (_dir select 1) - (_up select 1) * (_dir vectorDotProduct _up), 0];
    if (vectorMagnitude _flat < 0.01) then {_flat = [0, 1, 0];};
    _flat = vectorNormalized _flat;
    private _side = [_flat select 1, -(_flat select 0), 0];
    private _rest = _z;
    {
        private _sample = _at vectorAdd (_side vectorMultiply (_width * (_x#0))) vectorAdd (_flat vectorMultiply (_length * (_x#1)));
        private _height = ([_sample,_ceiling,_object,_actor] call acme_sked_fnc_dragSupport)#0;
        private _gradient = ((_sample vectorDiff _at) vectorDotProduct [_up#0,_up#1,0])/((_up#2) max .3);
        _rest = _rest max ((_height + _gradient) min (_z + .45));
    } forEach [[-1,-1],[-1,1],[1,-1],[1,1]];
    _at set [2,_rest-_bottom+.005];
};
if (!isNull _actor) then {
    _actor setVariable ["acme_frontObject",nil,true];
    [_actor,"forceWalk","acme_frontCarry",false] call ace_common_fnc_statusEffect_set;
};
if (isNull _object) exitWith {};
_object setVariable ["acme_frontHolder",nil,true];
_object setVariable ["ace_common_owner",nil,true];
// (B439: through the seat point it sits on, fn_holder.sqf; that seat goes once it is off it, fn_glide.sqf, or here when it
// is put down at once)
private _seat = attachedTo _object;
private _holder = [_object] call acme_sked_fnc_holder;
if (!isNull _holder && {_holder != _actor} && {typeOf _holder != "ACME_GlideCarrier"}) exitWith {};
// B437: set down over 0.45 s on every machine (fn_glide.sqf, on his machine; until B436 in one frame, 1 m down:
// measured on a dedicated server), the casualty on it. At once into a carrier's clamps, after a climb, or without him.
private _glide = !_docking && {!_forced} && {count _before != 2} && {!isNull _actor} && {alive _actor}
    && {isNull objectParent _actor} && {missionNamespace getVariable ["acme_sked_glide", true]};
if (!_glide) then {
    detach _object;
    if (typeOf _seat == "ACME_SeatPoint" && {(_seat getVariable ["acme_seat_kind", ""]) == "front"}) then {deleteVehicle _seat;};
};
if (!_docking) then {
    _dir = vectorNormalized (_dir vectorDiff (_up vectorMultiply (_dir vectorDotProduct _up)));
    private _patient = _object getVariable ["acme_sked_patient",objNull];
    if (_glide) then {
        private _time = missionNamespace getVariable ["acme_sked_liftTime", 0.45];
        _object setVariable ["acme_glideUntil", serverTime + _time + 2.5, true];
        // (he goes onto the litter first, where it hangs now: fn_patientRoot.sqf gives the litter while it glides)
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
        // (B442: on the server, fn_glideServer.sqf)
        [_actor, _object, ["world", _at, _dir, _up], _time, _patient] call acme_sked_fnc_glideServer;
        if (!isNull _patient) then {
            [{
                params ["_patient", "_object"];
                if (!isNull _object && {!isNull _patient} && {isNull attachedTo _object}) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
            }, [_patient, _object], _time + 0.9] call CBA_fnc_waitAndExecute;
        };
    } else {
        [_object,"frontSeat",[_object,_at,_dir,_up]] call acme_sked_fnc_sendLocal;
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
    };
};

