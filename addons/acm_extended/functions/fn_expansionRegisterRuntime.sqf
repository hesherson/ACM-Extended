/* Batch 3 cumulative runtime registration. */
if (missionNamespace getVariable ["ACME_expansion_batch3_registered", false]) exitWith {};
missionNamespace setVariable ["ACME_expansion_batch3_registered", true];

[{
    // B407: the discovery audit used to walk every owned unit in one frame once a second (37 ms with 100 units).
    // It now runs every frame over the few units that are due (ACME_fnc_sliceDue): once a second for a unit a
    // player is near, every two seconds for the rest. Preoxygenation keeps its own once-a-second pass.
    private _idleDue = ["idle", 1, missionNamespace getVariable ["ACME_perf_coldPeriodIdle", 2], {
        missionNamespace getVariable ["ACME_clinical_ownedUnits", []]
    }, 0.0003] call ACME_fnc_sliceDue;
    private _preoxNow = CBA_missionTime >= (missionNamespace getVariable ["ACME_preox_nextTickAt", -1])
        || {CBA_missionTime < (missionNamespace getVariable ["ACME_preox_nextTickAt", -1]) - 2};
    if (_idleDue isEqualTo [] && {!_preoxNow}) exitWith {};
    // Invocation-scoped raw support rays only. Discovery and preoxygenation must stay adjacent;
    // do not insert geometry-changing gameplay work between these reads.
    private _acmeFlightSupportSamples = createHashMap;
    private _acmePerf = missionNamespace getVariable ["ACME_performance_enabled", false];
    private _acmePerfGeneration = if (_acmePerf) then {(missionNamespace getVariable ["ACME_performance_state", createHashMap]) get "generation"} else {-1};
    private _acmePerfStart = if (_acmePerf) then {diag_tickTime} else {0};
    if !(_idleDue isEqualTo []) then {
        ["idle", {[_idleDue] call ACME_fnc_idlePhysDiscovery}] call ACME_fnc_sliceRun;
    };
    if (_acmePerf) then {
        ["idlePhysDiscovery", (diag_tickTime - _acmePerfStart) * 1000, -1, _acmePerfGeneration] call ACME_fnc_performanceRecord;
        _acmePerfStart = diag_tickTime;
    };
    if (_preoxNow) then {
        missionNamespace setVariable ["ACME_preox_nextTickAt", CBA_missionTime + 1];
        call ACME_fnc_preoxygenationTick;
        if (_acmePerf) then {["preoxygenationTick", (diag_tickTime - _acmePerfStart) * 1000, -1, _acmePerfGeneration] call ACME_fnc_performanceRecord;};
    };
}, 0, []] call CBA_fnc_addPerFrameHandler;
[{ ["shock", {call ACME_fnc_shockPhenotypeTick}] call ACME_fnc_sliceRun; }, 0, []] call CBA_fnc_addPerFrameHandler;  // B407: sliced, see ACME_fnc_sliceDue
[{
    private _acmePerf = missionNamespace getVariable ["ACME_performance_enabled", false];
    private _acmePerfGeneration = if (_acmePerf) then {(missionNamespace getVariable ["ACME_performance_state", createHashMap]) get "generation"} else {-1};
    private _acmePerfStart = if (_acmePerf) then {diag_tickTime} else {0};
    ["coag", {call ACME_fnc_coagulationTick}] call ACME_fnc_sliceRun;  // B407: sliced, see ACME_fnc_sliceDue
    if (_acmePerf) then {["coagulationTick", (diag_tickTime - _acmePerfStart) * 1000, -1, _acmePerfGeneration] call ACME_fnc_performanceRecord;};
}, 0, []] call CBA_fnc_addPerFrameHandler;
[{ ["aspiration", {call ACME_fnc_aspirationTick}] call ACME_fnc_sliceRun; }, 0, []] call CBA_fnc_addPerFrameHandler;  // B407: sliced, see ACME_fnc_sliceDue
[{ call ACME_fnc_megacodeAARTick; }, 1, []] call CBA_fnc_addPerFrameHandler;

["ACME_megacodeAARReset", {
    params ["_u"];
    if (!isNull _u && {local _u}) then {[_u] call ACME_fnc_megacodeAARReset;};
}] call CBA_fnc_addEventHandler;

