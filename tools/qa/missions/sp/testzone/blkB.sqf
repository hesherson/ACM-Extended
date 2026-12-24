// Block B: transfusion menu (files-b447): Dismantle Set row + Confirm?, cancel hook paths, FAST1 IO, cooler prop.
// Based on b447probe.sqf. Runs at the Testing Zone spawn with the issued kit (coolers carried).
disableSerialization;
B_cnt = {params ["_c"]; {_x == _c} count ((uniformItems player)+(vestItems player)+(backpackItems player))};
B_dc = {params ["_code",["_args",[]]]; private _r = 0; isNil {_r = _args call _code; if (isNil "_r") then {_r = 0;};}; _r};
B_rows = {
    private _l = (findDisplay 86000) displayCtrl 86005;
    private _r = [];
    for "_i" from 0 to (lbSize _l - 1) do {_r pushBack (_l lbData _i);};
    _r
};
B_sets = {(player getVariable ["ACME_preparedIVSets",[]]) apply {_x select 0}};
B_pickCoolerBlood = {
    params ["_bag"];
    private _l = (findDisplay 86000) displayCtrl 86005;
    private _i = (call B_rows) findIf {(_x find (_bag + "|")) == 0 && {((_x splitString "|") param [2,""]) == "COOLER"}};
    if (_i >= 0) then {_l lbSetCurSel _i;};
    _i
};
B_pos = {params ["_idc"]; private _c = (findDisplay 86000) displayCtrl _idc; [_idc, ctrlShown _c, ctrlEnabled _c, ctrlText _c, (ctrlPosition _c) apply {(round (_x * 10000)) / 10000}, ctrlTextColor _c, ctrlBackgroundColor _c]};
B_prop = {
    private _vals = values (missionNamespace getVariable ["ACME_coolerProps",createHashMap]);
    if (_vals isEqualTo []) then {objNull} else {(_vals select 0) select 3}
};
B_selSet = {
    params ["_id"];
    private _sl = (findDisplay 86000) displayCtrl 86145;
    private _fi = -1;
    for "_i" from 0 to (lbSize _sl - 1) do {if (_fi < 0 && {(_sl lbData _i) == _id}) then {_fi = _i;};};
    _sl lbSetCurSel _fi;
    _fi
};
B_propMeas = {
    params ["_tag", "_o", "_cas"];
    if (isNull _o) exitWith {(format ["PROP|%1|<none>", _tag]) call TQ_log;};
    private _medic = ["leftleg","rightleg","leftupleg","rightupleg","pelvis"] apply {[_x, [_o, [player, _x] call TQ_bp] call TQ_obbDist]};
    private _casD = ["pelvis","spine3","head","leftleg","rightleg","leftarm","rightarm","leftforearm","rightforearm"] apply {[_x, [_o, [_cas, _x] call TQ_bp] call TQ_obbDist]};
    private _mn = {private _m = 99; {_m = _m min (_x select 1)} forEach _this; _m};
    (format ["PROP|%1|%2|ASL %3|bottom above ground %4|up %5|dist2D medic %6|min to medic legs %7 %8|min to casualty %9 %10", _tag, getModelInfo _o select 0,
        (getPosASLVisual _o) call TQ_f3, ([_o] call TQ_bottom) toFixed 3, (vectorUpVisual _o) call TQ_f3, (_o distance2D player) toFixed 3,
        (_medic call _mn) toFixed 3, _medic apply {[_x select 0, (_x select 1) toFixed 3]}, (_casD call _mn) toFixed 3, _casD apply {[_x select 0, (_x select 1) toFixed 3]}]) call TQ_log;
};
B_propShots = {
    params ["_tag", "_o"];
    if (isNull _o) exitWith {};
    private _c = getPosATLVisual _o;
    // 3/4 from in front of the medic's right, 2 m, and level with the ground from the side
    private _d = getDir player;
    [_c vectorAdd [2 * sin (_d + 45), 2 * cos (_d + 45), 1.0], _c vectorAdd [0, 0, 0.2], 0.7, _tag + "_34"] call TQ_at;
    [_c vectorAdd [2 * sin (_d + 100), 2 * cos (_d + 100), 0.06], _c vectorAdd [0, 0, 0.12], 0.6, _tag + "_side_ground"] call TQ_at;
};

