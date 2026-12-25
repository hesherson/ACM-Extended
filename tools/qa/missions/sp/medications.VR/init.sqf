/* Medication test, single player. Tag MED.
   block.sqf names the blocks. Each block has its own file and its own time limit in real seconds.
   A item actions, B filled syringes through the ACE actions, C Narc Box into a line, D Narc Box into muscle,
   E fluids and blood, F infusions, G errors with items and syringes, H errors with blood, mixing and reversal, I what the player sees after a dose, J breath sounds and training casualties, K a plain syringe on its way into the Narc Box, L many pushes from the Narc Box.
   All times in the VIT lines are CBA_missionTime (game time). setAccTime makes the waiting short. */
if (!hasInterface) exitWith {};
call compile preprocessFileLineNumbers "lib.sqf";
call compile preprocessFileLineNumbers "box.sqf";

private _names = [
    "ace_medical_treatment_fnc_treatment", "ace_medical_treatment_fnc_canTreatCached", "ace_medical_treatment_fnc_ivBag",
    "ace_medical_fnc_adjustPainLevel", "ace_medical_fnc_setUnconscious", "ace_medical_fnc_addDamageToUnit",
    "ace_medical_status_fnc_getBloodPressure", "ace_common_fnc_progressBar",
    "ACM_circulation_fnc_hasIV", "ACM_circulation_fnc_hasIO", "ACM_circulation_fnc_Syringe_Inject",
    "ACM_circulation_fnc_openTransfusionMenu", "ACM_circulation_fnc_TransfusionMenu_AddBag",
    "ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory", "ACM_circulation_fnc_isBloodTypeCompatible",
    "ACME_fnc_ownerDispatch", "ACME_fnc_medicationCountCompat", "ACME_fnc_salineFlush", "ACME_fnc_rhythmToggle",
    "ACME_fnc_rhythmGet", "ACME_fnc_skMedicationSelect", "ACME_fnc_skCompoundDraw", "ACME_fnc_skCompoundSave",
    "ACME_fnc_skPageNavigate", "ACME_fnc_skStoreEnsureIds", "ACME_fnc_skSelectStored", "ACME_fnc_skToggleRoute",
    "ACME_fnc_skBuildHotspots", "ACME_fnc_skSiteGeometry", "ACME_fnc_skIMGeometry", "ACME_fnc_skSiteClick",
    "ACME_fnc_skBodyActionClick", "ACME_fnc_skToggleFlush", "ACME_fnc_vialSession", "ACME_fnc_vialClass",
    "ACME_fnc_narcStoreCommit", "ACME_fnc_epinephrinePrepare", "ACME_fnc_registerBagMedication", "ACME_fnc_bagIdentity",
    "ACME_fnc_clinicalEpoch", "ACME_fnc_medicationRouteAllowed", "ACME_fnc_clinicalClock", "ACME_fnc_clinicalClockTick",
    "ACME_fnc_clinicalTimingSync", "ACME_fnc_medicationHalfLife", "CBA_settings_fnc_get", "CBA_settings_fnc_set"
];
private _t = diag_tickTime;
waitUntil {
    uiSleep 0.2;
    diag_tickTime - _t > 60
        || {time > 1 && {!isNull player} && {(missionNamespace getVariable ["ACM_circulation_MedicationVialList", []]) isNotEqualTo []}
            && {(_names findIf {isNil _x}) < 0}}
};
private _missing = _names select {isNil _x};
["functions present", _missing isEqualTo [], format ["%1 checked, missing %2", count _names, _missing]] call MED_check;
if (_missing isNotEqualTo []) exitWith {call MED_done;};

private _list = call compile preprocessFileLineNumbers "block.sqf";
if (isNil "_list" || {!(_list isEqualType [])} || {_list isEqualTo []}) then {_list = ["A","B","C","D","E","F","G","H","I","J","K","L","M"]};
call MED_medic;
call MED_settings;
{
    private _b = _x;
    // the time limit of a block in real seconds: the last thing that keeps the run from hanging
    private _limit = switch (_b) do {
        case "A": {330}; case "B": {400}; case "C": {430}; case "D": {430};
        case "E": {340}; case "F": {330}; case "G": {400}; default {400};
    };
    private _file = format ["blk%1.sqf", _b];
    if !(fileExists _file) then {
        [format ["block %1", _b], "SKIP", "there is no such block"] call MED_check;
    } else {
        call MED_resetMedic;
        MED_id = _b; MED_cas = []; MED_cases = []; MED_n = 0; MED_group = createGroup [west, true];
        MED_blockEnd = diag_tickTime + _limit;
        MED_blockT0 = diag_tickTime; MED_blockG0 = CBA_missionTime;
        MED_finished = false; MED_gap = 0;
        (format ["INFO|block %1 starts|limit %2 s real", _b, _limit]) call MED_log;
        private _sampler = [] spawn MED_sampler;
        private _h = [] execVM _file;
        waitUntil {uiSleep 0.25; scriptDone _h || {diag_tickTime > MED_blockEnd + 25}};
        // a script error also ends the block: only the last line of the block sets MED_finished
        [format ["block %1 ran to its end", _b], MED_finished,
            format ["%1 s real, %2 s game, stopped by the limit %3", round (diag_tickTime - MED_blockT0), round (CBA_missionTime - MED_blockG0), !scriptDone _h]] call MED_check;
        terminate _h; terminate _sampler;
        [format ["block %1 longest time between two turns of one casualty's vital signs", _b], format ["%1 s of game time; over 5 s the mod loses time and slow bags or pulses are not its fault", MED_gap toFixed 1]] call MED_info;
        1 call MED_setSpeed;
        for "_i" from 1 to 8 do {if (dialog) then {closeDialog 0}; uiSleep 0.05;};
        {deleteVehicle _x} forEach MED_cas;
        uiSleep 0.5;
    };
} forEach _list;
call MED_done;
