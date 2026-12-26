#include "script_component.hpp"

call FUNC(registerCPRRuntime);

[QGVAR(handleCardiacArrest), LINKFUNC(handleCardiacArrest)] call CBA_fnc_addEventHandler;
[QGVAR(handleReversibleCardiacArrest), LINKFUNC(handleReversibleCardiacArrest)] call CBA_fnc_addEventHandler;

[QGVAR(attemptROSC), LINKFUNC(attemptROSC)] call CBA_fnc_addEventHandler;

[QACEGVAR(medical,CPRSucceeded), {
    params ["_patient"];

    _patient setVariable [QGVAR(Cardiac_RhythmState), ACM_Rhythm_Sinus, true];
    // (this arrest is over, however it ended: its start does not stand for a later one, ACM_core_fnc_onCardiacArrest)
    if (!isNil {_patient getVariable QGVAR(CardiacArrest_Time)}) then {_patient setVariable [QGVAR(CardiacArrest_Time), nil, true];};
    // (nor does the start of its PEA: ACM_circulation_fnc_handleCardiacArrest can have ended that worker without clearing it)
    if (!isNil {_patient getVariable QGVAR(ReversibleCardiacArrest_Time)}) then {_patient setVariable [QGVAR(ReversibleCardiacArrest_Time), nil, true];};
    // (nor does the rhythm it was asked for)
    if ((_patient getVariable [QGVAR(CardiacArrest_TargetRhythm), ACM_Rhythm_Sinus]) != ACM_Rhythm_Sinus) then {_patient setVariable [QGVAR(CardiacArrest_TargetRhythm), nil, true];};

    if (([_patient, "Adenosine_IV", false] call ACEFUNC(medical_status,getMedicationCount) > 0.1)) exitWith {};

    _patient setVariable [QGVAR(ROSC_Time), CBA_missionTime, true];
    if ([_patient] call FUNC(recentAEDShock)) then {
        _patient setVariable [QGVAR(AED_LastShock), 0, true];
    };
}] call CBA_fnc_addEventHandler;

[QGVAR(handleCPR), LINKFUNC(handleCPR)] call CBA_fnc_addEventHandler;

[QGVAR(checkCapillaryRefillLocal), LINKFUNC(checkCapillaryRefillLocal)] call CBA_fnc_addEventHandler;

[QGVAR(setIVLocal), LINKFUNC(setIVLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleIVComplication), LINKFUNC(handleIVComplication)] call CBA_fnc_addEventHandler;
[QGVAR(setAEDLocal), LINKFUNC(setAEDLocal)] call CBA_fnc_addEventHandler;
[QGVAR(setPressureCuffLocal), LINKFUNC(setPressureCuffLocal)] call CBA_fnc_addEventHandler;

[QGVAR(handleMed_AdenosineLocal), LINKFUNC(handleMed_AdenosineLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_AmmoniaInhalantLocal), LINKFUNC(handleMed_AmmoniaInhalantLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_AtropineLocal), LINKFUNC(handleMed_AtropineLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_CalciumChlorideLocal), LINKFUNC(handleMed_CalciumChlorideLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_DimercaprolLocal), LINKFUNC(handleMed_DimercaprolLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_NaloxoneLocal), LINKFUNC(handleMed_NaloxoneLocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_TXALocal), LINKFUNC(handleMed_TXALocal)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_KetamineLocal), LINKFUNC(handleAnestheticEffects)] call CBA_fnc_addEventHandler;
[QGVAR(handleMed_LidocaineLocal), LINKFUNC(handleAnestheticEffects)] call CBA_fnc_addEventHandler;

[QGVAR(setLozengeLocal), LINKFUNC(setLozengeLocal)] call CBA_fnc_addEventHandler;

[QGVAR(handleHemolyticReaction), LINKFUNC(handleHemolyticReaction)] call CBA_fnc_addEventHandler;

