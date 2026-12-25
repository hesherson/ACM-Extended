/* What was running for this casualty on the machine that had them before goes on here (ACME_fnc_ownerInit, once after each
 * change of owner). That machine may have left the game: then nobody hands anything over, and until now the wounds did not
 * clot any more, a chest went on bleeding, an extravasation did not heal and a tourniquet did no more harm.
 * Every start asks for the worker's own local mark, so nothing runs twice when the old machine does hand over.
 * Arguments: 0: casualty. */
params [["_patient", objNull, [objNull]]];
if (isNull _patient || {!local _patient} || {!alive _patient} || {_patient getVariable ["ACME_clinicalRestoring", false]}) exitWith {};

// clotting outside and inside, the bleeding chest, and clots that pressure can open again
if ((_patient getVariable ["ace_medical_woundBleeding", 0]) > 0
    || {(_patient getVariable ["ACM_damage_InternalBleeding", 0]) > 0}
    || {(_patient getVariable ["ACM_breathing_Hemothorax_State", 0]) > 0}
    || {((values (_patient getVariable ["ACM_damage_ClottedWounds", createHashMap])) findIf {_x isNotEqualTo []}) >= 0}) then {
    ["ACME_hemo_resumeLoops", [_patient]] call CBA_fnc_localEvent;
};

// a line stopped while a drug is mixed into its bag: the old machine was to look whether the medic is still at it, and
// opens the line again when he is not
private _mixing = _patient getVariable ["ACME_infusionMixFlowLeases", createHashMap];
{
    private _lease = _mixing get _x;
    if ((_lease param [0, ""]) == "active") then {
        _lease params ["", "_medic", "_part", "_iv", "_site", "_epoch", "_uid", "", "", "_kit", "_locality"];
        [_patient, "transfusionMixFlow", ["expire", _patient, _medic, _x, _part, _iv, _site, _epoch, _uid, _kit, _locality]] call ACME_fnc_ownerDispatch;
    };
} forEach (keys _mixing);

// a drug that ran beside the vein: bruise, pain and antidote
if (((_patient getVariable ["ACME_vesicant_records", []]) findIf {
    (_patient getVariable [_x param [0, ""], []]) isNotEqualTo []
}) >= 0) then {
    private _list = missionNamespace getVariable ["ACME_vesicant_patients", []];
    _list pushBackUnique _patient;
    missionNamespace setVariable ["ACME_vesicant_patients", _list];
};

// the limb below a tourniquet, and a splinted bone that can break again
if ((_patient getVariable ["ace_medical_tourniquets", [0,0,0,0,0,0]]) isNotEqualTo [0,0,0,0,0,0]
    || {(_patient getVariable ["ACM_disability_TourniquetEffects_Necrosis", [0,0,0,0]]) isNotEqualTo [0,0,0,0]}) then {
    [_patient] call ACM_disability_fnc_handleTourniquetEffects;
};
if (true in (_patient getVariable ["ACM_disability_Fracture_ReFracture", []])) then {
    [_patient] call ACM_disability_fnc_fractureWorker;
};

// an IV site that is going bad, a lozenge in the cheek
[_patient] call ACM_circulation_fnc_resumeWorkers;

// a surgical airway without its strap, and the recovery position (or the attempt that was under way)
[_patient] call ACM_airway_fnc_resumeWorkers;

// chemical exposure
if (missionNamespace getVariable ["ACM_CBRN_enable", false]) then {[_patient] call ACM_CBRN_fnc_resumeHazards;};
