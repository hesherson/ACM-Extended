/* Release any shared vial-source lease owned by this client. */
params [["_medic", objNull, [objNull]]];
if (isNull _medic) exitWith {false};
private _accepted = missionNamespace getVariable ["ACME_vialLeaseAccepted", []];
private _pending = missionNamespace getVariable ["ACME_vialLeasePending", []];
// Forgotten here before the owner is told. When the casualty belongs to this machine the answer comes at once, inside the
// call below: with the old token still written down it was taken for a renewal, the list was filled again, that claimed
// the vials anew, and so on. The Narc Box stood still for 36 s on the way back from the casualty's inventory.
missionNamespace setVariable ["ACME_vialLeaseAccepted", []];
missionNamespace setVariable ["ACME_vialLeasePending", []];
missionNamespace setVariable ["ACME_vialLeaseRenewAt", 0];
{
    if (_x isEqualType [] && {count _x >= 2}) then {
        _x params ["_holder","_token"];
        if (!isNull _holder && {_token != ""}) then {[_holder,"vialLease",[_medic,"release",_token]] call ACME_fnc_ownerDispatch;};
    };
} forEach [_accepted, _pending];
true
