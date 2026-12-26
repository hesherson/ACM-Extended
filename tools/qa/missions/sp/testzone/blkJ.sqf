// Block J (2026-12-23): v1.4.1.2 B451 stamp, and the Narc Box Body Map's Flush 10 mL button.
(format ["J stamp: version %1 batch %2 protocol %3 revision %4", getText (configFile >> "CfgPatches" >> "ACM_Extended" >> "version"),
    missionNamespace getVariable ["ACME_buildBatch", "?"], getNumber (configFile >> "CfgPatches" >> "ACM_Extended" >> "acmeNetworkProtocol"),
    missionNamespace getVariable ["ACME_networkAuditRevision", "?"]]) call TQ_log;
["J_stamp", (getText (configFile >> "CfgPatches" >> "ACM_Extended" >> "version")) == "1.4.1.2" && {(missionNamespace getVariable ["ACME_buildBatch", ""]) == "B452"}, ""] call TQ_check;
["J_fn", !isNil "ACME_fnc_skToggleFlush", "ACME_fnc_skToggleFlush compiled"] call TQ_check;
player addItem "ACME_SalineFlush_10"; player addItem "ACME_SalineFlush_10";
ACME_infusion_pendingContext = nil; [10] call ACME_fnc_skOpenDraw;
private _ok = [{!isNull findDisplay 84000}, 10] call TQ_wait;
["J_open", _ok, "display 84000"] call TQ_check;
if (_ok) then {
    sleep 1.5;
    uiNamespace setVariable ["ACME_SK_View", "body"]; call ACME_fnc_skSetView;
    sleep 1.5;
    private _d = findDisplay 84000; private _b = _d displayCtrl 84159;
    (format ["J button: null %1 shown %2 enabled %3 text '%4' pos %5", isNull _b, ctrlShown _b, ctrlEnabled _b, ctrlText _b, ctrlPosition _b]) call TQ_log;
    ["J_button", !isNull _b && {ctrlShown _b} && {ctrlText _b == "Flush 10 mL"}, ""] call TQ_check;
    [_b] call ACME_fnc_skToggleFlush; sleep 0.6;
    private _sel = uiNamespace getVariable ["ACME_SK_SelFlush", ""];
    (format ["J armed: SelFlush '%1' route '%2' text '%3'", _sel, uiNamespace getVariable ["ACME_SK_Route",""], ctrlText _b]) call TQ_log;
    ["J_arm", _sel == "ACME_SalineFlush_10" && {ctrlText _b == "Cancel Flush"}, ""] call TQ_check;
    [_b] call ACME_fnc_skToggleFlush; sleep 0.6;
    ["J_cancel", (uiNamespace getVariable ["ACME_SK_SelFlush", "x"]) == "" && {([player, "ACME_SalineFlush_10"] call ACME_fnc_itemCount) == 2}, format ["flushes %1", [player, "ACME_SalineFlush_10"] call ACME_fnc_itemCount]] call TQ_check;
    closeDialog 2; (findDisplay 84000) closeDisplay 2; sleep 1;
};
"J"
