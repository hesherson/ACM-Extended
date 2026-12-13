/*
 * B442: the server runs another ACM Extended than this player. A dedicated server still on v1.3.2 (B415) got v1.4.1
 * players kicked by BattlEye on a Talon lift (player report, 2026-12-13), and the player took it for a mod bug. mavis
 * 2026-12-13: "i want it to be MASSIVE with a gigantic obnoxious water mark across the screen and a timer over 5 seconds
 * that makes them accept before knowing that i will not accept responsibility for an outdated server version".
 *
 * Called on a player's machine when the server's handshake reply (fn_networkCompatReceive.sqf) names another public
 * version or build. Once per mission: a notice that blocks the game until the player accepts it, which can only be done
 * after 5 seconds, over a screen-wide watermark of ACME logos and the word OUTDATED in diagonal rows (mavis's reference:
 * a tiled diagonal "Sample" watermark). The watermark is up only while the notice is, and fades out slowly once it is
 * accepted (mavis 2026-12-13 10:43Z: "it should only stay for that 5 second popup. and then fade away slowly after
 * accepting"). Everything here is local to this player: nothing is sent over the network and nothing runs on the server.
 *
 * Arguments: 0: server version <STRING>, 1: server build <STRING>, 2: this player's version <STRING>,
 * 3: this player's build <STRING>.
 */
params [["_srvVer", "?", [""]], ["_srvBuild", "?", [""]], ["_myVer", "?", [""]], ["_myBuild", "?", [""]]];
if (!hasInterface || {missionNamespace getVariable ["ACME_versionWarningShown", false]}) exitWith {};
ACME_versionWarningShown = true;

// which one is older: by version number, then by build number (-1: the server's, 1: this player's, 0: unknown)
private _parts = {(_this splitString ".") apply {parseNumber _x}};
private _a = _srvVer call _parts;
private _b = _myVer call _parts;
private _older = 0;
for "_i" from 0 to (((count _a) max (count _b)) - 1) do {
    if (_older == 0) then {
        private _p = _a param [_i, 0];
        private _q = _b param [_i, 0];
        if (_p != _q) then {_older = [1, -1] select (_p < _q);};
    };
};
if (_older == 0) then {
    private _p = parseNumber (_srvBuild select [1]);
    private _q = parseNumber (_myBuild select [1]);
    if (_p != _q) then {_older = [1, -1] select (_p < _q);};
};
private _headline = switch (_older) do {case -1: {"OUTDATED SERVER"}; case 1: {"OUTDATED MOD"}; default {"VERSION MISMATCH"}};
private _server = format ["v%1 (%2)", _srvVer, _srvBuild];
private _mine = format ["v%1 (%2)", _myVer, _myBuild];
ACME_versionWarningInfo = [_headline, _server, _mine, _older];
diag_log format ["[ACME VERSION WARNING] shown: server ACM Extended %1, this player %2", _server, _mine];

// the watermark: the game darkened, and square tiles of \acm_extended\ui\acme_outdated_tile_ca.paa (1024 px,
// seamless: ACME logo + OUTDATED in rows rising 1 in 2, made by tools/version_warning/make_outdated_tile.py) over the
// whole screen. While the notice is up it is drawn inside the notice's own display, before the panel, so the panel is
// always on top of it (an RscTitles layer may be drawn over displays). Argument: the display to draw it in.
ACME_versionWatermarkDraw = {
    params ["_display"];
    private _shade = _display ctrlCreate ["RscText", -1];
    _shade ctrlSetBackgroundColor [0, 0, 0, 0.55];
    _shade ctrlSetPosition [safezoneX, safezoneY, safezoneW, safezoneH];
    _shade ctrlCommit 0;
    // (a tile is square on screen: about half the screen's height, as many pixels wide as high)
    private _th = safezoneH / 2.2;
    private _tw = _th * pixelW / pixelH;
    for "_ix" from 0 to (ceil (safezoneW / _tw)) do {
        for "_iy" from 0 to (ceil (safezoneH / _th)) do {
            private _tile = _display ctrlCreate ["RscPicture", -1];
            _tile ctrlSetText "\acm_extended\ui\acme_outdated_tile_ca.paa";
            _tile ctrlSetTextColor [1, 1, 1, 1];
            _tile ctrlSetPosition [safezoneX + _ix * _tw, safezoneY + _iy * _th, _tw, _th];
            _tile ctrlCommit 0;
        };
    };
};
// once the notice is accepted: the same watermark, now on its own title layer (it takes no input, so the game is free
// again), fades out over 3 s, then the layer goes. Called in the frame the notice closes, so it does not blink.
ACME_versionWatermarkFade = {
    private _layer = "ACME_versionWatermark" call BIS_fnc_rscLayer;
    _layer cutRsc ["ACME_VersionWatermark", "PLAIN", 0, false];
    private _display = uiNamespace getVariable ["ACME_versionWatermark", displayNull];
    if (isNull _display) exitWith {};
    [_display] call ACME_versionWatermarkDraw;
    {_x ctrlSetFade 1; _x ctrlCommit 3;} forEach (allControls _display);
    [{
        if (isNull (uiNamespace getVariable ["ACME_versionWatermark", displayNull])) exitWith {};
        ("ACME_versionWatermark" call BIS_fnc_rscLayer) cutText ["", "PLAIN", 0, false];
    }, [], 3.2] call CBA_fnc_waitAndExecute;
};

