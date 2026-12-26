// The blocks. Each one makes its own casualties, works on them, and asks the server for the verdicts.
SYN_ph = {params ["_name", ["_extra", 0]]; ["SYN_sPhase", [_name, _extra]] call SYN_srv; (format ["PHASE|%1|%2 s", _name, (call SYN_clock) toFixed 1]) call SYN_info};
SYN_val = {params ["_l", "_n"]; ["SYN_sValue", [_l, _n]] call SYN_srv};
SYN_all = {
    // do all machines hold a value that passes the test? [label, name, code on _this] -> [all, text]
    params ["_l", "_n", "_test"];
    private _r = [_l, _n] call SYN_val;
    if !(_r isEqualType []) exitWith {[false, "no reply from the server"]};
    _r = _r select {(_x select 2) < 3};         // (a machine that is gone does not count)
    [_r isNotEqualTo [] && {(_r findIf {!((_x select 1) call _test)}) < 0}, (_r apply {format ["%1: %2", _x select 0, (str (_x select 1)) select [0, 90]]}) joinString ", "]
};
SYN_begin = {
    params ["_b", "_rows"];
    (format ["BLOCK|%1 begins|%2 casualties|%3 s", _b, count _rows, (call SYN_clock) toFixed 1]) call SYN_info;
    [_b + ".setup"] call SYN_ph;
    ["SYN_sMake", [_rows]] call SYN_srv;
    private _ok = [{(_this select 0) findIf {isNull ([_x select 0] call SYN_cas_)} < 0}, 15, [_rows]] call SYN_wait;
    [_b + ".made", _ok, format ["%1 casualties are there for the actor", count _rows]] call SYN_case;
    sleep 11;
    _rows apply {_x select 0}
};
SYN_end = {
    // [block, labels, verdict names]: the control, the verdicts, what is meant, and clear the ground
    params ["_b", "_ls", ["_after", 24]];
    [_b + ".settle"] call SYN_ph;
    sleep _after;                               // (the vital signs go out every 10 to 20 s)
    private _none = _ls select {"_none" in _x};
    {
        private _l = _x;
        private _bad = [];
        {
            _x params ["_n", "_test"];
            ([_l, _n, _test] call SYN_all) params ["_ok", "_txt"];
            if (!_ok) then {_bad pushBack (_n + " " + _txt)};
        } forEach [
            ["acm_circulation_iv_bags", {_this isEqualTo "#nil" || {_this isEqualTo []}}],
            ["acme_medicationadmitted", {_this isEqualTo "#nil" || {_this isEqualTo []}}],
            ["ace_medical_medications", {_this isEqualTo "#nil" || {_this isEqualTo []}}],
            ["acm_airway_airwayitem_oral", {_this isEqualTo "#nil" || {_this isEqualTo ""}}],
            ["acme_vent_onpatient", {_this isEqualTo "#nil" || {_this isEqualTo false}}],
            ["ace_medical_tourniquets", {_this isEqualTo "#nil" || {_this isEqualType [] && {(_this findIf {_x != 0}) < 0}}}],
            ["acme_hpmk_state", {_this isEqualTo "#nil" || {_this isEqualTo ""}}]
        ];
        [_b + ".control.untouched", _bad isEqualTo [], format ["%1 got no treatment and shows none on any machine%2", _l, if (_bad isEqualTo []) then {""} else {": " + (_bad joinString "; ")}]] call SYN_case;
    } forEach _none;
    ["SYN_sVerdict", [_b, _ls], 20] call SYN_srv;
    if (_none isNotEqualTo []) then {
        // (each machine holds another value of this test variable: the comparison must have found it)
        private _found = ["SYN_sProbe"] call SYN_srv;
        [_b + ".control.probe", _found isEqualType [] && {count _found >= 2}, format ["the deliberately different test variable was noticed on %1", _found]] call SYN_case;
    };
    ["SYN_sMeant", [_ls], 20] call SYN_srv;
    ["SYN_sDrop", [_ls]] call SYN_srv;
    sleep 1;
    (format ["BLOCK|%1 ends|%2 s", _b, (call SYN_clock) toFixed 1]) call SYN_info;
};
SYN_jumpCase = {
    // the values over the owner changes of this step
    params ["_id"];
    private _r = ["SYN_sJumps"] call SYN_srv;
    if !(_r isEqualType []) exitWith {[_id, "no reply from the server"] call SYN_skipped};
    if (_r isEqualTo []) exitWith {[_id, "no owner change was seen in this step"] call SYN_skipped};
    // (the casualty under compressions: the medic who left took the compressions with him, so his pulse does end there)
    private _bad = _r select {(_x select 3) isNotEqualTo [] && {!((_x select 0) == "d_cpr" && {_id == "D.values.gone"})}};
    [_id, _bad isEqualTo [], format ["%1 owner changes|values that jumped: %2", count _r,
        if (_bad isEqualTo []) then {"none"} else {(_bad apply {format ["%1 (%2 to %3): %4", _x select 0, _x select 1, _x select 2, (_x select 3) joinString ", "]}) joinString "; "}]] call SYN_case;
};
SYN_vol = {
    // ml left in all bags, as the owner has it
    params ["_l"];
    private _o = (["SYN_sOwners", [[_l]]] call SYN_srv) param [0, ""];
    private _r = [_l, "acm_circulation_iv_bags"] call SYN_val;
    private _i = _r findIf {(_x select 0) == _o};
    if (_i < 0) exitWith {-1};
    private _map = (_r select _i) select 1; private _sum = 0;
    if (_map isEqualType []) then {{{_sum = _sum + (_x select 1)} forEach (_x select 1)} forEach _map};
    _sum
};
SYN_line14 = {
    // needle and running bag on one arm, a drug in it
    params ["_l", ["_part", "rightarm"], ["_mg", 100]];
    [_l] call SYN_fNear;
    private _a = [_l, _part, 2, "ACME_IV_14g", 1] call SYN_fIV;
    [{[(_this select 0), (_this select 1), true, 1] call ACME_fnc_transfusionAccessValid}, 6, [[_l] call SYN_cas_, _part]] call SYN_wait;
    private _b = [_l, _part, 1] call SYN_fHang;
    [{([(_this select 0), (_this select 1)] call SYN_bagsOf) isNotEqualTo []}, 6, [[_l] call SYN_cas_, _part]] call SYN_wait;
    private _c = if (_mg > 0) then {[_l, _part, "Ketamine", _mg] call SYN_fInfuse} else {"-"};
    (format ["SETUP|%1|needle %2|bag %3|drug in the bag %4", _l, _a, _b, _c]) call SYN_info;
};
SYN_ventOn = {
    // i-gel, ventilator, running
    params ["_l"];
    private _a = [_l, "head", "InsertIGel"] call SYN_fTreat;
    sleep 0.5;
    private _b = [_l] call SYN_fVentAttach;
    private _c = [_l] call SYN_fVentStart;
    private _d = [{(_this select 0) getVariable ["ACME_vent_driving", false]}, 10, [[_l] call SYN_cas_]] call SYN_wait;
    (format ["SETUP|%1|i-gel %2|ventilator attached %3|started %4|driving %5", _l, _a, _b, _c, _d]) call SYN_info;
    _d
};
SYN_used = {
    // [block check, items the two medics used, devices that are in place, text]
    params ["_id", "_used", "_there", "_what"];
    [_id, _used == _there, format ["%1: used %2, in place %3", _what, _used, _there]] call SYN_case;
};
SYN_countBoth = {
    // how many of an item both medics have now
    params ["_item"];
    private _id = ["SYN_count", [_item]] call SYN_other;
    private _h = [_id, 8] call SYN_answer;
    ([_item] call SYN_count) + (if (_h isEqualType 0) then {_h} else {0})
};

