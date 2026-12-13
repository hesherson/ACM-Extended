/*
 * Every machine, twice a second, for the casualties that are its own (local to it): an awake AI casualty strapped
 * to a litter that stands on something the game treats as a building is taken off that chain of attachments and
 * attached to an anchor of his own (a game Logic, standing free exactly where the litter holds him), so his face,
 * eyes and head move every frame.
 *
 * How often the game draws an attached man's animation depends on what the chain he hangs on ends in (measured
 * 2026-12-08, pictures of his face a tenth of a second apart, how many of 29 differ from the one before):
 *   a litter on the ground (ThingX) 29, a unit (a drag, a carrier being pushed) 29, a vehicle 29, a Logic 29;
 *   a parked wheeled carrier (NonStrategic, simulation "house") 6, a helipad 6, a simple object 0.
 * An animation running on the carrier or the litter does not change it; the carrier hanging on a Logic does (29).
 * So only a casualty whose chain ends in a "house" object needs this, and on the anchor he sits to the millimetre
 * where the litter held him (same place, direction and up in the litter's axes). He stays attached, so another
 * machine draws him at the same place (a man who is not attached is drawn on the surface under him there: 15 cm
 * into the litter, 2026-12-07; that was the first way this was done, single player only).
 *
 * The moment the litter moves, anything is asked of it (fn_request.sqf), he passes out, dies or is treated, he is
 * attached to it again and the anchor is deleted (fn_freeRelease.sqf). Players are always left on the litter
 * (their own machine would have to hold them, and the server acts on a litter request before that machine has put
 * them back: fn_srvLoad.sqf, a request of their own within 8 m, a client that stalls).
 * acme_sked_freeStill false: never (a plain variable, read on the machine he is local to: publicVariable it to
 * switch it off everywhere).
 *
 * He is anchored by the machine he is local to (a mission's AI the server, a Zeus's the Zeus, a headless client's
 * that client): only there are "acme_sked_loading" and his pose known for certain, and attaching him is done at
 * once. "acme_sked_freeOn" (public) names his litter while he is on the anchor, "acme_sked_freeFor" (public, on
 * the anchor) names him. When he changes machine, his new one sees an anchor that is not its own and puts him back.
 */
