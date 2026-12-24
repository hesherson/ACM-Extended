// Use the same mouse hints as CPR. Inputs belong to this session only.
params ["_actor","_litter","_head"];
private _d = findDisplay 46;
if (!hasInterface || {isNull _d} || {isNull _head} || {!isNull (_head getVariable ["acme_poleEditor",objNull])}
    || {!isNil {_d getVariable "acme_transferSelection"}} || {!isNil {_d getVariable "acme_poleAdjust"}}) exitWith {};
private _start = _head getVariable ["acme_talon_step",27];
_d setVariable ["acme_poleAdjust",[_start,"preview"]];
private _block = [_actor,"DefaultAction",{true},{}] call ace_common_fnc_addActionEventHandler;
private _wheel = _d displayAddEventHandler ["MouseZChanged",{
    params ["_d","_delta"];
    private _s = _d getVariable "acme_poleAdjust";
    if (_s#1 != "preview") exitWith {true};
    if (_delta != 0) then {_s set [0,((_s#0 + ([-1,1] select (_delta > 0))) max 0) min 27]};
    true
}];
private _mouse = _d displayAddEventHandler ["MouseButtonDown",{
    params ["_d","_button"];
    if !(_button in [0,1]) exitWith {false};
    if ((_d getVariable "acme_poleAdjust")#1 != "preview") exitWith {true};
    if (_button == 1) then {_d setVariable ["ACME_cancelMouseUp",true]};
    (_d getVariable "acme_poleAdjust") set [1,["commit","cancel"] select _button];
    true
}];
private _key = _d displayAddEventHandler ["KeyDown",{
    if (_this#1 != 1) exitWith {false};
    ((_this#0) getVariable "acme_poleAdjust") set [1,"cancel"];
    true
}];
[{
    params ["_args","_id"];
    _args params ["_d","_actor","_litter","_head","_start","_block","_mouse","_wheel","_key","_last","_next"];
    private _s = _d getVariable ["acme_poleAdjust",[_start,"cancel"]];
    _s params ["_value","_mode"];
    private _valid = !isNull _d && {alive _actor} && {!(_actor getVariable ["ACE_isUnconscious",false])}
        && {_actor == (call ace_common_fnc_player)} && {isNull objectParent _actor} && {!dialog && {!visibleMap}}
        && {!isNull _head} && {(_litter getVariable ["acme_talon_pole",objNull]) == _head}
        && {!(_litter getVariable ["acme_talon_busy",false])} && {!isObjectHidden _litter}
        && {[_actor,_litter] call acme_sked_fnc_reach <= 3}
        && {(_head getVariable ["acme_poleEditor",objNull]) in [objNull,_actor]}
        && {(_head getVariable ["acme_talon_step",27]) == _start};
    if (!_valid) then {_mode = "cancel"};
    if (_mode == "preview") exitWith {
        if (_last != _value || {diag_tickTime >= _next}) then {
            if (_last != _value) then {
                [format ["Set height (%1 in)",(18.5 + _value/2) toFixed 1],"Cancel","Scroll up / down"] call ace_interaction_fnc_showMouseHint;
            };
            [_actor,"poleHeight",_litter,_head,objNull,[_mode,_value,_start]] call acme_sked_fnc_request;
            _args set [9,_value];
            _args set [10,diag_tickTime + 2];
        };
    };
    if (!isNull _head && {!isNull _litter}) then {
        [_actor,"poleHeight",_litter,_head,objNull,[_mode,_value,_start]] call acme_sked_fnc_request;
    };
    if (!isNull _d) then {
        _d displayRemoveEventHandler ["MouseButtonDown",_mouse];
        _d displayRemoveEventHandler ["MouseZChanged",_wheel];
        _d displayRemoveEventHandler ["KeyDown",_key];
        _d setVariable ["acme_poleAdjust",nil];
    };
    [_actor,"DefaultAction",_block] call ace_common_fnc_removeActionEventHandler;
    [] call ace_interaction_fnc_hideMouseHint;
    [_id] call CBA_fnc_removePerFrameHandler;
},.05,[_d,_actor,_litter,_head,_start,_block,_mouse,_wheel,_key,-1,0]] call CBA_fnc_addPerFrameHandler;
