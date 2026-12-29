// ACME eFAST (dev only): the flat panel that mirrors the phone's picture, and the placing of the scan dialog.
//   ["layout", display] call ACME_fnc_efastPanel        the dialog's onLoad: place every control
//   ["update", stateHashMap] call ACME_fnc_efastPanel   about 15 times a second from the tick (the picture is a
//                                                        loop: ACME_fnc_efastImage picks the frame)
//
// The panel is laid out in whole screen pixels on an 8 px grid, measured from the screen's right edge with
// pixelW / pixelH (one screen pixel in UI coordinates, whatever the interface size), so every edge falls on a
// pixel and nothing is filtered soft. The grid step is 8 px times a whole factor, round (screen height / 1080),
// at least 1: one step at 1080p and 1440p, two at 2160p.
//   header 3 steps (24 px) | picture 40 x 40 steps (320 px, square) | two lines of 3 steps each
//   2 steps (16 px) from the right edge, centered in height (snapped to the grid)
// Colors are the mod's interface roles (main\ui_theme.hpp, B363), as numbers because the dev config has no macros:
// panel 0.067 0.071 0.078, surface 0.094 0.098 0.110, ink 0.953 0.945 0.929, secondary 0.796 0.816 0.855.
// Flat fills only: no gradients, no rounded corners.
//
// It leaves for others (missionNamespace, px from the screen's top left):
//   ACME_EFAST_panelRect     [x, y, w, h] of the whole panel
//   ACME_EFAST_panelPicRect  [x, y, w, h] of the picture inside it
//   ACME_EFAST_panelScale    the whole factor above
//   ACME_EFAST_panelKey      key of the picture shown ("" until the first update)
// and the display in uiNamespace "ACME_EFAST_display".
// Line 1 names the structure and side. Line 2 is empty: nothing on the panel names a finding. With the debug setting
// (ACME_EFAST_debug) line 2 shows the picture's key.
// The live picture (pass 4): the browser control 86715 lies exactly on the picture and shows
// \acme_efast\ui\efast_panel.html, a renderer that draws the scan from a model of the trunk. It is disabled, so the
// mouse over the panel still reaches the surface and drives the probe. The page says alert('efast:ready') after its
// first drawn frame: then the display variable ACME_EFAST_webReady is set, the stored picture 86712 is hidden and
// each update sends one efast.set(...) instead of picking a tile (ACME_EFAST_panelKey "web"). Until then the
// stored picture shows under the page; when no ready arrives within 3 s the page is frozen and hidden and the
// stored pictures stay the panel for the rest of the scan. The page's other answer, efast:stats:MS:BEAMS:FRAMES
// (to efast.stats()), is kept in ACME_EFAST_webStats [ms per frame, beams, frames drawn, diag_tickTime]; the last call
// sent is ACME_EFAST_webLast (for tests and for drawing the same picture outside the game).
// Preload: the layout puts every tile of the PBO once on a picture of its own under the panel's picture, so the game
// loads them all at the start and not at their first use mid-scan; the update removes those controls 1.5 s later.
disableSerialization;
params [["_mode", "", [""]], "_arg"];