// the notice: over the game, once the game's screen is up and nothing else is open; it cannot be closed until it is
// accepted, and the accept button only works after 5 seconds
ACME_versionNoticeOpen = {
    [{!isNull (findDisplay 46) && {!dialog} && {!visibleMap}}, {
        if (missionNamespace getVariable ["ACME_versionWarningAccepted", false]) exitWith {};
        ACME_versionWarningInfo params ["_headline", "_server", "_mine", "_older"];
        private _display = (findDisplay 46) createDisplay "RscDisplayEmpty";
        if (isNull _display) exitWith {};
        // (the watermark first, so everything after it is drawn over it)
        [_display] call ACME_versionWatermarkDraw;
        // (Escape does nothing here)
        _display displayAddEventHandler ["KeyDown", {(_this select 1) == 1}];
        // (closed any other way before it is accepted, it comes back)
        _display displayAddEventHandler ["Unload", {
            if !(missionNamespace getVariable ["ACME_versionWarningAccepted", false]) then {[{call ACME_versionNoticeOpen;}, [], 1] call CBA_fnc_waitAndExecute;};
        }];
        // square, flat, on an 8 px grid. The boxes are sized from their text: text sizes are in interface units, so a
        // box of a fixed number of pixels is too small for its text at a high resolution (the header overflowed at
        // 3840x2160, B442 test)
        private _gx = pixelW * 8;
        private _gy = pixelH * 8;
        private _snapX = {(ceil (_this / _gx)) * _gx};
        private _snapY = {(ceil (_this / _gy)) * _gy};
        private _w = (safezoneW * 0.5) call _snapX;
        private _padX = 0.02 call _snapX;
        private _padY = 0.016 call _snapY;
        private _hHead = 0.11 call _snapY;
        private _hButton = 0.064 call _snapY;
        private _add = {
            params ["_class", ["_bg", []]];
            private _c = _display ctrlCreate [_class, -1];
            if (_bg isNotEqualTo []) then {_c ctrlSetBackgroundColor _bg;};
            _c
        };
        private _place = {
            params ["_c", "_pos"];
            _c ctrlSetPosition _pos;
            _c ctrlCommit 0;
        };
        private _panel = ["RscText", [0.06, 0.06, 0.06, 0.97]] call _add;
        private _headBar = ["RscText", [0.7, 0, 0, 1]] call _add;
        private _head = ["RscStructuredText"] call _add;
        private _body = ["RscStructuredText"] call _add;
        private _button = ["RscButton"] call _add;
        [_head, [0, 0, _w, _hHead]] call _place;
        _head ctrlSetStructuredText parseText format [
            "<t align='center' font='PuristaBold' size='2' shadow='0' color='#FFFFFFFF'>%1: UNSUPPORTED</t>", _headline];
        private _what = if (_older == 1) then {
            format ["Your ACM Extended (%1) is <t font='PuristaBold'>older</t> than this server's (%2). Update the mod from the Steam Workshop (or repair it in the Arma 3 Launcher) so your version matches the server.", _mine, _server]
        } else {
            format ["This server runs ACM Extended <t font='PuristaBold'>%1</t>. You have <t font='PuristaBold'>%2</t>. Ask the server admin to update ACM Extended (and its key) on the server to the current Workshop version.", _server, _mine]
        };
        // (the body is as tall as its text)
        [_body, [0, 0, _w - 2 * _padX, 1]] call _place;
        _body ctrlSetStructuredText parseText format [
            "<t size='1.15' shadow='0' color='#FFFFFFFF'>%1<br/><br/>Mixed versions are not supported. Litters, treatments and other features can break, desync, or get players kicked by BattlEye.<br/><br/><t font='PuristaBold' color='#FFFF4040'>The ACM Extended author does not accept any responsibility for problems on a server running a different or outdated version. Do not report bugs from this server.</t></t>",
            _what];
        private _hBody = (ctrlTextHeight _body) call _snapY;
        private _h = _hHead + _hBody + _hButton + 3 * _padY;
        private _px = safezoneX + (round (((safezoneW - _w) / 2) / _gx)) * _gx;
        private _py = safezoneY + (round (((safezoneH - _h) / 2) / _gy)) * _gy;
        [_panel, [_px, _py, _w, _h]] call _place;
        [_headBar, [_px, _py, _w, _hHead]] call _place;
        [_head, [_px, _py + ((_hHead - (ctrlTextHeight _head)) / 2), _w, ctrlTextHeight _head]] call _place;
        [_body, [_px + _padX, _py + _hHead + _padY, _w - 2 * _padX, _hBody]] call _place;
        [_button, [_px + _padX, _py + _h - _hButton - _padY, _w - 2 * _padX, _hButton]] call _place;
        _button ctrlEnable false;
        _button ctrlSetText "I UNDERSTAND (5)";
        _button ctrlAddEventHandler ["ButtonClick", {
            params ["_button"];
            ACME_versionWarningAccepted = true;
            ACME_versionWarningInfo params ["", "_server", "_mine"];
            diag_log format ["[ACME VERSION WARNING] accepted by %1 (%2): server ACM Extended %3, this player %4",
                profileName, getPlayerUID player, _server, _mine];
            [{call ACME_versionWatermarkFade; _this closeDisplay 1;}, ctrlParent _button] call CBA_fnc_execNextFrame;
        }];
        // the 5 seconds, counted down on the button
        [{
            params ["_args", "_handle"];
            _args params ["_button", "_until"];
            if (isNull _button) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
            private _left = ceil (_until - diag_tickTime);
            if (_left > 0) exitWith {_button ctrlSetText format ["I UNDERSTAND (%1)", _left];};
            _button ctrlSetText "I UNDERSTAND AND ACCEPT";
            _button ctrlSetBackgroundColor [0.7, 0, 0, 1];
            _button ctrlEnable true;
            [_handle] call CBA_fnc_removePerFrameHandler;
        }, 0.1, [_button, diag_tickTime + 5]] call CBA_fnc_addPerFrameHandler;
    }] call CBA_fnc_waitUntilAndExecute;
};
call ACME_versionNoticeOpen;
