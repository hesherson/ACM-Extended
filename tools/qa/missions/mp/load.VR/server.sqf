// Server: makes the casualties and the things that stand beside them, heals, kills and deletes them, and says what
// state they are really in. Everything is made here, as on a dedicated server with AI or Zeus casualties.

// run code for a client: [code as text, arguments, name of the answer]
"LOD_do" addPublicVariableEventHandler {
    params ["", "_v"];
    _v params ["_code", "_args", "_reply"];
    private _r = _args call compile _code;
    if (isNil "_r") then {_r = true};
    missionNamespace setVariable [_reply, _r, true];
};
// the observer asks which variables the server knows too (the others are his own notes)
"LOD_ask" addPublicVariableEventHandler {
    params ["", "_v"];
    _v params ["_to", "_win", "_list"];
    LOD_ans = [_win, _list apply {_x params ["_o", "_name"]; !isNull _o && {!isNil {_o getVariable _name}}}];
    _to publicVariableClient "LOD_ans";
};

LOD_props = [];         // what this mission put down itself: it takes only these away again
LOD_mk = {
    params ["_class", "_pos", "_dir"];
    private _o = createVehicle [_class, _pos, [], 0, "CAN_COLLIDE"];
    _o setDir _dir;
    _o setPosATL _pos;
    LOD_props pushBack _o;
    _o
};