if (_mode == "layout") exitWith {
    if (isNil "_arg") exitWith {};
    private _display = _arg;
    if !(_display isEqualType displayNull) exitWith {};
    if (isNull _display) exitWith {};
    uiNamespace setVariable ["ACME_EFAST_display", _display];

    private _res = getResolution;
    private _pw = pixelW;
    private _ph = pixelH;
    // never seen at 0 with an interface, but a division by it would leave the dialog unplaced
    if (_pw <= 0) then {_pw = safeZoneW / ((_res select 0) max 1);};
    if (_ph <= 0) then {_ph = safeZoneH / ((_res select 1) max 1);};
    private _scale = (round ((_res select 1) / 1080)) max 1;
    private _g = 8 * _scale;
    // the screen in px as the interface sees it (the middle screen of a triple-head setup)
    private _scrW = round (safeZoneW / _pw);
    private _scrH = round (safeZoneH / _ph);
    private _right = safeZoneX + safeZoneW;

    private _pic = 40 * _g;
    private _row = 3 * _g;
    private _mar = 2 * _g;
    private _w = _pic;
    private _h = _row + _pic + 2 * _row;
    private _x = _scrW - _mar - _w;
    private _y = _g * (round (((_scrH - _h) / 2) / _g));

    // [idc, x, y, w, h] in px from the screen's top left; x is counted back from the right edge
    private _place = {
        params ["_idc", "_cx", "_cy", "_cw", "_ch"];
        private _c = _display displayCtrl _idc;
        _c ctrlSetPosition [_right - (_scrW - _cx) * _pw, safeZoneY + _cy * _ph, _cw * _pw, _ch * _ph];
        _c ctrlCommit 0;
        _c
    };
    // [control, background, text color]: the mod's font at 16 px, two grid steps, in a 24 px row
    private _dress = {
        params ["_c", "_bg", "_fg"];
        _c ctrlSetBackgroundColor _bg;
        _c ctrlSetTextColor _fg;
        _c ctrlSetFont "RobotoCondensed";
        _c ctrlSetFontHeight (2 * _g * _ph);
    };
    private _ink = [0.953, 0.945, 0.929, 1];
    private _secondary = [0.796, 0.816, 0.855, 1];
    private _clear = [0, 0, 0, 0];

    // the surface takes the mouse over the whole screen (all of it on a triple-head setup); it is declared first
    // in the dialog, so the panel draws over it
    private _surface = _display displayCtrl 86701;
    _surface ctrlSetPosition [safeZoneXAbs, safeZoneY, safeZoneWAbs, safeZoneH];
    _surface ctrlCommit 0;
    _surface ctrlEnable true;
    _surface ctrlShow true;

    [[86710, _x, _y, _w, _h] call _place, [0.067, 0.071, 0.078, 0.92], _ink] call _dress;

    private _header = [86711, _x, _y, _w, _row] call _place;
    [_header, [0.094, 0.098, 0.110, 1], _ink] call _dress;
    _header ctrlSetText "ULTRASOUND";

    private _picture = [86712, _x, _y + _row, _pic, _pic] call _place;
    _picture ctrlSetTextColor [1, 1, 1, 1];

    private _line1 = [86713, _x, _y + _row + _pic, _w, _row] call _place;
    [_line1, _clear, _ink] call _dress;
    _line1 ctrlSetText "";

    private _line2 = [86714, _x, _y + _row + _pic + _row, _w, _row] call _place;
    [_line2, _clear, _secondary] call _dress;
    _line2 ctrlSetText "";

    // the hint: a strip at the bottom center, as wide as its text plus two grid steps each side
    private _hintText = "Move mouse: probe   Wheel: rotate   Right mouse button or Esc: finish";
    private _textPx = (_hintText getTextWidth ["RobotoCondensed", 2 * _g * _ph]) / _pw;
    if (_textPx < 8 * _g || {_textPx > _scrW}) then {_textPx = 60 * _g;};
    private _hw = (_g * (ceil (_textPx / _g)) + 4 * _g) min (_g * (floor (_scrW / _g)));
    private _hx = _g * (round (((_scrW - _hw) / 2) / _g));
    private _hint = [86720, _hx, _scrH - _mar - _row, _hw, _row] call _place;
    [_hint, [0.067, 0.071, 0.078, 0.78], _secondary] call _dress;
    _hint ctrlSetText _hintText;

    // Every tile once, drawn at the picture's full size so that the game loads it whole (a hidden control is not
    // drawn and loads nothing; a 1 px one would load only the smallest mip level). They sit in the surface group,
    // which is declared first and so drawn under the panel: the panel's own opaque picture covers them.
    private _pre = [];
    // (the picture's rectangle in the group's coordinates; _x is the loop's own inside forEach)
    private _preAt = [(_right - (_scrW - _x) * _pw) - safeZoneXAbs, (_y + _row) * _ph, _pic * _pw, _pic * _ph];
    if (!isNil "ACME_fnc_efastImage") then {
        {
            private _c = _display ctrlCreate ["RscPicture", -1, _surface];
            _c ctrlSetPosition _preAt;
            _c ctrlSetTextColor [1, 1, 1, 1];
            _c ctrlSetText (_x select 1);
            _c ctrlCommit 0;
            _pre pushBack _c;
        } forEach (["all"] call ACME_fnc_efastImage);
    };
    _display setVariable ["ACME_EFAST_preload", _pre];
    _display setVariable ["ACME_EFAST_preloadUntil", diag_tickTime + 1.5];
    if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text format ["ACME_EFAST| panel|preloading %1 tiles", count _pre];};

    // the live picture (pass 6b): made here with ctrlCreate, the way acme_atak makes its working browser control, at
    // the picture's own rectangle (never at zero size) and enabled while it loads. The old control, declared in the
    // dialog at zero size and disabled before loading, never sent a message. The page is loaded on the next frame,
    // once the dialog is up (acme_atak loads into a display that already exists). The control is disabled when the
    // page says efast:loaded or efast:ready, so from then on the cursor over the panel reaches the surface.
    private _web = _display ctrlCreate ["ACME_EFAST_Web", 86715];
    _display setVariable ["ACME_EFAST_webReady", false];
    _display setVariable ["ACME_EFAST_webGaveUp", false];
    _display setVariable ["ACME_EFAST_webAt", diag_tickTime];
    ACME_EFAST_webStats = []; ACME_EFAST_webReadyIn = -1; ACME_EFAST_webLoadedIn = -1;
    if (isNull _web) then {
        _display setVariable ["ACME_EFAST_webGaveUp", true];
        if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text "ACME_EFAST| panel|web|no browser control 86715: stored pictures";};
    } else {
        _web ctrlSetPosition [_right - (_scrW - _x) * _pw, safeZoneY + (_y + _row) * _ph, _pic * _pw, _pic * _ph];
        _web ctrlCommit 0;
        _web ctrlEnable true;
        _web ctrlShow true;
        uiNamespace setVariable ["ACME_EFAST_webCtl", _web];
        // Use the CT_WEBBROWSER event name as in Tempus. HEMTT's event table predates JSDialog.
        private _jsDialogEvent = "JSDialog";
        _web ctrlAddEventHandler [_jsDialogEvent, {
            // only the text goes on (a control kept in CBA's mission-namespace buffer is not serializable);
            // the handler finds the dialog through uiNamespace. The page has started: from now on it never takes the mouse.
            params ["_c", "", "_msg"];
            if (_msg isEqualType "" && {_msg in ["efast:loaded", "efast:ready"]}) then {_c ctrlEnable false;};
            [{_this call ACME_EFAST_webMsg}, [_msg]] call CBA_fnc_execNextFrame;
            true
        }];
        if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {
            diag_log text format ["ACME_EFAST| panel|web|control made: class %1, type %2, displayCtrl 86715 finds it %3, rect %4, enabled %5",
                ctrlClassName _web, ctrlType _web, (_display displayCtrl 86715) isEqualTo _web, ctrlPosition _web, ctrlEnabled _web];
        };
        [{
            disableSerialization;
            private _d = uiNamespace getVariable ["ACME_EFAST_display", displayNull];
            if !(_d isEqualType displayNull) exitWith {};
            if (isNull _d) exitWith {};
            private _w = _d displayCtrl 86715;
            if (isNull _w) then {_w = uiNamespace getVariable ["ACME_EFAST_webCtl", controlNull];};
            if (isNull _w) exitWith {
                if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text "ACME_EFAST| panel|web|the browser control is gone before loading: stored pictures";};
            };
            private _html = loadFile "\acme_efast\ui\efast_panel.html";
            if (_html isEqualTo "") exitWith {
                _d setVariable ["ACME_EFAST_webGaveUp", true];
                _w ctrlShow false;
                _w ctrlEnable false;
                if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text "ACME_EFAST| panel|web|efast_panel.html not found in the PBO: stored pictures";};
            };
            _d setVariable ["ACME_EFAST_webAt", diag_tickTime];
            _w ctrlWebBrowserAction ["OpenDataAsURL", _html];
            if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text format ["ACME_EFAST| panel|web|page loading (%1 characters), stored pictures until it is ready", count _html];};
        }, []] call CBA_fnc_execNextFrame;
    };

    // a new dialog shows no picture yet: the first update sets it
    _display setVariable ["ACME_EFAST_key", ""];
    _display setVariable ["ACME_EFAST_line1", ""];
    _display setVariable ["ACME_EFAST_rect", [_x, _y, _w, _h]];
    ACME_EFAST_panelKey = "";
    ACME_EFAST_panelRect = [_x, _y, _w, _h];
    ACME_EFAST_panelPicRect = [_x, _y + _row, _pic, _pic];
    ACME_EFAST_panelScale = _scale;
};

