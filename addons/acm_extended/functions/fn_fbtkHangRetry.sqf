/* Bounded retransmission. Unknown outcome never creates a speculative refund. Only when the casualty himself is gone
 * does the kit come back: nothing hangs on him any more, whatever became of the request. */
params ["_m","_token"];
if (isNull _m || {!local _m}) exitWith {};
private _p=_m getVariable ["ACME_fbtkPending",[]];
if (count _p<5 || {(_p select 1)!=_token}) exitWith {};
if (serverTime>((_p select 3) select 6)+2) exitWith {
    private _gone=isNull (_p select 0);
    private _back=[_p select 2,_gone] call ACME_fnc_treatmentSupplyRefund;
    _m setVariable ["ACME_fbtkPending",[]];
    [if (_gone && {_back}) then {"The casualty is gone. The kit was given back."} else {"Collection request timed out. Recheck the line."},3,_m] call ace_common_fnc_displayTextStructured;
};
[_p select 0,"fbtkHang",_p select 3] call ACME_fnc_ownerDispatch;
[{_this call ACME_fnc_fbtkHangRetry;},[_m,_token],1] call CBA_fnc_waitAndExecute;
