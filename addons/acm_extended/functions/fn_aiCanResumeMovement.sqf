// Used both before a wake transition and while a treated AI waits for its pose to be free.
params ["_patient"];
alive _patient && {local _patient} && {!([_patient] call ace_common_fnc_isPlayer)}
    && {!(_patient getVariable ["ACME_trainingCrouchOnly", false])}
    && {_patient checkAIFeature "MOVE"} && {_patient checkAIFeature "ANIM"}
    && {!(_patient getVariable ["ACME_clinicalRestoring", false])}
    && {isNull objectParent _patient} && {(isNull attachedTo _patient && {isNull (_patient getVariable ["acme_sked_litter",objNull])})}
    && {isNull (_patient getVariable ["acme_sked_litter", objNull])} && {!(_patient getVariable ["acme_sked_stowed", false])}
    && {!(_patient call ace_common_fnc_isBeingDragged)} && {!(_patient call ace_common_fnc_isBeingCarried)}
    && {!(_patient getVariable ["ace_captives_isHandcuffed", false])} && {!(_patient getVariable ["ace_captives_isSurrendering", false])}
    && {(_patient getVariable ["ACME_hpmk_state", ""]) == ""}
    && {!(_patient getVariable ["ACM_airway_RecoveryPosition_State", false])} && {!(_patient getVariable ["ACME_headElevated", false])}
    && {((_patient getVariable ["ACME_patientAnimLock", []]) param [4,-1]) <= serverTime}
    && {((_patient getVariable ["ACME_wakeVisualToken", []]) param [1,-1]) <= serverTime}
    && {!(_patient getVariable ["ACME_AAJT_zone3", false])} && {!(_patient getVariable ["ACME_obtunded", false])}
    && {(_patient getVariable ["ACME_lido_seizureState", ""]) == ""}
    && {!(_patient getVariable ["ACME_vent_connected", false])}
    && {!([_patient] call ACME_fnc_chestAccessManeuverActive)}
    && {[_patient, true] call ACM_core_fnc_canWake}
