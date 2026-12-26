// A handle claim leaves both the provider's movement and camera under player control.
params ["_unit", "_litter", "_mode", ["_side", -1]];
if (!local _unit) exitWith {};
if !((_unit getVariable ["acme_sked_bearing", objNull]) isEqualTo _litter) exitWith {};
if (_mode == "side") then {
    // At his side of the SKED, beside the middle of its side, facing its head: it is lifted from where it lies, and
    // carried there at his side (fn_srvLift.sqf).
    private _handles = (getArray (configOf _litter >> "acmeLitterHandles")) apply {_litter selectionPosition [_x, "Memory"]};
    if (_side in [0, 1] && {count _handles == 4}) then {
        private _mid = ((_handles select _side) vectorAdd (_handles select (_side + 2))) vectorMultiply 0.5;
        private _spot = _litter modelToWorld [(_mid select 0) + ([-0.42, 0.42] select ((_mid select 0) > 0)), _mid select 1, 0];
        if (_unit distance2D _spot < 3.2) then {
            _unit setPosASL [_spot select 0, _spot select 1, (getPosASL _unit) select 2];
            _unit setDir getDir _litter;
        };
    };
    if (hasInterface && {_unit isEqualTo player} && {isNull ((_litter getVariable ["acme_sked_bearers", []]) param [1 - _side, objNull])}) then {
        ["Waiting for partner on the opposite side. Right-click to let go."] call ace_common_fnc_displayTextStructured;
    };
};
// B452: a player at an end puts his weapon away as he takes the handle: his left click lifts it (acme_sked_liftClick).
// Only as he takes it (his watch does not run yet): the server says "hold" again after every set down, and a weapon he has
// drawn since then stays in his hands.
if ((_mode == "lead" || {_mode == "hold" && {hasInterface} && {_unit isEqualTo (call ace_common_fnc_player)}
    && {(_unit getVariable ["acme_sked_bearerWatch", -1]) < 0} && {!(_litter getVariable ["acme_sked_lifted", false])}})
    && {currentWeapon _unit != ""}) then {_unit action ["SwitchWeapon", _unit, _unit, 299]};
