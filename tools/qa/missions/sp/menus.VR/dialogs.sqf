// Opening, pressing, closing and re-opening one window, and the cases in which it must close by itself.

// Every control class of a dialog, also the ones inside groups.
MNU_cfgControls = {
    params ["_cfg"];
    private _out = [];
    {
        private _sec = _cfg >> _x;
        private _kids = if (isArray _sec) then {(getArray _sec) apply {_cfg >> _x}} else {configProperties [_sec, "isClass _x", true]};
        {
            _out pushBack _x;
            _out append ([_x] call MNU_cfgControls);
        } forEach _kids;
    } forEach ["controlsBackground", "controls"];
    _out
};
// The window of a row that is open now.
MNU_disp = {
    params ["_class", "_known"];
    private _idd = getNumber (configFile >> _class >> "idd");
    private _d = displayNull;
    if (_idd > 0) then {_d = findDisplay _idd};
    if (isNull _d && {_idd <= 0}) then {
        private _new = allDisplays select {!(_x in _known) && {ctrlIDD _x != 38580}};
        if (_new isNotEqualTo []) then {_d = _new select (count _new - 1)};
    };
    _d
};
MNU_isShown = {
    // params: row, displays known before
    params ["_row", "_known"];
    if ((_row get "class") == "") then {call (_row get "shown")} else {!isNull ([_row get "class", _known] call MNU_disp)}
};
// The code texts that close a window. They are pressed last.
MNU_closes = {
    private _t = toLowerANSI _this;
    (["closedialog", "closedisplay", "minigameclose", "ivminigamedone", "dialogconfirm"] findIf {_x in _t}) >= 0
};
// Open the window of a row. Gives "" or the reason why it did not come.
MNU_open = {
    params ["_row", "_what", "_known", ["_twice", false]];
    MNU_twice = _twice;
    private _why = [_what] call (_row get "open");
    if (isNil "_why") then {_why = ""};
    _twice = _twice && {MNU_twice};   // (a treatment has made both clicks itself, see MNU_treat)
    MNU_twice = false;
    if (_why == "" && _twice) then {[_what] call (_row get "open")};   // the second click of a double click
    if (_why != "") exitWith {_why};
    if ([{[_row, _known] call MNU_isShown}, _row get "max"] call MNU_wait) then {""} else {
        // What stands in the way: windows, both animations, and what the medic is busy with.
        private _busy = (["ACME_chestAccessPreflightActive", "ACME_chestAccess_treatment", "ACME_rollProviderToken", "ACME_treatmentPoseState"]
            apply {str (player getVariable [_x, "-"])}) joinString " / ";
        private _on = if (isNull _what || {_what isEqualTo player}) then {""} else {format ["%1, side %2, %3 m away", animationState _what, _what getVariable ["ACME_CS_facing", "-"], (player distance _what) toFixed 1]};
        format ["not on screen after %1 s; windows %2; player %3; casualty %4; held action %5; busy %6", _row get "max",
            allDisplays apply {ctrlIDD _x}, animationState player, _on, missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false], _busy]
    }
};
// Get the casualty or device of a row ready. Gives [object, reason].
MNU_ready = {
    params ["_row", ["_what", objNull]];
    (_row get "items") call MNU_give;
    if (_row getOrDefault ["debug", false]) then {MNU_dbg = missionNamespace getVariable ["ACME_debug_enabled", false]; ACME_debug_enabled = true};
    private _who = _row get "who";
    if (isNull _what) then {
        _what = switch (_who) do {
            case "pat": {private _u = [_row get "state"] call MNU_mk; sleep 2.5; _u};
            case "obj": {
                private _n = MNU_casN; MNU_casN = _n + 1;
                private _pos = [4010 + 7 * (_n mod 9), 3950 - 7 * floor (_n / 9), 0];
                private _o = _pos call (_row get "make");
                sleep 1.5;
                if (isNil "_o") then {objNull} else {_o}
            };
            default {player};
        };
    };
    if (isNull _what) exitWith {[objNull, "the device was not made"]};
    MNU_cur = _what;
    if (_what isNotEqualTo player) then {[_what, [1.1, 1.8] select (_who == "obj")] call MNU_side; sleep 0.3};
    private _why = [_what] call (_row get "prep");
    call MNU_closeAll;
    call MNU_stance; sleep 0.3;
    [_what, [_why, ""] select (isNil "_why")]
};