private _p = player;
private _bag = format ["ACME_BloodBag_%1_500", missionNamespace getVariable ["ACME_coolerFillType","ON"]];
private _t0 = time;
waitUntil {sleep 0.5; count ([_p] call ACME_fnc_coolerRows) >= 2 || {time > _t0 + 40}};
sleep 1.5;
(format ["B start bag=%1 coolers carried=%2 at %3", _bag, count ([_p] call ACME_fnc_coolerRows), (getPosATL _p) call TQ_f3]) call TQ_log;

// casualty + menu
private _cas = (createGroup civilian) createUnit ["C_man_polo_1_F", _p modelToWorld [0,1.3,0], [], 0, "CAN_COLLIDE"];
_cas disableAI "ALL"; _cas allowDamage false;
[_cas, true, 900, true] call ace_medical_fnc_setUnconscious;
sleep 3;
[_p, _cas, "leftarm"] call ACM_circulation_fnc_openTransfusionMenu;
private _t = time + 10;
waitUntil {sleep 0.1; !isNull (findDisplay 86000) || {time > _t}};
sleep 2;
[{call ACME_fnc_updateTransfusionControls}] call B_dc;
sleep 1;
private _d = findDisplay 86000;
private _list = _d displayCtrl 86005;
(format ["B menu open=%1 rows=%2", !isNull _d, call B_rows]) call TQ_log;

// cooler prop: pick a cooled row
private _bi = [_bag] call B_pickCoolerBlood;
sleep 0.2;
[{[ACE_player,"pick"] call ACME_fnc_coolerPropCue}] call B_dc;
sleep 1.2;
private _prop = call B_prop;
["B_prop_shown", _bi >= 0 && {!isNull _prop}, format ["cooledRow=%1 '%2' prop=%3", _bi, (call B_rows) param [_bi,""], _prop]] call TQ_check;
["shown", _prop, _cas] call B_propMeas;
["b_cooler", _prop] call B_propShots;

// build a Y set from the carried cooler; one still while the draw runs
private _sets0 = call B_sets;
[{[] call ACME_fnc_transfusionYTubing}] call B_dc;
sleep 0.6;
private _all = call B_rows;
private _si = _all findIf {(_x find "ACE_salineIV_500|") == 0};
if (_si < 0) then {_si = _all findIf {private _s = _x splitString "|"; [_s param [0,""], _s param [1,""]] call ACME_fnc_isSalineItem};};
private _salCls = ((_all param [_si,""]) splitString "|") param [0,""];
_list lbSetCurSel _si;
sleep 0.2;
private _c = getPosATLVisual _prop; private _dd = getDir player;
[_c vectorAdd [2 * sin (_dd + 45), 2 * cos (_dd + 45), 1.0], _c vectorAdd [0, 0, 0.3], 0.75] call TQ_aim;
uiSleep 0.8;
private _tA = diag_tickTime;
[{call ACME_fnc_yAutoBuild}] call B_dc;
sleep 0.4;
"b_cooler_draw_04s.png" call T_shot;
["draw 0.4s", call B_prop, _cas] call B_propMeas;
sleep 0.5;
"b_cooler_draw_09s.png" call T_shot;
(format ["SHOT b_cooler_draw_04s / 09s|drawPending=%1", missionNamespace getVariable ["ACME_yCoolerDrawPending",[]]]) call TQ_log;
waitUntil {sleep 0.1; count (call B_sets) > count _sets0 || {diag_tickTime > _tA + 15}};
sleep 0.5;
private _yset = ((call B_sets) - _sets0) param [0,""];
(format ["B built set=%1 after %2s saline=%3", _yset, (round ((diag_tickTime - _tA) * 10)) / 10, _salCls]) call TQ_log;