// casualties _from up to (not with) _to
LOD_make = {
    scriptName "lod_make";
    params ["_from", "_to", "_mode"];
    private _new = [];
    private _g = createGroup [west, true];
    for "_i" from _from to (_to - 1) do {
        (LOD_slots select _i) params ["_pos", "_kind"];
        private _u = _g createUnit ["B_Soldier_F", _pos, [], 0, "CAN_COLLIDE"];
        _u setPosATL _pos;
        _u setDir 90;
        _u allowDamage false;
        _u disableAI "ALL";
        removeAllWeapons _u;
        if (_mode == "full" && {_kind == 3}) then {
            // his own cylinder, full
            _u addBackpack "B_AssaultPack_khk";
            (unitBackpack _u) addMagazineAmmoCargo ["ACME_OxygenTank_425", 1, 283];
        };
        _u setVariable ["LOD_i", _i, true];
        [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
        // (a unit that was never hurt has no vital signs loop, so every casualty gets a wound)
        private _w = LOD_wounds select (_i % count LOD_wounds);
        [_u, _w select 0, _w select 1, _w select 2] call ace_medical_fnc_addDamageToUnit;
        if (_mode == "full") then {
            private _things = [
                ["ACME_TempusPro", _pos vectorAdd [0.5, -0.95, 0], 0] call LOD_mk,
                ["Land_IntravenStand_01_empty_F", _pos vectorAdd [1.15, -0.85, 0], 0] call LOD_mk,
                objNull
            ];
            private _class = ["ACME_SKED_Open", "ACME_Talon_Open", "ACME_Talon_Open", "", "ACME_SKED_Open"] select _kind;
            if (_class != "") then {_things set [2, [_class, _pos vectorAdd [0, 1.0, 0], 90] call LOD_mk]};
            _u setVariable ["LOD_things", _things, true];
        };
        _new pushBack _u;
        sleep 0.12;
    };
    LOD_pats = LOD_pats + _new;
    publicVariable "LOD_pats";
    LOD_made = _to;
    publicVariable "LOD_made";
};

// what the casualties are really in, by the server
LOD_state = {
    private _all = LOD_pats select {!isNull _x};
    private _n = {
        params ["_code"];
        _code count _all
    };
    private _vol = 0; {_vol = _vol + (_x getVariable ["ace_medical_bloodVolume", 6])} forEach _all;
    createHashMapFromArray [
        ["units", count _all],
        ["alive", [{alive _x}] call _n],
        ["unconscious", [{_x getVariable ["ACE_isUnconscious", false]}] call _n],
        ["arrest", [{_x getVariable ["ace_medical_inCardiacArrest", false]}] call _n],
        ["bleeding", [{(_x getVariable ["ace_medical_woundBleeding", 0]) > 0}] call _n],
        ["blood", if (_all isEqualTo []) then {0} else {_vol / count _all}],
        ["here", [{local _x}] call _n],
        // (a litre is through in about two minutes: a bag that ran dry since an earlier look counts as well, and as "dry")
        ["bags", [{private _r = ([_x, "leftarm"] call ACME_fnc_ivRunningBag) isNotEqualTo []; if (_r) then {_x setVariable ["LOD_bag", true]}; _x getVariable ["LOD_bag", false]}] call _n],
        ["dry", [{_x getVariable ["LOD_bag", false] && {([_x, "leftarm"] call ACME_fnc_ivRunningBag) isEqualTo []}}] call _n],
        ["infusion", [{(_x getVariable ["ACME_infusion_BagMedications", []]) isNotEqualTo []}] call _n],
        ["stand", [{if (!isNull (_x getVariable ["ACME_hang_Stand", objNull])) then {_x setVariable ["LOD_hung", true]}; _x getVariable ["LOD_hung", false]}] call _n],
        ["monitor", [{private _o = _x getVariable ["ACME_eq_pro", objNull]; !isNull _o && {(_o getVariable ["acme_tempus_pat", objNull]) isEqualTo _x}}] call _n],
        ["screen", [{private _o = _x getVariable ["ACME_eq_pro", objNull]; !isNull _o && {(_o getVariable ["acme_tempus_pw", [false]]) select 0}}] call _n],
        ["sensors", [{private _o = _x getVariable ["ACME_eq_pro", objNull]; !isNull _o && {!(false in (_o getVariable ["acme_tempus_sensors", [false]]))}}] call _n],
        ["lifepak", [{_x getVariable ["ACM_circulation_AED_Placement_Pads", false] && {_x getVariable ["ACM_circulation_AED_Placement_Capnograph", false]}}] call _n],
        ["vent", [{_x getVariable ["ACME_vent_onPatient", false]}] call _n],
        ["driving", [{_x getVariable ["ACME_vent_driving", false]}] call _n],
        ["ventO2", [{([_x] call ACME_fnc_ventOxygenState) select 1}] call _n],
        ["mask", [{_x getVariable ["ACME_nrb_on", false]}] call _n],
        ["hpmk", [{(_x getVariable ["ACME_hpmk_state", ""]) == "wrapped"}] call _n],
        ["sked", [{typeOf (_x getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}] call _n],
        ["talon", [{typeOf (_x getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}] call _n],
        ["carrier", [{private _l = _x getVariable ["acme_sked_litter", objNull]; !isNull _l && {(LOD_carts findIf {(_x getVariable ["acme_cartLitter", objNull]) isEqualTo _l}) >= 0}}] call _n]
    ]
};
LOD_carts = [];
// a wheeled carrier where the casualty lay, beside his Talon
LOD_cart = {
    params ["_i"];
    private _o = ["ACME_WheeledLitterCarrier", ((LOD_slots select _i) select 0) vectorAdd [0, -0.35, 0], 90] call LOD_mk;
    LOD_carts pushBack _o;
    _o
};

// heal the first third, kill the second, delete the last
LOD_fate = {
    params ["_n"];
    ([_n] call LOD_thirds) params ["_heal", "_kill", "_gone"];
    private _pick = {(_this select {_x < count LOD_pats}) apply {LOD_pats select _x}};
    LOD_healed = _heal call _pick;
    LOD_dead = _kill call _pick;
    publicVariable "LOD_healed";
    publicVariable "LOD_dead";
    // the event that the mod's own healing station uses (addons\mission\functions\fnc_initFullHealFacility.sqf)
    {["ace_medical_treatment_fullHealLocal", [_x], _x] call CBA_fnc_targetEvent} forEach LOD_healed;
    // where he is local: a casualty of a player dies there
    {
        if (local _x) then {_x allowDamage true; _x setDamage 1} else {[_x, {_this allowDamage true; _this setDamage 1}] remoteExecCall ["call", _x]};
    } forEach LOD_dead;
    {deleteVehicle _x} forEach (_gone call _pick);
    [count _heal, count _kill, count _gone]
};
LOD_fateState = {
    [
        {!isNull _x && {alive _x} && {!(_x getVariable ["ACE_isUnconscious", false])} && {(_x getVariable ["ace_medical_woundBleeding", 0]) <= 0}} count LOD_healed,
        {!isNull _x && {!alive _x}} count LOD_dead,
        {isNull _x} count LOD_pats
    ]
};
// what of the treatment is still on the healed ones and on the dead ones (for the log)
LOD_leftOn = {
    {
        _x params ["_what", "_units"];
        private _on = _units select {!isNull _x};
        ["after", format ["still on the %1", _what], format ["%1 of them: ventilator %2, driving %3, infusion %4, bag running %5, on a stand %6, mask %7, HPMK %8, monitor %9, litter %10", count _on,
            {_x getVariable ["ACME_vent_onPatient", false]} count _on, {_x getVariable ["ACME_vent_driving", false]} count _on,
            {(_x getVariable ["ACME_infusion_BagMedications", []]) isNotEqualTo []} count _on, {([_x, ""] call ACME_fnc_ivRunningBag) isNotEqualTo []} count _on,
            {!isNull (_x getVariable ["ACME_hang_Stand", objNull])} count _on, {_x getVariable ["ACME_nrb_on", false]} count _on,
            {(_x getVariable ["ACME_hpmk_state", ""]) != ""} count _on, {!isNull (_x getVariable ["ACME_eq_pro", objNull])} count _on,
            {!isNull (_x getVariable ["acme_sked_litter", objNull])} count _on]] call LOD_info;
    } forEach [["healed", LOD_healed], ["dead", LOD_dead]];
};

// everything away: the casualties, then the things this mission put down (and the litters they turned into)
LOD_wipe = {
    private _litters = (LOD_pats select {!isNull _x}) apply {_x getVariable ["acme_sked_litter", objNull]};
    // (a litter whose casualty was deleted has no casualty to ask: they are the ones in the test area)
    _litters append (nearestObjects [[4008, 4000, 0], ["ACME_SKED_Open", "ACME_SKED_Wrapped", "ACME_Talon_Open", "ACME_Talon_Occupied"], 60]);
    private _count = {!isNull _x} count (_litters arrayIntersect _litters);
    {deleteVehicle _x} forEach LOD_pats;
    {if (!isNull _x) then {deleteVehicle _x}} forEach _litters;
    {if (!isNull _x) then {deleteVehicle _x}} forEach LOD_props;
    // a deleted casualty's litter is put down again as an open one a moment later: these go too, before the next count
    [] spawn {
        for "_i" from 1 to 3 do {
            sleep 2;
            {deleteVehicle _x} forEach (nearestObjects [[4008, 4000, 0], ["ACME_SKED_Open", "ACME_SKED_Wrapped", "ACME_Talon_Open", "ACME_Talon_Occupied"], 60]);
        };
    };
    LOD_props = []; LOD_carts = [];
    LOD_pats = []; LOD_healed = []; LOD_dead = []; LOD_made = 0;
    {publicVariable _x} forEach ["LOD_pats", "LOD_healed", "LOD_dead", "LOD_made"];
    _count
};
// the server's own ledgers, which must be empty in the end
LOD_ledgers = {
    [
        ["ventilators in use", count (missionNamespace getVariable ["ACME_vent_custody", createHashMap])],
        ["bags on stands", count (missionNamespace getVariable ["ACME_ivStand_hung", []])],
        ["devices", {!isNull _x} count (missionNamespace getVariable ["ACME_eqDevices", []])],
        ["device requests", count (missionNamespace getVariable ["ACME_eqPending", createHashMap])]
    ]
};

LOD_made = 0;
publicVariable "LOD_made";
// one soldier nobody touches: he must stay without any medical state (negative control)
LOD_ctlU = (createGroup [west, true]) createUnit ["B_Soldier_F", [4008.5, 4011, 0], [], 0, "CAN_COLLIDE"];
LOD_ctlU setPosATL [4008.5, 4011, 0];
LOD_ctlU allowDamage false;
LOD_ctlU disableAI "ALL";
publicVariable "LOD_ctlU";
// during the meter's own hold a variable of his is broadcast once a second
[] spawn {
    scriptName "lod_ctlvar";
    private _i = 0;
    while {isNil "LOD_ended"} do {
        if (LOD_ctlWin != "" && {LOD_win == LOD_ctlWin} && {LOD_mode == 1}) then {
            _i = _i + 1;
            LOD_ctlU setVariable ["LOD_ctlVar", _i, true];
        };
        sleep 1;
    };
};