// Press everything that can be pressed. Gives [pressed, lines worth a note].
// A press that holds the game up is worth a line of its own.
MNU_slowPress = {
    params ["_label", "_from"];
    if (diag_tickTime - _from > 0.3) then {
        (format ["slow press: '%1' of %2 held the game up for %3 s", _label, MNU_ctx, (diag_tickTime - _from) toFixed 2]) call MNU_info;
    };
};
// Frames that took very long, with what the test was doing: a handler or the game itself, not the press.
MNU_lastFrame = diag_tickTime;
addMissionEventHandler ["EachFrame", {
    private _dt = diag_tickTime - MNU_lastFrame; MNU_lastFrame = diag_tickTime;
    if (_dt > 1.5) then {(format ["the game stood still for %1 s during '%2'", _dt toFixed 1, MNU_ctx]) call MNU_info};
}];
MNU_pressAll = {
    params ["_row", "_what", "_known"];
    private _class = _row get "class";
    private _notes = []; private _n = 0; private _t0 = diag_tickTime; private _again = 0;
    private _cfgs = [configFile >> _class] call MNU_cfgControls;
    private _rest = [];   // what the time limit or a closed window left out
    private _d = [_class, _known] call MNU_disp;
    private _open = +allDisplays;
    // After each press: is the window still there, and did another one open on top of it?
    private _after = {
        params ["_label"];
        sleep 0.12;
        {
            if !(_x in _open) then {
                if (ctrlIDD _x != 38580) then {_notes pushBack format ["'%1' opened window %2", _label, ctrlIDD _x]};
                if ([_class, _known] call MNU_disp isNotEqualTo _x) then {_x closeDisplay 2};
            };
        } forEach +allDisplays;
        _d = [_class, _known] call MNU_disp;
        if (isNull _d) then {
            _notes pushBack format ["'%1' closed the window", _label];
            if (_again < 3) then {
                _again = _again + 1;
                sleep 0.8; call MNU_closeAll;
                private _why = [_row, _what, _known] call MNU_open;
                _open = +allDisplays;
                _d = [_class, _known] call MNU_disp;
                if (_why != "") then {_notes pushBack format ["after '%1' it did not open again: %2", _label, _why]};
            };
        };
        !isNull _d
    };
    private _go = !isNull _d;
    // 1. The presses in the table: what the window's run-time buttons call.
    private _table = _row get "press";
    {
        if (!_go || {diag_tickTime - _t0 > 14}) exitWith {_rest pushBack format ["%1 of %2 presses of the table, from '%3'", count _table - _forEachIndex, count _table, _x select 0]};
        _x params ["_label", "_code"];
        MNU_ctx = format ["%1: %2", _row get "name", _label];
        private _p0 = diag_tickTime;
        if ("sleep " in str _code) then {[_d, _what] call _code; _p0 = diag_tickTime} else {isNil {[_d, _what] call _code}};
        [_label, _p0] call MNU_slowPress;
        _n = _n + 1;
        _go = [_label] call _after;
    } forEach _table;
    // 2. The buttons that are on the screen and enabled.
    private _ids = if (_go) then {(allControls _d) select {ctrlType _x in [1, 11, 16]} apply {[ctrlIDC _x, ctrlClassName _x]}} else {[]};
    if (!_go) then {_rest pushBack "all buttons on the screen"};
    private _unread = 0; private _off = 0;
    {
        if (!_go || {diag_tickTime - _t0 > 20}) exitWith {_rest pushBack format ["%1 of %2 buttons on the screen", count _ids - _forEachIndex, count _ids]};
        _x params ["_idc", "_cn"];
        private _i = (allControls _d) findIf {ctrlIDC _x == _idc && {ctrlClassName _x == _cn}};
        if (_i >= 0) then {
            private _c = (allControls _d) select _i;
            if (!ctrlShown _c || {!ctrlEnabled _c}) exitWith {_off = _off + 1};
            private _k = _cfgs findIf {configName _x == _cn && {getNumber (_x >> "idc") == _idc}};
            private _cfg = if (_k >= 0) then {_cfgs select _k} else {configFile >> _cn};
            private _text = getText (_cfg >> "onButtonClick");
            private _act = if (ctrlType _c in [1, 16]) then {buttonAction _c} else {""};
            if (_act == "") then {_act = getText (_cfg >> "action")};
            private _label = format ["%1 %2 '%3'", _cn, _idc, ctrlText _c];
            if ((_text + _act) call MNU_closes || {toLower ctrlText _c in ["close", "done", "cancel", "x", "exit", "ok"]}) exitWith {};
            if (!MNU_act && {_text + _act == ""}) exitWith {_unread = _unread + 1};
            MNU_ctx = format ["%1: button %2", _row get "name", _label];
            private _p0 = diag_tickTime;
            if (MNU_act) then {ctrlActivate _c} else {
                if (_text != "") then {isNil {[_c] call compile _text}};
                if (_act != "") then {MNU_actCode = compile _act; isNil {[] call MNU_actCode}};
            };
            [_label, _p0] call MNU_slowPress;
            _n = _n + 1;
            _go = [_label] call _after;
        };
    } forEach _ids;
    // 3. Lists, sliders and text fields.
    if (!_go) then {_rest pushBack "all lists, sliders and text fields"} else {
        private _fields = allControls _d;
        {
            if (!_go || {diag_tickTime - _t0 > 25}) exitWith {_rest pushBack format ["lists, sliders and text fields among the last %1 of %2 controls", count _fields - _forEachIndex, count _fields]};
            private _c = _x;
            if (isNull _c || {!ctrlShown _c} || {!ctrlEnabled _c}) then {continue};
            private _type = ctrlType _c;
            private _label = format ["%1 %2", ctrlClassName _c, ctrlIDC _c];
            MNU_ctx = format ["%1: field %2", _row get "name", _label];
            private _did = true;
            switch (true) do {
                case (_type in [4, 5]): {for "_i" from 0 to ((lbSize _c min 4) - 1) do {if (!isNull _c) then {_c lbSetCurSel _i; sleep 0.05}}};
                case (_type in [3, 43]): {
                    private _cn = ctrlClassName _c;
                    private _k = _cfgs findIf {configName _x == _cn};
                    private _code = if (_k >= 0) then {getText ((_cfgs select _k) >> "onSliderPosChanged")} else {""};
                    {_c sliderSetPosition _x; if (_code != "") then {isNil {[_c, _x] call compile _code}}; sleep 0.03} forEach (sliderRange _c);
                };
                case (_type == 2): {_c ctrlSetText "<t size='9'>%1 '99999999999"; sleep 0.1; if (!isNull _c) then {_c ctrlSetText ""}};
                default {_did = false};
            };
            if (_did) then {_n = _n + 1; _go = [_label] call _after};
        } forEach _fields;
    };
    _notes pushBack format ["%1 buttons hidden or disabled", _off];
    if (_rest isNotEqualTo []) then {
        [(_row get "name") + ": the rest of the buttons and fields", format ["not pressed (%1 s, window open: %2): %3", round (diag_tickTime - _t0), !isNull _d, _rest joinString "; "]] call MNU_skip;
    };
    if (_unread > 0) then {
        [(_row get "name") + ": buttons that get their code while the window opens", format ["%1 of them; that code can not be read and ctrlActivate does not press here. The table presses what it calls, where the source shows it", _unread]] call MNU_skip;
    };
    [_n, _notes, _again]
};
// Press the window's own close button. Gives "" or the reason why it could not be pressed.
MNU_closeButton = {
    params ["_row", "_d"];
    if ((_row get "close") isNotEqualTo {}) exitWith {isNil (_row get "close"); ""};
    private _cfgs = [configFile >> (_row get "class")] call MNU_cfgControls;
    private _done = false;
    {
        private _c = _x; private _cn = ctrlClassName _c; private _idc = ctrlIDC _c;
        if (!ctrlShown _c || {!ctrlEnabled _c}) then {continue};
        private _k = _cfgs findIf {configName _x == _cn && {getNumber (_x >> "idc") == _idc}};
        private _cfg = if (_k >= 0) then {_cfgs select _k} else {configFile >> _cn};
        private _text = getText (_cfg >> "onButtonClick");
        private _act = if (ctrlType _c in [1, 16]) then {buttonAction _c} else {""};
        if (_act == "") then {_act = getText (_cfg >> "action")};
        if ((_text + _act) call MNU_closes && {!("dialogconfirm" in toLowerANSI (_text + _act))}) exitWith {
            _done = true;
            if (MNU_act) then {ctrlActivate _c} else {
                if (_text != "") then {isNil {[_c] call compile _text}} else {MNU_actCode = compile _act; isNil {[] call MNU_actCode}};
            };
        };
        // The game closes a window by itself on a button with number 1 or 2.
        if (_idc == 2 && {!_done}) exitWith {_done = true; if (MNU_act) then {ctrlActivate _c} else {_d closeDisplay 2}};
    } forEach ((allControls _d) select {ctrlType _x in [1, 11, 16]});
    if (_done) then {""} else {"no close button that can be read"}
};
// What the Escape key does.
MNU_escape = {
    params ["_row", "_d"];
    if ((_row get "esc") isNotEqualTo {}) then {isNil (_row get "esc")} else {_d closeDisplay 2};
};
MNU_goneList = {
    params ["_row", "_what"];
    private _bad = [];
    {
        _x params ["_label", "_code"];
        private _r = _what call _code;
        if (isNil "_r" || {!(_r isEqualTo true)}) then {_bad pushBack _label};
    } forEach (_row get "gone");
    _bad
};