if (_mode == "update") exitWith {
    private _display = uiNamespace getVariable ["ACME_EFAST_display", displayNull];
    if !(_display isEqualType displayNull) exitWith {};
    if (isNull _display) exitWith {};
    private _st = if (isNil "_arg") then {createHashMap} else {_arg};
    // the preload's pictures have done their work
    private _pre = _display getVariable ["ACME_EFAST_preload", []];
    if (_pre isNotEqualTo [] && {diag_tickTime > (_display getVariable ["ACME_EFAST_preloadUntil", 0])}) then {
        {ctrlDelete _x;} forEach _pre;
        _display setVariable ["ACME_EFAST_preload", []];
    };

    // the live picture: the page has not answered within 3 s, so the stored pictures stay for good
    private _webReady = _display getVariable ["ACME_EFAST_webReady", false];
    if (!_webReady && {!(_display getVariable ["ACME_EFAST_webGaveUp", true])} && {diag_tickTime > (_display getVariable ["ACME_EFAST_webAt", 0]) + 3}) then {
        _display setVariable ["ACME_EFAST_webGaveUp", true];
        private _web = _display displayCtrl 86715;
        // hidden, not frozen: a frozen page never draws its first frame, so it could never say a late ready
        if (!isNull _web) then {_web ctrlShow false; _web ctrlEnable false;};
        if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text "ACME_EFAST| panel|web|no ready from the page within 3 s: stored pictures until it is ready";};
    };

    private _key = "web";
    if (_webReady) then {
        // one call per update: the probe's place and rotation and the casualty's state; the page draws the rest
        private _num = {
            params ["_k", "_d", "_n"];
            private _v = if (_st isEqualType createHashMap) then {_st getOrDefault [_k, _d]} else {_d};
            if !(_v isEqualType 0) then {_v = _d;};
            if !(finite _v) then {_v = _d;};
            _v toFixed _n
        };
        private _sideOf = {
            private _v = if (_st isEqualType createHashMap) then {_st getOrDefault [_this, ""]} else {""};
            if (_v isEqualType "" && {_v in ["right", "left"]}) then {_v} else {""}
        };
        private _g = {
            private _v = missionNamespace getVariable [_this select 0, 0];
            if !(_v isEqualType 0) then {_v = 0;};
            if !(finite _v) then {_v = 0;};
            _v toFixed (_this select 1)
        };
        private _mainstem = if (_st isEqualType createHashMap) then {_st getOrDefault ["mainstem", false]} else {false};
        private _js = format ["efast.set(%1,%2,%3,%4,%5,'%6',%7,'%8',%9,'%10',0,%11,%12)",
            ["ACME_EFAST_th", 2] call _g, ["ACME_EFAST_v", 4] call _g, ["ACME_EFAST_psi", 1] call _g,
            ["rr", 0, 1] call _num, ["hr", 0, 1] call _num,
            "ptxSide" call _sideOf, ["ptxFraction", 0, 3] call _num,
            "fluidSide" call _sideOf, ["pleuralFluidL", 0, 3] call _num,
            ["", "left"] select (_mainstem isEqualTo true),
            ["ACME_EFAST_breathPh", 3] call _g, ["ACME_EFAST_pulsePh", 3] call _g];
        // pass 5: each lung on its own, the other lung injuries, and injuries with a place (acme_torso)
        private _ards = if (_st isEqualType createHashMap) then {_st getOrDefault ["ards", false]} else {false};
        private _spots = if (_st isEqualType createHashMap) then {_st getOrDefault ["spots", []]} else {[]};
        private _tens = if (_st isEqualType createHashMap) then {_st getOrDefault ["tension", false]} else {false};
        private _spotsJs = (_spots apply {format ["['%1',%2,%3,%4,%5]", ["wound", "contusion"] select ((_x select 0) == "contusion"),
            (_x select 1) toFixed 1, (_x select 2) toFixed 1, (_x select 3) toFixed 1, (_x select 4) toFixed 2]}) joinString ",";
        // lung() first: sides() then sets blast lung per side
        _js = _js + format [";efast.lung(0,%1,%2,%3,%4);efast.sides(%5,%6,%7,%8,%9,%10);efast.spots([%11])",
            ["false", "true"] select (_ards isEqualTo true), ["aspiration", 0, 3] call _num,
            ["edemaL", 0, 2] call _num, ["false", "true"] select (_tens isEqualTo true),
            ["ptxR", 0, 3] call _num, ["ptxL", 0, 3] call _num, ["hemoR", 0, 3] call _num, ["hemoL", 0, 3] call _num,
            ["contR", 0, 3] call _num, ["contL", 0, 3] call _num,
            _spotsJs];
        (_display displayCtrl 86715) ctrlWebBrowserAction ["ExecJS", [_js] call ACME_EFAST_webJs];
        ACME_EFAST_webLast = _js;
        if !((_display getVariable ["ACME_EFAST_key", ""]) isEqualTo _key) then {
            (_display displayCtrl 86714) ctrlSetText (["", _key] select (missionNamespace getVariable ["ACME_EFAST_debug", false]));
            _display setVariable ["ACME_EFAST_key", _key];
        };
    } else {
        private _path = "";
        ([_st] call ACME_fnc_efastImage) params ["_k", "_p"];
        _key = _k; _path = _p;
        // the texture and line 2 change only with the key
        if !(_key isEqualTo (_display getVariable ["ACME_EFAST_key", ""])) then {
            (_display displayCtrl 86712) ctrlSetText _path;
            (_display displayCtrl 86714) ctrlSetText (["", _key] select (missionNamespace getVariable ["ACME_EFAST_debug", false]));
            _display setVariable ["ACME_EFAST_key", _key];
        };
    };

    private _text = "";
    if (_st isEqualType createHashMap) then {
        private _structure = _st get "structure";
        if (!isNil "_structure" && {_structure isEqualType ""}) then {
            _text = _structure;
            private _side = _st get "side";
            if (!isNil "_side" && {_side isEqualType ""}) then {
                if (_side in ["left", "right"]) then {_text = format ["%1, %2 side", _structure, _side];};
                if (_side == "midline") then {_text = format ["%1, midline", _structure];};
            };
        };
    };
    if !(_text isEqualTo (_display getVariable ["ACME_EFAST_line1", ""])) then {
        (_display displayCtrl 86713) ctrlSetText _text;
        _display setVariable ["ACME_EFAST_line1", _text];
    };

    ACME_EFAST_panelKey = _key;
    ACME_EFAST_panelRect = _display getVariable ["ACME_EFAST_rect", [0, 0, 0, 0]];
};