// ======== A: two medics treat the same casualty at the same moment ========
SYN_blockA = {
    private _ls = ["A", [["a_iv"], ["a_io"], ["a_drug"], ["a_bag"], ["a_tq"], ["a_seal", "holes"], ["a_hpmk"], ["a_mon"], ["a_cpr", "arrest"], ["a_air"], ["a_vent"], ["a_none"]]] call SYN_begin;

    ["A.needle"] call SYN_ph;
    [ "SYN_fNear", ["a_iv"], "SYN_fNear", ["a_iv"]] call SYN_both;
    private _n = (["ACME_IV_16g"] call SYN_countBoth) + (["ACME_IV_18g"] call SYN_countBoth);
    ["SYN_fIV", ["a_iv", "rightarm", 1, "ACME_IV_16g", 1], "SYN_fIV", ["a_iv", "rightarm", 5, "ACME_IV_18g", 1]] call SYN_both;
    sleep 4;
    private _p = ["a_iv"] call SYN_cas_;
    private _there = {_x > 0} count (((_p getVariable ["ACM_circulation_IV_Placement", []]) param [3, []]) select {_x isEqualType 0});
    ["A.needle.items", _n - ((["ACME_IV_16g"] call SYN_countBoth) + (["ACME_IV_18g"] call SYN_countBoth)), _there, "a 16g and an 18g into the same vein"] call SYN_used;

    ["A.drill"] call SYN_ph;
    _n = ["ACME_IO_EZ"] call SYN_countBoth;
    private _r = ["SYN_fTreat", ["a_io", "leftleg", "InsertIO_EZ"], "SYN_fTreat", ["a_io", "leftleg", "InsertIO_EZ"]] call SYN_both;
    sleep 2;
    _p = ["a_io"] call SYN_cas_;
    _there = [0, 1] select ([_p, "leftleg", 0] call ACM_circulation_fnc_hasIO);
    ["A.drill.items", _n - (["ACME_IO_EZ"] call SYN_countBoth), _there, format ["two bone needles into the same leg %1", _r]] call SYN_used;

    ["A.drug"] call SYN_ph;
    [["a_drug"] call SYN_cas_, SYN_side] call SYN_beside;
    ["a_drug", "rightarm", 2, "ACME_IV_14g", 1] call SYN_fIV;
    _p = ["a_drug"] call SYN_cas_;
    _n = ["ACE_epinephrine"] call SYN_countBoth;
    _r = ["SYN_fTreat", ["a_drug", "rightleg", "Epinephrine"], "SYN_fTreat", ["a_drug", "rightleg", "Epinephrine"]] call SYN_both;
    sleep 2;
    _there = {((_x param [0, ""]) isEqualType "") && {"epinephrine" in toLowerANSI (_x param [0, ""])}} count (_p getVariable ["ace_medical_medications", []]);
    ["A.drug.injectors", _n - (["ACE_epinephrine"] call SYN_countBoth), _there, format ["two epinephrine injectors at once %1", _r]] call SYN_used;
    // 2 ml of 50 mg/ml from each
    ["SYN_fPush", ["a_drug", "rightarm", "Ketamine", 2], "SYN_fPush", ["a_drug", "rightarm", "Ketamine", 2]] call SYN_both;
    private _got = [{((_this select 0) getVariable ["ACME_medicationAdmitted", createHashMap]) getOrDefault ["Ketamine_IV", 0] >= 199}, 15, [_p]] call SYN_wait;
    sleep 3;      // (the machines report what they hold about once a second)
    ([ "a_drug", "acme_medicationadmitted", {_this isEqualType [] && {(_this findIf {(_x select 0) == str "Ketamine_IV" && {abs ((_x select 1) - 200) < 1}}) >= 0}}] call SYN_all) params ["_ok", "_txt"];
    ["A.drug.push", _ok, format ["two pushes of 100 mg at once must add up to 200 mg everywhere|%1", _txt]] call SYN_case;
    (["a_drug", "rightarm", "TXA", 2, 1, 100] call SYN_fPushOffered) params ["_doses", "_held"];
    ["A.drug.offered", _doses isEqualTo [100, 100, 100, 100, 100, 100, 100, 100] && {abs (_held - 2) < 0.01},
        format ["eight pushes of 100 mg while the drug box takes the syringe in, and an older one of 200 mg stays|mg given: %1|ml kept: %2 of 2", _doses, _held]] call SYN_case;

    ["A.bag"] call SYN_ph;
    ["SYN_fNear", ["a_bag"], "SYN_fNear", ["a_bag"]] call SYN_both;
    ["a_bag", "rightarm", 2, "ACME_IV_14g", 1] call SYN_fIV;
    ["a_bag", "leftarm", 2, "ACME_IV_14g", 1] call SYN_fIV;
    _p = ["a_bag"] call SYN_cas_;
    [{[(_this select 0), "leftarm", true, 1] call ACME_fnc_transfusionAccessValid && {[(_this select 0), "rightarm", true, 1] call ACME_fnc_transfusionAccessValid}}, 6, [_p]] call SYN_wait;
    sleep 1;
    _n = ["ACE_salineIV_500"] call SYN_countBoth;
    ["SYN_fHang", ["a_bag", "rightarm", 1], "SYN_fHang", ["a_bag", "rightarm", 1]] call SYN_both;
    sleep 3;
    private _bags = [_p, "rightarm"] call SYN_bagsOf;
    ["A.bag.items", _n - (["ACE_salineIV_500"] call SYN_countBoth), count _bags, "two bags on the same needle"] call SYN_used;
    private _uids = _bags apply {_x select 0};
    ["A.bag.names", count (_uids arrayIntersect _uids) == count _uids, format ["every bag has its own mark: %1", _uids]] call SYN_case;
    if (_uids isEqualTo []) then {["A.bag.move", "no bag is hanging"] call SYN_skipped} else {
        private _u = _uids select 0;
        _r = ["SYN_fMove", ["a_bag", _u, "rightarm", "leftarm", 1], "SYN_fMove", ["a_bag", _u, "rightarm", "leftarm", 1]] call SYN_both;
        sleep 2;
        private _all = ([_p, "rightarm"] call SYN_bagsOf) + ([_p, "leftarm"] call SYN_bagsOf);
        private _times = {(_x select 0) == _u} count _all;
        ["A.bag.move", _times == 1 && {count _all == count _bags}, format ["both move the same bag %1: it is there %2 time(s), %3 of %4 bags in all", _r, _times, count _all, count _bags]] call SYN_case;
    };

    ["A.limb"] call SYN_ph;
    _r = ["SYN_fTreat", ["a_tq", "leftarm", "ApplyTourniquet"], "SYN_fTreat", ["a_tq", "leftarm", "ApplyTourniquet"]] call SYN_both;
    sleep 1.5;
    (["a_tq", "ace_medical_tourniquets", {_this isEqualType [] && {(_this param [2, 0]) > 0}}] call SYN_all) params ["_okT", "_txtT"];
    ["A.limb.tourniquet", _okT, format ["both put a tourniquet on the same arm %1|%2", _r, _txtT]] call SYN_case;
    // (the mask is put on by the menu's own action; it needs the oxygen tank in the pack)
    _r = ["SYN_fTreat", ["a_tq", "head", "ACME_ApplyNRB"], "SYN_fTreat", ["a_tq", "head", "ACME_ApplyNRB"]] call SYN_both;
    sleep 1.5;
    (["a_tq", "acme_nrb_on", {_this isEqualTo true}] call SYN_all) params ["_okN", "_txtN"];
    ["A.limb.mask", _okN, format ["both put the oxygen mask on %1|%2", _r, _txtN]] call SYN_case;

    ["A.seal"] call SYN_ph;
    _n = ["ACME_ChestSeal"] call SYN_countBoth;
    _r = ["SYN_fSealOpen", ["a_seal"], "SYN_fSealOpen", ["a_seal"], 45] call SYN_both;
    if ((_r select 0) isEqualTo true && {(_r select 1) isEqualTo true}) then {
        _r = ["SYN_fSealPut", [], "SYN_fSealPut", []] call SYN_both;
        sleep 2;
        ["A.seal.items", _n - (["ACME_ChestSeal"] call SYN_countBoth), 1, format ["two seals on the same hole %1", _r]] call SYN_used;
    } else {
        ["SYN_fSealPut", [], "SYN_fSealPut", []] call SYN_both;     // (closes the screens)
        ["A.seal.items", format ["the chest screen did not open for both: %1", _r]] call SYN_skipped;
    };

    ["A.wrap"] call SYN_ph;
    _n = ["ACME_HPMK"] call SYN_countBoth;
    _r = ["SYN_fTreat", ["a_hpmk", "body", "ACME_PrepHPMK"], "SYN_fTreat", ["a_hpmk", "body", "ACME_PrepHPMK"]] call SYN_both;
    sleep 1;
    private _r2 = ["SYN_fTreat", ["a_hpmk", "body", "ACME_WrapHPMK"], "SYN_fTreat", ["a_hpmk", "body", "ACME_WrapHPMK"]] call SYN_both;
    sleep 2;
    (["a_hpmk", "acme_hpmk_state", {_this isEqualTo "wrapped"}] call SYN_all) params ["_okH", "_txtH"];
    ["A.wrap.state", _okH, format ["both prepare and wrap %1 %2|%3", _r, _r2, _txtH]] call SYN_case;
    ["A.wrap.items", _n - (["ACME_HPMK"] call SYN_countBoth), 1, "two blankets for one casualty"] call SYN_used;

    ["A.monitor"] call SYN_ph;
    private _mon = ["a_mon"] call SYN_fMonitor;
    if (_mon) then {
        _r = ["SYN_fTreat", ["a_mon", "body", "ACME_TempusProECGAttach"], "SYN_fTreat", ["a_mon", "rightarm", "ACME_TempusProSpO2Attach"]] call SYN_both;
        ["A.monitor.sensors", ((_r select 0) param [0, false]) isEqualTo true && {(((_r select 1) param [0, false])) isEqualTo true}, format ["leads and finger clip put on at the same time %1 (the agreement is in A.agree.a_mon)", _r]] call SYN_case;
    } else {["A.monitor.sensors", "the monitor could not be set up"] call SYN_skipped};

    ["A.cpr"] call SYN_ph;
    _r = ["SYN_fCPR", ["a_cpr"], "SYN_fCPR", ["a_cpr"]] call SYN_both;
    ["A.cpr.one", ({_x isEqualTo true} count _r) == 1, format ["both start compressions: actor %1, helper %2 (one of them must get it)", _r select 0, _r select 1]] call SYN_case;
    sleep 5;
    ["SYN_fStop", [], "SYN_fStop", []] call SYN_both;
    sleep 2;
    (["a_cpr", "acm_circulation_cpr_medic", {_this in ["#nil", "#none"]}] call SYN_all) params ["_okC", "_txtC"];
    ["A.cpr.free", _okC, format ["after both stopped nobody holds the chest|%1", _txtC]] call SYN_case;
    _r = ["SYN_fBVM", ["a_cpr"], "SYN_fBVM", ["a_cpr"]] call SYN_both;
    ["A.bvm.one", ({_x isEqualTo true} count _r) == 1, format ["both start bagging: actor %1, helper %2 (one of them must get it)", _r select 0, _r select 1]] call SYN_case;
    sleep 5;
    ["SYN_fStop", [], "SYN_fStop", []] call SYN_both;
    sleep 2;
    (["a_cpr", "acm_breathing_bvm_medic", {_this in ["#nil", "#none"]}] call SYN_all) params ["_okB", "_txtB"];
    ["A.bvm.free", _okB, format ["after both stopped nobody holds the mask|%1", _txtB]] call SYN_case;

    ["A.airway"] call SYN_ph;
    _n = (["ACME_OPA"] call SYN_countBoth) + (["ACME_IGel"] call SYN_countBoth);
    _r = ["SYN_fTreat", ["a_air", "head", "InsertOPA"], "SYN_fTreat", ["a_air", "head", "InsertIGel"]] call SYN_both;
    sleep 3;
    private _item = (["a_air"] call SYN_cas_) getVariable ["ACM_airway_AirwayItem_Oral", ""];
    ["A.airway.items", _n - ((["ACME_OPA"] call SYN_countBoth) + (["ACME_IGel"] call SYN_countBoth)), [0, 1] select (_item != ""), format ["an OPA and an i-gel at once %1, in the mouth now '%2'", _r, _item]] call SYN_used;

    ["A.vent"] call SYN_ph;
    // (an i-gel can fail or be refused, for vomit in the mouth for example; without one no ventilator goes on)
    for "_try" from 1 to 3 do {
        if ([([(["a_vent"] call SYN_cas_)] call ACME_fnc_ventCanAttach)] isEqualTo [true]) exitWith {};
        // (he vomits now and then, by chance: this step is about the ventilator)
        {(["a_vent"] call SYN_cas_) setVariable ["ACM_airway_AirwayObstruction" + _x, 0, true]} forEach ["Vomit_State", "Blood_State"]; sleep 0.5;
        _r = ["a_vent", "head", "InsertIGel"] call SYN_fTreat; sleep 1.5;
        (format ["VENT|i-gel, try %1: %2, in the mouth '%3'", _try, _r, (["a_vent"] call SYN_cas_) getVariable ["ACM_airway_AirwayItem_Oral", ""]]) call SYN_info;
    };
    _n = ["ACME_Ventilator"] call SYN_countBoth;
    ["SYN_fVentAttach", ["a_vent"], "SYN_fVentAttach", ["a_vent"]] call SYN_both;
    sleep 2;
    ["A.vent.items", _n - (["ACME_Ventilator"] call SYN_countBoth), 1, "two ventilators for one casualty"] call SYN_used;
    ["SYN_fClose"] call SYN_other;
    private _st = ["a_vent"] call SYN_fVentStart;
    private _pan = ["SYN_fVentPanel", ["a_vent"], "SYN_fVentPanel", ["a_vent"]] call SYN_both;
    if (_st isEqualTo true && {(_pan select 0) isEqualTo true} && {(_pan select 1) isEqualTo true}) then {
        // three clicks up and three clicks down on the same dial
        _r = ["SYN_fDial", ["a_vent", 1, 3], "SYN_fDial", ["a_vent", -1, 3]] call SYN_both;
        sleep 5;
        private _v = ["a_vent", "acme_vent_bpm"] call SYN_val;
        private _set = (_v apply {_x select 1}); _set = _set arrayIntersect _set;
        ["A.vent.dial", count _set == 1, format ["both turn the breath rate dial at once|%1", _v apply {[_x select 0, _x select 1]}]] call SYN_case;
    } else {["A.vent.dial", format ["ventilator started %1, panels open %2", _st, _pan]] call SYN_skipped};
    ["SYN_fClose", [], "SYN_fClose", []] call SYN_both;

    ["A", _ls] call SYN_end;
};

