// The two medics (actor and helper) give the full treatment. Each has his own group of casualties (plan.sqf).
//
// How it is given: every treatment is asked for as the medical menu does (ace_medical_treatment_fnc_canTreat with the
// real class), then finished with ACE's own code for a finished progress bar (ace_medical_treatment_fnc_treatmentSuccess),
// which runs the callback from the config. Only the bar, the animation and the use of the item are left out: with
// them 30 casualties would take over half an hour. One treatment in block B goes the whole real way (LOD_realEntry).
// Not through a player's hands (written as INFO "short cuts" too):
//   IV        the event that ACM_circulation_fnc_setIV sends after a successful stick (it can fail by chance)
//   infusion  ACME_fnc_registerBagMedication, which the Inject button of the infusion window calls
//   ventilator start  the variables that the panel's CONNECT screen sets (weight 70, SIMV VC PS)
//   stand, litter, carrier, oxygen, power  the functions that the menu entries and buttons call

LOD_standSaid = "";
["ACME_ivStandMessage", {LOD_standSaid = _this param [0, ""]}] call CBA_fnc_addEventHandler;
LOD_times = [];
LOD_acts = createHashMap;       // treatment -> [asked, allowed, worked]
LOD_note = {
    params ["_name", "_can", "_ok"];
    private _r = LOD_acts getOrDefault [_name, [0, 0, 0]];
    LOD_acts set [_name, [(_r select 0) + 1, (_r select 1) + parseNumber _can, (_r select 2) + parseNumber _ok]];
    if (!_can || {!_ok}) then {["setup", "not done", format ["%1 on casualty %2: allowed %3, worked %4", _name, _i, _can, _ok]] call LOD_info};
};

LOD_ready = {
    // a medic with empty hands and a big pack
    removeAllWeapons player;
    removeBackpackGlobal player;
    player addBackpack "B_Carryall_khk";
    player setVariable ["ace_medical_medicClass", 2, true];
    player setUnitTrait ["Medic", true];
    player enableStamina false;
    player enableFatigue false;
    for "_k" from 1 to 4 do {player addItemToBackpack "ACME_OxygenTank_425"};
};
LOD_kit = {
    // what is used up or handed over is filled up again before each casualty
    {
        private _item = _x;
        if (([player, _item, false] call ACME_fnc_itemCount) < 1) then {player addItemToBackpack _item};
        if (([player, _item, false] call ACME_fnc_itemCount) < 1) then {["setup", "kit", format ["no room for %1", _item]] call LOD_info};
    } forEach ["ACME_IGel", "ACME_NRBMask", "ACME_Ventilator", "ACME_HPMK"];
};

// one treatment: [casualty, body part, class, what must be true afterwards, seconds to wait for it]
LOD_act = {
    params ["_pat", "_part", "_class", ["_done", {true}], ["_limit", 3]];
    private _can = [{params ["_p", "_b", "_c"]; [player, _p, _b, _c] call ace_medical_treatment_fnc_canTreat}, 1.5, [_pat, _part, _class]] call LOD_wait;
    private _ok = false;
    if (_can) then {
        isNil {[[player, _pat, _part, _class, player, "", false]] call ace_medical_treatment_fnc_treatmentSuccess};
        _ok = [_done, _limit, [_pat]] call LOD_wait;
    };
    [_class, _can, _ok] call LOD_note;
    _ok
};

LOD_stand = {
    params ["_pos"];
    player setPosATL _pos;
    player setVelocity [0, 0, 0];
    // the server judges the distance, so his place has to get there first
    sleep 0.45;
};