// One window, from start to end: open, look, press, close, open with a double click, Escape.
MNU_runRow = {
    params ["_name"];
    disableSerialization;
    private _row = MNU_rows get _name;
    MNU_ctx = _name + ": prepare";
    if ((_row get "note") != "") then {(_name + ": " + (_row get "note")) call MNU_info};
    private _class = _row get "class";
    if !(isClass (configFile >> _class)) exitWith {[_name + ": window class exists", false, _class] call MNU_check};
    private _t0 = diag_tickTime;
    ([_row] call MNU_ready) params ["_what", "_why"];
    if (_why != "") exitWith {
        [_name + ": opens", "could not be prepared: " + _why] call MNU_skip;
        if (_what isNotEqualTo player && {!isNull _what}) then {deleteVehicle _what};
    };
    private _was = call MNU_snap;
    private _known = _was select 0;
    private _e0 = count MNU_errs;
    MNU_ctx = _name + ": open";
    private _tOpen = diag_tickTime;
    _why = [_row, _what, _known] call MNU_open;
    _tOpen = diag_tickTime - _tOpen;
    [_name + ": opens", _why == "", [_why, format ["%1 s", _tOpen toFixed 1]] select (_why == "")] call MNU_check;
    if (_why != "") exitWith {
        [_name + ": no script error", count MNU_errs == _e0, [_e0] call MNU_errText] call MNU_check;
        call MNU_closeAll;
        if (_what isNotEqualTo player) then {deleteVehicle _what};
    };
    sleep 1;
    private _d = [_class, _known] call MNU_disp;
    // Controls: each number in the config must be on the window.
    private _cfgs = [configFile >> _class] call MNU_cfgControls;
    // (30004 is the spare button of the game's Zeus attribute frame. Its own script takes it away)
    private _want = (_cfgs apply {getNumber (_x >> "idc")}) select {_x > 0 && {_x != 30004}};
    private _miss = (_want arrayIntersect _want) select {isNull (_d displayCtrl _x)};
    private _all1 = count allControls _d;
    [_name + ": all controls are there", _miss isEqualTo [], format ["%1 controls on the window, %2 numbers in the config, missing %3", _all1, count (_want arrayIntersect _want), _miss]] call MNU_check;
    // Presses.
    ([_row, _what, _known] call MNU_pressAll) params ["_n", "_notes"];
    [_name + ": notes on the buttons", _notes] call MNU_list;
    [_name + ": buttons and fields work", count MNU_errs == _e0, format ["%1 presses; %2", _n, [_e0] call MNU_errText]] call MNU_check;
    // Close with its own button.
    MNU_ctx = _name + ": close button";
    private _e1 = count MNU_errs;
    _d = [_class, _known] call MNU_disp;
    if (isNull _d) then {call MNU_closeAll; sleep 0.5; [_row, _what, _known] call MNU_open; sleep 0.8; _d = [_class, _known] call MNU_disp};
    if (isNull _d) then {
        [_name + ": closes with its own button", "the window was closed by a press and did not open again"] call MNU_skip;
    } else {
        _why = [_row, _d] call MNU_closeButton;
        if (_why != "") then {
            [_name + ": closes with its own button", _why] call MNU_skip;
            _d closeDisplay 2;
        } else {
            private _ok = [{!([_row, _known] call MNU_isShown)}, 3] call MNU_wait;
            [_name + ": closes with its own button", _ok, ["still open after 3 s", "closed"] select _ok] call MNU_check;
        };
    };
    private _left = [_was] call MNU_settle;
    _left append ([_row, _what] call MNU_goneList);
    [_name + ": nothing left behind after closing", _left isEqualTo [], format ["left: %1; goes back to the medical menu: %2", _left, MNU_menuBack]] call MNU_check;
    call MNU_closeAll;
    private _p1 = call MNU_pfhs;
    // Open it again, with a double click where a player can make one, then Escape.
    private _twice = !(_row get "single");
    MNU_ctx = _name + ([": open again", ": open again with a double click"] select _twice);
    (_row get "items") call MNU_give;
    if (_what isNotEqualTo player) then {[_what, [1.1, 1.8] select ((_row get "who") == "obj")] call MNU_side};
    sleep 0.4;
    _why = [_row, _what, _known, _twice] call MNU_open;
    [_name + ": opens a second time", _why == "", _why] call MNU_check;
    if (_why != "") then {
        {[_name + _x, "it did not open a second time"] call MNU_skip} forEach [": a double click opens one window", ": closes with Escape", ": nothing left behind after Escape", ": no per-frame handler piles up"];
    } else {
        // The number of the window, taken before a second click can close it.
        private _idd = ctrlIDD ([_class, _known] call MNU_disp);
        sleep 1.5;
        private _same = {ctrlIDD _x == _idd && {!(_x in _known)}} count allDisplays;
        if (_twice) then {
            [_name + ": a double click opens one window", _same == 1, format ["%1 windows with number %2, 1.5 s after it was there", _same, _idd]] call MNU_check;
        } else {
            [_name + ": a double click opens one window", "the menu entry or key that opens it can not be clicked twice, because the window lies over it"] call MNU_skip;
        };
        MNU_ctx = _name + ": Escape";
        while {_same > 1 && {dialog}} do {closeDialog 0; _same = _same - 1; sleep 0.1};
        _d = [_class, _known] call MNU_disp;
        if (isNull _d) then {[_row, _what, _known] call MNU_open; sleep 0.8; _d = [_class, _known] call MNU_disp};
        if (isNull _d) then {
            [_name + ": closes with Escape", "the window was gone before Escape was pressed"] call MNU_skip;
        } else {
            [_row, _d] call MNU_escape;
            private _ok = [{!([_row, _known] call MNU_isShown)}, 3] call MNU_wait;
            [_name + ": closes with Escape", _ok, ["still open after 3 s", "closed"] select _ok] call MNU_check;
        };
        _left = [_was] call MNU_settle;
        _left append ([_row, _what] call MNU_goneList);
        [_name + ": nothing left behind after Escape", _left isEqualTo [], format ["left: %1", _left]] call MNU_check;
        // A handler that stays after each round, with the same code, adds up over a mission. Some need a few seconds
        // to end, so they get 6 s.
        private _first = _was select 6;
        [{(([_first, _p1] call MNU_leaks) select 2) isEqualTo []}, 6] call MNU_wait;
        ([_first, _p1] call MNU_leaks) params ["_old1", "_new2", "_leak"];
        [_name + ": no per-frame handler piles up", _leak isEqualTo [], format ["%1 still there from the first round, %2 new from the second, the same code twice: %3", _old1, _new2, _leak]] call MNU_check;
    };
    [_name + ": no script error while closing and opening again", count MNU_errs == _e1, [_e1] call MNU_errText] call MNU_check;
    if (!isNil {_row get "after"}) then {call (_row get "after")};
    if (_row getOrDefault ["debug", false]) then {ACME_debug_enabled = missionNamespace getVariable ["MNU_dbg", false]};
    call MNU_closeAll;
    if (_what isNotEqualTo player && {!isNull _what}) then {deleteVehicle _what};
    (format ["%1 took %2 s", _name, round (diag_tickTime - _t0)]) call MNU_info;
};

