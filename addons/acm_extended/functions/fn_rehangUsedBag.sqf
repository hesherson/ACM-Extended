// Both fluid pickers reference the same returned bag until this request reserves it.
params ["_usedId", "_lineContext"];
if ((missionNamespace getVariable ["ACME_piggybackPending",[]]) isNotEqualTo []) exitWith {
    [_usedId] call ACME_fnc_piggybackStageUsed;
};
private _target2=missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Target",objNull];
private _bp2=missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart",""];
private _iv2=missionNamespace getVariable ["ACM_circulation_TransfusionMenu_SelectIV",true];
private _site2=missionNamespace getVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",-1];
if (isNull _target2 || {_bp2==""} || {_site2<0}) exitWith {["Select an access site to hang the used bag on.",3,ACE_player,13] call ace_common_fnc_displayTextStructured;};
if (_target2 getVariable ["ACME_persistenceFrozen",false]) exitWith {};
private _used=ACE_player getVariable ["ACME_usedBags",[]]; private _ui=_used findIf {(_x param [0,""])==_usedId}; if (_ui<0) exitWith {};
private _record=+(_used select _ui);
private _recipient = [_record] call ACME_fnc_usedBloodRecipient;
if (_recipient isNotEqualTo [] && {(_recipient select 0) != ([_target2] call ACME_fnc_bloodRecipientKey)}) exitWith {[ACE_player,"This blood belongs to " + (_recipient select 1) + "."] call ACME_fnc_clinicalNotice;};
if ([_record,"used","expired"] call ACME_fnc_bloodUseRow) exitWith {[ACE_player,"This blood has expired and remains in your used-bag inventory for disposal."] call ACME_fnc_clinicalNotice;};
if ((_record param [9, ""]) isEqualTo "bagOnly" && {_lineContext isEqualTo []}) exitWith {
    [ACE_player,"Select an installed empty IV line for this bag. It has no tubing of its own."] call ACME_fnc_clinicalNotice;
};
// Reserve locally before the network round-trip. A rejected owner transaction restores this exact record.
_used deleteAt _ui; ACE_player setVariable ["ACME_usedBags",_used,true];
private _requestId=format ["rehang:%1:%2:%3",clientOwner,diag_frameNo,floor(diag_tickTime*1000)];
private _pending=uiNamespace getVariable ["ACME_usedRehangPending",createHashMap]; _pending set [_requestId,_record]; uiNamespace setVariable ["ACME_usedRehangPending",_pending]; uiNamespace setVariable ["ACME_usedRowSig","__force__"];
private _contexts = uiNamespace getVariable ["ACME_usedRehangContext",createHashMap];
_contexts set [_requestId,[ACE_player,_target2,_usedId]];
uiNamespace setVariable ["ACME_usedRehangContext",_contexts];
private _warmer=false;
private _args = [_target2,ACE_player,_bp2,_iv2,_site2,_usedId,_record,[_target2] call ACME_fnc_clinicalEpoch,_requestId,_warmer,serverTime];
if (_lineContext isNotEqualTo []) then {_args pushBack (_lineContext select 4);};
[_target2,"rehangUsedBag",_args] call ACME_fnc_ownerDispatch;
// The casualty's machine may be gone with the request, and then nobody answers. It refuses a request older than 10 s
// (ACME_fnc_rehangUsedBagCommit), so after 45 s without an answer the bag was not hung, unless his receipt says otherwise.
[{
    params ["_patient","_requestId","_usedId","_record","_part"];
    if !(_requestId in (uiNamespace getVariable ["ACME_usedRehangPending",createHashMap])) exitWith {};
    private _answer = if (isNull _patient) then {[]} else {
        (_patient getVariable ["ACME_usedRehangReceipts",createHashMap]) getOrDefault [_requestId,[]]
    };
    if (_answer isEqualTo []) then {
        _answer = [_patient,_requestId,false,_usedId,_record,_part,"The bag was not hung in time. Try again.",""];
    };
    _answer call ACME_fnc_rehangUsedBagResult;
},[_target2,_requestId,_usedId,_record,_bp2],45] call CBA_fnc_waitAndExecute;
