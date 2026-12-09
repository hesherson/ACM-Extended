// Reserve or release the companion hook for a Y set or a pole-mounted blood bag.
params ["_stand","_need",["_probe",false],["_slot",0]];
if (_stand isKindOf "Land_IntravenStand_01_base_F") exitWith {
    private _indices = _stand getVariable ["ACME_ivStand_hookIndices",[0,1]];
    if (!_need) exitWith {
        if (!_probe && {isServer} && {_indices isEqualTo [_slot]}) then {
            _stand setVariable ["ACME_ivStand_hookIndices",[0,1],true];
        };
        true
    };
    if (_indices isEqualTo [_slot]) exitWith {true};
    if !((1-_slot) in ([_stand] call ACME_fnc_ivStandFreeSlots)) exitWith {false};
    if (!_probe && {isServer}) then {_stand setVariable ["ACME_ivStand_hookIndices",[_slot],true]};
    true
};
if !(_stand isKindOf "ACME_IVCarabiner") exitWith {true};
if (!isServer && {!_probe}) exitWith {false};
private _mate = _stand getVariable ["ACME_ivRigMate",objNull];
if (!_need && {_probe}) exitWith {true};
if (!_need) exitWith {
    if (!isNull _mate && {(_mate getVariable ["ACME_ivRigPrimary",objNull]) isEqualTo _stand}) then {
        _mate setVariable ["ACME_ivRigPrimary",nil,true];
        _mate setVariable ["ACME_ivStand_hookIndices",[0],true];
    };
    _stand setVariable ["ACME_ivRigMate",nil,true];
    true
};
if (!isNull _mate) exitWith {true};
private _root = _stand getVariable ["ACME_ivRigRoot",objNull];
private _nodes = _root getVariable ["ACME_ivRigNodes",[]];
private _i = _nodes find _stand;
if (_i < 1) exitWith {false};
private _index = [_i+1,_i-1] findIf {
    private _node = _nodes param [_x,objNull];
    _node isKindOf "ACME_IVCarabiner" && {isNull (_node getVariable ["ACME_ivRigPrimary",objNull])}
    && {isNull (_node getVariable ["ACME_ivRigMate",objNull])}
    && {isNull ((_node getVariable ["ACME_ivStand_slots",[objNull]])#0)}
    && {((_node getVariable ["ACME_ivStand_staged",[[]]])#0) isEqualTo []}
};
if (_index < 0) exitWith {false};
if (_probe) exitWith {true};
_mate = _nodes select ([_i+1,_i-1] select _index);
_mate setVariable ["ACME_ivStand_hookIndices",[],true];
_mate setVariable ["ACME_ivRigPrimary",_stand,true];
_stand setVariable ["ACME_ivRigMate",_mate,true];
true