private _on = missionNamespace getVariable ["acme_sked_freeStill", true];
{
    private _litter = _x;
    private _patient = _litter getVariable ["acme_sked_patient", objNull];
    // (another machine's casualty: not ours to anchor or put back, unless we still hold him from when he was ours)
    private _mine = !isNull _patient && {local _patient || {_patient in ACME_sked_freeHeld}};
    private _free = _mine && {(_patient getVariable ["acme_sked_freeOn", objNull]) isEqualTo _litter};
    private _here = [getPosWorld _litter, vectorDir _litter, vectorUp _litter];
    private _was = _litter getVariable ["acme_sked_freeSeen", []];
    _litter setVariable ["acme_sked_freeSeen", _here];
    private _still = _was isNotEqualTo [] && {((_was#0) distance (_here#0)) < 0.01} && {((_was#1) vectorDotProduct (_here#1)) > 0.9999}
        && {((_was#2) vectorDotProduct (_here#2)) > 0.9999};
    // what the litter's chain of attachments ends in
    private _top = _litter;
    while {!isNull attachedTo _top} do {_top = attachedTo _top;};
    private _ok = _on && {_mine} && {local _patient} && {!isPlayer _patient} && {alive _patient}
        && {lifeState _patient != "INCAPACITATED"} && {!(_patient getVariable ["ACE_isUnconscious", false])}
        && {isNull objectParent _patient} && {!(_patient getVariable ["acme_sked_loading", false])}
        && {(_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter}
        && {(_litter getVariable ["acme_sked_attach", []]) isNotEqualTo []}
        && {(toLowerANSI getText (configOf _top >> "simulation")) == "house"}
        // (A litter in a carrier's clamps lies half round on it, fn_carrierMount.sqf, and that turn is set where
        // the litter is local. The anchor is put where THIS machine sees the litter hold him: only where it sees
        // the litter lie as every machine should.)
        // (B439: on the carrier's seat point, fn_holder.sqf: this machine sees the seat turned so)
        && {!(([_litter] call acme_sked_fnc_holder) isKindOf "ACME_WheeledLitterCarrier")
            || {((([_litter] call acme_sked_fnc_holder) vectorWorldToModelVisual (_litter vectorModelToWorldVisual [0, 1, 0])) vectorDotProduct [0, -1, 0]) > 0.99}}
        // (a carrier somebody has just taken in hand hangs on him a moment later: not for that moment)
        && {isNull (_top getVariable ["acme_cartOperator", objNull])} && {isNull (_top getVariable ["acme_drag_by", objNull])}
        // (B434: nor a dragged thing that rests on the ground for a moment, fn_dragLocal.sqf)
        && {!(_top getVariable ["acme_drag_carrier", false])}
        // (a provider bagging him is fixed beside him, and the mask needs his head still)
        && {(_patient getVariable ["ACME_bvmVis", []]) isEqualTo []} && {!(_patient getVariable ["ACME_bvmFaceSeal", false])}
        && {([_litter] call acme_sked_fnc_patientRoot) isEqualTo _litter}
        && {isNull (_litter getVariable ["acme_drag_by", objNull])}
        && {isNull (_litter getVariable ["acme_hoistHook", objNull])}
        && {isNull (_litter getVariable ["acme_hoistRoot", objNull])}
        && {isNull (_litter getVariable ["acme_sked_inVehicle", objNull])}
        && {isNull (_litter getVariable ["ace_common_owner", objNull])}
        && {!(_litter getVariable ["acme_talon_busy", false])}
        && {isNil "ACME_fnc_patientAnimHeld" || {!([_patient] call ACME_fnc_patientAnimHeld)}};
    if (_free) then {
        // (also when his anchor is gone, deleted by something else: he hangs on nothing then)
        if (!_ok || {!_still} || {isNull attachedTo _patient}
            || {(attachedTo _patient) isNotEqualTo (_patient getVariable ["acme_sked_freeAnchor", objNull])}) then {
            [_patient, _litter] call acme_sked_fnc_freeRelease;
        };
    } else {
        if (_mine && {_ok} && {_still} && {(attachedTo _patient) isEqualTo _litter}
            && {(toLowerANSI animationState _patient) isEqualTo (toLowerANSI ([_patient, _litter] call acme_sked_fnc_patientPose))}) then {
            (_litter getVariable ["acme_sked_attach", []]) params ["_off", ["_dir", [0, 1, 0]], ["_up", [0, 0, 1]]];
            // (one group for all anchors: a group for each would use up the side's groups)
            if (isNull (missionNamespace getVariable ["ACME_sked_freeGroup", grpNull])) then {
                ACME_sked_freeGroup = createGroup [sideLogic, false];
                ACME_sked_freeGroup setVariable ["acme_sked_freeGroup", true, true];
            };
            private _anchor = ACME_sked_freeGroup createUnit ["Logic", [0, 0, 0], [], 0, "CAN_COLLIDE"];
            // no anchor (no Logic side in this mission): he stays on the litter
            if (isNull _anchor) exitWith {};
            _anchor setPosASL (_litter modelToWorldWorld _off);
            _anchor setVectorDirAndUp [_litter vectorModelToWorld _dir, _litter vectorModelToWorld _up];
            // (attachTo leaves him turned the way his parent is: the anchor carries the litter's turn of him)
            _patient attachTo [_anchor, [0, 0, 0]];
            _anchor setVariable ["acme_sked_freeFor", _patient, true];
            _patient setVariable ["acme_sked_freeAnchor", _anchor];
            _patient setVariable ["acme_sked_freeHold", _here];
            _patient setVariable ["acme_sked_freeOn", _litter, true];
            if ((_patient getVariable ["acme_sked_freeKilledEh", -1]) < 0) then {
                _patient setVariable ["acme_sked_freeKilledEh", _patient addEventHandler ["Killed", {
                    params ["_unit"];
                    private _on = _unit getVariable ["acme_sked_freeOn", objNull];
                    if (!isNull _on) then {[_unit, _on] call acme_sked_fnc_freeRelease;};
                }]];
            };
            ACME_sked_freeHeld pushBackUnique _patient;
            ["patient on his own anchor", _litter, _patient, [typeOf _top]] call acme_sked_fnc_traceTransport;
        };
    };
} forEach entities [["ACME_SKED_Wrapped"], [], false, true];
// whoever is still held but no longer on a litter we looked at
{
    private _on = _x getVariable ["acme_sked_freeOn", objNull];
    // (his litter is gone, or he is no longer its casualty: he is only let go of)
    if (isNull _x || {isNull _on} || {(_on getVariable ["acme_sked_patient", objNull]) isNotEqualTo _x}) then {
        [_x, objNull] call acme_sked_fnc_freeRelease;
    };
} forEach +ACME_sked_freeHeld;
// An anchor whose man is gone (deleted, or taken off it by something else) is deleted: this machine's own, and on
// the server those it took over from a machine that is gone (they are local to it then; an anchor of a machine
// that is still there is that machine's to judge, the server sees its man hang on it a moment late). Only at the
// second look in a row.
private _anchors = units (missionNamespace getVariable ["ACME_sked_freeGroup", grpNull]);
if (isServer) then {
    {
        if (local _x && {!isNil {_x getVariable "acme_sked_freeFor"}}) then {_anchors pushBackUnique _x;};
    } forEach (entities [["Logic"], [], false, false]);
    // (and the empty anchor group such a machine left behind)
    {
        if (local _x && {_x getVariable ["acme_sked_freeGroup", false]} && {(units _x) isEqualTo []}
            && {_x isNotEqualTo (missionNamespace getVariable ["ACME_sked_freeGroup", grpNull])}) then {deleteGroup _x;};
    } forEach (groups sideLogic);
};
{
    private _for = _x getVariable ["acme_sked_freeFor", objNull];
    private _lit = _for getVariable ["acme_sked_freeOn", objNull];
    // (He still hangs on it, but this machine does not hold him and no litter lists him: his machine changed while
    // the word to put him back was on its way, fn_request.sqf. He is let go of, at the second look in a row.)
    private _orphan = !isNull _for && {(attachedTo _for) isEqualTo _x} && {!(_for in ACME_sked_freeHeld)}
        && {isNull _lit || {(_lit getVariable ["acme_sked_patient", objNull]) isNotEqualTo _for}};
    if (isNull _for || {_orphan} || {(attachedTo _for) isNotEqualTo _x}) then {
        if (_x getVariable ["acme_sked_freeLoose", false]) then {
            if (_orphan && {local _for || {isServer}}) then {[_for, objNull] call acme_sked_fnc_freeRelease;} else {deleteVehicle _x;};
        } else {_x setVariable ["acme_sked_freeLoose", true];};
    } else {
        if (_x getVariable ["acme_sked_freeLoose", false]) then {_x setVariable ["acme_sked_freeLoose", nil];};
    };
} forEach _anchors;
