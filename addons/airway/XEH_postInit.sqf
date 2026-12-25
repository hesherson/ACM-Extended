#include "script_component.hpp"

[QGVAR(handleAirway), LINKFUNC(handleAirway)] call CBA_fnc_addEventHandler;
[QGVAR(handleAirwayCollapse), LINKFUNC(handleAirwayCollapse)] call CBA_fnc_addEventHandler;
[QGVAR(handleAirwayObstruction_Vomit), LINKFUNC(handleAirwayObstruction_Vomit)] call CBA_fnc_addEventHandler;
[QGVAR(handleAirwayObstruction_Blood), LINKFUNC(handleAirwayObstruction_Blood)] call CBA_fnc_addEventHandler;

[QGVAR(handleRecoveryPosition), LINKFUNC(handleRecoveryPosition)] call CBA_fnc_addEventHandler;
// Fixed native owner endpoint; no dynamic function or arbitrary variable transport.
[QGVAR(setRecoveryPosition), LINKFUNC(setRecoveryPosition)] call CBA_fnc_addEventHandler;

// ACE may settle a ragdoll after the treatment packet, independently on each viewer.
// Repair only a remote casualty in a default unconscious pose. The patient owner
// still arbitrates wake, roll, transport and treatment interruptions.
if (hasInterface && {isMultiplayer} && {isNil QGVAR(recoveryObserverPFH)}) then {
    GVAR(recoveryObserverPFH) = [{
        private _view = cameraOn;
        if (isNull _view) exitWith {};
        {
            if (!local _x && {_x getVariable [QGVAR(RecoveryPosition_State), false]}
                && {_x getVariable ["ACME_recoveryPresentation", true]}
                && {alive _x} && {IS_UNCONSCIOUS(_x)}
                && {(isNull attachedTo _x && {isNull (_x getVariable ["acme_sked_litter",objNull])})} && {isNull objectParent _x}
                && {!([_x] call ACME_fnc_patientAnimHeld)}) then {
                private _pose = toLowerANSI animationState _x;
                if (_pose == "acm_lyingstate" || {(_pose find "ace_medical_engine_uncon_anim_") == 0}) then {
                    _x switchMove ["ACM_RecoveryPosition", 0, 1, false];
                };
            };
        } forEach (_view nearEntities ["CAManBase", 150]);
    }, 1] call CBA_fnc_addPerFrameHandler;
};

// B220: catch native/third-party rolls as well as ACME's arbiter. State changes
// in an animation chain are observed immediately, without an all-unit polling loop.
if (isNil QGVAR(recoveryRollEH)) then {
    GVAR(recoveryRollEH) = ["CAManBase", "AnimStateChanged", {
        params ["_patient", "_animation"];
        if (!local _patient || {!alive _patient}) exitWith {};
        private _anim = toLowerANSI _animation;
        if ((_anim find "rolltofront") < 0 && {(_anim find "rolltoback") < 0}) exitWith {};
        [objNull, _patient, false, true, "interrupt"] call FUNC(setRecoveryPosition);
    }] call CBA_fnc_addClassEventHandler;
};

[QGVAR(handleSuctionLocal), LINKFUNC(handleSuctionLocal)] call CBA_fnc_addEventHandler;
[QGVAR(setAirwayCheckedTime), {
    params [["_patient", objNull, [objNull]]];
    if (isNull _patient || {!local _patient}) exitWith {};
    _patient setVariable [QGVAR(AirwayChecked_Time), CBA_missionTime, true];
    _patient setVariable ["ACME_airwayCheckedServer", serverTime, true];
}] call CBA_fnc_addEventHandler;

["ace_unconscious", LINKFUNC(onUnconscious)] call CBA_fnc_addEventHandler;

// The provider left the game in the middle of a surgical airway (ACME_fnc_registerAirwayConflictRuntime, server).
[QGVAR(surgicalAirwayAbandoned), {
    params ["_patient"];
    if !(_patient getVariable [QGVAR(SurgicalAirway_InProgress), false]) exitWith {};
    _patient setVariable [QGVAR(SurgicalAirway_InProgress), false, true];
    if (_patient getVariable [QGVAR(SurgicalAirway_State), false]) exitWith {[_patient] call FUNC(surgicalAirwayStrapWatch);};
    // No tube in him yet: as when he calls it off himself, the cuts become wounds that show and can be bandaged. Before,
    // they bled on unseen, and nobody could stop it.
    for "_i" from 1 to (_patient getVariable [QGVAR(SurgicalAirway_IncisionCount), 0]) do {
        [QACEGVAR(medical,woundReceived), [_patient, [[0.11, "Head", 0.11]], objNull, "incision"], _patient] call CBA_fnc_targetEvent;
    };
    _patient setVariable [QGVAR(SurgicalAirway_Progress), 0, true];
    _patient setVariable [QGVAR(SurgicalAirway_Incision), false, true];
    _patient setVariable [QGVAR(SurgicalAirway_IncisionCount), 0, true];
    _patient setVariable [QGVAR(SurgicalAirway_IncisionSeverity), 0, true];
}] call CBA_fnc_addEventHandler;
[QGVAR(surgicalAirwayStrapWatch), LINKFUNC(surgicalAirwayStrapWatch)] call CBA_fnc_addEventHandler;