// A window must close by itself. Cases: "gone" (casualty or device deleted), "far" (moved 40 m away),
// "out" (the player loses consciousness), "dead" (the casualty dies).
MNU_autoCase = {
    params ["_name", "_case", ["_what", objNull]];
    disableSerialization;
    private _row = MNU_rows get _name;
    private _says = createHashMapFromArray [["gone", "is deleted"], ["far", "is 40 m away"], ["out", "- the player goes unconscious"], ["dead", "dies"]];
    private _label = format ["%1: closes by itself when the %2 %3", _name, ["casualty", "device"] select ((_row get "who") == "obj"), _says get _case];
    if (_case == "out") then {_label = _name + ": closes by itself when the player goes unconscious"};
    MNU_ctx = _label;
    ([_row, _what] call MNU_ready) params ["_obj", "_why"];
    if (_why != "") exitWith {[_label, "could not be prepared: " + _why] call MNU_skip; _obj};
    private _was = call MNU_snap;
    private _known = _was select 0;
    _why = [_row, _obj, _known] call MNU_open;
    if (_why != "") exitWith {[_label, "it did not open: " + _why] call MNU_skip; call MNU_closeAll; _obj};
    sleep 0.8;
    private _e0 = count MNU_errs;
    private _t0 = diag_tickTime;
    switch (_case) do {
        case "gone": {deleteVehicle _obj};
        case "far": {
            // From a device the player walks away; a casualty is carried away.
            if ((_row get "who") == "obj") then {player setPosATL ((getPosATL player) vectorAdd [0, 40, 0])}
            else {_obj setPosATL ((getPosATL _obj) vectorAdd [0, 40, 0])};
        };
        case "out": {
            [player, true, 1e6, true] call ace_medical_fnc_setUnconscious;
            if !([{player getVariable ["ACE_isUnconscious", false]}, 1.5] call MNU_wait) then {
                "ACE's own way did not knock the player out; the state is set directly" call MNU_info;
                [player, true] call ace_medical_status_fnc_setUnconsciousState;
            };
        };
        case "dead": {[_obj, "MNU test"] call ace_medical_status_fnc_setDead};
    };
    if (_case == "out" && {!(player getVariable ["ACE_isUnconscious", false])}) exitWith {
        [_label, "the player could not be knocked out"] call MNU_skip;
        call MNU_closeAll; _obj
    };
    private _ok = [{!([_row, _known] call MNU_isShown)}, 8] call MNU_wait;
    private _dt = (diag_tickTime - _t0) toFixed 1;
    private _errs = count MNU_errs - _e0;
    if (_case == "dead") then {
        // The source lets a medic go on working on a dead casualty in some windows. So this one checks that it does not
        // break: either it closes, or it is still usable and closes by hand.
        private _by = _ok;
        if (!_ok) then {
            [_row, [_row get "class", _known] call MNU_disp] call MNU_escape;
            _by = [{!([_row, _known] call MNU_isShown)}, 3] call MNU_wait;
        };
        [_name + ": the casualty dies while it is open", _by && {_errs == 0}, format ["closed by itself: %1 (the source: %2); closes by hand: %3; %4", _ok, _row get "dead", _by, [_e0] call MNU_errText]] call MNU_check;
    } else {
        // A window that stays open by its own code: the reason goes into the line.
        private _known1 = ((_row get "known") select {(_x select 0) == _case}) apply {_x select 1};
        private _hint = if (_ok || {_known1 isEqualTo []}) then {""} else {"; known from the source: " + (_known1 select 0)};
        [_label, (_ok || {_known1 isNotEqualTo []}) && {_errs == 0}, format ["%1; %2%3", ["still open after 8 s", "after " + _dt + " s"] select _ok, [_e0] call MNU_errText, _hint]] call MNU_check;
    };
    if (!_ok) then {
        private _d = [_row get "class", _known] call MNU_disp;
        if ((_row get "class") == "" || {!isNull _d}) then {[_row, _d] call MNU_escape};
    };
    if (_case == "out") then {call MNU_wake};
    call MNU_closeAll;
    private _left = [_was, 4] call MNU_settle;
    if (_case == "out") then {_left = _left select {!("weapon" in _x) && {!("view" in _x)}}};
    // (the move out of a hold still plays when it was closed by hand a moment ago)
    [{([_row, _obj] call MNU_goneList) isEqualTo []}, 3] call MNU_wait;
    private _bad = [_row, _obj] call MNU_goneList;
    if (isNull _obj) then {_bad = _bad select {!("casualty" in _x)}};
    [_label + ", nothing left", (_left + _bad) isEqualTo [], format ["left: %1", _left + _bad]] call MNU_check;
    call MNU_closeAll;
    if (!isNil {_row get "after"}) then {call (_row get "after")};
    _obj
};
MNU_runAuto = {
    params ["_name"];
    private _row = MNU_rows get _name;
    private _who = _row get "who";
    private _t0 = diag_tickTime;
    if (_who == "self") exitWith {[_name, "out"] call MNU_autoCase};
    [_name, "gone"] call MNU_autoCase;
    private _obj = [_name, "far"] call MNU_autoCase;
    if (!isNull _obj && {_who == "pat"}) then {_obj setPosATL ((getPosATL _obj) vectorAdd [0, -40, 0]); sleep 0.2};
    // The same casualty again, so it needs no second preparation where that is possible.
    _obj = [_name, "out", _obj] call MNU_autoCase;
    if (_who == "pat") then {_obj = [_name, "dead", _obj] call MNU_autoCase};
    if (!isNull _obj && {_obj isNotEqualTo player}) then {deleteVehicle _obj};
    (format ["%1: closing cases took %2 s", _name, round (diag_tickTime - _t0)]) call MNU_info;
};

