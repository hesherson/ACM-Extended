/*
 * B442: the server runs another ACM Extended than this player. A dedicated server still on v1.3.2 (B415) got v1.4.1
 * players kicked by BattlEye on a Talon lift (player report, 2026-12-13), and the player took it for a mod bug. mavis
 * 2026-12-13: "i want it to be MASSIVE with a gigantic obnoxious water mark across the screen and a timer over 5 seconds
 * that makes them accept before knowing that i will not accept responsibility for an outdated server version".
 *
 * Called on a player's machine when the server's handshake reply (fn_networkCompatReceive.sqf) names another public
 * version or build. Once per mission: a gigantic watermark across the screen that stays for the whole mission, and a
 * notice that blocks the game until the player accepts it, which can only be done after 5 seconds. Everything here is
 * local to this player: nothing is sent over the network and nothing runs on the server.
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

// the watermark: its own title layer, so it stays over the game for the whole mission and takes no input; put back
// if anything takes it down
ACME_versionWatermarkDraw = {
    private _layer = "ACME_versionWatermark" call BIS_fnc_rscLayer;
    _layer cutRsc ["ACME_VersionWatermark", "PLAIN", 0, false];
    private _display = uiNamespace getVariable ["ACME_versionWatermark", displayNull];
    if (isNull _display) exitWith {};
    ACME_versionWarningInfo params ["_headline", "_server", "_mine"];
    private _rows = 5;
    private _h = safezoneH / _rows;
    for "_r" from 0 to (_rows - 1) do {
        private _ctrl = _display ctrlCreate ["RscStructuredText", -1];
        // (every other row shifted, so the words run across the whole screen like a stamp)
        private _shift = [-0.12, 0.12] select (_r mod 2 == 1);
        _ctrl ctrlSetPosition [safezoneX + safezoneW * _shift, safezoneY + _h * _r + _h * 0.15, safezoneW, _h * 0.85];
        _ctrl ctrlSetStructuredText parseText format [
            "<t align='center' font='PuristaBold' shadow='0' size='%1' color='#38FF1A1A'>%2</t>",
            (_h / 0.04) * 0.55, _headline];
        _ctrl ctrlCommit 0;
    };
    private _band = _display ctrlCreate ["RscStructuredText", -1];
    _band ctrlSetBackgroundColor [0.55, 0, 0, 0.55];
    _band ctrlSetPosition [safezoneX, safezoneY + safezoneH * 0.46, safezoneW, safezoneH * 0.08];
    _band ctrlSetStructuredText parseText format [
        "<t align='center' font='PuristaBold' shadow='0' size='%1' color='#FFFFFFFF'>SERVER ACM EXTENDED %2  /  YOURS %3  /  UNSUPPORTED, DO NOT REPORT BUGS FROM THIS SERVER</t>",
        (safezoneH * 0.08 / 0.04) * 0.42, _server, _mine];
    _band ctrlCommit 0;
};
call ACME_versionWatermarkDraw;
[{
    if (isNull (uiNamespace getVariable ["ACME_versionWatermark", displayNull])) then {call ACME_versionWatermarkDraw;};
}, 5] call CBA_fnc_addPerFrameHandler;

// the notice: over the game, once the game's screen is up and nothing else is open; it cannot be closed until it is
// accepted, and the accept button only works after 5 seconds
ACME_versionNoticeOpen = {
    [{!isNull (findDisplay 46) && {!dialog} && {!visibleMap}}, {
        if (missionNamespace getVariable ["ACME_versionWarningAccepted", false]) exitWith {};
        ACME_versionWarningInfo params ["_headline", "_server", "_mine", "_older"];
        private _display = (findDisplay 46) createDisplay "RscDisplayEmpty";
        if (isNull _display) exitWith {};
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
        private _shade = ["RscText", [0, 0, 0, 0.6]] call _add;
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
        [_shade, [safezoneX, safezoneY, safezoneW, safezoneH]] call _place;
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
            [{_this closeDisplay 1;}, ctrlParent _button] call CBA_fnc_execNextFrame;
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