[QGVAR(handleMedicationEffects), {
    params ["_patient", "_bodyPart", "_classname", ["_dose", 1]];

    private _transport = _this param [6, []];
    if (_classname in ["Naloxone", "AmmoniaInhalant"] && {!(_transport param [1, true])}) exitWith {};
    // Handle special medication effects
    if (_classname in ["AmmoniaInhalant", "Naloxone", "TXA_IV", "Ketamine", "Ketamine_IV", "Lidocaine", "CalciumChloride_IV", "Adenosine_IV", "Atropine", "Atropine_IV", "Dimercaprol"]) then {
        private _shortClassname = (_classname splitString "_") select 0;
        [(format ["ACM_circulation_handleMed_%1Local", toLower _shortClassname]), [_patient, _bodyPart, _classname, _dose], _patient] call CBA_fnc_targetEvent;
    };
}] call CBA_fnc_addEventHandler;

call FUNC(generateBloodTypeList);

["isNotPerformingCPR", {!((_this select 0) getVariable [QGVAR(isPerformingCPR), false])}] call ACEFUNC(common,addCanInteractWithCondition);

if (GVAR(Hardcore_PostCardiacArrest)) then {
    [QGVAR(Hardcore_PostCardiacArrest), {
        ([1, 1.4] select (_this getVariable [QGVAR(Hardcore_PostCardiacArrest), false]));
    }] call ACEFUNC(advanced_fatigue,addDutyFactor);
};

GVAR(Fluids_Array) = FLUIDS_ARRAY;
GVAR(Fluids_Array_Data) = FLUIDS_ARRAY_DATA;

// Blood Bags
{
    private _bloodType = _x;

    {
        private _entry = format ["BloodBag_%1_%2", _bloodType, _x];
        GVAR(Fluids_Array_Data) pushBack _entry;
        GVAR(Fluids_Array) pushBack format ["ACME_%1", _entry];
    } forEach [1000,500,250];
} forEach ["O","ON","A","AN","B","BN","AB","ABN"];

GVAR(Fluids_Array) append FBTK_ARRAY;
GVAR(Fluids_Array_Data) append FBTK_ARRAY_DATA;

["ACE_bloodIV", "ACME_BloodBag_ON_1000"] call ACEFUNC(common,registerItemReplacement);
["ACE_bloodIV_500", "ACME_BloodBag_ON_500"] call ACEFUNC(common,registerItemReplacement);
["ACE_bloodIV_250", "ACME_BloodBag_ON_250"] call ACEFUNC(common,registerItemReplacement);

// Syringes

ACM_SYRINGES_10 = ['ACME_Syringe_10'];
ACM_SYRINGES_5 = ['ACME_Syringe_5'];
ACM_SYRINGES_3 = ['ACME_Syringe_3'];
ACM_SYRINGES_1 = ['ACME_Syringe_1'];

{ // Filled Syringes
    private _size = getNumber (_x >> "count");

    private _targetArray = switch (_size) do {
        case 1000: {ACM_SYRINGES_10};
        case 500: {ACM_SYRINGES_5};
        case 300: {ACM_SYRINGES_3};
        default {ACM_SYRINGES_1};
    };

    _targetArray pushBack (configName _x);
} forEach ("getNumber (_x >> 'ACM_isSyringe') > 0 && {getText (_x >> 'ACME_itemReplacement') == ''}" configClasses (configFile >> "CfgMagazines"));

// Vials

ACM_MEDICATION_VIALS = [];

{ // Medication Vials
    ACM_MEDICATION_VIALS pushBack (configName _x);
} forEach ("getNumber (_x >> 'ACM_isVial') > 0 && {getText (_x >> 'ACME_itemReplacement') == ''}" configClasses (configFile >> "CfgWeapons"));

// Fresh whole blood registry. The server is authoritative for ID allocation and keeps one compatibility seed at
// ID 0; usable inventory classes are IDs 1..512. Clients explicitly request a snapshot on postInit/JIP rather than
// relying on a one-time publicVariable broadcast that may have happened before they connected.
if (isServer) then {
    missionNamespace setVariable [QGVAR(FreshBloodList), (createHashMapFromArray [[0,[objNull,250,ACM_BLOODTYPE_ON,true,([true] call ACME_fnc_clinicalClock)]]]), true];
};