// ======== B: the owner changes in the middle of everything ========
SYN_step = {
    // [name, code that changes the owner, casualties, expected owner, limb for the treatment, action]
    params ["_name", "_code", "_ls", "_to", "_part", "_cls"];
    ["B." + _name] call SYN_ph;
    ["SYN_sJumps"] call SYN_srv;
    private _id = ["SYN_fValueOf", ["ACM_circulation_isPerformingCPR"]] call SYN_other;
    private _pressed = [_id, 5] call SYN_answer;
    // a treatment that is running while the owner changes
    ["b_prog"] call SYN_fNear;
    private _p = ["b_prog"] call SYN_cas_;
    private _done = [player, _p, _part, _cls] call ace_medical_treatment_fnc_treatment;
    sleep 0.8;
    call _code;
    [{isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, 20] call SYN_wait;
    sleep 9;
    private _now = ["SYN_sOwners", [_ls]] call SYN_srv;
    private _moved = _now isEqualType [] && {({_x == _to} count _now) == count _ls};
    // (this one is about the test itself: without the change the other lines of this step mean nothing)
    [format ["B.owner.%1", _name], _moved, format ["owner should be %1|%2: %3", _to, _ls, _now]] call SYN_case;
    ["B.values." + _name] call SYN_jumpCase;
    private _rest = ["SYN_sRecover", [_ls]] call SYN_srv;
    ["B.takeover." + _name, _rest isEqualTo [], format ["the new owner has taken up all running work after 9 s|not yet: %1", _rest]] call SYN_case;
    private _i = ["head", "body", "leftarm", "rightarm", "leftleg", "rightleg"] find _part;
    private _want = _cls == "ApplyTourniquet";
    private _r = ["b_prog", "ace_medical_tourniquets"] call SYN_val;
    private _bad = _r select {private _v = _x select 1; ((_v isEqualType [] && {(_v param [_i, 0]) > 0})) isNotEqualTo _want};
    if (_done isEqualTo true) then {
        ["B.treatment." + _name, _bad isEqualTo [], format ["%1 on %2 begun before the change|wrong on %3", _cls, _part, _bad apply {_x select 0}]] call SYN_case;
    } else {["B.treatment." + _name, format ["%1 on %2 could not be started", _cls, _part]] call SYN_skipped};
    (["b_vent", "acme_vent_driving", {_this isEqualTo true}] call SYN_all) params ["_okV", "_txtV"];
    ["B.vent." + _name, _okV, format ["the ventilator still breathes for him|%1", _txtV]] call SYN_case;
    // compressions must go on; and the medic and the casualty must agree about who presses
    _id = ["SYN_fValueOf", ["ACM_circulation_isPerformingCPR"]] call SYN_other;
    private _doing = [_id, 5] call SYN_answer;
    (["b_cpr", "acm_circulation_cpr_medic", [{_this in ["#nil", "#none"]}, {!(_this in ["#nil", "#none"])}] select (_doing isEqualTo true)] call SYN_all) params ["_okC", "_txtC"];
    ["B.cpr." + _name, _okC, format ["helper is pressing: %1|who holds the chest: %2", _doing, _txtC]] call SYN_case;
    if (_pressed isEqualTo true) then {
        ["B.cprgoeson." + _name, _doing isEqualTo true, format ["compressions were running before the change, now %1", _doing]] call SYN_case;
        // (start again for the next step)
        if !(_doing isEqualTo true) then {_id = ["SYN_fCPR", ["b_cpr"]] call SYN_other; [_id, 20] call SYN_answer};
    } else {["B.cprgoeson." + _name, format ["the helper was not pressing before the change: %1", _pressed]] call SYN_skipped};
};
SYN_blockB = {
    missionNamespace setVariable ["ACME_debug_seizureDuration", 100, true];
    private _ls = ["B", [["b_bag"], ["b_twin"], ["b_vent"], ["b_cpr", "arrest"], ["b_seiz"], ["b_prog"], ["b_litter"], ["b_none"], ["b_vf"]]] call SYN_begin;
    // a heart that fibrillates goes on doing so with its next owner: ACE announces the arrest once more on that machine
    ["SYN_sArrest", ["b_vf", 2]] call SYN_srv; sleep 2;
    private _vf0 = ["SYN_sHeart", ["b_vf"]] call SYN_srv;
    if ((_vf0 param [0, false]) isEqualTo true && {(_vf0 select 1) in [2, 3]}) then {
        {
            ["SYN_sGroupOwner", [["b_vf"], _x]] call SYN_srv; sleep 4;
            private _vf = ["SYN_sHeart", ["b_vf"]] call SYN_srv;
            ["B.vf." + _x, (_vf select 0) && {(_vf select 1) in [1, _vf0 select 1]} && {(_vf select 2) == (_vf0 select 2)} && {(_vf select 1) == 1 || {(_vf select 3) == (_vf0 select 3)}}, format ["[arrest, rhythm, pulse back at, arrest since] before %1, with the new owner %2", _vf0, _vf]] call SYN_case;
        } forEach ["actor", "helper", "actor", "helper"];
    } else {["B.vf", format ["he does not fibrillate: %1", _vf0]] call SYN_skipped};
    ["b_bag"] call SYN_line14;
    ["b_twin"] call SYN_line14;
    ["b_vent"] call SYN_ventOn;
    private _pl = ["b_litter"] call SYN_cas_;
    private _lit = ["SYN_sProp", ["ACME_Talon_Open", (getPosATL _pl) vectorAdd [0, 1.1, 0], getDir _pl]] call SYN_srv;
    ["b_litter"] call SYN_fNear;
    private _strapped = false;
    if (_lit isEqualType objNull && {!isNull _lit}) then {
        [player, _lit, _pl] call acme_sked_fnc_strapNearest;
        _strapped = [{!isNull ((_this select 0) getVariable ["acme_sked_litter", objNull])}, 18, [_pl]] call SYN_wait;
        sleep 1;
    };
    if (_strapped) then {(format ["SETUP|b_litter|strapped on %1", typeOf (_pl getVariable ["acme_sked_litter", objNull])]) call SYN_info}
    else {["B.litter", "he could not be strapped on the Talon: the owner changes are tested on him without a litter"] call SYN_skipped};
    private _id = ["SYN_fCPR", ["b_cpr"]] call SYN_other;
    (format ["SETUP|b_cpr|helper presses %1", [_id, 20] call SYN_answer]) call SYN_info;
    // (the pulse the compressions make starts some seconds later: not a jump of the first change of owner)
    if !([{(((["b_cpr"] call SYN_cas_) getVariable ["ace_medical_heartRate", 0]) > 0)}, 15] call SYN_wait) then {"SETUP|b_cpr|no pulse from the compressions after 15 s" call SYN_info};
    // (the seizure is started by the mod's own debug menu action: there is no quick way to one by treatment)
    [player, ["b_seiz"] call SYN_cas_] call ACME_fnc_debugInduceSeizure;
    private _mv = ["b_bag", "b_vent", "b_cpr", "b_seiz", "b_prog", "b_litter"];
    // the slow push runs over the first change, and at the same time on the twin
    private _v0 = [["b_bag"] call SYN_vol, ["b_twin"] call SYN_vol];
    ["b_bag", "rightarm", "Ketamine", 6] call SYN_fPush;
    ["b_twin", "rightarm", "Ketamine", 6] call SYN_fPush;

    ["toactor", {["SYN_sGroupOwner", [_mv, "actor"]] call SYN_srv}, _mv, "actor", "leftarm", "ApplyTourniquet"] call SYN_step;
    ["tohelper", {["SYN_sGroupOwner", [_mv, "helper"]] call SYN_srv; ["SYN_sLitterOwner", ["b_litter", "helper"]] call SYN_srv}, _mv, "helper", "rightarm", "ApplyTourniquet"] call SYN_step;
    ["ingroup", {["SYN_sPlayersOneGroup"] call SYN_srv; sleep 0.5; ["SYN_sLeader", ["helper"]] call SYN_srv; ["SYN_sJoin", [_mv, "helper"]] call SYN_srv}, _mv, "helper", "leftleg", "ApplyTourniquet"] call SYN_step;
    ["newleader", {["SYN_sLeader", ["actor"]] call SYN_srv}, _mv, "actor", "rightleg", "ApplyTourniquet"] call SYN_step;
    ["toserver", {["SYN_sApart", [_mv]] call SYN_srv; ["SYN_sLitterOwner", ["b_litter", "server"]] call SYN_srv}, _mv, "server", "leftarm", "RemoveTourniquet"] call SYN_step;
    ["andback", {["SYN_sFlip", [_mv, "actor"]] call SYN_srv}, _mv, "server", "rightarm", "RemoveTourniquet"] call SYN_step;
    // setOwner on a soldier: the engine may refuse it. What it did is logged, and he goes on being compared.
    ["B.setowner"] call SYN_ph;
    private _so = ["SYN_sSetOwner", [["b_seiz"], "helper"]] call SYN_srv;
    sleep 6;
    (format ["SETOWNER|setOwner on a soldier returned %1|owner now %2", _so, ["SYN_sOwners", [["b_seiz"]]] call SYN_srv]) call SYN_info;
    // the pulse under compressions, looked at every frame on three machines: over all these owner changes it never fell to 0
    _id = ["SYN_fPulseFalls"] call SYN_other;
    private _falls = [["actor", SYN_pulseFalls], ["helper", [_id, 10] call SYN_answer], ["server", ["SYN_sPulseFalls"] call SYN_srv]];
    ["B.pulse.compressed", (_falls findIf {(_x select 1) isNotEqualTo []}) < 0, format ["times it fell to 0 while somebody pressed (casualty, from, owned here): %1", _falls]] call SYN_case;
    _id = ["SYN_fStop"] call SYN_other; [_id, 10] call SYN_answer;
    sleep 2;

    // the bag that changed hands six times against the one that never did
    private _v1 = [["b_bag"] call SYN_vol, ["b_twin"] call SYN_vol];
    private _ran = [(_v0 select 0) - (_v1 select 0), (_v0 select 1) - (_v1 select 1)];
    if ((_ran select 1) < 5) then {["B.twin.bag", format ["the bag that nobody touched did not run: %1 to %2", _v0, _v1]] call SYN_skipped} else {
        private _q = (_ran select 0) / (_ran select 1);
        ["B.twin.bag", _q > 0.85 && {_q < 1.15}, format ["ml run in with six owner changes %1, without %2", (_ran select 0) toFixed 1, (_ran select 1) toFixed 1]] call SYN_case;
    };
    private _mg = ["b_bag", "b_twin"] apply {
        private _m = ([_x] call SYN_cas_) getVariable ["ACME_medicationAdmitted", createHashMap];
        _m getOrDefault ["Ketamine_IV", 0]
    };
    // (300 mg pushed, and what has come out of the bag so far)
    ["B.twin.drug", (_mg select 0) >= 299 && {abs ((_mg select 0) - (_mg select 1)) <= 0.15 * ((_mg select 1) max 1)}, format ["ketamine in the body, mg: with owner changes %1, without %2 (300 pushed, the rest from the bag)", (_mg select 0) toFixed 1, (_mg select 1) toFixed 1]] call SYN_case;
    (["b_seiz", "acme_lido_seizurestate", {true}] call SYN_all) params ["", "_txtS"];
    (format ["SEIZURE|state after the changes|%1", _txtS]) call SYN_info;
    ["B", _ls] call SYN_end;
};

// ======== C: he dies and comes back, a vehicle, a server that stands still ========
SYN_blockC = {
    private _ls = ["C", [["c_bag"], ["c_vent"], ["c_own"], ["c_veh"], ["c_cpr", "arrest"], ["c_none"]]] call SYN_begin;
    ["c_bag"] call SYN_line14;
    ["c_own"] call SYN_line14;
    ["c_veh"] call SYN_line14;
    ["c_vent"] call SYN_ventOn;
    ["SYN_sGroupOwner", [["c_own"], "actor"]] call SYN_srv;

    // the helper himself is the casualty
    ["C.respawn"] call SYN_ph;
    private _old = MPX_helperUnit;
    private _id = ["SYN_fDown", ["c_me"]] call SYN_other;
    private _down = [_id, 12] call SYN_answer;
    ["SYN_sAdd", ["c_me", _old]] call SYN_srv;
    [{!isNull (["c_me"] call SYN_cas_)}, 5] call SYN_wait;
    ["c_me", "rightarm", 0] call SYN_line14;
    private _tq = ["c_me", "leftarm", "ApplyTourniquet"] call SYN_fTreat;
    sleep 6;
    _id = ["SYN_fDie"] call SYN_other;
    private _back = [_id, 30] call SYN_answer;
    private _new = MPX_helperUnit;
    if (_down isEqualTo true && {_back isEqualTo true} && {_new isNotEqualTo _old}) then {
        ["SYN_sAdd", ["c_new", _new]] call SYN_srv;
        sleep 9;
        {
            _x params ["_n", "_test"];
            (["c_new", _n, _test] call SYN_all) params ["_ok", "_txt"];
            ["C.newbody." + _n, _ok, format ["nothing of the old body on the new one|%1", _txt]] call SYN_case;
        } forEach [
            ["acm_circulation_iv_bags", {_this isEqualTo "#nil" || {_this isEqualTo []}}],
            ["acm_circulation_iv_placement", {_this isEqualTo "#nil" || {_this isEqualType [] && {((flatten _this) findIf {_x isEqualType 0 && {_x > 0}}) < 0}}}],
            ["ace_medical_tourniquets", {_this isEqualTo "#nil" || {_this isEqualType [] && {(_this findIf {_x != 0}) < 0}}}],
            ["ace_isunconscious", {_this isEqualTo "#nil" || {_this isEqualTo false}}],
            ["ace_medical_openwounds", {_this isEqualTo "#nil" || {_this isEqualTo []}}]
        ];
        (["c_me", "#alive", {_this isEqualTo false}] call SYN_all) params ["_okD", "_txtD"];
        ["C.oldbody.dead", _okD, format ["the old body is dead for everybody (tourniquet put on before: %1)|%2", _tq, _txtD]] call SYN_case;
        _ls append ["c_me", "c_new"];
    } else {
        ["C.newbody", format ["down %1, came back %2", _down, _back]] call SYN_skipped;
        _ls pushBack "c_me";
    };

    // into a vehicle and out again, with a running bag
    ["C.vehicle"] call SYN_ph;
    private _p = ["c_veh"] call SYN_cas_;
    private _v0 = ["c_veh"] call SYN_vol;
    private _truck = ["SYN_sProp", ["B_Truck_01_medical_F", (getPosATL _p) vectorAdd [0, 7, 0], 90]] call SYN_srv;
    sleep 1.5;
    // his head is raised on his plate carrier when he is loaded straight from the ground: the raise is over then, and he wears it again
    ["SYN_sVest", ["c_veh"]] call SYN_srv; sleep 1.5;
    private _vest = vest _p;
    ["c_veh", "head", "ACME_ElevateHead"] call SYN_fTreat;
    private _up = [{(_this select 0) getVariable ["ACME_headElevated", false]}, 8, [_p]] call SYN_wait;
    sleep 5;
    private _off = vest _p;
    ["c_veh"] call SYN_fNear;
    if (_truck isEqualType objNull && {!isNull _truck}) then {
        [player, _p, _truck] call ace_medical_treatment_fnc_loadUnit;
        private _in = [{!isNull objectParent (_this select 0)}, 8, [_p]] call SYN_wait;
        sleep 9;
        (["c_veh", "#vehicle", {_this isEqualType [] && {(_this select 0) isNotEqualTo "#none"}}] call SYN_all) params ["_okI", "_txtI"];
        ["C.vehicle.in", _in && {_okI}, format ["in the truck for everybody|%1", _txtI]] call SYN_case;
        if (!_up) then {["C.vehicle.headup", "his head could not be raised"] call SYN_skipped} else {
            (["c_veh", "acme_headelevated", {_this in ["#nil", false]}] call SYN_all) params ["_okH", "_txtH"];
            ["C.vehicle.headup", _okH && {vest _p == _vest}, format ["the raise is over and he wears his carrier: %1, then %2, now %3|%4", _vest, _off, vest _p, _txtH]] call SYN_case;
        };
        player setPosATL ((getPosATL _truck) vectorAdd [0, -3, 0]);
        [player, _p] call ace_medical_treatment_fnc_unloadUnit;
        private _out = [{isNull objectParent (_this select 0)}, 8, [_p]] call SYN_wait;
        sleep 8;
        (["c_veh", "#vehicle", {_this isEqualType [] && {(_this select 0) isEqualTo "#none"}}] call SYN_all) params ["_okO", "_txtO"];
        ["C.vehicle.out", _out && {_okO}, format ["out of the truck for everybody|%1", _txtO]] call SYN_case;
        private _v1 = ["c_veh"] call SYN_vol;
        ["C.vehicle.bag", _v1 >= 0 && {_v1 <= _v0} && {_v1 > _v0 - 250}, format ["the bag went with him: %1 ml before, %2 ml after", _v0 toFixed 0, _v1 toFixed 0]] call SYN_case;
    } else {["C.vehicle.in", "the truck was not made"] call SYN_skipped};

    // the server stands still for 4 s while a bag, a ventilator and compressions run
    _id = ["SYN_fCPR", ["c_cpr"]] call SYN_other;
    private _cpr = [_id, 20] call SYN_answer;
    private _b0 = ["c_bag"] call SYN_vol; private _t0 = call SYN_clock;
    sleep 10;
    private _b1 = ["c_bag"] call SYN_vol; private _t1 = call SYN_clock;
    ["C.stall", 4] call SYN_ph;
    ["SYN_sStall", [4]] call SYN_srv;
    sleep 10;
    private _b2 = ["c_bag"] call SYN_vol; private _t2 = call SYN_clock;
    private _rate = (_b0 - _b1) / ((_t1 - _t0) max 1); private _rate2 = (_b1 - _b2) / ((_t2 - _t1) max 1);
    if (_rate < 0.05) then {["C.stall.bag", format ["the bag hardly runs: %1 ml/s", _rate toFixed 3]] call SYN_skipped} else {
        ["C.stall.bag", _rate2 < 1.5 * _rate && {_rate2 > 0.4 * _rate}, format ["ml/s before %1, over the standstill %2", _rate toFixed 3, _rate2 toFixed 3]] call SYN_case;
    };
    (["c_vent", "acme_vent_driving", {_this isEqualTo true}] call SYN_all) params ["_okV", "_txtV"];
    ["C.stall.vent", _okV, format ["the ventilator still breathes for him|%1", _txtV]] call SYN_case;
    _id = ["SYN_fValueOf", ["ACM_circulation_isPerformingCPR"]] call SYN_other;
    private _doing = [_id, 5] call SYN_answer;
    if (_cpr isEqualTo true) then {
        (["c_cpr", "acm_circulation_cpr_medic", {!(_this in ["#nil", "#none"])}] call SYN_all) params ["_okC", "_txtC"];
        ["C.stall.cpr", _doing isEqualTo true && {_okC}, format ["compressions go on through the standstill: helper %1|%2", _doing, _txtC]] call SYN_case;
    } else {["C.stall.cpr", format ["the helper could not start: %1", _cpr]] call SYN_skipped};
    _id = ["SYN_fStop"] call SYN_other; [_id, 10] call SYN_answer;
    if ("c_new" in _ls) then {
        // after compressions his medical menu opens again, and with it the crouch at the menu: on the others it runs at 1.5
        // speed while the menu is open (a pose that hardly moves). With the menu closed he moves at 1 on every machine
        sleep 3;
        private _speeds = {(["c_new", "#speed"] call SYN_val) select {(_x select 0) != "server" && {(_x select 2) < 3}}};
        private _say = {(_this apply {format ["%1 %2", _x select 0, _x select 1]}) joinString ", "};
        private _open = [] call _speeds;
        _id = ["SYN_fClose"] call SYN_other; [_id, 10] call SYN_answer;
        sleep 4;
        private _shut = [] call _speeds;
        ["C.cpr.speed", count _shut >= 2 && {(_shut findIf {(_x select 1) isNotEqualTo 1}) < 0}, format ["the helper's animation speed after compressions, menu open: %1; menu closed: %2", _open call _say, _shut call _say]] call SYN_case;
    };
    ["C", _ls] call SYN_end;
};

// ======== D: the owner's game is gone in the middle of it, and he joins again late ========
SYN_blockD = {
    missionNamespace setVariable ["ACME_debug_seizureDuration", 60, true];
    private _ls = ["D", [["d_bag"], ["d_vent"], ["d_cpr", "arrest"], ["d_seiz"], ["d_mid"], ["d_work", "bleeds"], ["d_side"], ["d_none"]]] call SYN_begin;
    ["d_bag"] call SYN_line14;
    ["d_vent"] call SYN_ventOn;
    ["D.helperowns"] call SYN_ph;
    ["SYN_sGroupOwner", [_ls, "helper"]] call SYN_srv;
    sleep 7;
    private _own = ["SYN_sOwners", [_ls]] call SYN_srv;
    private _id = ["SYN_fCPR", ["d_cpr"]] call SYN_other;
    private _cpr = [_id, 20] call SYN_answer;
    [player, ["d_seiz"] call SYN_cas_] call ACME_fnc_debugInduceSeizure;
    ["d_work", "leftarm", "ApplyTourniquet"] call SYN_fTreat;
    private _side = ["d_side", "body", "RecoveryPosition"] call SYN_fTreat;
    private _cs = [["SYN_fExpose", ["d_side"]] call SYN_other, 10] call SYN_answer;
    (format ["SETUP|on his side %1|CS in him, on the helper's machine %2", _side, _cs]) call SYN_info;
    // two pushes are running when the helper's game stops: a loose syringe (given at once by the casualty's machine), and
    // one registered in the drug box (the server's journal gives it at the end, 8 s)
    private _held0 = ["TXA", "Ketamine"] apply {[_x] call SYN_heldMl};
    private _reg = ["d_bag", "rightarm", "TXA", 8] call SYN_fPushHeld;
    private _loose = ["d_bag", "rightarm", "Ketamine", 6] call SYN_fPush;
    sleep 2;
    (format ["PUSH|registered %1|loose %2|the casualty's receipts %3|waiting for an answer %4|server's journal %5", _reg, _loose,
        values ((["d_bag"] call SYN_cas_) getVariable ["ACME_medicationReceiptsB14", createHashMap]), count (player getVariable ["ACME_medicationEscrow", createHashMap]),
        values (player getVariable ["ACME_syringeDeliverySessions", createHashMap])]) call SYN_info;
    sleep 1;
    (format ["SETUP|owners %1|helper presses %2", _own, _cpr]) call SYN_info;
    ["SYN_sJumps"] call SYN_srv;
    private _v0 = ["d_bag"] call SYN_vol;

    ["D.gone"] call SYN_ph;
    MPX_helperLate = nil;
    private _unit = MPX_helperUnit;
    // he is drilling into a leg when his game stops
    ["SYN_fTreat", ["d_mid", "leftleg", "InsertIO_EZ"]] call SYN_other;
    diag_log text "MPS|JIPGO";              // (run_mp.ps1 -Rejoin stops the helper at this line and starts him again)
    private _t0 = call SYN_clock;
    private _gone = [{private _o = ["SYN_sOwners", [_this select 0]] call SYN_srv; _o isEqualType [] && {(_o findIf {_x != "server"}) < 0}}, 40, [_ls]] call SYN_wait;
    (format ["GONE|the server owns all casualties after %1 s|%2", ((call SYN_clock) - _t0) toFixed 1, _gone]) call SYN_info;
    if (!_gone) then {
        ["D.gone", format ["the helper did not leave within 40 s (is -Rejoin missing in the run command?)|owners %1", ["SYN_sOwners", [_ls]] call SYN_srv]] call SYN_skipped;
    } else {
        sleep 12;
        ["D.values.gone"] call SYN_jumpCase;
        private _rest = ["SYN_sRecover", [_ls]] call SYN_srv;
        ["D.takeover", _rest isEqualTo [], format ["the server has taken up all running work after 12 s|not yet: %1", _rest]] call SYN_case;
        // what ran only in the helper's game must run on the server now
        private _w = ["SYN_sWorkers", ["d_work"]] call SYN_srv;
        if !(_w isEqualType [] && {count _w == 9} && {_w select 0}) then {["D.workers", format ["he is not the server's: %1", _w]] call SYN_skipped} else {
            if ((_w select 1) > 0) then {["D.workers.clot", _w select 2, format ["his wounds go on clotting after the helper is gone|%1", _w]] call SYN_case}
                else {["D.workers.clot", format ["he does not bleed any more|%1", _w]] call SYN_skipped};
            if (_w select 3) then {["D.workers.tourniquet", _w select 4, format ["the limb below the tourniquet is still watched|%1", _w]] call SYN_case}
                else {["D.workers.tourniquet", format ["no tourniquet on him|%1", _w]] call SYN_skipped};
        };
        private _w = ["SYN_sWorkers", ["d_side"]] call SYN_srv;
        if !(_w isEqualType [] && {count _w == 9} && {_w select 0}) then {["D.workers.side", format ["he is not the server's: %1", _w]] call SYN_skipped} else {
            if (_w select 5) then {["D.workers.side", (_w select 6) < 3, format ["somebody still notices when he is turned back|%1", _w]] call SYN_case}
                else {["D.workers.side", format ["he does not lie on his side|%1", _w]] call SYN_skipped};
            sleep 4;
            private _w2 = ["SYN_sWorkers", ["d_side"]] call SYN_srv;
            if ((_w2 select 7) > 0) then {["D.workers.cs", (_w2 select 8) && {(_w2 select 7) < (_w select 7)}, format ["the CS goes on leaving him|%1 then %2", _w, _w2]] call SYN_case}
                else {["D.workers.cs", format ["no CS in him|%1 then %2", _w, _w2]] call SYN_skipped};
        };
        (["d_cpr", "acm_circulation_cpr_medic", {_this in ["#nil", "#none"]}] call SYN_all) params ["_okC", "_txtC"];
        ["D.cpr.free", _okC, format ["nobody holds the chest after the helper is gone (he pressed: %1)|%2", _cpr, _txtC]] call SYN_case;
        private _again = ["d_cpr"] call SYN_fCPR;
        ["D.cpr.again", _again, "the actor can start compressions on him now"] call SYN_case;
        [] call SYN_fStop;
        (["d_vent", "acme_vent_driving", {_this isEqualTo true}] call SYN_all) params ["_okV", "_txtV"];
        ["D.vent", _okV, format ["the ventilator still breathes for him|%1", _txtV]] call SYN_case;
        private _v1 = ["d_bag"] call SYN_vol;
        ["D.bag", _v1 >= 0 && {_v1 < _v0} && {_v1 > _v0 - 250}, format ["the bag runs on: %1 ml, now %2 ml", _v0 toFixed 0, _v1 toFixed 0]] call SYN_case;
        // every push is in him once, or the full syringe is back with its medic: never both, never neither
        {
            _x params ["_med", "_ml", "_mgMl", "_other", "_was", "_did"];
            private _look = {
                params ["_med", "_was"];
                [((["d_bag"] call SYN_cas_) getVariable ["ACME_medicationAdmitted", createHashMap]) getOrDefault [_med + "_IV", 0], ([_med] call SYN_heldMl) - _was]
            };
            private _judge = {
                params ["_med", "_was", "_ml", "_mgMl", "_other", "_look"];
                ([_med, _was] call _look) params ["_mg", "_back"];
                (_mg >= _ml * _mgMl - 1 && {_mg <= _ml * _mgMl + _other} && {abs _back < 0.01}) || {_mg <= _other && {abs (_back - _ml) < 0.01}}
            };
            private _id = "D.push." + _med;
            if (_did isNotEqualTo true) then {[_id, format ["it was not begun: %1", _did]] call SYN_skipped} else {
                private _ok = [_judge, 15, [_med, _was, _ml, _mgMl, _other, _look]] call SYN_wait;
                ([_med, _was] call _look) params ["_mg", "_back"];
                [_id, _ok, format ["the push of %1 mg that was running is in him once, or the syringe is back with the medic: %2 mg in him (%3 mg of it from a bag at most), %4 of %5 ml back|receipts %6|waiting %7|journal %8",
                    _ml * _mgMl, _mg toFixed 1, _other, _back toFixed 2, _ml, values ((["d_bag"] call SYN_cas_) getVariable ["ACME_medicationReceiptsB14", createHashMap]),
                    count (player getVariable ["ACME_medicationEscrow", createHashMap]), values (player getVariable ["ACME_syringeDeliverySessions", createHashMap])]] call SYN_case;
            };
        } forEach [["TXA", 8, 100, 0, _held0 select 0, _reg], ["Ketamine", 6, 50, 100, _held0 select 1, _loose]];
        private _io = [["d_mid"] call SYN_cas_, "leftleg", 0] call ACM_circulation_fnc_hasIO;
        (format ["MID|the drill he had begun: a needle in the leg %1 (none is right if his game stopped before the end)", _io]) call SYN_info;
        ["SYN_sVerdict", ["D.gone", _ls, ["actor", "watch"]], 20] call SYN_srv;

        ["D.late"] call SYN_ph;
        private _in = [{!isNil "MPX_helperLate" && {!isNil "MPX_helperUnit"} && {!isNull MPX_helperUnit}}, 2400] call SYN_wait;
        if (!_in) then {["D.late.join", "the helper did not join again within 130 s"] call SYN_skipped} else {
            (format ["LATE|the helper is back after %1 s", ((call SYN_clock) - _t0) toFixed 1]) call SYN_info;
            // his copies are compared from his first sample on; the vital signs may take 20 s
            sleep 6;
            ["SYN_fNear", ["d_bag"], "SYN_fNear", ["d_bag"]] call SYN_both;
        };
    };
    ["D", _ls] call SYN_end;
};
