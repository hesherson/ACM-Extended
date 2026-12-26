// Block J: a casualty on a litter on the floor of a vehicle, and the medic in a seat of that vehicle. He hangs on the
// vehicle there and sits in no seat, so care that compared the two seats refused, or came off again at once.
disableSerialization;
{[_x] call MNU_give} forEach [["ACME_AED", 1], ["ACME_NRBMask", 2], ["ACME_OxygenTank_425", 2], ["ACME_Stethoscope", 1]];
MNU_cab = ["down"] call MNU_mk;
private _open = createVehicle ["ACME_Talon_Open", (getPosATL MNU_cab) vectorAdd [0, 1.4, 0], [], 0, "CAN_COLLIDE"];
sleep 11;   // a new casualty needs that long to lie still before a litter takes him
if !([MNU_cab, _open, "ACME_Talon_Occupied"] call MNU_loadLitter) exitWith {["care in a cabin", "the casualty was not loaded in 30 s"] call MNU_skip};
private _air = [MNU_cab, (getPosATL MNU_cab) vectorAdd [-40, 0, 0]] call MNU_cabin;
if !([{!isNull ((MNU_cab call MNU_litter) getVariable ["acme_sked_inVehicle", objNull])}, 8] call MNU_wait) exitWith {
    ["care in a cabin", "the litter found no place in a vehicle"] call MNU_skip;
};
sleep 3;
// The seats of the vanilla vehicle are farther from its floor than a hand reaches. The distances are not the question here.
private _was = [ace_medical_gui_maxDistance, ACM_circulation_AEDDistanceLimit, ACME_nrb_maxDistance];
ace_medical_gui_maxDistance = 14; ACM_circulation_AEDDistanceLimit = 14; ACME_nrb_maxDistance = 14;
player moveInCargo _air;
if !([{vehicle player == _air}, 2] call MNU_wait) then {player moveInAny _air};
if !([{vehicle player == _air}, 4] call MNU_wait) exitWith {["care in a cabin", "no seat"] call MNU_skip};
sleep 1;
(format ["in %1, seat and litter %2 m apart, casualty in seat of %3, hangs on %4", typeOf _air, (player distance MNU_cab) toFixed 1, objectParent MNU_cab, attachedTo MNU_cab]) call MNU_info;
["the casualty sits in no seat, or this test shows nothing", isNull objectParent MNU_cab && {attachedTo MNU_cab == _air}, str attachedTo MNU_cab] call MNU_check;
MNU_done1 = [];
private _eh = ["ace_treatmentSucceded", {MNU_done1 pushBack (_this param [3, ""])}] call CBA_fnc_addEventHandler;
private _ehs = ["ace_treatmentStarted", "ace_treatmentSucceded", "ace_treatmentFailed"] apply {
    [_x, [_x, compile format ["(format ['%1 %%1 at %%2, bar %%3, dialog %%4, getting ready %%5', _this param [3, ''], (time toFixed 1), !isNull (uiNamespace getVariable ['ace_common_dlgProgress', displayNull]), dialog, player getVariable ['ACME_chestAccessPreflightActive', false]]) call MNU_info;", _x]] call CBA_fnc_addEventHandler]
};

MNU_ctx = "cabin: LifePak";
private _why = [MNU_cab, "body", "AED_ApplyPads", 20] call MNU_treat;
for "_i" from 1 to 6 do {
    sleep 0.2;
    (format ["pads, %1 s: bar %2, getting ready %3, dialog %4, distance %5, vest '%6', chest %7", _i / 5, !isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull]), player getVariable ["ACME_chestAccessPreflightActive", false], dialog,
        ([player, MNU_cab] call ACME_fnc_patientInteractionDistance) toFixed 1, vest MNU_cab, MNU_cab getVariable ["ACME_chestAccess_vestBusy", ""]]) call MNU_info;
};
// (the casualty may be got ready first: his chest is bared before the pads go on)
[{(MNU_done1 findIf {_x == "AED_ApplyPads"}) >= 0}, 20] call MNU_wait;
sleep 3;
["LifePak pads stay on", _why == "" && {[MNU_cab, "body", 1] call ACM_circulation_fnc_hasAED}, _why] call MNU_check;

MNU_ctx = "cabin: oxygen mask";
_why = [MNU_cab, "head", "ACME_ApplyNRB", 8] call MNU_treatDone;
private _on = [{MNU_cab getVariable ["ACME_nrb_on", false]}, 3] call MNU_wait;
sleep 3;
["the oxygen mask stays on", _why == "" && _on && {MNU_cab getVariable ["ACME_nrb_on", false]}, format ["%1; went on: %2", _why, _on]] call MNU_check;

