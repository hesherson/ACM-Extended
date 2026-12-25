/* Ensure this client owns the short lease for a shared vial source. Returns true only after owner acknowledgement. */
params [["_medic", objNull, [objNull]], ["_holder", objNull, [objNull]]];
if (isNull _medic || {isNull _holder}) exitWith {false};
if (_holder isEqualTo _medic) exitWith {true};
if (!local _medic) exitWith {false};

private _accepted = missionNamespace getVariable ["ACME_vialLeaseAccepted", []];
if (_accepted isEqualType [] && {count _accepted >= 3}) then {
    _accepted params ["_oldHolder","_oldToken","_oldUntil"];
    if (_oldHolder isEqualTo _holder && {_oldToken != ""} && {_oldUntil > serverTime}) then {
        private _nextRenew = missionNamespace getVariable ["ACME_vialLeaseRenewAt", 0];
        if (diag_tickTime >= _nextRenew) then {
            missionNamespace setVariable ["ACME_vialLeaseRenewAt", diag_tickTime + 1.5];
            [_holder,"vialLease",[_medic,"claim",_oldToken]] call ACME_fnc_ownerDispatch;
        };
        true
    } else {
        // (forgotten before the owner is told: he may answer at once, see ACME_fnc_vialLeaseRelease)
        missionNamespace setVariable ["ACME_vialLeaseAccepted", []];
        if (!isNull _oldHolder && {_oldToken != ""}) then {
            [_oldHolder,"vialLease",[_medic,"release",_oldToken]] call ACME_fnc_ownerDispatch;
        };
        false
    };
} else {
    private _pending = missionNamespace getVariable ["ACME_vialLeasePending", []];
    // While awaiting the owner, retain this request token. A nested exitWith here used to leave only
    // the inner block and then send a replacement claim on every stock refresh.
    if (_pending isEqualType [] && {count _pending >= 3}
        && {(_pending select 0) isEqualTo _holder}
        && {diag_tickTime - (_pending select 2) < 1.5}) exitWith {false};
    private _refused = missionNamespace getVariable ["ACME_vialLeaseRefused", []];
    if (count _refused == 2 && {(_refused select 0) isEqualTo _holder} && {diag_tickTime < (_refused select 1)}) exitWith {false};
    if (_pending isEqualType [] && {count _pending >= 3}) then {
        _pending params ["_pendingHolder","_pendingToken","_sentAt"];
        missionNamespace setVariable ["ACME_vialLeasePending", []];
        if (!isNull _pendingHolder && {_pendingToken != ""}) then {
            [_pendingHolder,"vialLease",[_medic,"release",_pendingToken]] call ACME_fnc_ownerDispatch;
        };
    };
    private _token = format ["%1:%2:%3", clientOwner, netId _holder, floor (diag_tickTime * 1000)];
    missionNamespace setVariable ["ACME_vialLeasePending", [_holder,_token,diag_tickTime]];
    [_holder,"vialLease",[_medic,"claim",_token]] call ACME_fnc_ownerDispatch;
    // A casualty on this machine has answered by now. "Not yet" here emptied the list that his answer had just filled.
    private _now = missionNamespace getVariable ["ACME_vialLeaseAccepted", []];
    count _now >= 2 && {(_now select 0) isEqualTo _holder} && {(_now select 1) == _token}
};
