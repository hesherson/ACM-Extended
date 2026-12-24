/* Arm a sealed saline flush on the Body Map. Only a subsequent site click spends it. */
disableSerialization;
params ["_ctrl"];
if (isNull _ctrl) exitWith {};
private _display = ctrlParent _ctrl;
if (isNull _display || {!(_display isEqualTo findDisplay 84000)}) exitWith {};
private _epoch = _display getVariable ["ACME_SK_CloseEpoch", -1];
if (_epoch < 0 || {_epoch != (uiNamespace getVariable ["ACME_SK_CloseEpoch", -2])}) exitWith {};
if ((uiNamespace getVariable ["ACME_SK_View",""]) != "body"
    || {!((_display getVariable ["ACME_SK_Return",[]]) isEqualTo [])}
    || {uiNamespace getVariable ["ACME_SK_TagEditMode",false]}
    || {uiNamespace getVariable ["ACME_SK_InjectionBusy",false]}
    || {uiNamespace getVariable ["ACME_SK_CarouselBusy",false]}) exitWith {};

private _arm = (uiNamespace getVariable ["ACME_SK_SelFlush",""]) == "";
private _patient = _display getVariable ["ACME_SK_ReturnPatient",objNull];
if (isNull _patient) then {_patient = ACE_player;};
if (_arm && {([ACE_player,_patient,"ACME_SalineFlush_10"] call ACME_fnc_treatmentSupplyCount) < 1}) exitWith {
    ["No 10 mL saline flush in inventory.", 2, ACE_player, 13] call ace_common_fnc_displayTextStructured;
};

uiNamespace setVariable ["ACME_SK_SelFlush", ["","ACME_SalineFlush_10"] select _arm];
uiNamespace setVariable ["ACME_SK_Route","vascular"];
uiNamespace setVariable ["ACME_SK_SiteIdx",-1];
uiNamespace setVariable ["ACME_SK_PendingInjection",[]];
uiNamespace setVariable ["ACME_SK_DiscardArmedId",""];
uiNamespace setVariable ["ACME_SK_CarouselHeldDir",0];
uiNamespace setVariable ["ACME_SK_CarouselRepeatAt",0];
uiNamespace setVariable ["ACME_SK_CarouselExpanded",false];
uiNamespace setVariable ["ACME_SK_CarouselCollapseAt",0];
call ACME_fnc_skDynamicLayout;
call ACME_fnc_skCarouselRender;
call ACME_fnc_skBuildHotspots;
