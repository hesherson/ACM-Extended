// Server-owned, two-piece NAR pole. The moving head is the stand, so IV
// ownership, hook identities and attached lines survive height changes.
params ["_litter","_op",["_actor",objNull],["_other",objNull],["_adjust",[]]];
if (!isServer || {isNull _litter} || {!(typeOf _litter in ["ACME_Talon_Open","ACME_Talon_Occupied"])}) exitWith {};
private _head = _litter getVariable ["acme_talon_pole",objNull];
private _post = _litter getVariable ["acme_talon_post",objNull];
// ("restore" [step]: by the server itself, on the litter that is made again after a ride in a seat, fn_srvRestore.sqf)
if (!(_op in ["swap","transport","restore"]) && {isNull _actor || {[_actor,_litter] call acme_sked_fnc_reach > 3}
    || {_litter getVariable ["acme_talon_busy",false]} || {isObjectHidden _litter}
    || {_other isNotEqualTo _head}}) exitWith {};
if (_op == "poleDetach") exitWith {
    if (isNull _head) exitWith {};
    if (!isNil "ACME_ivStand_hung" && {!(["removeMast",[_head,_actor]] call ACME_fnc_ivStandServer)}) exitWith {};
    _litter setVariable ["acme_talon_pole",nil,true];
    _litter setVariable ["acme_talon_post",nil,true];
    deleteVehicle _post;
    deleteVehicle _head;
};
if (_op == "swap") then {
    if (!isNull _head && {typeOf _other in ["ACME_Talon_Open","ACME_Talon_Occupied"]}) then {
        _litter setVariable ["acme_talon_pole",nil,true];
        _litter setVariable ["acme_talon_post",nil,true];
        _litter = _other;
    } else {_head = objNull};
};
if (_op in ["poleAttach","restore"] && {isNull _head}) then {
    _post = createVehicle ["ACME_Talon_IVPost",getPosATL _litter,[],0,"CAN_COLLIDE"];
    _head = createVehicle ["ACME_Talon_IVPole",getPosATL _litter,[],0,"CAN_COLLIDE"];
    if (isNull _post || {isNull _head}) then {deleteVehicle _post; deleteVehicle _head};
    if (!isNull _head) then {
        _head setVariable ["acme_talon_stagedKeys",[0,1] apply {format ["ACME_ivStandStaged_%1_%2",netId _head,_x]}];
        _head addEventHandler ["Deleted",{
            {[_x] call CBA_fnc_removeGlobalEventJIP} forEach ((_this#0) getVariable ["acme_talon_stagedKeys",[]]);
        }];
    };
};
if (isNull _head || {isNull _post}) exitWith {};
private _socket = [.26695,0,.14465];
if (_op in ["poleAttach","swap","transport","restore"]) then {
    [_post,_litter,_socket] call acme_sked_fnc_attachInLitterFrame;
};
if (_op in ["poleAttach","swap","restore"]) then {
    _litter setVariable ["acme_talon_post",_post,true];
    _litter setVariable ["acme_talon_pole",_head,true];
    if !(_litter getVariable ["acme_talon_poleCleanup",false]) then {
        _litter setVariable ["acme_talon_poleCleanup",true];
        _litter addEventHandler ["Deleted",{
            params ["_old"];
            deleteVehicle (_old getVariable ["acme_talon_post",objNull]);
            deleteVehicle (_old getVariable ["acme_talon_pole",objNull]);
        }];
    };
};
// Half inches above the minimum. A preview moves the same head and hooks.
// Keep the committed value separate so an interrupted adjustment can unwind.
private _step = _head getVariable ["acme_talon_step",27];
private _preset = ["poleLow","poleMid","poleHigh"] find _op;
if (_preset >= 0) then {_step = [0,13,27] select _preset};
if (_op == "restore") then {_step = (_adjust param [0,27]) max 0 min 27};
private _preview = _op == "poleHeight";
if (_preview) then {
    _adjust params [["_mode","",[""]],["_wanted",-1,[0]],["_start",-1,[0]]];
    private _owner = _head getVariable ["acme_poleEditor",objNull];
    if (!(_mode in ["preview","commit","cancel"]) || {!finite _wanted} || {_wanted < 0 || {_wanted > 27}}
        || {_start != _step} || {!isNull _owner && {_actor != _owner}}) exitWith {_step = -1};
    if (_mode != "cancel") then {_step = round _wanted};
    _preview = _mode == "preview";
    if (_preview) then {
        _head setVariable ["acme_poleDeadline",diag_tickTime + 6];
        if (isNull _owner) then {
            _head setVariable ["acme_poleEditor",_actor,true];
            [{
                params ["_head","_actor"];
                isNull _head || {isNull _actor} || {(_head getVariable ["acme_poleEditor",objNull]) != _actor}
                    || {diag_tickTime > (_head getVariable ["acme_poleDeadline",0])}
            },{
                params ["_head","_actor"];
                if (isNull _head || {(_head getVariable ["acme_poleEditor",objNull]) != _actor}) exitWith {};
                private _current = (_head getVariable ["acme_talon_mount",[]]) param [0,objNull];
                if (!isNull _current && {(_current getVariable ["acme_talon_pole",objNull]) == _head}) then {
                    [_current,"transport"] call acme_sked_fnc_talonPole;
                };
            },[_head,_actor]] call CBA_fnc_waitUntilAndExecute;
        };
    };
};
if (_step < 0) exitWith {};
if (!_preview) then {
    _head setVariable ["acme_poleEditor",nil,true];
    _head setVariable ["acme_talon_step",_step,true];
    _head setVariable ["acme_talon_level",[0,13,27] find _step,true];
};
private _height = .4699 + .0127 * _step;
private _seat = _socket vectorAdd [0,0,_height];
if (_op == "poleHeight" && {(_head getVariable ["acme_talon_mount",[]]) isEqualTo [_litter,_seat]}) exitWith {};
[_head,_litter,_seat] call acme_sked_fnc_attachInLitterFrame;
_head setVariable ["acme_talon_mount",[_litter,_seat],true];