if (hasInterface || isServer) then {
    [QGVAR(updateFreshBloodBagName), {
        params ["_size", "_id", ["_bloodTypeNet", -1]];

        private _classname = format ["ACME_FreshBloodBag_%1_%2", _size, _id];
        private _freshEntry = [_id] call FUNC(getFreshBloodEntry);
        private _bloodType = if (_freshEntry isEqualType [] && {count _freshEntry >= 3}) then {_freshEntry param [2, -1]} else {_bloodTypeNet};
        if (_bloodType < 0) exitWith {};
        private _bloodTypeString = [_bloodType, 1] call FUNC(convertBloodType);
        private _newName = format [C_LLSTRING(FreshBloodBag), (format ["%1 (%2ml) [%3]", _bloodTypeString, _size, _id])];
        [_classname, _newName] call CBA_fnc_renameInventoryItem;
    }] call CBA_fnc_addEventHandler;
};

// Send the current registry to a newly joined client, or to a client that detects an inventory item before its
// metadata. Serialize as key/value pairs so the network payload is ordinary arrays on every supported Arma build.
[QGVAR(requestFreshBloodRegistry), {
    if (!isServer) exitWith {};
    params ["_requester"];
    if (isNull _requester) exitWith {};
    private _freshList = missionNamespace getVariable [QGVAR(FreshBloodList), createHashMap];
    private _pairs = [];
    { _pairs pushBack [_x, _y]; } forEach _freshList;
    [QGVAR(syncFreshBloodRegistry), [_pairs], _requester] call CBA_fnc_targetEvent;
}] call CBA_fnc_addEventHandler;

[QGVAR(syncFreshBloodRegistry), {
    if (!hasInterface) exitWith {};
    params ["_pairs"];
    private _freshList = createHashMapFromArray _pairs;
    missionNamespace setVariable [QGVAR(FreshBloodList), _freshList, false];
    {
        _x params ["_id", "_entry"];
        if (_id > 0 && {_entry isEqualType []} && {count _entry >= 3}) then {
            [QGVAR(updateFreshBloodBagName), [_entry param [1, 0], _id, _entry param [2, -1]]] call CBA_fnc_localEvent;
        };
    } forEach _pairs;
}] call CBA_fnc_addEventHandler;

// A filled FBTK is funded by its patient-owner removal receipt. Allocation,
// replay and delivery are journaled independently of the collector's UI.
[QGVAR(requestFreshBloodBag), {["request",_this] call FUNC(freshBloodGrant);}] call CBA_fnc_addEventHandler;
[QGVAR(receiveFreshBloodBag), {_this call FUNC(receiveFreshBloodBag);}] call CBA_fnc_addEventHandler;
[QGVAR(freshBloodGrantAck), {["ack",_this] call FUNC(freshBloodGrant);}] call CBA_fnc_addEventHandler;
[QGVAR(freshBloodGrantDecision), {["decision",_this] call FUNC(freshBloodGrant);}] call CBA_fnc_addEventHandler;
[QGVAR(freshBloodGrantQuery), {_this call FUNC(freshBloodGrantQuery);}] call CBA_fnc_addEventHandler;
["ACME_resourceReturn", {
    // Internal proof/admission flags belong to server recursion, never a wire.
    if (_this isEqualType [] && {count _this==2}
        && {(_this select 0) in ["request","ack","decision","sourceProof","recover"]}) then {
        [_this select 0,_this select 1] call ACME_fnc_resourceReturnBroker;
    };
}] call CBA_fnc_addEventHandler;
["ACME_resourceReturnDelivery", {_this call ACME_fnc_resourceReturnReceive;}] call CBA_fnc_addEventHandler;
["ACME_resourceReturnQuery", {_this call ACME_fnc_resourceReturnQuery;}] call CBA_fnc_addEventHandler;
["ACME_resourceReturnSourceQuery", {_this call ACME_fnc_resourceReturnSourceQuery;}] call CBA_fnc_addEventHandler;
["ACME_resourceReturnSourceAdmitted", {["admitted",_this] call ACME_fnc_resourceReturnSource;}] call CBA_fnc_addEventHandler;
["ACME_resourceReturnSourceDelivered", {["delivered",_this] call ACME_fnc_resourceReturnSource;}] call CBA_fnc_addEventHandler;

if (hasInterface) then {
    [{!isNull player}, {
        [QGVAR(requestFreshBloodRegistry), [player]] call CBA_fnc_serverEvent;
    }, []] call CBA_fnc_waitUntilAndExecute;
};
