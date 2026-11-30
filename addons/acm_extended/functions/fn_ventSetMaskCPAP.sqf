/* Stale commands from the retired patient mask action must not change a circuit. */
params ["_patient", "_medic", "_custody", "_epoch", "_deadline", ["_request", []]];
if (!isNull _medic && {_request isNotEqualTo []}) then {
    [_medic, "ventMaskApplyReply", [_medic, _request, false]] call ACME_fnc_ownerDispatch;
};
false
