// ACME eFAST (dev only): callbackSuccess of the treatment action ACME_ScanChestUltrasound.
// [_medic, _patient, _bodyPart, ...] call ACME_fnc_efastStart
// ACE calls this unscheduled, on the medic's machine, when the "Preparing Ultrasound..." bar has run out. Nothing
// here waits in place: it keeps the medical menu from coming back, puts the weapon away and hands over to a CBA
// wait that starts the scan (ACME_fnc_efastBegin) once
//   - the medic's own roll theatre has played out (the action has ACM_rollToBack = 1, so the mod plays
//     ACME_fnc_rollProviderStart on him from the start of the bar; it is left to finish, not cut),
//   - his weapon is away,
//   - the casualty lies on his back, in the mod's flat rest, and has stopped moving (the mod rolls him for the same
//     ACM_rollToBack; the chest is measured once at the start and must be at rest then).
// After 6 s it waits no longer: the scan starts if the casualty is on his back by then, and is called off with a
// message if not. Until the scan begins both units are checked every frame.
disableSerialization;
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_bodyPart", ""]];

if (!hasInterface) exitWith {};
if (isNil "ACME_EFAST_canAct") exitWith {};
if (ACME_EFAST_on || {ACME_EFAST_live} || {ACME_EFAST_pending}) exitWith {};
// the scan is the local player's own: it takes his camera and his mouse
private _me = if (isNil "ACME_fnc_controlledProvider") then {missionNamespace getVariable ["ACE_player", player]} else {call ACME_fnc_controlledProvider};
if (isNull _me) then {_me = player;};
if (isNull _medic || {_medic isNotEqualTo _me}) exitWith {};
if !([_medic] call ACME_EFAST_canAct) exitWith {};
// (the action's condition hides it then; he may have raised the bag while the bar ran)
if ([_medic] call ACME_EFAST_handsBusy) exitWith {
    ["Free both hands first: lower the IV bag or release direct pressure.", _medic] call ACME_EFAST_say;
};
if (isNull _patient || {!alive _patient} || {!([_patient] call ACME_EFAST_casFree)} || {!([_patient] call ACME_EFAST_lying)}) exitWith {
    ["The casualty cannot be scanned right now.", _medic] call ACME_EFAST_say;
};
private _by = _patient getVariable ["ACME_EFAST_scannedBy", objNull];
if (!isNull _by && {alive _by} && {_by isNotEqualTo _medic}) exitWith {
    ["Someone else is scanning this casualty.", _medic] call ACME_EFAST_say;
};

// The scan brings its own window. ACE would reopen the medical menu after the treatment (its "reopen" pending);
// the mod's own mini-games stop that the same way (fn_ivMinigameOpen.sqf, fn_chestSealOpen.sqf).
ace_medical_gui_pendingReopen = false;
private _menu = findDisplay 38580;
if (!isNull _menu) then {_menu closeDisplay 2;};

ACME_EFAST_pending = true;
ACME_EFAST_pendingId = ACME_EFAST_pendingId + 1;
ACME_EFAST_pendMed = _medic; ACME_EFAST_pendCas = _patient;
// the casualty is spoken for from here on (public: other medics' action goes away)
[_patient, _medic] call ACME_EFAST_claim;

// the weapon away now, where he is, the way CPR does it (fnc_beginCPR.sqf): the wait below gives it the time
ACME_EFAST_weapon0 = currentWeapon _medic;
private _armed = ACME_EFAST_weapon0 != "";
if (_armed && {!isNil "ace_weaponselect_fnc_putWeaponAway"}) then {[_medic] call ace_weaponselect_fnc_putWeaponAway;};

if (ACME_EFAST_debug) then {
    (format ["start|medic %1|casualty %2|his animation %3|ACE unconscious %4|chest up %5|medic armed %6|medic's pose owner %7", _medic, _patient, animationState _patient,
        _patient getVariable ["ACE_isUnconscious", false], ([_patient] call ACME_EFAST_supine) call ACME_EFAST_r2, _armed,
        (_medic getVariable ["ACME_treatmentPoseState", []]) param [1, "none"]]) call ACME_EFAST_log;
};

// [start time, the chest's last place, at rest since, asked to lie flat at, a window closed at, this start's number, armed]
private _w = [CBA_missionTime, [], CBA_missionTime, -1, -1, ACME_EFAST_pendingId, _armed];

