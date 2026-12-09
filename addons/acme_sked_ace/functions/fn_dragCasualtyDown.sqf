// Used both to offer the drag and to keep it active while the casualty is attached.
params ["_patient"];
private _life = lifeState _patient;
!(_life in ["HEALTHY","INJURED"])
|| {_patient getVariable ["ACM_core_Lying_State",false]}
|| {_life == "INJURED" && {stance _patient == "PRONE" || {
    toLowerANSI animationState _patient in ["acme_drag_rest","acme_drag_limp","acme_drag_trail_left","acme_drag_trail_right"]
}}}
