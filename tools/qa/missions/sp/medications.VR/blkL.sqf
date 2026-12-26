// Block L: the same push from the Narc Box many times, into muscle and into a line. A push that does nothing happened once in
// twenty-four (24 December); here every push writes down what changed while it ran, and one that fails shows it.
private _drug = "CalciumGluconate";
private _u = ["L", "none", createHashMapFromArray [["lines", [["leftarm", 1, true, 1]]]]] call MED_newCas;
call MED_states;
[4, 2] call MED_elapse;
[[_drug] call ACME_fnc_vialClass, 60] call MED_add;
[12] call MED_empties;
uiSleep 0.3;
MED_lId = "";
MED_lU = _u;
MED_lLook = {
    private _row = (player getVariable ["ACME_narcStore", []]) select {(_x param [11, ""]) == MED_lId};
    private _token = (missionNamespace getVariable ["ACME_inventoryLedgerIndex", createHashMap]) getOrDefault ["syringe:" + MED_lId, 0];
    private _rec = missionNamespace getVariable [format ["ACME_inventoryToken_%1", _token], []];
    private _cache = (player getVariable ["ACME_inventoryPayloadCache", createHashMap]) getOrDefault ["syringe:" + MED_lId, []];
    private _pay = if (_cache isNotEqualTo [] && {(_cache select 1) > (_rec param [6, 0])}) then {_cache select 0} else {_rec param [2, []]};
    [
        ["busy", uiNamespace getVariable ["ACME_SK_InjectionBusy", false]], ["view", uiNamespace getVariable ["ACME_SK_View", ""]],
        ["job", count (uiNamespace getVariable ["ACME_SK_NormalPush", []])], ["waiting site", count (uiNamespace getVariable ["ACME_SK_PendingInjection", []])],
        ["epoch", (uiNamespace getVariable ["ACME_SK_CloseEpoch", -2]) == ((findDisplay 84000) getVariable ["ACME_SK_CloseEpoch", -1])],
        ["same patient", (uiNamespace getVariable ["ACME_SK_Patient", objNull]) isEqualTo MED_lU],
        ["selected", (uiNamespace getVariable ["ACME_SK_SelectedSyringeId", "?"]) == MED_lId],
        ["row", count _row], ["row's custody", (_row param [0, []]) param [13, ""]],
        ["in the bag", _token > 0 && {(([player, "syringe"] call ACME_fnc_inventoryLedgerNative) findIf {(_x select 0) == _token}) >= 0}],
        ["record", [_rec param [5, ""], (_rec param [3, objNull]) isEqualTo player, _rec param [6, -1], count (_rec param [4, ""])]],
        ["payload settled", _pay isEqualTo (_rec param [2, []])],
        ["incoming", [count (player getVariable ["ACME_inventoryIncoming", createHashMap]), player getVariable ["ACME_inventoryIncomingKinds", []]]],
        ["held for a push", count (player getVariable ["ACME_inventoryEscrow", createHashMap])],
        ["near", player distance MED_lU < 5], ["message", ctrlText ((uiNamespace getVariable ["ace_common_dlgHint", displayNull]) displayCtrl 1)]
    ]
};
private _n = 0; private _bad = 0; private _why = []; private _mg = 0; private _again = 0;
private _to = createHashMap;
while {diag_tickTime < MED_blockEnd - 45 && {_n < 120}} do {
    private _ids = [_u, [[[_drug, 1]], [[_drug, 1]], [[_drug, 1]], [[_drug, 1]], [[_drug, 1]], [[_drug, 1]]]] call MED_boxPrepare;
    {
        if (_x == "") then {continue};
        if (diag_tickTime > MED_blockEnd - 30) then {continue};
        2 call MED_setSpeed;
        MED_lId = _x; MED_lTrace = []; MED_lWas = []; MED_lT = diag_tickTime;
        private _h = addMissionEventHandler ["EachFrame", {
            private _now = call MED_lLook;
            if (_now isNotEqualTo MED_lWas) then {
                MED_lTrace pushBack [(diag_tickTime - MED_lT) toFixed 2, _now select {!(_x in MED_lWas)}];
                MED_lWas = _now;
            };
        }];
        private _route = ["im", "vascular"] select (_forEachIndex % 2);
        // (four of six through the Narc Box, two through "Give Drawn Syringe": one into muscle, one into the line)
        private _r = [_u, _x, _route, "leftarm", 1, "", -1, _forEachIndex >= 4] call MED_boxInject;
        removeMissionEventHandler ["EachFrame", _h];
        _n = _n + 1;
        if !(_r select 0) then {
            _bad = _bad + 1;
            (format ["INFO|L push %1 (%2) did nothing: %3", _n, _route, _r select 1]) call MED_log;
            {(format ["INFO|L push %1 trace %2", _n, _x]) call MED_log} forEach MED_lTrace;
            // what a medic would do: press again
            private _r2 = [_u, _x, _route, "leftarm", 1] call MED_boxInject;
            if !(_r2 select 0) then {_again = _again + 1};
            _why pushBack [_n, _route, _r select 1, _r2 select 0];
        };
        call MED_boxClose;
    } forEach _ids;
    // the drug itself is not looked at here: out of the body with it
    [_u, "ACME_medicationPending", []] call ACME_fnc_setVarNet;
};
["L every push from the Narc Box empties its syringe", _n > 20 && {_bad == 0}, format ["%1 pushes, %2 did nothing, %3 of them also not at the second try; %4", _n, _bad, _again, _why]] call MED_check;
MED_finished = true;