_unit setVariable ["acme_sked_leading",_mode == "lead"];
if (_mode != "lead") then {[_unit,"acme_sked",true] call acme_sked_fnc_dragPace;};
[_unit, "blockSprint", "acme_sked", _mode == "lead"] call ace_common_fnc_statusEffect_set;
[_unit, "forceWalk", "acme_sked", _mode == "lead"] call ace_common_fnc_statusEffect_set;
if ((_unit getVariable ["acme_sked_bearerWatch", -1]) >= 0) exitWith {};
[_unit] call acme_sked_fnc_handsTaken;
private _watch = [{
    params ["_args", "_id"];
    _args params ["_unit", "_litter"];
    if (!local _unit || {!alive _unit} || {isNull _litter} || {!((_unit getVariable ["acme_sked_bearing", objNull]) isEqualTo _litter)}) exitWith {
        [_id] call CBA_fnc_removePerFrameHandler;
        _unit setVariable ["acme_sked_bearerWatch", nil];
        // (dead with the handle still his: a word sent as he died is lost inside a remote call, fn_request.sqf)
        if (!isNull _unit && {local _unit} && {!alive _unit} && {!isNull _litter} && {(_unit getVariable ["acme_sked_bearing", objNull]) isEqualTo _litter}) then {[_unit, "letGo"] call acme_sked_fnc_request;};
        if (!isNil {_unit getVariable "acme_sked_bearerHint"}) then {
            _unit setVariable ["acme_sked_bearerHint", nil];
            if (_unit isEqualTo (call ace_common_fnc_player)) then {[] call ace_interaction_fnc_hideMouseHint;};
        };
    };
    // B443c: his right click sets it down while it is lifted, else lets go (XEH_postInit.sqf acme_sked_cancelClick, as
    // every other carry); the mouse hint says which, as on every other carry
    if (hasInterface && {_unit isEqualTo (call ace_common_fnc_player)}) then {
        private _hint = ["Let go", "Set down"] select (_litter getVariable ["acme_sked_lifted", false]);
        // B452: and his left click lifts it, once enough hands hold it (never at the sides, where it lifts by itself)
        private _lift = ["", "Lift"] select (!(_litter getVariable ["acme_sked_side", false]) && {currentWeapon _unit == ""}
            && {[_unit] call acme_sked_fnc_canLift});
        if ((_lift + _hint) != (_unit getVariable ["acme_sked_bearerHint", ""])) then {
            _unit setVariable ["acme_sked_bearerHint", _lift + _hint];
            [_lift, _hint] call ace_interaction_fnc_showMouseHint;
        };
        // B451: at an end nothing lifts by itself (as it does at the sides), and nobody was told what is missing. Said once
        // each time it changes; not to those who have just set it down.
        if !(_litter getVariable ["acme_sked_side", false]) then {
            private _told = _args param [2, ""];
            private _state = if (_litter getVariable ["acme_sked_lifted", false]) then {"lifted"} else {
                if (({!isNull _x && {alive _x}} count (_litter getVariable ["acme_sked_bearers", []])) < (([_litter] call acme_sked_fnc_bearerLimits) select 0)) then {"alone"} else {
                    if (_told != "lifted" && {[_unit] call acme_sked_fnc_canLift}) then {"ready"} else {_told}
                }
            };
            if (_state != _told) then {
                _args set [2, _state];
                if (_state == "alone") then {["Waiting for a partner at another handle. Right-click to let go.", 3] call ace_common_fnc_displayTextStructured;};
                if (_state == "ready") then {[["Ready to lift: left-click.", "Ready to lift: put your weapon away, then left-click."] select (currentWeapon _unit != ""), 3] call ace_common_fnc_displayTextStructured;};
            };
        };
    };
    // as it is lifted everybody at a handle gets up (he may have waited for the others prone); who lies down later lets go
    private _isUp = _litter getVariable ["acme_sked_lifted", false];
    private _lies = _isUp && {!([_unit, !(_args param [3, false])] call acme_sked_fnc_onFeet)};
    _args set [3, _isUp];
    if (_unit getVariable ["acme_sked_leading",false]) then {[_unit,"acme_sked"] call acme_sked_fnc_dragPace;};
    // B443c: the second one at a side lift rides at his side of it, on the one who leads (as the SKED does), and steps
    // as he is carried: forward, back or sideways in his own axes, or stands. They go as one ("doesn't allow us to drag
    // him in unison", 2026-12-13); he looks round with Alt and lets go as before. Off: acme_sked_bearerLock false.
    if (missionNamespace getVariable ["acme_sked_bearerLock", true] && {_litter getVariable ["acme_sked_side", false]}
        && {!(_unit getVariable ["acme_sked_leading", false])}) then {
        private _lead = _litter getVariable ["acme_sked_lead", objNull];
        private _up = !isNull _lead && {_litter getVariable ["acme_sked_lifted", false]} && {(attachedTo _litter) isEqualTo _lead};
        // (v1.4.1.2 smoke A6b: fixed on the leader with attachTo, he saw the SKED and himself turn in 4-5 degree steps on
        // every turn, his own machine drawing the leader's turn as it came over the network (half the frames still, p95
        // 50-100 mm; the third player saw it smooth). He is placed instead, every frame and on his own machine, at his
        // place in the SKED's axes as this machine draws the SKED, and turned with it: he goes and turns as smoothly as
        // the SKED is drawn here. Nothing is sent but his own movement. Off: acme_sked_bearerFrame false, the attachTo.)
        private _frame = missionNamespace getVariable ["acme_sked_bearerFrame", true];
        if (_up && {isNull attachedTo _unit} && {isNull (_unit getVariable ["acme_sked_bearerParent", objNull])}) then {
            if (currentWeapon _unit != "") then {_unit action ["SwitchWeapon", _unit, _unit, 299]};
            _unit setVariable ["acme_sked_bearerParent", _lead];
            _unit setVariable ["acme_sked_bearerStep", ""];
            if (_frame) then {
                private _off = _litter worldToModelVisual (ASLToAGL getPosASLVisual _unit);
                private _rel = (getDirVisual _unit) - (getDirVisual _litter);
                addMissionEventHandler ["EachFrame", {
                    _thisArgs params ["_unit", "_lead", "_litter", "_off", "_rel"];
                    // (the leader's unit deleted, as when he leaves the game: both sides of the last test are null then)
                    if (isNull _unit || {isNull _litter} || {isNull _lead} || {!alive _unit} || {!local _unit}
                        || {!isNull objectParent _unit} || {_unit getVariable ["ACE_isUnconscious", false]}
                        || {(_unit getVariable ["acme_sked_bearing", objNull]) isNotEqualTo _litter}
                        || {!((_unit getVariable ["acme_sked_bearerParent", objNull]) isEqualTo _lead)}) exitWith {
                        _unit setVariable ["acme_sked_bearerSpot", nil];
                        removeMissionEventHandler ["EachFrame", _thisEventHandler];
                    };
                    // (moved, not set: with its velocity, so the other machines draw his steps as they draw a walking
                    // man, not as a man put somewhere each frame; set with setPosASL he jumped up to a metre there)
                    // (his velocity is the spot's own, from where it was last frame: set from the gap he still had, the
                    // step after overshot it and he swayed about it, 2026-12-14)
                    private _from = getPosASL _unit;
                    private _to = AGLToASL (_litter modelToWorldVisual _off);
                    // (one of the two was put somewhere else, as by a mission that moves its players: he is not fetched back
                    // to it. The watch below lets go for him, at the same distance)
                    if (_from distance _to > 8) exitWith {_unit setVariable ["acme_sked_bearerSpot", nil];};
                    private _last = _unit getVariable ["acme_sked_bearerSpot", _to];
                    _unit setVariable ["acme_sked_bearerSpot", _to];
                    private _v = (_to vectorDiff _last) vectorMultiply (1 / (diag_deltaTime max 0.001));
                    if (vectorMagnitude _v > 6) then {_v = [0, 0, 0];};
                    private _d = (getDirVisual _litter) + _rel;
                    _unit setVelocityTransformation [_from, _to, velocity _unit, _v, vectorDir _unit, [sin _d, cos _d, 0], vectorUp _unit, [0, 0, 1], 1];
                }, [_unit, _lead, _litter, _off, _rel]];
            } else {
                private _on = [_lead, _litter] select ((missionNamespace getVariable ["acme_sked_bearerOn", "litter"]) == "litter");
                private _off = _on worldToModelVisual (ASLToAGL getPosASLVisual _unit);
                private _rel = (getDirVisual _unit) - (getDirVisual _on);
                _unit attachTo [_on, _off];
                _unit setDir _rel;
            };
        };
        if (!_up && {!isNil {_unit getVariable "acme_sked_bearerParent"}}) then {
            private _parent = _unit getVariable ["acme_sked_bearerParent", objNull];
            if (!isNull attachedTo _unit && {(attachedTo _unit) in [_parent, _litter]}) then {detach _unit;};
            _unit setVariable ["acme_sked_bearerParent", nil]; _unit setVariable ["acme_sked_bearerSpot", nil];
            _unit setVariable ["acme_sked_bearerStep", nil];
            if (alive _unit && {isNull objectParent _unit} && {stance _unit != "PRONE"} && {!(_unit getVariable ["ACE_isUnconscious", false])}) then {_unit playMoveNow "AmovPercMstpSnonWnonDnon";};
        };
        if (_up && {(_unit getVariable ["acme_sked_bearerParent", objNull]) isEqualTo _lead}
            && {isNull objectParent _unit} && {!(_unit getVariable ["ACE_isUnconscious", false])}) then {
            private _v = _unit vectorWorldToModelVisual (velocity _lead);
            private _step = if (vectorMagnitude _v < 0.6) then {"AmovPercMstpSnonWnonDnon"} else {
                if (abs (_v select 1) >= abs (_v select 0)) then {["AmovPercMwlkSnonWnonDb", "AmovPercMwlkSnonWnonDf"] select ((_v select 1) > 0)}
                else {["AmovPercMwlkSnonWnonDl", "AmovPercMwlkSnonWnonDr"] select ((_v select 0) > 0)}
            };
            if (_step != (_unit getVariable ["acme_sked_bearerStep", ""])) then {
                _unit setVariable ["acme_sked_bearerStep", _step];
                if (stance _unit != "PRONE") then {_unit playMoveNow _step;};
            };
        };
    };
    // he walked away from it, or took something else up with ACE: he lets go
    // (or climbs, or gets into a vehicle: B435; or walks into deep water, fn_tooDeep.sqf: B451)
    // (B443c: the second one at a side lift only when he is far off, 8 m: at 3.5 m a few steps out of time with the
    // one who leads set the SKED down and the casualty was left behind, 2026-12-13)
    if (_unit distance _litter > ([3.5, 8] select (!(_unit getVariable ["acme_sked_leading", false]) && {_litter getVariable ["acme_sked_side", false]}))
        || {_unit getVariable ["ace_dragging_isDragging", false]} || {_unit getVariable ["ace_dragging_isCarrying", false]}
        || {!isNull objectParent _unit} || {_unit getVariable ["ACE_isUnconscious", false]}
        || {[_unit] call acme_sked_fnc_dragClimbing} || {[_unit] call acme_sked_fnc_tooDeep} || {_lies}) then {
        // B451: once a second until the server has answered, not ten times. (Unconscious: the ace_unconscious handler asks
        // for it at once, but that is lost when a script knocked him out from another machine.)
        if (diag_tickTime - (_unit getVariable ["acme_sked_letGoSent", -10]) > 1) then {
            _unit setVariable ["acme_sked_letGoSent", diag_tickTime];
            [_unit, "letGo"] call acme_sked_fnc_request;
        };
    };
}, 0.1, [_unit, _litter]] call CBA_fnc_addPerFrameHandler;
_unit setVariable ["acme_sked_bearerWatch", _watch];