LOD_treat = {
    params ["_i"];
    private _t0 = diag_tickTime;
    private _pat = LOD_pats select _i;
    (LOD_slots select _i) params ["_pos", "_kind", "_c"];
    (_pat getVariable ["LOD_things", [objNull, objNull, objNull]]) params ["_monitor", "_stand", "_litter"];
    call LOD_kit;
    [_pos vectorAdd [-0.5, -0.75, 0]] call LOD_stand;

    // two IVs and a litre on each
    {["ACM_circulation_setIVLocal", [player, _pat, _x, 1, true, 0], _pat] call CBA_fnc_targetEvent} forEach ["leftarm", "rightarm"];
    private _lines = [{
        private _p = (_this select 0) getVariable ["ACM_circulation_IV_Placement", []];
        count _p > 3 && {((_p select 2) select 0) == 1} && {((_p select 3) select 0) == 1}
    }, 3, [_pat]] call LOD_wait;
    ["IV", true, _lines] call LOD_note;
    private _item = (getArray (configFile >> "ace_medical_treatment_actions" >> "SalineIV" >> "items")) param [0, "ACE_salineIV"];
    {[player, _pat, _x, "SalineIV", player, _item, true, 0] call ace_medical_treatment_fnc_ivBag} forEach ["leftarm", "rightarm"];

    // the monitor that lies beside him, its five sensors, and on
    [_pat, "body", "ACME_TempusProSetup", {!isNull ((_this select 0) getVariable ["ACME_eq_pro", objNull])}] call LOD_act;
    private _dev = _pat getVariable ["ACME_eq_pro", objNull];
    if (!isNull _dev) then {
        {[_pat, _x select 0, _x select 1] call LOD_act} forEach [["body", "ACME_TempusProECGAttach"], ["rightarm", "ACME_TempusProSpO2Attach"],
            ["rightarm", "ACME_TempusProNIBPAttach"], ["head", "ACME_TempusProCapnoAttach"], ["body", "ACME_TempusProTemperatureAttach"]];
        [_dev, true] call ACME_fnc_tempusPower;
        private _all = [{!(false in ((_this select 0) getVariable ["acme_tempus_sensors", [false]]))}, 3, [_dev]] call LOD_wait;
        ["all sensors on", true, _all] call LOD_note;
    };

    // the airway: i-gel, ventilator and oxygen, or the mask
    if (_kind < 3) then {
        [_pat, "head", "InsertIGel", {((_this select 0) getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA"}] call LOD_act;
        private _on = [_pat, "head", "ACME_ConnectETVent", {
            private _p = _this select 0;
            _p getVariable ["ACME_vent_onPatient", false] && {_p getVariable ["ACME_vent_circuit", false]} && {!isNil {_p getVariable "ACME_vent_hasBooted"}}
        }, 5] call LOD_act;
        if (_on) then {
            sleep 0.1;
            {_pat setVariable [_x select 0, _x select 1, true]} forEach [["ACME_vent_powerOn", true], ["ACME_vent_hasBooted", true], ["ACME_vent_weight", 70],
                ["ACME_vent_mode", "SIMV VC PS"], ["ACME_vent_configured", true], ["ACME_vent_connected", true], ["ACME_vent_operator", player]];
            [_pat, "attach", player] call ACME_fnc_ventOxygenRequest;
        };
    };
    if (_kind == 3) then {
        [_pat, "head", "ACME_ApplyNRB", {(_this select 0) getVariable ["ACME_nrb_on", false]}] call LOD_act;
    };

    // the blanket
    if (_kind != 3) then {
        private _state = _pat getVariable ["ACME_hpmk_state", ""];
        if (_state == "" && {_i == 0} && {!(missionNamespace getVariable ["LOD_realDone", false])}) then {[_pat] call LOD_realEntry};
        if ((_pat getVariable ["ACME_hpmk_state", ""]) == "") then {
            [_pat, "body", "ACME_PrepHPMK", {((_this select 0) getVariable ["ACME_hpmk_state", ""]) == "prepped"}] call LOD_act;
        };
        [_pat, "body", "ACME_WrapHPMK", {((_this select 0) getVariable ["ACME_hpmk_state", ""]) == "wrapped"}] call LOD_act;
    };

    // the infusion goes into the right arm's bag
    private _bag = [{((((_this select 0) getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault ["rightarm", []]) isNotEqualTo [])}, 3, [_pat]] call LOD_wait;
    if (_bag) then {
        private _row = ((_pat getVariable "ACM_circulation_IV_Bags") get "rightarm") select 0;
        _row params ["_type", "_left", "_access", "_site", "_iv", ["_blood", -1], ["_full", 0], ["_fresh", -1]];
        private _context = [_pat, "rightarm", 0, _type, _access, _site, _iv, _blood, _full, _fresh, _left];
        private _can = [_context] call ACME_fnc_canMedicateBagContext;
        [_context, "TXA", 1000, -1, -1, -1, -1, [], 0] call ACME_fnc_registerBagMedication;
        private _ok = [{((_this select 0) getVariable ["ACME_infusion_BagMedications", []]) isNotEqualTo []}, 3, [_pat]] call LOD_wait;
        ["infusion", _can, _ok] call LOD_note;
    } else {["bag", true, false] call LOD_note};

    // the litter, and the wheeled carrier under it
    if (!isNull _litter) then {
        [player, "strap", _pat, _litter] call acme_sked_fnc_request;
        private _on = [{!isNull ((_this select 0) getVariable ["acme_sked_litter", objNull])}, 4, [_pat]] call LOD_wait;
        [["on the SKED", "on the Talon"] select (_kind in [1, 2]), true, _on] call LOD_note;
        if (_on && {_kind == 2}) then {
            [_pos vectorAdd [-1.6, 0.4, 0]] call LOD_stand;
            private _lit = _pat getVariable ["acme_sked_litter", objNull];
            private _cart = ["_this call LOD_cart", [_i]] call LOD_srv;
            if (isNil "_cart") then {_cart = objNull};
            private _can = [{[player, "cartMount", _this select 0] call acme_sked_fnc_carrierCan}, 4, [_lit]] call LOD_wait;
            [player, "cartMount", _lit] call acme_sked_fnc_request;
            private _up = [{params ["_c", "_l"]; !isNull _c && {(_c getVariable ["acme_cartLitter", objNull]) isEqualTo _l} && {!(_l getVariable ["acme_talon_busy", false])}}, 6, [_cart, _lit]] call LOD_wait;
            ["Talon on the carrier", _can, _up] call LOD_note;
        };
    };

    // the left arm's bag goes on the stand
    if (!isNull _stand) then {
        if (player distance _stand > 2.6) then {[_pos vectorAdd [-0.3, -0.75, 0]] call LOD_stand};
        private _up = false;
        // (a player who gets no for an answer asks a second time; the server's answer is written down)
        for "_try" from 1 to 2 do {
            if (_up) exitWith {};
            LOD_standSaid = "no answer";
            [_stand, _pat, true, "leftarm"] call ACME_fnc_ivStandRequest;
            _up = [{"leftarm" in ((_this select 0) getVariable ["ACME_hang_StandParts", []])}, 3, [_pat]] call LOD_wait;
            if (!_up) then {["setup", "stand", format ["casualty %1, asked %2 times, %3 m from the stand, the server said: %4", _i, _try, [player distance _stand, 2] call LOD_num, LOD_standSaid]] call LOD_info};
        };
        ["bag on the stand", true, _up] call LOD_note;
    };
    LOD_times pushBack (diag_tickTime - _t0);
};

// one treatment the whole way: medical menu entry, gloves, animation, progress bar, callback
LOD_realEntry = {
    params ["_pat"];
    LOD_realDone = true;
    private _t = diag_tickTime;
    private _began = [player, _pat, "body", "ACME_PrepHPMK"] call ace_medical_treatment_fnc_treatment;
    private _ok = [{((_this select 0) getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 20, [_pat]] call LOD_wait;
    ["real entry: Prep HPMK through the medical menu's own function", _ok, format ["started %1, done after %2 s", _began, [diag_tickTime - _t, 1] call LOD_num]] call LOD_check;
    [{isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, 8, []] call LOD_wait;
};

// all casualties of one medic from _from up to (not with) _to, then to the middle of his group, where his oxygen reaches
LOD_treatAll = {
    params ["_group", "_from", "_to"];
    LOD_times = [];
    for "_k" from _from to (_to - 1) do {
        if (((LOD_slots select _k) select 2) == _group) then {[_k] call LOD_treat};
    };
    [_group] call LOD_toMiddle;
    [_group] call LOD_lifepak;
    private _s = 0; {_s = _s + _x} forEach LOD_times;
    ["setup", "treated", format ["%1 casualties in %2 s; treatment [asked, allowed, worked] so far: %3", count LOD_times, [_s, 1] call LOD_num,
        ((keys LOD_acts) apply {format ["%1 %2", _x, LOD_acts get _x]}) joinString ", "]] call LOD_info;
};
// A LifePak with all four sensors on the first casualty of his group, who lies in the middle (one medic has one device).
// Last of all: its leads come off when he goes more than 5 m away
LOD_lifepak = {
    params ["_group"];
    private _pat = LOD_pats param [_group, objNull];
    if (isNull _pat) exitWith {};
    private _on = {
        params ["_p"];
        _p getVariable ["ACM_circulation_AED_Placement_Pads", false] && {_p getVariable ["ACM_circulation_AED_Placement_Capnograph", false]}
            && {(_p getVariable ["ACM_circulation_AED_Placement_PulseOximeter", -1]) >= 0} && {(_p getVariable ["ACM_circulation_AED_Placement_PressureCuff", -1]) >= 0}
    };
    sleep 1;
    if (_pat call _on) exitWith {};
    if (([player, "ACME_AED", false] call ACME_fnc_itemCount) < 1) then {player addItemToBackpack "ACME_AED"};
    private _can = [player, _pat] call ACM_circulation_fnc_canConnectAED;
    {[player, _pat, _x select 0, _x select 1, true, true] call ACM_circulation_fnc_setAED; sleep 0.1} forEach [["body", 0], ["leftarm", 1], ["leftarm", 2], ["head", 3]];
    private _all = [_on, 3, [_pat]] call LOD_wait;
    ["LifePak", _can, _all] call LOD_note;
};
LOD_toMiddle = {
    params ["_group"];
    player setPosATL ((LOD_centre select _group) vectorAdd [-0.2, 0.3, 0]);
    player setDir 0;
};
