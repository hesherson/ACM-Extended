/* Block M: a drug is mixed into a running bag through the menus, many times. The mod stops the bag for the mixing and lets it
   run again when the Narc Box closes. On 24 December one bag of three never ran again; here every one writes down what was
   left behind: the flow of the line, the pause on the casualty and the mark on the medic. */
private _rowOf = {params ["_u"]; (_u getVariable ["ACME_infusion_BagMedications", []]) param [0, []]};
// ---- mixing through the menus: Transfuse, choose the bag, Narc Box, choose the drug, Inject, Done ----
private _mix = {
    disableSerialization;
    params ["_u", "_drug", "_ml"];
    if !([_u] call MED_menuOpen) exitWith {"the Transfuse menu did not open"};
    private _l = (findDisplay 86000) displayCtrl 86004;
    if (lbSize _l < 1) exitWith {"the bag is not in the list"};
    isNil {_l lbSetCurSel 0}; uiSleep 0.15;
    isNil {call ACME_fnc_openFromTransfusionMenu};
    if !([{!isNull (findDisplay 84000) && {((findDisplay 84000) getVariable ["ACME_SK_CloseEpoch", -1]) >= 0} && {(missionNamespace getVariable ["ACME_infusion_pendingContext", []]) isNotEqualTo []}}, 6] call MED_wait) exitWith {"the Narc Box did not open for the bag"};
    uiSleep 0.3;
    private _d = findDisplay 84000; private _list = _d displayCtrl 84006; private _row = -1;
    for "_i" from 0 to ((lbSize _list) - 1) do {if ((_list lbData _i) == _drug) exitWith {_row = _i}};
    if (_row < 0) exitWith {"the drug is not in the list"};
    isNil {_list lbSetCurSel _row; if ((missionNamespace getVariable ["ACM_circulation_SyringeDraw_Medication", ""]) != _drug) then {[_list, _row] call ACME_fnc_skMedicationSelect}};
    uiSleep 0.2;
    isNil {[_ml, _d, true] call ACME_fnc_syringeDrawSetAmount};
    uiSleep 0.1;
    private _in = missionNamespace getVariable ["ACM_circulation_SyringeDraw_DrawnAmount", 0];
    isNil {call ACME_fnc_injectIntoBag};
    [{(missionNamespace getVariable ["ACME_infusion_pendingInject", ""]) == "" && {([_u] call _rowOf) isNotEqualTo []}}, 4] call MED_wait;
    isNil {call ACME_fnc_infusionDone};
    uiSleep 0.4;
    call MED_noDialog; uiSleep 0.2; call MED_noDialog;
    if (([_u] call _rowOf) isEqualTo []) exitWith {format ["nothing arrived in the bag, %1 mL were in the syringe", _in]};
    ""
};