[{
    params ["_medic", "_patient", "_w"];
    // called off, or someone is gone or can no longer act: the statement below sorts it out
    if (!ACME_EFAST_pending || {(_w select 5) != ACME_EFAST_pendingId}) exitWith {true};
    if (!([_medic] call ACME_EFAST_canAct) || {isNull _patient} || {!alive _patient}
        || {!([_patient] call ACME_EFAST_casFree)} || {!([_patient] call ACME_EFAST_lying)}) exitWith {true};
    private _now = CBA_missionTime;
    private _el = _now - (_w select 0);
    if (_el > 6) exitWith {true};

    // A window in the way. The medical menu takes a frame or more to go, and it can come back although it was told
    // not to (fnc_beginCPR.sqf found the same and closes it in its first second): closed once, then waited out.
    if (dialog) exitWith {
        if (_el > 0.3 && {(_w select 4) < 0}) then {
            _w set [4, _now];
            ace_medical_gui_pendingReopen = false;
            closeDialog 0;
        };
        false
    };
    // the medic's roll theatre plays out; a pose owner that still holds him after 3.5 s is retired at the begin
    if (_el < 3.5 && {(_medic getVariable ["ACME_rollProviderActive", false]) || {(_medic getVariable ["ACME_treatmentPoseState", []]) isNotEqualTo []}}) exitWith {false};
    // the weapon on its way to his back (CPR allows 0.9 s for it before its first step)
    if ((_w select 6) && {_el < 0.9 || {_el < 2 && {currentWeapon _medic != ""}}}) exitWith {false};

    // the casualty: at rest for 0.3 s (the chest's own bone, 2 mm)
    private _p = _patient modelToWorldVisualWorld (_patient selectionPosition "spine3");
    if ((_w select 1) isEqualTo [] || {(_p distance (_w select 1)) > 0.002}) then {_w set [2, _now];};
    _w set [1, _p];
    private _still = (_now - (_w select 2)) >= 0.3;
    // An unconscious casualty belongs in the mod's flat rest. The mod's roll ends in the game's own lying pose
    // (ainjppnemstpsnonwrfldnon); from there, or from wherever he still is after 2.5 s, he is laid flat once.
    if (_patient getVariable ["ACE_isUnconscious", false]) then {
        private _as = toLowerANSI animationState _patient;
        if (_as != toLowerANSI (missionNamespace getVariable ["ACME_uncon_faceUp", "ACM_LyingState"]) && {(_w select 3) < 0}) then {
            if (_el >= 2.5 || {_still && {_as == "ainjppnemstpsnonwrfldnon"}}) then {
                // (refused by the mod's arbiter: asked again every frame; after 4 s the plain event)
                if ([_patient, _medic, _el >= 4] call ACME_EFAST_layFlat) then {
                    _w set [3, _now];
                    if (ACME_EFAST_debug) then {(format ["start|casualty laid flat from %1 after %2 s", _as, _el call ACME_EFAST_r2]) call ACME_EFAST_log;};
                };
            };
            _still = false;      // not there yet: either just asked, or the mod is still rolling him
        };
    };
    // half a second for the flat rest to arrive, on every machine
    if ((_w select 3) >= 0 && {(_now - (_w select 3)) < 0.5}) exitWith {false};
    if (!_still) exitWith {false};
    // on his back (still on his side: wait, to the time limit)
    ([_patient] call ACME_EFAST_supine) >= 0.8
}, {
    params ["_medic", "_patient", "_w"];
    // called off meanwhile (ACME_fnc_efastStop), or a newer start owns the wait
    if (!ACME_EFAST_pending || {(_w select 5) != ACME_EFAST_pendingId}) exitWith {};
    ACME_EFAST_pending = false;
    ACME_EFAST_pendMed = objNull; ACME_EFAST_pendCas = objNull;
    if !([_medic] call ACME_EFAST_canAct) exitWith {[_patient, _medic, "", "the medic cannot act"] call ACME_EFAST_startAbort;};
    if (isNull _patient || {!alive _patient} || {!([_patient] call ACME_EFAST_casFree)} || {!([_patient] call ACME_EFAST_lying)}) exitWith {
        [_patient, _medic, "The casualty cannot be scanned right now.", "the casualty is gone, moved or up"] call ACME_EFAST_startAbort;
    };
    if (dialog) exitWith {[_patient, _medic, "The scan could not start: another window is open.", "a window stayed open"] call ACME_EFAST_startAbort;};
    if (([_patient] call ACME_EFAST_supine) < 0.8) exitWith {
        [_patient, _medic, "The casualty must be lying face up for the scan.", "the casualty is not on his back"] call ACME_EFAST_startAbort;
    };
    if (ACME_EFAST_debug) then {
        (format ["start|ready after %1 s|casualty animation %2|chest up %3", (CBA_missionTime - (_w select 0)) call ACME_EFAST_r2, animationState _patient,
            ([_patient] call ACME_EFAST_supine) call ACME_EFAST_r2]) call ACME_EFAST_log;
    };
    [_medic, _patient] call ACME_fnc_efastBegin;
}, [_medic, _patient, _w]] call CBA_fnc_waitUntilAndExecute;
