/* Recheck the actual operator, their own inventory and the server switch.
   The eFAST chest training option cannot lower the IV requirement. */
params ["_display"];
private _medic = _display getVariable ["ACME_IV_Medic",objNull];
!isNull _medic && {alive _medic} && {local _medic}
    && {_medic isEqualTo (uiNamespace getVariable ["ACME_IV_Medic",objNull])}
    && {_medic isEqualTo (call ACME_fnc_controlledProvider)}
    && {missionNamespace getVariable ["ACME_allowUltrasound",true]}
    && {isClass (configFile >> "CfgPatches" >> "acme_efast")}
    // ACE can temporarily raise a Medic's effective training inside a medical
    // vehicle or facility. This instrument also requires the actual Doctor class.
    && {(_medic getVariable ["ace_medical_medicClass",0]) isEqualTo 2}
    && {!isNil "ace_medical_treatment_fnc_isMedic"}
    && {[_medic,2] call ace_medical_treatment_fnc_isMedic}
    && {([_medic,"ACME_HandheldUltrasound",false] call ACME_fnc_itemCount) > 0}
