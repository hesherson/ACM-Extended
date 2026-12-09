// Start a walk-and-point selection. Mouse events exist only while the selector is open.
params ["_actor","_source"];
private _display = findDisplay 46;
if (!hasInterface || {isNull _display} || {isNull _source} || {_actor distance _source > 3.5}
    || {!isNil {_display getVariable "acme_transferSelection"}}) exitWith {};
if ((_actor getVariable ["acme_drag_target",objNull]) == _source) then {[_actor,true] call acme_sked_fnc_dragStop;};
private _patient = _source getVariable ["acme_sked_patient",objNull];
_actor switchGesture ["ACME_TransferHold",0,1,false];
private _block = [_actor,"DefaultAction",{true},{}] call ace_common_fnc_addActionEventHandler;
private _mouse = _display displayAddEventHandler ["MouseButtonDown",{
    params ["_display","_button"];
    if !(_button in [0,1]) exitWith {false};
    private _selection = _display getVariable ["acme_transferSelection",[]];
    if (_selection isEqualTo [] || {dialog} || {visibleMap}) exitWith {false};
    if (_selection select 2) exitWith {true};
    _selection params ["_actor","_source"];
    if (_button == 1) then {_display setVariable ["ACME_cancelMouseUp",true];};
    if (_button == 0) then {
        private _dest = cursorObject;
        if (isNull _dest) then {_dest = cursorTarget;};
        private _kind = [_actor,_source,_dest] call acme_sked_fnc_transferKind;
        if (_kind != "") then {
            private _patient = _selection select 3;
            [_actor,"transfer",_source,_dest,_patient] call acme_sked_fnc_request;
            _selection set [2,true];
            _selection set [4,true];
            [{
                params ["_patient","_source","_dest","_kind"];
                if (isNull _patient) exitWith {false};
                private _lit = _patient getVariable ["acme_sked_litter",objNull];
                switch (_kind) do {
                    case "cot": {!isNull _dest && {_lit == _dest} && {attachedTo _patient == _dest || {(_patient getVariable ["acme_sked_freeOn",objNull]) isEqualTo _dest}}};
                    case "seat": {!isNull _dest && {objectParent _patient == _dest}};
                    case "rack": {!isNull _dest && {attachedTo _patient == _dest}};
                    // (or already on his own anchor beside it: fn_freeHold.sqf)
                    default {!isNull _lit && {_lit != _source} && {attachedTo _patient == _lit || {(_patient getVariable ["acme_sked_freeOn",objNull]) isEqualTo _lit}}};
                }
            }, {(_this select 4) set [4,false]; ["Patient transferred.",2] call ace_common_fnc_displayTextStructured;},
            [_patient,_source,_dest,_kind,_selection],15,{(_this select 4) set [4,false]; ["Patient transfer could not be confirmed.",3] call ace_common_fnc_displayTextStructured;}] call CBA_fnc_waitUntilAndExecute;
        } else {["Approach an empty cot, litter or available vehicle within 8 m.",2] call ace_common_fnc_displayTextStructured;};
    } else {_selection set [2,true];};
    true
}];
_display setVariable ["acme_transferSelection",[_actor,_source,false,_patient]];
["Transfer (8 m)","Cancel"] call ace_interaction_fnc_showMouseHint;
[{
    params ["_args","_handle"];
    _args params ["_actor","_source","_patient","_display","_mouse","_block"];
    if (!isNull _display && {!((_display getVariable ["acme_transferSelection",[objNull,objNull,true]]) select 2)}
        && {alive _actor} && {!(_actor getVariable ["ACE_isUnconscious",false])} && {isNull objectParent _actor}
        && {_actor == (call ace_common_fnc_player)} && {!isNull _source} && {!isNull _patient}
        && {_actor distance _source <= 8} && {(_source getVariable ["acme_sked_patient",objNull]) == _patient}
        && {!visibleMap} && {!dialog}) exitWith {
        if (toLowerANSI gestureState _actor != "acme_transferhold") then {
            _actor switchGesture ["ACME_TransferHold",0,1,false];
        };
    };
    if (!isNull _display && {_actor == (call ace_common_fnc_player)} && {alive _actor}
        && {!dialog} && {!visibleMap} && {
            ((_display getVariable ["acme_transferSelection",[]]) param [4,false])
            || {inputMouse 0 > 0} || {inputAction "DefaultAction" > 0}
        }) exitWith {
            if (toLowerANSI gestureState _actor != "acme_transferhold") then {_actor switchGesture ["ACME_TransferHold",0,1,false];};
        };
    if (!isNull _display) then {
        _display setVariable ["acme_transferSelection",nil];
        _display displayRemoveEventHandler ["MouseButtonDown",_mouse];
    };
    [_actor,"DefaultAction",_block] call ace_common_fnc_removeActionEventHandler;
    if (toLowerANSI gestureState _actor == "acme_transferhold") then {
        _actor switchGesture ["ACME_DragGripRelease",0,1,false];
    };
    [] call ace_interaction_fnc_hideMouseHint;
    [_handle] call CBA_fnc_removePerFrameHandler;
},0,[_actor,_source,_patient,_display,_mouse,_block]] call CBA_fnc_addPerFrameHandler;
