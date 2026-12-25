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
    if (_button == 0 && {_selection param [8,false]}) exitWith {true};
    // Waiting for the casualty to arrive: right click stops the wait, and so does a refusal by the server
    // (acme_sked_transferRefused, XEH_postInit.sqf).
    if (_button == 1 && {_selection param [4,false]}) exitWith {
        _selection set [4,false];
        _display setVariable ["ACME_cancelMouseUp",true];
        true
    };
    if (_selection select 2) exitWith {true};
    _selection params ["_actor","_source"];
    if (_button == 1) then {_display setVariable ["ACME_cancelMouseUp",true];};
    if (_button == 0) then {
        private _dest = cursorObject;
        if (isNull _dest) then {_dest = cursorTarget;};
        // Require the previewed object and outcome, including on a last-frame change.
        private _preview = _selection param [5,[]];
        private _wanted = _preview param [1,""];
        private _kind = [_actor,_source,_dest,_wanted] call acme_sked_fnc_transferKind;
        if (_preview isEqualTo [] || {_preview param [3,false]} || {_dest isNotEqualTo (_preview#0)} || {_kind != _wanted}) exitWith {
            ["Check the destination preview and try again.",2] call ace_common_fnc_displayTextStructured;
        };
        if (_kind != "") then {
            private _patient = _selection select 3;
            [_actor,"transfer_" + _kind,_source,_dest,_patient] call acme_sked_fnc_request;
            _selection set [2,true];
            _selection set [4,true];
            [{
                params ["_patient","_source","_dest","_kind","_selection"];
                if !(_selection select 4) exitWith {true};
                if (isNull _patient) exitWith {false};
                private _lit = _patient getVariable ["acme_sked_litter",objNull];
                switch (_kind) do {
                    case "cot": {!isNull _dest && {_lit == _dest} && {attachedTo _patient == _dest || {(_patient getVariable ["acme_sked_freeOn",objNull]) isEqualTo _dest}}};
                    case "seat": {!isNull _dest && {objectParent _patient == _dest}};
                    case "rack": {!isNull _dest && {attachedTo _patient == _dest}};
                    // (or already on his own anchor beside it: fn_freeHold.sqf)
                    default {!isNull _lit && {_lit != _source} && {attachedTo _patient == _lit || {(_patient getVariable ["acme_sked_freeOn",objNull]) isEqualTo _lit}}};
                }
            }, {
                // (stopped by a right click or a refusal: that has been said)
                if !((_this select 4) select 4) exitWith {};
                (_this select 4) set [4,false]; ["Patient transferred.",2] call ace_common_fnc_displayTextStructured;
            }, [_patient,_source,_dest,_kind,_selection],15,{
                if !((_this select 4) select 4) exitWith {};
                (_this select 4) set [4,false]; ["Patient transfer could not be confirmed.",3] call ace_common_fnc_displayTextStructured;
            }] call CBA_fnc_waitUntilAndExecute;
        } else {[[_actor,_source,_dest] call acme_sked_fnc_transferHint,2] call ace_common_fnc_displayTextStructured;};
    } else {_selection set [2,true];};
    true
}];
_display setVariable ["acme_transferSelection",[_actor,_source,false,_patient,false,[],-1,"",false]];
private _wheel = _display displayAddEventHandler ["MouseZChanged",{
    private _selection = (_this#0) getVariable ["acme_transferSelection",[]];
    private _preview = _selection param [5,[]];
    if (!(_preview param [2,false]) || {_selection#2}) exitWith {false};
    _preview set [1,["seat","rack"] select (_preview#1 == "seat")];
    _selection set [6,-1];
    // Do not commit a scrolled option until its label has been drawn.
    _selection set [8,true];
    true
}];
["Aim at destination","Cancel"] call ace_interaction_fnc_showMouseHint;
[{
    params ["_args","_handle"];
    _args params ["_actor","_source","_patient","_display","_mouse","_block","_wheel"];
    // Apply the same interruption rules while waiting for the server or mouse-up.
    private _canHold = !isNull _display && {local _actor} && {alive _actor} && {_actor == (call ace_common_fnc_player)}
        && {!(_actor getVariable ["ACE_isUnconscious",false])} && {lifeState _actor != "INCAPACITATED"}
        && {isNull objectParent _actor} && {!visibleMap} && {!dialog};
    private _selection = _display getVariable ["acme_transferSelection",[]];
    if (_canHold && {!(_selection param [2,true])} && {!isNull _source} && {!isNull _patient}
        && {_actor distance _source <= 8} && {(_source getVariable ["acme_sked_patient",objNull]) == _patient}) exitWith {
        if (diag_tickTime > (_selection param [6,-1])) then {
            private _dest = cursorObject;
            if (isNull _dest) then {_dest = cursorTarget};
            private _old = _selection param [5,[]];
            private _kind = [_actor,_source,_dest] call acme_sked_fnc_transferKind;
            private _both = _kind == "rack" && {[_actor,_source,_dest,"seat"] call acme_sked_fnc_transferKind == "seat"};
            if (_both && {_old param [0,objNull] == _dest} && {_old param [1,""] == "seat"}) then {_kind = "seat"};
            // Keep an explicit selection locked if capacity changes while aiming.
            private _lost = _old param [0,objNull] == _dest && {(_old param [1,""]) in ["seat","rack"]} && {_old#1 != _kind};
            private _label = if (_kind == "") then {[_actor,_source,_dest] call acme_sked_fnc_transferHint} else {[_source,_kind] call acme_sked_fnc_transferLabel};
            if (_both) then {_label = _label + " (scroll to switch)"};
            if (_lost) then {_kind = _old#1; _label = "Place unavailable. Aim away to choose again"};
            _selection set [5,[_dest,_kind,_both,_lost]];
            _selection set [6,diag_tickTime + .18];
            if (_label != (_selection param [7,""])) then {
                [_label,"Cancel"] call ace_interaction_fnc_showMouseHint;
                _selection set [7,_label];
            };
            _selection set [8,false];
        };
        if (toLowerANSI gestureState _actor != "acme_transferhold") then {
            _actor switchGesture ["ACME_TransferHold",0,1,false];
        };
    };
    if (_canHold && {_selection param [2,false]} && {
            (_selection param [4,false])
            || {inputMouse 0 > 0} || {inputAction "DefaultAction" > 0}
        }) exitWith {
            if (toLowerANSI gestureState _actor != "acme_transferhold") then {_actor switchGesture ["ACME_TransferHold",0,1,false];};
        };
    if (!isNull _display) then {
        _display setVariable ["acme_transferSelection",nil];
        _display displayRemoveEventHandler ["MouseButtonDown",_mouse];
        _display displayRemoveEventHandler ["MouseZChanged",_wheel];
    };
    [_actor,"DefaultAction",_block] call ace_common_fnc_removeActionEventHandler;
    if (local _actor && {toLowerANSI gestureState _actor == "acme_transferhold"}) then {
        _actor switchGesture ["ACME_DragGripRelease",0,1,false];
    };
    [] call ace_interaction_fnc_hideMouseHint;
    [_handle] call CBA_fnc_removePerFrameHandler;
},0,[_actor,_source,_patient,_display,_mouse,_block,_wheel]] call CBA_fnc_addPerFrameHandler;
