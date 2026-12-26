// A treatment or transport pose owns the body until every applicable hold ends.
params ["_patient"];
private _bagger = _patient getVariable ["ACM_breathing_BVM_Medic",objNull];
!isNull objectParent _patient
    || {!isNull (_patient getVariable ["acme_drag_by",objNull])}
    || {!isNull (_patient getVariable ["acme_sked_litter",objNull])}
    || {_patient getVariable ["ace_dragging_isDragged",false]}
    || {_patient getVariable ["ace_dragging_isCarried",false]}
    || {alive (_patient getVariable ["ACM_circulation_CPR_Medic",objNull])}
    || {alive (_patient getVariable ["ace_medical_CPR_provider",objNull])}
    || {_bagger isNotEqualTo _patient && {alive _bagger}}
    // v1.4.1.2: wrapped in the HPMK he keeps the shell's pose; the seizure plays no motion on him (fn_hpmkPose.sqf)
    || {(_patient getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]}
