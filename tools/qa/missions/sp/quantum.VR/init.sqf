// The LifeWarmer Quantum in a real game (single player): stills of the warmer on a running line whose bag hangs on an
// IV pole, on a 550 cord rig and in the hand, and of a staged set, by day and by night, and of the item's picture.
// Read too: which models the game drew (lamps lit on a running line, dark on a staged set), whether the lead's plug
// sits in the battery's socket and its other end in the controller, the frame rate. Every line in the RPT starts
// with "QTW|". The last line is "QTW|DONE|passes|fails". Stills land in the run folder's Screenshots.
//   .\run_sp.ps1 -Build <folder> -Part qtw -Mission missions\sp\quantum.VR -DonePattern 'QTW\|DONE' -LimitMin 10
QTW_log = {diag_log text ("QTW|" + _this)};
QTW_pass = 0; QTW_fail = 0;
QTW_case = {
    params ["_name", "_ok", ["_text", ""]];
    if (_ok) then {QTW_pass = QTW_pass + 1} else {QTW_fail = QTW_fail + 1};
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _name, _text]) call QTW_log;
};
QTW_errs = 0;
addMissionEventHandler ["ScriptError", {QTW_errs = QTW_errs + 1; (format ["script error|%1|%2|line %3", _this select 0, _this select 2, _this select 3]) call QTW_log;}];
[] spawn {
    waitUntil {sleep 0.1; !isNull player && {time > 3}};
    player allowDamage false;
    setDate [2035, 6, 24, 12, 0];
    private _home = getPosATL player;
    private _item = (getArray (configFile >> "ace_medical_treatment_actions" >> "SalineIV" >> "items")) param [0, "ACE_salineIV"];

    QTW_cam = "camera" camCreate (_home vectorAdd [0, 0, 2]);
    QTW_cam cameraEffect ["internal", "back"]; showCinemaBorder false;
    // [name, looked at (ASL), from (ASL), field of view]
    QTW_shot = {
        params ["_name", "_to", "_from", ["_fov", 0.4]];
        QTW_cam setPosASL _from;
        QTW_cam camSetPos (ASLToAGL _from); QTW_cam camSetTarget (ASLToAGL _to); QTW_cam camSetFov _fov; QTW_cam camCommit 0;
        sleep 0.9;
        screenshot (_name + ".png");
        sleep 0.5;
        (format ["shot|%1|from %2|to %3|fov %4", _name, _from apply {_x toFixed 3}, _to apply {_x toFixed 3}, _fov]) call QTW_log;
    };
    private _name = {if (isNull _this) then {"none"} else {(getModelInfo _this) select 0}};
    // the same views of one set: whole set, battery, its socket end and plug, controller from the front and from behind
    QTW_views = {
        params ["_tag", "_bag", ["_wide", 1.25]];
        private _tail = _bag getVariable ["ACME_ivInlineTail", objNull];
        private _pack = _bag getVariable ["ACME_ivRigBattery", objNull];
        if (isNull _tail || {isNull _pack}) exitWith {(format ["no stills for %1: tail %2, battery %3", _tag, _tail call _name, _pack call _name]) call QTW_log;};
        private _ctl = _tail modelToWorldVisualWorld [0, 0.0187, 0.487];
        private _ctlFront = _tail vectorModelToWorldVisual [0, 1, 0];
        private _socket = _pack modelToWorldVisualWorld (_pack selectionPosition ["power_out", "Memory"]);
        private _packFront = _pack vectorModelToWorldVisual [0, 1, 0];
        // (the hanging battery's own up is the world's; a battery on a held bag hangs with the bag: take the case's
        // middle as 6 cm from the socket's mouth toward the clip)
        private _upPack = if (((getModelInfo _pack) select 0) find "hanging" >= 0) then {[0, 0, 1]} else {vectorNormalized ((getPosWorldVisual _bag) vectorDiff _socket)};
        private _case = _socket vectorAdd (_upPack vectorMultiply 0.06);
        private _side = vectorNormalized (_packFront vectorCrossProduct [0, 0, 1]);
        private _mid = (_case vectorAdd _ctl) vectorMultiply 0.5;
        [_tag + "_1_set", _mid, _mid vectorAdd (_packFront vectorMultiply _wide) vectorAdd (_side vectorMultiply 0.5) vectorAdd [0, 0, 0.15], 0.42] call QTW_shot;
        [_tag + "_2_battery", _case, _case vectorAdd (_packFront vectorMultiply 0.55) vectorAdd (_side vectorMultiply 0.16) vectorAdd [0, 0, 0.06], 0.3] call QTW_shot;
        [_tag + "_3_plug", _socket, _socket vectorAdd (_packFront vectorMultiply 0.42) vectorAdd (_side vectorMultiply -0.2) vectorAdd [0, 0, -0.1], 0.26] call QTW_shot;
        // (the bag hangs behind the battery and a pole may stand in front of it: its clip and edge from the side)
        [_tag + "_4_battery_side", _case, _case vectorAdd (_packFront vectorMultiply 0.14) vectorAdd (_side vectorMultiply 0.5) vectorAdd [0, 0, 0.1], 0.3] call QTW_shot;
        private _ctlSide = vectorNormalized (_ctlFront vectorCrossProduct [0, 0, 1]);
        [_tag + "_5_controller", _ctl, _ctl vectorAdd (_ctlFront vectorMultiply 0.4) vectorAdd (_ctlSide vectorMultiply 0.3) vectorAdd [0, 0, 0.05], 0.22] call QTW_shot;
        [_tag + "_5_controller_b", _ctl, _ctl vectorAdd (_ctlFront vectorMultiply 0.4) vectorAdd (_ctlSide vectorMultiply -0.3) vectorAdd [0, 0, 0.05], 0.22] call QTW_shot;
        [_tag + "_6_controller_back", _ctl, _ctl vectorAdd (_ctlFront vectorMultiply -0.5) vectorAdd (_ctlSide vectorMultiply 0.16) vectorAdd [0, 0, 0.04], 0.22] call QTW_shot;
    };
    // a casualty with a running saline line and a warmer fitted to it (what fn_lineWarmerCommit.sqf records)
    QTW_casualty = {
        params ["_at", "_item"];
        private _pat = (createGroup west) createUnit ["B_Soldier_F", _at, [], 0, "NONE"];
        _pat disableAI "ALL"; _pat setPosATL _at; _pat setDir 0;
        sleep 1;
        player addItem _item;
        player setPosATL (_at vectorAdd [-1.1, 0, 0]); player setDir 90;
        sleep 0.5;
        ["ACM_circulation_setIVLocal", [player, _pat, "leftarm", 1, true, 0], _pat] call CBA_fnc_targetEvent;
        private _t = time + 3;
        waitUntil {sleep 0.1; time > _t || {(((_pat getVariable ["ACM_circulation_IV_Placement", []]) param [2, [0]]) select 0) == 1}};
        isNil {[player, _pat, "leftarm", "SalineIV", player, _item, true, 0] call ace_medical_treatment_fnc_ivBag};
        _t = time + 3;
        waitUntil {sleep 0.1; time > _t || {((_pat getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault ["leftarm", []]) isNotEqualTo []}};
        private _bag = ((_pat getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault ["leftarm", []]) param [0, []];
        if (_bag isNotEqualTo []) then {
            private _lines = _pat getVariable ["ACME_lineWarmers", createHashMap];
            _lines set [toLowerANSI format ["%1#%2#%3", "leftarm", _bag param [4, true], _bag param [3, 0]], true];
            [_pat, "ACME_lineWarmers", _lines] call ACME_fnc_setVarNet;
        };
        [_pat, _bag]
    };
    // the bag the game drew on a hook of a stand or on a clip of a cord
    private _hung = {
        params ["_stand"];
        private _bag = objNull;
        private _t = time + 5;
        waitUntil {
            sleep 0.1;
            private _v = (values (missionNamespace getVariable ["ACME_ivStand_local", createHashMap])) select {(_x param [4, objNull]) isEqualTo _stand && {!isNull (_x param [0, objNull])}};
            _bag = (_v param [0, []]) param [0, objNull];
            time > _t || {!isNull _bag}
        };
        sleep 2;
        _bag
    };
    private _staged = {
        params ["_stand"];
        isNil {[_stand, 0, true, "blood", 500, [], true] call ACME_fnc_ivStandStagedVisual};
        sleep 2;
        (missionNamespace getVariable ["ACME_ivStand_stagedLocal", createHashMap]) getOrDefault [format ["%1_%2", hashValue _stand, 0], objNull]
    };
    private _models = {
        params ["_bag"];
        [(_bag getVariable ["ACME_ivInlineTail", objNull]) call _name, (_bag getVariable ["ACME_ivRigBattery", objNull]) call _name]
    };

    // ---- 1. a running line, its bag on an IV pole: the warmer runs, lamps lit ----
    ([_home vectorAdd [3, -3, 0], _item] call QTW_casualty) params ["_pat1", "_row1"];
    private _stand1 = createVehicle ["Land_IntravenStand_01_empty_F", (getPosATL _pat1) vectorAdd [-0.6, 0.9, 0], [], 0, "CAN_COLLIDE"];
    sleep 0.5;
    ["ACME_ivStandPhysics", [_stand1, false, (getPosASL player) select 2]] call CBA_fnc_serverEvent;
    sleep 1.5;
    isNil {[_stand1, _pat1, true, "leftarm"] call ACME_fnc_ivStandRequest};
    private _bag1 = [_stand1] call _hung;
    private _m1 = [_bag1] call _models;
    ["on a pole the running warmer shows its lit models", _m1 isEqualTo ["qtts_clip_warmed.p3d", "qtts_hanging_pack.p3d"],
        format ["line with a bag %1, bag drawn %2, tail %3, battery %4", _row1 isNotEqualTo [], !isNull _bag1, _m1 select 0, _m1 select 1]] call QTW_case;
    // the lead: its plug in the battery's socket, its other end in the controller's strain relief
    private _cables = allSimpleObjects ["ACME_QuantumCable"];
    private _cable = _cables param [0, objNull];
    private _gaps = [-1, -1];
    if (!isNull _cable && {!isNull _bag1}) then {
        private _tail = _bag1 getVariable ["ACME_ivInlineTail", objNull];
        private _pack = _bag1 getVariable ["ACME_ivRigBattery", objNull];
        sleep 0.5;
        _gaps = [
            ((_cable modelToWorldVisualWorld (_cable selectionPosition ["battery_end", "Memory"])) vectorDistance (_pack modelToWorldVisualWorld (_pack selectionPosition ["power_out", "Memory"]))) * 1000,
            ((_cable modelToWorldVisualWorld (_cable selectionPosition ["socket_end", "Memory"])) vectorDistance (_tail modelToWorldVisualWorld (_tail selectionPosition ["power_in", "Memory"]))) * 1000];
    };
    ["the lead runs from the battery's socket to the controller", count _cables == 1 && {(_gaps select 0) >= 0} && {(_gaps select 0) < 6} && {(_gaps select 1) < 6},
        format ["leads in the world %1; plug to socket %2 mm, other end to the controller %3 mm", count _cables, (_gaps select 0) toFixed 1, (_gaps select 1) toFixed 1]] call QTW_case;

    // ---- 2. a staged set on a second pole: not on a patient, lamps dark ----
    private _stand2 = createVehicle ["Land_IntravenStand_01_empty_F", (getPosATL _pat1) vectorAdd [-0.6, 3.4, 0], [], 0, "CAN_COLLIDE"];
    sleep 0.5;
    ["ACME_ivStandPhysics", [_stand2, false, (getPosASL player) select 2]] call CBA_fnc_serverEvent;
    sleep 1.5;
    private _bag2 = [_stand2] call _staged;
    private _m2 = [_bag2] call _models;
    ["a staged set shows the warmer with dark lamps", _m2 isEqualTo ["qtts_clip_warmed_idle.p3d", "qtts_hanging_pack_idle.p3d"],
        format ["bag drawn %1, tail %2, battery %3", !isNull _bag2, _m2 select 0, _m2 select 1]] call QTW_case;

    // ---- 3. a 550 cord between two walls: a running line on one clip, a staged set on the next ----
    private _walls = [];
    {
        private _w = createVehicle ["Land_CncWall4_F", _home vectorAdd [12, _x, 0], [], 0, "CAN_COLLIDE"];
        _w setDir 0; _w setPosATL (_home vectorAdd [12, _x, 0]);
        _walls pushBack _w;
    } forEach [-2.2, 2.2];
    player setPosATL (_home vectorAdd [12, 0, 0]); player setDir 0;
    sleep 1;
    private _say = "nothing";
    ["ACME_ivStandMessage", {QTW_said = _this param [0, ""]}] call CBA_fnc_addEventHandler;
    QTW_said = "nothing";
    private _eye = eyePos player;
    private _ends = [];
    {
        private _hit = lineIntersectsSurfaces [_eye, _eye vectorAdd [0, _x * 4, 0.35], player, objNull, true, 1, "GEOM", "NONE", true];
        if (_hit isNotEqualTo []) then {_ends pushBack [(_hit select 0) select 0, (_hit select 0) select 1];};
    } forEach [-1, 1];
    private _clips = [];
    if (count _ends == 2) then {
        ["ACME_ivRigCommand", ["start", player, (_ends select 0) select 0, (_ends select 0) select 1]] call CBA_fnc_serverEvent;
        sleep 1;
        private _root = player getVariable ["ACME_ivRigPending", objNull];
        ["ACME_ivRigCommand", ["finish", player, (_ends select 1) select 0, (_ends select 1) select 1]] call CBA_fnc_serverEvent;
        sleep 1.5;
        _clips = (_root getVariable ["ACME_ivRigNodes", []]) select {_x isKindOf "ACME_IVCarabiner"};
    };
    ["a 550 cord is strung between two walls", count _clips > 0,
        format ["wall hits %1, clips on the cord %2, the server said: %3", count _ends, count _clips, QTW_said]] call QTW_case;
    private _bag3 = objNull; private _bag4 = objNull; private _pat3 = objNull;
    if (count _clips > 0) then {
        ([_home vectorAdd [13.2, 0, 0], _item] call QTW_casualty) params ["_p", "_row3"];
        _pat3 = _p;
        player setPosATL (_home vectorAdd [12.2, -0.9, 0]); player setDir 0;
        sleep 0.5;
        isNil {[_clips select 0, _pat3, true, "leftarm"] call ACME_fnc_ivStandRequest};
        _bag3 = [_clips select 0] call _hung;
        private _m3 = [_bag3] call _models;
        ["on the cord the running warmer shows its lit models", _m3 isEqualTo ["qtts_clip_warmed.p3d", "qtts_hanging_pack.p3d"],
            format ["bag drawn %1, tail %2, battery %3, the server said: %4", !isNull _bag3, _m3 select 0, _m3 select 1, QTW_said]] call QTW_case;
        if (count _clips > 1) then {
            _bag4 = [_clips select (count _clips - 1)] call _staged;
            private _m4 = [_bag4] call _models;
            ["a staged set on the cord shows the warmer with dark lamps", _m4 isEqualTo ["qtts_clip_warmed_idle.p3d", "qtts_hanging_pack_idle.p3d"],
                format ["bag drawn %1, tail %2, battery %3", !isNull _bag4, _m4 select 0, _m4 select 1]] call QTW_case;
        };
    };

    // ---- 4. a running line whose bag the player holds up: the battery hangs from the bag ----
    ([_home vectorAdd [-6, 0, 0], _item] call QTW_casualty) params ["_pat5", "_row5"];
    private _bag5 = objNull;
    // (empty hands, so the raise does not wait for a weapon to be put away)
    removeAllWeapons player;
    player switchMove "AmovPercMstpSnonWnonDnon";
    sleep 1.5;
    private _can = [player, _pat5] call ACME_fnc_hangBagCanStart;
    private _trail = [];
    if (_row5 isNotEqualTo [] && {_can}) then {
        private _type = [_pat5, "leftarm", _row5 select 3, _row5] call ACME_fnc_hangBagFluidType;
        isNil {[player, _pat5] call ACME_fnc_hangBagPrep};
        sleep ((missionNamespace getVariable ["ACME_hang_raiseTime", 1.5]) + 0.5);
        isNil {[player, _pat5, "leftarm", _type, [_row5 select 3, _row5 select 4, _row5 param [8, ""]]] call ACME_fnc_hangBagStart};
        private _t = time + 8;
        private _next = 0;
        waitUntil {
            sleep 0.1;
            if (time > _next) then {
                _next = time + 1;
                _trail pushBack format ["%1 active %2 claimed %3 raising %4 prep %5 ready %6 %7", time toFixed 1, player getVariable ["ACME_hang_Active", false],
                    player getVariable ["ACME_hang_Claimed", false], player getVariable ["ACME_hang_Raising", false], player getVariable ["ACME_hang_PrepComplete", false],
                    [player] call ACME_fnc_medicAnimationReady, animationState player];
            };
            time > _t || {!isNull (player getVariable ["ACME_hang_Bag", objNull])}
        };
        sleep 3;
        _bag5 = player getVariable ["ACME_hang_Bag", objNull];
    };
    private _m5 = [_bag5] call _models;
    ["in the hand the running warmer shows its lit controller and the battery on the bag", (_m5 select 0) == "qtts_clip_warmed.p3d" && {(_m5 select 1) find "qtts_held_battery_" == 0},
        format ["line with a bag %1, may raise %2, held %3, bag drawn %4, tail %5, battery %6", _row5 isNotEqualTo [], _can, player getVariable ["ACME_hang_Active", false], !isNull _bag5, _m5 select 0, _m5 select 1]] call QTW_case;
    if (isNull _bag5) then {{(format ["raise|%1", _x]) call QTW_log;} forEach _trail;};

    // ---- 5. the item's picture and the action's icon, as the game loads them ----
    private _picture = getText (configFile >> "CfgWeapons" >> "ACME_BloodWarmer" >> "picture");
    private _boards = [];
    {
        private _b = createVehicle ["UserTexture1m_F", _home vectorAdd [_x select 0, 9, 1.2], [], 0, "CAN_COLLIDE"];
        _b setPosATL (_home vectorAdd [_x select 0, 9, 1.2]); _b setDir 0;
        _b setObjectTexture [0, _x select 1];
        _boards pushBack _b;
    } forEach [[-0.6, _picture], [0.6, "\acm_extended\ui\actions\quantum_ca.paa"]];
    ["the item has its picture", _picture != "" && {fileExists _picture} && {getText (configFile >> "CfgWeapons" >> "ACME_BloodWarmer" >> "displayName") == "LifeWarmer Quantum"},
        format ["picture %1, file there %2", _picture, fileExists _picture]] call QTW_case;

    // ---- the frame rate with every set in the world ----
    sleep 1;
    private _f0 = diag_frameNo; private _t0 = diag_tickTime;
    sleep 4;
    (format ["frame rate with four warmers drawn: %1 a second (the run's cap is 60)", ((diag_frameNo - _f0) / (diag_tickTime - _t0)) toFixed 1]) call QTW_log;

    // ---- stills by day ----
    {
        _x params ["_tag", "_bag"];
        if (!isNull _bag) then {[_tag + "_day", _bag] call QTW_views;};
    } forEach [["pole", _bag1], ["staged", _bag2], ["cord", _bag3], ["cordstaged", _bag4], ["hand", _bag5]];
    private _mid = (getPosASL (_boards select 0)) vectorAdd [0.6, 0, 0];
    ["picture_day_a", _mid, _mid vectorAdd [0, -2.2, 0.1], 0.5] call QTW_shot;
    ["picture_day_b", _mid, _mid vectorAdd [0, 2.2, 0.1], 0.5] call QTW_shot;
    if (!isNull _bag5) then {
        private _at = getPosASL player;
        ["hand_day_0_medic", _at vectorAdd [0, 0, 1.3], _at vectorAdd [1.6, -2.6, 1.5], 0.6] call QTW_shot;
        ["hand_day_0_medic_b", _at vectorAdd [0, 0, 1.3], _at vectorAdd [-1.6, 2.6, 1.5], 0.6] call QTW_shot;
    };
    if (!isNull _bag3) then {
        private _at = getPosASL (_clips select 0);
        ["cord_day_0_whole", _at vectorAdd [0, 0, -0.4], _at vectorAdd [3.2, 0.4, -0.2], 0.7] call QTW_shot;
        ["cord_day_0_whole_b", _at vectorAdd [0, 0, -0.4], _at vectorAdd [-3.2, 0.4, -0.2], 0.7] call QTW_shot;
    };

    // ---- stills by night: the lamps of a running warmer glow, those of a staged set do not ----
    setDate [2035, 6, 24, 0, 30];
    sleep 6;
    {
        _x params ["_tag", "_bag"];
        if (!isNull _bag) then {[_tag + "_night", _bag] call QTW_views;};
    } forEach [["pole", _bag1], ["staged", _bag2], ["cord", _bag3], ["hand", _bag5]];
    // Compare the same active and staged sets through the night-vision camera.
    camUseNVG true;
    sleep 2;
    {
        _x params ["_tag", "_bag"];
        if (!isNull _bag) then {[_tag + "_nods", _bag] call QTW_views;};
    } forEach [["pole", _bag1], ["staged", _bag2]];
    camUseNVG false;
    // the same by the light of a dim lamp two metres off, so that the case round the lamps can be seen
    private _lamp = "#lightpoint" createVehicleLocal (getPosATL _stand1);
    _lamp setPosATL ((getPosATL _stand1) vectorAdd [1.6, 1.2, 1.7]);
    _lamp setLightColor [1, 0.93, 0.8]; _lamp setLightAmbient [0.05, 0.05, 0.05];
    _lamp setLightAttenuation [2, 0, 0, 1];
    {
        _lamp setLightBrightness (_x select 1);
        sleep 2;
        private _tag = _x select 0;
        {
            _x params ["_set", "_bag"];
            if (!isNull _bag) then {[_set + "_" + _tag, _bag] call QTW_views;};
        } forEach [["pole", _bag1], ["staged", _bag2]];
    } forEach [["lamp1", 0.04], ["lamp2", 0.2]];
    deleteVehicle _lamp;
    // and as the daylight goes: one still of the running battery and one of the staged one at each time
    {
        setDate [2035, 6, 24, _x select 0, _x select 1];
        sleep 5;
        private _tag = format ["late_%1%2", _x select 0, _x select 1];
        {
            _x params ["_set", "_bag"];
            private _pack = _bag getVariable ["ACME_ivRigBattery", objNull];
            if (!isNull _pack) then {
                private _socket = _pack modelToWorldVisualWorld (_pack selectionPosition ["power_out", "Memory"]);
                private _front = _pack vectorModelToWorldVisual [0, 1, 0];
                private _side = vectorNormalized (_front vectorCrossProduct [0, 0, 1]);
                [_set + "_" + _tag, _socket vectorAdd [0, 0, 0.06], _socket vectorAdd (_front vectorMultiply 0.42) vectorAdd (_side vectorMultiply 0.2) vectorAdd [0, 0, 0.05], 0.3] call QTW_shot;
            };
        } forEach [["pole", _bag1], ["staged", _bag2]];
    } forEach [[18, 30], [19, 10], [19, 40], [20, 0]];

    ["no script error in the run", QTW_errs == 0, format ["%1 errors", QTW_errs]] call QTW_case;
    (format ["DONE|%1|%2", QTW_pass, QTW_fail]) call QTW_log;
};
