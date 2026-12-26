// B452 in a real game (single player): the changes whose proof needs the engine and not only the scripts. Each is
// played with the real functions. Every line in the RPT starts with "B52|". The last line is "B52|DONE|passes|fails".
//   .\run_sp.ps1 -Build <folder> -Part b52 -Mission missions\sp\b452.VR -DonePattern 'B52\|DONE' -LimitMin 6
B52_log = {diag_log text ("B52|" + _this)};
B52_pass = 0; B52_fail = 0;
B52_case = {
    params ["_name", "_ok", ["_text", ""]];
    if (_ok) then {B52_pass = B52_pass + 1} else {B52_fail = B52_fail + 1};
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _name, _text]) call B52_log;
};
// A change that was taken out of the build again takes its checks with it: they are skipped, not failed.
B52_have = {
    params ["_fnc", "_what"];
    if (isNil _fnc) exitWith {(format ["SKIP|%1|%2 is not in this build", _what, _fnc]) call B52_log; false};
    true
};
B52_errs = 0;
addMissionEventHandler ["ScriptError", {B52_errs = B52_errs + 1; (format ["script error|%1|%2|line %3", _this select 0, _this select 2, _this select 3]) call B52_log;}];
[] spawn {
    waitUntil {sleep 0.1; !isNull player && {time > 3}};
    player allowDamage false;
    private _home = getPosATL player;

    // 1. A gas zone is as high as it is wide. Without a height it reached to any height (choice 27).
    private _mid = _home vectorAdd [0, 200, 0];
    private _ref = createVehicle ["Land_HelipadEmpty_F", _mid, [], 0, "CAN_COLLIDE"];
    private _before = count allMissionObjects "EmptyDetector";
    isNil {[_ref, false, "Chemical_CS", [20, 20, 0, false, -1], -1, false, true, false, player] call ACM_CBRN_fnc_initHazardZone};
    sleep 2;
    private _zones = (allMissionObjects "EmptyDetector") select {(_x distance2D _mid) < 5};
    private _zone = _zones param [0, objNull];
    private _ball = createVehicle ["Sign_Sphere10cm_F", _mid, [], 0, "CAN_COLLIDE"];
    private _in = [];
    {
        _ball setPosATL [_mid select 0, _mid select 1, _x];
        _in pushBack (_ball inArea _zone);
    } forEach [1, 15, 19, 25, 60];
    if (["ACME_fnc_gasZoneSize", "the height of a gas zone"] call B52_have) then {
        ["a gas zone of 20 m radius is 20 m high", !isNull _zone && {_in isEqualTo [true, true, true, false, false]},
            format ["zones made %1, size %2, inside at 1, 15, 19, 25 and 60 m above its middle: %3", count (allMissionObjects "EmptyDetector") - _before, triggerArea _zone, _in]] call B52_case;
        ["a grenade's cloud keeps its own height", ([[2.5, 2.5, 0, false, 2.5]] call ACME_fnc_gasZoneSize) isEqualTo [2.5, 2.5, 0, false, 2.5]
            && {([[4, 3, 0, false, -1]] call ACME_fnc_gasZoneSize) isEqualTo [4, 3, 0, false, 4]} && {([[1, 1]] call ACME_fnc_gasZoneSize) isEqualTo [1, 1, 0, false, 2.5]},
            str [[[2.5, 2.5, 0, false, 2.5]] call ACME_fnc_gasZoneSize, [[4, 3, 0, false, -1]] call ACME_fnc_gasZoneSize, [[1, 1]] call ACME_fnc_gasZoneSize]] call B52_case;
        // made 12 m above the ground (a roof, a deck) and not fixed to anything: its middle lies on the ground below, so it
        // is that much higher and reaches the place it was made at, and as far above it as it is wide
        private _roofAt = _mid vectorAdd [300, 0, 0];
        private _roof = createVehicle ["Land_HelipadEmpty_F", _roofAt, [], 0, "CAN_COLLIDE"];
        _roof setPosATL [_roofAt select 0, _roofAt select 1, 12];
        isNil {[_roof, false, "Chemical_CS", [5, 5, 0, false, -1], -1, false, true, false, player] call ACM_CBRN_fnc_initHazardZone};
        sleep 2;
        private _high = ((allMissionObjects "EmptyDetector") select {(_x distance2D _roofAt) < 5}) param [0, objNull];
        private _inHigh = [];
        {
            _ball setPosATL [_roofAt select 0, _roofAt select 1, _x];
            _inHigh pushBack (_ball inArea _high);
        } forEach [1, 12, 16, 19, 40];
        ["a zone of 5 m radius made 12 m up reaches that place and 5 m above it", !isNull _high && {_inHigh isEqualTo [true, true, true, false, false]},
            format ["size %1, its middle %2 m up, inside at 1, 12, 16, 19 and 40 m: %3", triggerArea _high, round ((getPosATL _high) select 2), _inHigh]] call B52_case;
        deleteVehicle _roof;
    };

    // 2. A sealed vehicle that took gas in becomes clean again in clean air, and not while it stands in gas (choice 28).
    if (["ACM_CBRN_fnc_vehicleAirOut", "a vehicle airs out"] call B52_have) then {
        ["the gas addon is on in this mission", missionNamespace getVariable ["ACM_CBRN_enable", false], format ["hazard types known: %1", count (missionNamespace getVariable ["ACM_CBRN_HazardType_Array", []])]] call B52_case;
        ACME_cbrn_vehicleAirOutMinutes = 0.02;
        private _flag = "ACM_CBRN_Vehicle_Contaminated_State";
        private _car = createVehicle ["B_MRAP_01_F", _mid vectorAdd [6, 0, 0], [], 0, "NONE"];
        _car setVariable [_flag, true, true];
        _car setVariable ["ACM_CBRN_Vehicle_Exposed_State", true, true];
        private _far = createVehicle ["B_MRAP_01_F", _mid vectorAdd [0, 120, 0], [], 0, "NONE"];
        _far setVariable [_flag, true, true];
        private _heli = createVehicle ["B_Heli_Light_01_F", _mid vectorAdd [-6, 0, 0], [], 0, "NONE"];
        _heli enableSimulation false;
        _heli setPosATL [(_mid select 0) - 6, _mid select 1, 45];
        _heli setVariable [_flag, true, true];
        sleep 1;
        for "_i" from 1 to 3 do {isNil {[] call ACM_CBRN_fnc_vehicleAirOut}; sleep 1.5;};
        ["a vehicle in the gas stays contaminated", (_car getVariable [_flag, false]) && {_car inArea _zone}, format ["in the zone %1, contaminated %2", _car inArea _zone, _car getVariable [_flag, false]]] call B52_case;
        ["a vehicle in clean air becomes clean", !(_far getVariable [_flag, true]), format ["in the zone %1, contaminated %2", _far inArea _zone, _far getVariable [_flag, false]]] call B52_case;
        if (!isNil "ACME_fnc_gasZoneSize") then {["an aircraft 45 m above the zone is in clean air", !(_heli inArea _zone) && {!(_heli getVariable [_flag, true])}, format ["in the zone %1, contaminated %2", _heli inArea _zone, _heli getVariable [_flag, false]]] call B52_case;};
        _car setPosATL (_mid vectorAdd [20, 130, 0]);
        sleep 1;
        for "_i" from 1 to 3 do {isNil {[] call ACM_CBRN_fnc_vehicleAirOut}; sleep 1.5;};
        ["driven out of the gas it becomes clean, and keeps the next gas out", !(_car getVariable [_flag, true]) && {!(_car getVariable ["ACM_CBRN_Vehicle_Exposed_State", true])},
            format ["contaminated %1, exposed %2", _car getVariable [_flag, false], _car getVariable ["ACM_CBRN_Vehicle_Exposed_State", false]]] call B52_case;
        ACME_cbrn_vehicleAirOutMinutes = 0;
        _far setVariable [_flag, true, true];
        for "_i" from 1 to 2 do {isNil {[] call ACM_CBRN_fnc_vehicleAirOut}; sleep 1;};
        ["with the time set to 0 a vehicle stays contaminated, as before", _far getVariable [_flag, false], ""] call B52_case;
        {deleteVehicle _x} forEach [_car, _far, _heli];
    };
    deleteVehicle _ball;

    // 3. "Unload Litter, All" takes the casualties out of the seats too (choice 33).
    if (["acme_sked_fnc_vehicleSeated", "Unload Litter, All"] call B52_have) then {
        private _truck = createVehicle ["B_Truck_01_transport_F", _home vectorAdd [12, 12, 0], [], 0, "NONE"];
        private _grp = createGroup west;
        private _seated = [];
        for "_i" from 1 to 2 do {
            private _u = _grp createUnit ["B_Soldier_F", _home vectorAdd [8, 4 + _i, 0], [], 0, "NONE"];
            _u moveInCargo _truck;
            _seated pushBack _u;
        };
        private _awake = _grp createUnit ["B_Soldier_F", _home vectorAdd [8, 8, 0], [], 0, "NONE"];
        _awake moveInCargo _truck;
        sleep 2;
        {isNil {[_x, true] call ace_medical_fnc_setUnconscious}} forEach _seated;
        sleep 4;
        private _list = [_truck] call acme_sked_fnc_vehicleSeated;
        ["the casualties in the seats are found, the awake man is not", count _list == 2 && {!(_awake in _list)}, format ["%1 found, in the truck %2", count _list, count crew _truck]] call B52_case;
        player setPosATL (_truck modelToWorld [4, 0, 0]);
        sleep 1;
        isNil {[player, "vehicleLitterOutAll", _truck] call acme_sked_fnc_request};
        sleep 6;
        ["both come out, the awake man stays in his seat", (_seated findIf {!isNull objectParent _x}) < 0 && {(objectParent _awake) isEqualTo _truck},
            format ["casualties still aboard %1, the awake man aboard %2, their distances to the truck %3", {!isNull objectParent _x} count _seated, (objectParent _awake) isEqualTo _truck, _seated apply {round (_x distance _truck)}]] call B52_case;
        {deleteVehicle _x} forEach (_seated + [_awake]);
        deleteVehicle _truck;
        player setPosATL _home;
    };

    // 4. A prepared syringe whose record is gone is taken out of the kit, and the medic is told (choice 11).
    if (["ACME_fnc_syringeDeadTick", "prepared syringes without a record"] call B52_have) then {
        private _classes = ("getText (_x >> 'ACME_inventoryKind') == 'syringe'" configClasses (configFile >> "CfgMagazines")) apply {configName _x};
        if (_classes isEqualTo []) then {
            ["a prepared syringe exists as an item", false, "no magazine of the kind 'syringe'"] call B52_case;
        } else {
            private _class = _classes select 0;
            if (isNull (vestContainer player)) then {player addVest "V_PlateCarrier1_rgr"};
            private _number = (getNumber (configFile >> "CfgMagazines" >> _class >> "count")) min 4242;
            (vestContainer player) addMagazineAmmoCargo [_class, 1, _number];
            sleep 1;
            private _has = {((magazinesAmmoCargo (vestContainer player)) findIf {(_x select 0) == _class && {(_x select 1) == _number}}) >= 0};
            private _there = call _has;
            B52_told = [];
            ["ace_common_displayTextStructured", {B52_told pushBack str (_this param [0, ""])}] call CBA_fnc_addEventHandler;
            // (young: it stays for now)
            player setVariable ["ACME_syringeDeadNext", -1];
            isNil {[player] call ACME_fnc_syringeDeadTick};
            sleep 2;
            private _young = call _has;
            // (a minute old: the server is asked, and has no record)
            player setVariable ["ACME_syringeDeadSeen", [[[_class, _number], diag_tickTime - 61]]];
            player setVariable ["ACME_syringeDeadNext", -1];
            isNil {[player] call ACME_fnc_syringeDeadTick};
            sleep 3;
            ["a prepared syringe without a record goes after a minute, not before", _there && {_young} && {!(call _has)} && {(B52_told findIf {(_x find "old prepared syringe") >= 0}) >= 0},
                format ["%1 number %2: in the vest %3, after the first look %4, a minute later %5, told %6", _class, _number, _there, _young, call _has, B52_told]] call B52_case;
            // (switched off by a mission: it stays)
            ACME_syringeDeadRemove = false;
            (vestContainer player) addMagazineAmmoCargo [_class, 1, _number];
            player setVariable ["ACME_syringeDeadSeen", [[[_class, _number], diag_tickTime - 61]]];
            player setVariable ["ACME_syringeDeadNext", -1];
            isNil {[player] call ACME_fnc_syringeDeadTick};
            sleep 3;
            ["a mission can switch that off", call _has, ""] call B52_case;
            ACME_syringeDeadRemove = true;
            [player, _class, _number] call ace_common_fnc_removeSpecificMagazine;
        };
    };

    // 5. A player's wrong version is one chat line for the host or a logged-in admin (choice 29).
    if (["ACME_fnc_networkCompatAdminLine", "the admin line"] call B52_have) then {
        B52_lines = [];
        ["ACME_networkCompatAdminLine", {B52_lines pushBack (_this param [0, ""])}] call CBA_fnc_addEventHandler;
        isNil {["set", 77, "unavailable", []] call ACME_fnc_networkCompatAdminLine};
        isNil {["set", 77, "unavailable", []] call ACME_fnc_networkCompatAdminLine};
        isNil {["set", 78, "ok", []] call ACME_fnc_networkCompatAdminLine};
        isNil {["set", 79, "incompatible", ["build B451, the server has B452"]] call ACME_fnc_networkCompatAdminLine};
        sleep 1;
        private _first = +B52_lines;
        isNil {["set", 77, "ok", []] call ACME_fnc_networkCompatAdminLine};
        isNil {["clear", 79] call ACME_fnc_networkCompatAdminLine};
        sleep 1;
        ["the host gets one line for each bad check, and one when it is fine after all", count _first == 2 && {count B52_lines == 3}
            && {((_first select 0) find "did not answer") > 0} && {((_first select 1) find "B451") > 0} && {((B52_lines select 2) find "after all") > 0}
            && {count (missionNamespace getVariable ["ACME_networkCompatAdminLines", createHashMap]) == 0}, str B52_lines] call B52_case;
    };

    // 6. "Update from patient" on the Tempus Pro: what the game knows of the casualty (choice 24).
    if (["ACME_fnc_tempusFill", "Update from patient"] call B52_have) then {
        private _cas = (createGroup west) createUnit ["B_Soldier_F", _home vectorAdd [2, 3, 0], [], 0, "NONE"];
        _cas disableAI "ALL";
        sleep 1;
        private _tq = [0, 0, 0, 0, 0, 0];
        // (ACE keeps the mission time at which each went on; the mission is under a minute old)
        _tq set [2, CBA_missionTime - 12];
        _tq set [5, CBA_missionTime - 5];
        _cas setVariable ["ace_medical_tourniquets", _tq, true];
        private _fill = [_cas] call ACME_fnc_tempusFill;
        ["the card gets his name and his tourniquets with their times", toString (_fill select 0) == ([_cas, false, true] call ace_common_fnc_getName)
            && {count (_fill select 1) == 2} && {((_fill select 1) select 0) select 0 == 2} && {abs ((((_fill select 1) select 0) select 1) - 12) <= 2} && {((_fill select 1) select 1) select 0 == 5},
            format ["name %1, tourniquets %2, done %3, given %4", toString (_fill select 0), _fill select 1, count (_fill select 2), count (_fill select 3)]] call B52_case;
        deleteVehicle _cas;
    };

    // 7. A bag hung on an IV pole that stands still hangs the right way up at once (picture fault 2).
    if (["ACME_fnc_ivPoleBag", "a bag on a pole that stands still"] call B52_have) then {
        [_home] call compile preprocessFileLineNumbers "pole.sqf";
    };

    // 8. One entry at the evacuation point takes everybody who lies there (choice 6).
    if (["ACM_evacuation_fnc_evacuatePoint", "Evacuate Casualties"] call B52_have) then {
        private _spot = _home vectorAdd [-30, 20, 0];
        private _point = createVehicle ["FlagPole_F", _spot, [], 0, "CAN_COLLIDE"];
        isNil {[_point, 0, 4, [0, 0, 0]] call ACM_evacuation_fnc_defineEvacuationPoint};
        private _grp8 = createGroup west;
        private _lying = [];
        {
            _lying pushBack (_grp8 createUnit ["B_Soldier_F", _spot vectorAdd _x, [], 0, "NONE"]);
        } forEach [[2, 1, 0], [-2, 2, 0], [1, -3, 0], [3, 3, 0], [0, 14, 0]];
        sleep 2;
        {isNil {[_x, true] call ace_medical_fnc_setUnconscious}} forEach _lying;
        sleep 5;
        {
            _x setVariable ["ACM_evacuation_casualtyTicketClaimed", true, true];
            _x setVariable ["ACM_evacuation_CasualtySide", 0, true];
            _x setVariable ["ACM_evacuation_convertedAt", CBA_missionTime - 30, true];
        } forEach _lying;
        // the third is still in a rescuer's hands, the fourth became a casualty a moment ago (his player has not left the
        // body yet), the fifth lies 14 m away
        (_lying select 2) setVariable ["acme_drag_by", player, true];
        (_lying select 3) setVariable ["ACM_evacuation_convertedAt", CBA_missionTime, true];
        private _here = [_point, [0, 0, 0], 10] call ACM_evacuation_fnc_pointCasualties;
        ["the two who lie at the point are found: not the held one, the fresh one or the far one", count _here == 2 && {(_lying select 0) in _here} && {(_lying select 1) in _here},
            format ["found %1 of 5, out cold %2, their distances %3", count _here, {_x getVariable ["ACE_isUnconscious", false]} count _lying, _lying apply {round (_x distance _point)}]] call B52_case;
        isNil {[player, _point, [0, 0, 0], 10] call ACM_evacuation_fnc_evacuatePoint};
        sleep 2;
        ["one click evacuates both, and only them", isNull (_lying select 0) && {isNull (_lying select 1)} && {({!isNull _x} count (_lying select [2, 3])) == 3},
            format ["still there: %1", _lying apply {!isNull _x}]] call B52_case;
        {if (!isNull _x) then {deleteVehicle _x}} forEach _lying;
        deleteVehicle _point;
    };

    // 9. What the real filler weights cost (choice 35): ten 155 mm shells among 30 men who stand 6 to 35 m from them.
    //    With the old weight such a shell is searched for out to about 13 m, with the real one out to about 32 m.
    //    The blast option itself is beta and off by default; it is switched on for this block only.
    if (["ACME_fnc_blastCharge", "the real filler weights"] call B52_have) then {
        private _blastWas = missionNamespace getVariable ["ACME_sys_blastOverpressure", false];
        ACME_sys_blastOverpressure = true;
        private _at = _home vectorAdd [-120, -80, 0];
        private _cost = [];
        {
            ACME_blast_useFillerWeight = _x;
            private _men = [];
            for "_i" from 0 to 29 do {
                private _d = 6 + _i;
                private _m = createAgent ["B_Soldier_F", _at vectorAdd [_d * sin (_i * 37), _d * cos (_i * 37), 0], [], 0, "CAN_COLLIDE"];
                _m disableAI "ALL";
                _men pushBack _m;
            };
            sleep 3;
            private _shell = AGLToASL (_at vectorAdd [0, 0, 0.5]);
            private _times = [];
            for "_i" from 1 to 10 do {
                // (both readings in the same unscheduled block: a script that was held up would count the wait)
                isNil {
                    private _t0 = diag_tickTime;
                    [_shell, "Sh_155mm_AMOS"] call ACME_fnc_blastDetonated;
                    _times pushBack ((diag_tickTime - _t0) * 1000);
                };
                sleep 0.2;
            };
            // (the first shell finds all 30 alive; the dead are passed over by the later ones)
            _cost pushBack [["Sh_155mm_AMOS"] call ACME_fnc_blastCharge, _times select 0, selectMax _times,
                {(_x getVariable ["ACME_blast_history", []]) isNotEqualTo []} count _men, {alive _x} count _men];
            {deleteVehicle _x} forEach _men;
            sleep 1;
        } forEach [false, true];
        ACME_blast_useFillerWeight = true;
        ACME_sys_blastOverpressure = _blastWas;
        (_cost select 0) params ["_w0", "_first0", "_max0", "_dosed0", "_alive0"];
        (_cost select 1) params ["_w1", "_first1", "_max1", "_dosed1", "_alive1"];
        ["a 155 mm shell among 30 men: more of them are reached with the real weight, in under 10 ms", _w1 > _w0 && {_dosed1 > _dosed0} && {_max1 < 10},
            format ["old weight %1 kg: first shell %2 ms (worst of ten %3), %4 of 30 men dosed, %5 alive after ten. Real weight %6 kg: first shell %7 ms (worst %8), %9 dosed, %10 alive",
                _w0 toFixed 2, _first0 toFixed 2, _max0 toFixed 2, _dosed0, _alive0, _w1 toFixed 2, _first1 toFixed 2, _max1 toFixed 2, _dosed1, _alive1]] call B52_case;
    };

    ["no script error in all of it", B52_errs == 0, format ["%1 errors", B52_errs]] call B52_case;
    (format ["DONE|%1|%2", B52_pass, B52_fail]) call B52_log;
};