private _drugs = ["Amiodarone", "Norepinephrine", "TXA"];
private _u = []; private _line = [["leftarm", 2, true, 1]];
for "_i" from 1 to 36 do {_u pushBack ([format ["mix_%1", _i], ["none", "lowbp"] select (_i % 4 == 0), createHashMapFromArray [["lines", _line]]] call MED_newCas)};
call MED_states;
[6, 2] call MED_elapse;
MED_mLook = {
    params ["_u"];
    private _leases = _u getVariable ["ACME_infusionMixFlowLeases", createHashMap];
    [
        ["flow", ((_u getVariable ["ACM_circulation_FluidBagsFlow_IV", [[1,1,1],[1,1,1],[1,1,1],[1,1,1],[1,1,1],[1,1,1]]]) param [2, []]) param [1, -1]],
        ["pauses", (keys _leases) apply {private _l = _leases get _x; [_x, _l param [0, ""], _l param [7, -1], _l param [6, ""]]}],
        ["mark on the medic", player getVariable ["ACME_infusionMixFlowInput", []] apply {if (_x isEqualType objNull) then {_x getVariable ["MED_id", "?"]} else {_x}}],
        ["waiting here", count (missionNamespace getVariable ["ACME_infusion_pendingPausedFlow", []])],
        ["bag", (([_u] call MED_bags) param [0, []]) select [0, 9]],
        ["windows", [86000, 84000] apply {!isNull (findDisplay _x)}],
        ["epoch", [uiNamespace getVariable ["ACME_SK_CloseEpoch", -2], (findDisplay 84000) getVariable ["ACME_SK_CloseEpoch", -1]]],
        ["line", [_u, "leftarm", 1] call ACME_fnc_medicationLineIdentity]
    ]
};
private _bad = []; private _n = 0; private _no = 0;
{
    if (diag_tickTime > MED_blockEnd - 25) then {continue};
    private _p = _x; private _drug = _drugs select (_forEachIndex % 3);
    ([1, 2, 4] select (floor (_forEachIndex / 3) % 3)) call MED_setSpeed;
    clearItemCargoGlobal (backpackContainer player);
    ["ACME_SalineBag_50", 1] call MED_add; [[_drug] call ACME_fnc_vialClass, 2] call MED_add; ["ACME_Syringe_10", 1] call MED_add;
    [_p] call MED_goto;
    [_p, "ACME_SalineBag_50", "SalineIV_50"] call MED_hang;
    [{([_p] call MED_bags) isNotEqualTo []}, 1.5] call MED_wait;
    MED_mU = _p; MED_mTrace = []; MED_mWas = []; MED_mT = diag_tickTime;
    private _h = addMissionEventHandler ["EachFrame", {
        private _now = [MED_mU] call MED_mLook;
        if (_now isNotEqualTo MED_mWas) then {
            MED_mTrace pushBack [(diag_tickTime - MED_mT) toFixed 2, _now select {!(_x in MED_mWas)}];
            MED_mWas = _now;
        };
    }];
    private _why = [_p, _drug, (([_drug] call MED_vialMl) min 10)] call _mix;
    uiSleep 0.3;
    removeMissionEventHandler ["EachFrame", _h];
    if (_why != "") then {_no = _no + 1; [format ["M mixing %1 (%2)", _forEachIndex + 1, _drug], _why] call MED_info; continue};
    _n = _n + 1;
    private _look = [_p] call MED_mLook;
    private _flow = (_look select 0) select 1;
    if (_flow != 1 || {((_look select 3) select 1) > 0} || {((_look select 2) select 1) isNotEqualTo []}) then {
        _bad pushBack [_forEachIndex + 1, _drug, MED_speed, _flow];
        {[format ["M mixing %1 trace", _bad select (count _bad - 1)], str _x] call MED_info} forEach MED_mTrace;
        // (what a medic would see: is it running after he opened and closed the menu again?)
    };
} forEach _u;
["M a bag runs again after every mixing", _n > 15 && {_bad isEqualTo []}, format ["%1 bags mixed, %2 could not be mixed by the script; still stopped [number, drug, game speed, flow]: %3", _n, _no, _bad]] call MED_check;
// ---- the Narc Box after it is an ordinary one again, and closing it cleans up ----
call MED_noDialog; 1 call MED_setSpeed; [_u select 0] call MED_goto;
isNil {[10, _u select 0, "leftarm"] call ACME_fnc_skOpenDraw};
[{!isNull (findDisplay 84000) && {((findDisplay 84000) getVariable ["ACME_SK_CloseEpoch", -1]) >= 0}}, 6] call MED_wait; uiSleep 0.4;
disableSerialization;
private _d = findDisplay 84000;
["M the Narc Box after a mixing is an ordinary one", !isNull _d && {(missionNamespace getVariable ["ACME_infusion_pendingContext", []]) isEqualTo []} && {(_d getVariable ["ACME_infusionStockPFH", -1]) < 0},
    format ["open %1, bag it is for %2, list worker of a mixing %3", !isNull _d, missionNamespace getVariable ["ACME_infusion_pendingContext", []], _d getVariable ["ACME_infusionStockPFH", -1]]] call MED_check;
private _own = _d getVariable ["ACME_SK_CloseEpoch", -1];
isNil {_d closeDisplay 2}; uiSleep 0.5;
["M closing it runs its own clean-up", (uiNamespace getVariable ["ACME_SK_CloseEpoch", -1]) > _own, format ["window %1, now %2", _own, uiNamespace getVariable ["ACME_SK_CloseEpoch", -1]]] call MED_check;
call MED_noDialog;
MED_finished = true;