MNU_ctx = "cabin: airway";
_why = [MNU_cab, "head", "CheckAirway", 12] call MNU_treatDone;
["the airway check runs to its end", _why == "" && {(MNU_done1 findIf {_x == "CheckAirway"}) >= 0}, format ["%1; done: %2", _why, MNU_done1]] call MNU_check;

MNU_ctx = "cabin: pulse";
// (in a vehicle it is read at once, without the watch; the log tells that it was)
_why = [MNU_cab, "leftarm", "CheckPulse"] call MNU_treat;
_on = [{((MNU_cab getVariable ["ace_medical_log_activity", []]) findIf {"felt for a" in str _x}) >= 0}, 5] call MNU_wait;
["the pulse can be felt", _why == "" && _on, format ["%1; read: %2", _why, _on]] call MNU_check;
sleep 1;

MNU_ctx = "cabin: respirations";
_why = [MNU_cab, "body", "ACME_MeasureRespirations"] call MNU_treat;
_on = [{(uiNamespace getVariable ["ACME_RespirationSession", []]) isNotEqualTo []}, 5] call MNU_wait;
sleep 2;
["breaths can be counted", _why == "" && _on && {(uiNamespace getVariable ["ACME_RespirationSession", []]) isNotEqualTo []}, format ["%1; began: %2", _why, _on]] call MNU_check;
[false, false, -1, true] call ACME_fnc_respirationStop; sleep 1;

MNU_ctx = "cabin: aboard";
["he counts as aboard that vehicle", ([MNU_cab] call ACME_fnc_patientVehicle) isEqualTo _air, str ([MNU_cab] call ACME_fnc_patientVehicle)] call MNU_check;
_air engineOn true;
[{isEngineOn (vehicle player)}, 4] call MNU_wait;
isNil {
    // one tick of the ventilator's battery, as if ten seconds had passed (no ventilator is set up here)
    {MNU_cab setVariable _x} forEach [["ACME_vent_connected", true], ["ACME_vent_battLastT", CBA_missionTime - 10], ["ACME_vent_battery", 50]];
    [MNU_cab] call ACME_fnc_ventBatteryTick;
    MNU_power = [MNU_cab getVariable ["ACME_vent_battExternal", false], MNU_cab getVariable ["ACME_vent_battery", -1], isEngineOn _air];
    {MNU_cab setVariable [_x, nil, true]} forEach ["ACME_vent_connected", "ACME_vent_battLastT", "ACME_vent_battery", "ACME_vent_battExternal", "ACME_vent_battWarned"];
};
["a ventilator there runs on the vehicle's power", (MNU_power select 0) && {(MNU_power select 1) > 50}, format ["external %1, battery %2, engine on %3", MNU_power select 0, MNU_power select 1, MNU_power select 2]] call MNU_check;
_air engineOn false;

MNU_ctx = "cabin: IV";
isNil {[player, MNU_cab, "leftarm", 1, true, true, 0] call ACM_circulation_fnc_setIV};
_on = [{[MNU_cab, "leftarm", 0, -1] call ACM_circulation_fnc_hasIV}, 5] call MNU_wait;
_why = [MNU_cab, "leftarm", "ACME_IVMinigameStart"] call MNU_treat;
[{!isNull (uiNamespace getVariable ["ACME_IV_DLG", displayNull])}, 10] call MNU_wait;
sleep 2;
["the IV window opens and stays", _on && {_why == ""} && {!isNull (uiNamespace getVariable ["ACME_IV_DLG", displayNull])}, _why] call MNU_check;
call MNU_closeAll;

MNU_ctx = "cabin: one gets out";
moveOut player; sleep 0.5;
player setPosATL ((getPosATL _air) vectorAdd [30, 0, 0]);
["the pads come off when he walks away", [{!([MNU_cab, "body", 1] call ACM_circulation_fnc_hasAED)}, 5] call MNU_wait, ""] call MNU_check;
["the mask comes off when he walks away", [{!(MNU_cab getVariable ["ACME_nrb_on", false])}, 5] call MNU_wait, ""] call MNU_check;

["ace_treatmentSucceded", _eh] call CBA_fnc_removeEventHandler;
{_x call CBA_fnc_removeEventHandler} forEach _ehs;
_was params ["_a", "_b", "_c"];
ace_medical_gui_maxDistance = _a; ACM_circulation_AEDDistanceLimit = _b; ACME_nrb_maxDistance = _c;
deleteVehicle _air;