// Instructor surfaces live on the existing Megacode laptop, so there is no second control panel to maintain.
if ((hasInterface || isServer) && {!isNil "ace_interact_menu_fnc_createAction"}) then {
    private _aar = [
        "ACME_MegacodeAAR",
        "Generate Objective AAR",
        "\acm_extended\ui\actions\report_ca.paa",
        { [(_target getVariable ["ACME_megacodeDummy",objNull]),_player] call ACME_fnc_megacodeAARShow; },
        { _target getVariable ["ACME_isMegacodeLaptop",false] }
    ] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions"],_aar] call ace_interact_menu_fnc_addActionToClass;

    private _aarReset = [
        "ACME_MegacodeAARReset",
        "Reset AAR Timeline",
        "\acm_extended\ui\actions\reset_ca.paa",
        {
            private _d = _target getVariable ["ACME_megacodeDummy",objNull];
            if (!isNull _d) then {["ACME_megacodeAARReset",[_d],_d] call CBA_fnc_targetEvent;};
        },
        { _target getVariable ["ACME_isMegacodeLaptop",false] }
    ] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions"],_aarReset] call ace_interact_menu_fnc_addActionToClass;

    private _shockRoot = [
        "ACME_MegacodeShock",
        "Shock Phenotype",
        "\acm_extended\ui\actions\heart_ca.paa",
        {},
        { _target getVariable ["ACME_isMegacodeLaptop",false] }
    ] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions"],_shockRoot] call ace_interact_menu_fnc_addActionToClass;

    private _shockAuto = ["ACME_ShockAuto","Auto / Clear Forced Shock","\acm_extended\ui\actions\rotate_ca.paa",{
        private _d = _target getVariable ["ACME_megacodeDummy",objNull]; if (!isNull _d) then {[_d,"auto",0] call ACME_fnc_shockSetPhenotype;};
    },{true}] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions","ACME_MegacodeShock"],_shockAuto] call ace_interact_menu_fnc_addActionToClass;
    private _shockHem = ["ACME_ShockHem","Hemorrhagic Shock","\acm_extended\ui\actions\drop_ca.paa",{
        private _d = _target getVariable ["ACME_megacodeDummy",objNull]; if (!isNull _d) then {[_d,"hemorrhagic",0.75] call ACME_fnc_shockSetPhenotype;};
    },{true}] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions","ACME_MegacodeShock"],_shockHem] call ace_interact_menu_fnc_addActionToClass;
    private _shockDis = ["ACME_ShockDis","Distributive Shock","\acm_extended\ui\actions\transfer_ca.paa",{
        private _d = _target getVariable ["ACME_megacodeDummy",objNull]; if (!isNull _d) then {[_d,"distributive",0.75] call ACME_fnc_shockSetPhenotype;};
    },{true}] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions","ACME_MegacodeShock"],_shockDis] call ace_interact_menu_fnc_addActionToClass;
    private _shockCard = ["ACME_ShockCard","Cardiogenic Shock","\acm_extended\ui\actions\heart_ca.paa",{
        private _d = _target getVariable ["ACME_megacodeDummy",objNull]; if (!isNull _d) then {[_d,"cardiogenic",0.75] call ACME_fnc_shockSetPhenotype;};
    },{true}] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions","ACME_MegacodeShock"],_shockCard] call ace_interact_menu_fnc_addActionToClass;
    private _shockObs = ["ACME_ShockObs","Obstructive Shock","\acm_extended\ui\actions\disconnect_ca.paa",{
        private _d = _target getVariable ["ACME_megacodeDummy",objNull]; if (!isNull _d) then {[_d,"obstructive",0.75] call ACME_fnc_shockSetPhenotype;};
    },{true}] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions","ACME_MegacodeShock"],_shockObs] call ace_interact_menu_fnc_addActionToClass;
    private _shockNeuro = ["ACME_ShockNeuro","Neurogenic Shock","\acm_extended\ui\actions\scope_ca.paa",{
        private _d = _target getVariable ["ACME_megacodeDummy",objNull]; if (!isNull _d) then {[_d,"neurogenic",0.75] call ACME_fnc_shockSetPhenotype;};
    },{true}] call ace_interact_menu_fnc_createAction;
    ["Land_Laptop_03_olive_F",0,["ACE_MainActions","ACME_MegacodeShock"],_shockNeuro] call ace_interact_menu_fnc_addActionToClass;
};

if (call ACME_fnc_debugEnabled) then {diag_log "[ACME][Expansion] Batch 3 registered: cumulative physiology + aspiration + Megacode AAR";};