// the Prepared IV sets row
[{[true] call ACME_fnc_togglePreparedSets}] call B_dc;
sleep 0.8;
private _fi = [_yset] call B_selSet;
sleep 0.3;
[{call ACME_fnc_updateTransfusionControls}] call B_dc;
sleep 0.5;
private _pH = [86141] call B_pos; private _pP = [86121] call B_pos; private _pD = [86142] call B_pos;
(format ["B rowpos hang=%1 prep=%2 dismantle=%3", _pH, _pP, _pD]) call TQ_log;
["B_row", _fi >= 0 && {_pD select 1} && {(_pD select 3) == "Dismantle Set"} && {abs ((_pH#4#1) - (_pD#4#1)) < 0.0015} && {abs ((_pP#4#1) - (_pD#4#1)) < 0.0015},
    format ["row texts '%1' / '%2' / '%3' y %4 %5 %6 dismantle color %7", _pH#3, _pP#3, _pD#3, _pH#4#1, _pP#4#1, _pD#4#1, _pD#5]] call TQ_check;
call TQ_camOff; uiSleep 0.8;
"b_menu_dismantle_row.png" call T_shot;
"SHOT b_menu_dismantle_row (player view; SQF screenshot holds the 3D scene only)" call TQ_log;

// first press arms
[{[] call ACME_fnc_transfusionYTubing}] call B_dc;
sleep 0.5;
private _arm = _d getVariable ["ACME_txDismantleArm",""];
private _pD2 = [86142] call B_pos;
["B_confirm", _arm == _yset && {(_pD2 select 3) == "Confirm?"} && {_yset in (call B_sets)}, format ["arm='%1' 86142=%2", _arm, _pD2]] call TQ_check;
"b_menu_confirm.png" call T_shot;
"SHOT b_menu_confirm (player view)" call TQ_log;

// cancel hook: count the ButtonClick handlers the layout put on the buttons (probe handler index = handlers before it)
private _btns = (allControls _d) select {(ctrlType _x) in [1,11,16] && {ctrlIDC _x != 86142}};
private _hooked = 0;
{
    private _i = _x ctrlAddEventHandler ["ButtonClick", {false}];
    if (_i >= 1) then {_hooked = _hooked + 1};
    _x ctrlRemoveEventHandler ["ButtonClick", _i];
} forEach _btns;
(format ["B cancel hook: %1 of %2 buttons (types 1/11/16, not 86142) already carry a ButtonClick handler", _hooked, count _btns]) call TQ_log;
// (a) another button, (b) a tab: the hook's own code on that control; (c) another set: the real update path
{
    _x params ["_tag", "_idc"];
    // arm only when not armed (a press on an armed set confirms and dismantles it)
    [_yset] call B_selSet; sleep 0.2;
    [{call ACME_fnc_updateTransfusionControls}] call B_dc; sleep 0.3;
    if ((_d getVariable ["ACME_txDismantleArm",""]) != _yset) then {[{[] call ACME_fnc_transfusionYTubing}] call B_dc;};
    sleep 0.4;
    private _before = _d getVariable ["ACME_txDismantleArm",""];
    private _ctl = _d displayCtrl _idc;
    [{(ctrlParent (_this select 0)) setVariable ["ACME_txDismantleArm",""]; false}, [_ctl]] call B_dc;
    [{call ACME_fnc_updateTransfusionControls}] call B_dc;
    sleep 0.4;
    private _after = _d getVariable ["ACME_txDismantleArm",""];
    [format ["B_cancel_%1", _tag], _before == _yset && {_after == ""} && {ctrlText (_d displayCtrl 86142) == "Dismantle Set"},
        format ["ctrl %1 (%2) arm before '%3' after '%4' label '%5'", _idc, ctrlText _ctl, _before, _after, ctrlText (_d displayCtrl 86142)]] call TQ_check;
} forEach [["a_button", 86144], ["b_tab", 86214]];
[_yset] call B_selSet; sleep 0.2;
[{call ACME_fnc_updateTransfusionControls}] call B_dc; sleep 0.3;
if ((_d getVariable ["ACME_txDismantleArm",""]) != _yset) then {[{[] call ACME_fnc_transfusionYTubing}] call B_dc;};
sleep 0.4;
private _before = _d getVariable ["ACME_txDismantleArm",""];
((_d displayCtrl 86145) lbSetCurSel -1);
[{call ACME_fnc_updateTransfusionControls}] call B_dc;
sleep 0.4;
["B_cancel_c_otherSet", _before == _yset && {(_d getVariable ["ACME_txDismantleArm",""]) == ""},
    format ["sets %1; selection -> none; arm before '%2' after '%3' label '%4'", call B_sets, _before, _d getVariable ["ACME_txDismantleArm",""], ctrlText (_d displayCtrl 86142)]] call TQ_check;
"B note: the real mouse wiring (ButtonClick from a click) is still unverified on Ws47; ctrlActivate fires no ButtonClick there" call TQ_log;

// confirm path
[_yset] call B_selSet; sleep 0.3;
[{call ACME_fnc_updateTransfusionControls}] call B_dc; sleep 0.4;
_d setVariable ["ACME_txDismantleArm",""];
[{call ACME_fnc_updateTransfusionControls}] call B_dc; sleep 0.3;
[{[] call ACME_fnc_transfusionYTubing}] call B_dc; sleep 0.4;
private _armed = (_d getVariable ["ACME_txDismantleArm",""]) == _yset;
[{[] call ACME_fnc_transfusionYTubing}] call B_dc;
_t = time + 10;
waitUntil {sleep 0.1; !(_yset in (call B_sets)) || {time > _t}};
sleep 1;
["B_dismantled", _armed && {!(_yset in (call B_sets))}, format ["armedFirst=%1 setGone=%2 label '%3'", _armed, !(_yset in (call B_sets)), ctrlText (_d displayCtrl 86142)]] call TQ_check;

// close: the prop goes away
private _pr = call B_prop;
private _c2 = getPosATLVisual _pr;
closeDialog 0;
sleep 1.5;
[_c2 vectorAdd [2 * sin (_dd + 45), 2 * cos (_dd + 45), 1.0], _c2 vectorAdd [0, 0, 0.2], 0.7] call TQ_aim;
uiSleep 0.6; "b_cooler_after_close_15s.png" call T_shot;
private _near = count ((nearestObjects [player, [], 3, true]) select {(getModelInfo _x select 0) find "bloodcooler" == 0});
["B_prop_gone", isNull (call B_prop) && {_near == 0}, format ["props=%1 coolerModelsNear=%2 firstPropNull=%3", count values (missionNamespace getVariable ["ACME_coolerProps",createHashMap]), _near, isNull _pr]] call TQ_check;
call TQ_camOff;

// a real FAST1 IO
sleep 1;
_p addItem "ACME_IO_FAST";
private _hasIO0 = [_cas, "body"] call ACM_circulation_fnc_hasIO;
private _tS = diag_tickTime;
private _started = [{_this call ace_medical_treatment_fnc_treatment}, [_p, _cas, "body", "InsertIO_FAST1"]] call B_dc;
waitUntil {sleep 0.05; ([_cas, "body"] call ACM_circulation_fnc_hasIO) || {diag_tickTime > _tS + 12}};
private _secs = diag_tickTime - _tS;
["B_FAST1", _started isEqualTo true && {!_hasIO0} && {[_cas, "body"] call ACM_circulation_fnc_hasIO} && {_secs <= 3.6},
    format ["started=%1 hadIO=%2 hasIO after %3 s", _started, _hasIO0, (round (_secs * 100)) / 100]] call TQ_check;
sleep 2;
deleteVehicle _cas;