// An action the medic holds without a window: start, Escape, start again, and nothing left.
MNU_runHold = {
    params ["_name"];
    disableSerialization;
    private _row = MNU_rows get _name;
    MNU_ctx = _name;
    ([_row] call MNU_ready) params ["_what", "_why"];
    if (_why != "") exitWith {[_name, "could not be prepared: " + _why] call MNU_skip};
    private _was = call MNU_snap;
    private _known = _was select 0;
    private _e0 = count MNU_errs;
    {
        _why = [_row, _what, _known] call MNU_open;
        [format ["%1: starts (%2)", _name, _x], _why == "", _why] call MNU_check;
        if (_why == "") then {
            sleep 2.5;
            private _stays = [_row, _known] call MNU_isShown;
            isNil (_row get "esc");
            private _ok = [{!([_row, _known] call MNU_isShown)}, 3] call MNU_wait;
            private _left = [_was] call MNU_settle;
            // (the medical menu comes back after a hold, and closing it plays its own way out)
            [{([_row, _what] call MNU_goneList) isEqualTo []}, 3] call MNU_wait;
            _left append ([_row, _what] call MNU_goneList);
            [format ["%1: goes on, and Escape ends it (%2)", _name, _x], _stays && {_ok} && {_left isEqualTo []}, format ["still on after 2.5 s: %1; ended %2; left: %3", _stays, _ok, _left]] call MNU_check;
        };
        call MNU_closeAll;
    } forEach ["first time", "second time"];
    [_name + ": no script error", count MNU_errs == _e0, [_e0] call MNU_errText] call MNU_check;
    if (!isNull _what) then {deleteVehicle _what};
};
