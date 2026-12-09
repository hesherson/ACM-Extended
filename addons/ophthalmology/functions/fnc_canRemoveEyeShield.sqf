#include "..\script_component.hpp"
/*
 * Author: mavis
 * Condition for the Remove Eye Shield action: the patient wears one of ACME's eye shields.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * Can remove <BOOL>
 *
 * Public: No
 */
params ["_medic", "_patient"];
!isNull _patient && {(hmd _patient) in ["ACME_EyeCover_Left","ACME_EyeCover_Right","ACME_EyeCover"]}
