/* B452: a player's wrong or unverified ACM Extended is also told to the logged-in admins, in one chat line. (SERVER)
 * In two cases only the server's log said so: a machine that never answered the version check (no ACM Extended, an
 * older build or still loading), and one that answered with another version or build. An admin in the game did not see it.
 *   ["set", owner, status, issues, first]  the check of that machine ended: "incompatible" and "unavailable" give one
 *                                   line, "ok" after such a line gives one line that it is fine after all. first: it
 *                                   is the first end of that machine's own check, so its chat can show a line only
 *                                   from now on: a logged-in admin there gets the lines that still stand.
 *   ["late", owner, challenge, [], false, looks]  no answer within 45 s. The line waits until that machine is in the
 *                                   game and is still silent 15 s later: a player who only loads slowly, or waits
 *                                   in the lobby, and then answers gives no line at all. Only a machine that is
 *                                   not listed at all is told after 10 minutes.
 *   ["clear", owner]                the machine left.
 *   ["admin", owner]                an admin logged in on that machine: the lines that still stand, 6 at most.
 * A line goes to every logged-in admin whose own check has ended (before that his machine shows no chat line; he
 * gets what stands when it ends), and to the host of a hosted game. Nobody else gets it, and the players' own
 * notices are as before. Cost: one short message per admin when a check ends badly; a good check looks nobody up.
 */
params [["_op", "", [""]], ["_owner", -1, [0]], ["_status", "", [""]], ["_issues", [], [[]]], ["_first", false, [false]], ["_looks", 0, [0]]];
if (!isServer) exitWith {};
private _lines = missionNamespace getVariable ["ACME_networkCompatAdminLines", createHashMap];
private _key = str _owner;
if (_op == "clear") exitWith {_lines deleteAt _key;};
// [.., owner, .., name, .., .., state (10 and more: in the game), .., admin state (2: logged in), ..] of everybody connected
private _fnc_users = {allUsers apply {getUserInfo _x}};
if (_op == "late") exitWith {
    // (_status carries the challenge of that connection)
    private _row = (missionNamespace getVariable ["ACME_networkCompatPeers", createHashMap]) getOrDefault [_key, []];
    if (_row isEqualTo [] || {(_row select 0) != _status} || {(_row select 3) != "unavailable"}) exitWith {};
    if (_looks >= 100) exitWith {["set", _owner, "unavailable", _row select 4] call ACME_fnc_networkCompatAdminLine;};
    // (-1: not listed. A listed machine that is not in the game yet is waited for: nothing is known about it)
    private _state = -1;
    {if ((_x param [1, -1]) == _owner) exitWith {_state = _x param [6, 0];};} forEach (call _fnc_users);
    [{_this call ACME_fnc_networkCompatAdminLine;}, ["late", _owner, _status, [], false, [(_looks + 1) min 99, 100] select (_state >= 10 || {_state < 0 && {_looks >= 40}})], 15] call CBA_fnc_waitAndExecute;
};
if (_op == "admin") exitWith {
    // (not the line about that machine itself: its own notice says it)
    private _standing = ((keys _lines) - [_key]) apply {(_lines get _x) select 1};
    private _more = (count _standing) - 6;
    if (_more > 0) then {
        _standing = _standing select [0, 6];
        _standing pushBack format ["ACME: and %1 more, see NETWORK COMPAT in the server log.", _more];
    };
    {["ACME_networkCompatAdminLine", [_x], _owner] call CBA_fnc_ownerEvent;} forEach _standing;
};
if (_op != "set" || {!(_status in ["ok", "incompatible", "unavailable"])}) exitWith {};
private _before = if (_key in _lines) then {(_lines get _key) select 0} else {""};
private _changed = !(_before == _status || {_status == "ok" && {_before == ""}});
// nothing new to say, and nothing that stands for a machine whose check just ended: nobody is looked up
if (!_changed && {!_first || {count _lines == 0}}) exitWith {};
private _users = call _fnc_users;
if (_changed) then {
    private _who = format ["machine %1", _owner];
    {
        if ((_x param [1, -1]) == _owner && {(_x param [3, ""]) != ""}) exitWith {_who = format ["%1 (machine %2)", _x select 3, _owner];};
    } forEach _users;
    private _line = switch (_status) do {
        case "unavailable": {format ["ACME: %1 did not answer the version check. ACM Extended is missing or older there.", _who]};
        case "incompatible": {format ["ACME: %1 has another ACM Extended than this server. %2", _who, ((_issues param [0, "See the server log.", [""]]) select [0, 110])]};
        default {format ["ACME: %1 answered the version check after all: same ACM Extended as this server.", _who]};
    };
    if (_status == "ok") then {_lines deleteAt _key;} else {_lines set [_key, [_status, _line]];};
    missionNamespace setVariable ["ACME_networkCompatAdminLines", _lines];
    // (only an admin whose own check has ended: the others have no chat yet and get it with what stands, below)
    private _peers = missionNamespace getVariable ["ACME_networkCompatPeers", createHashMap];
    private _admins = ((_users select {(_x param [8, 0]) == 2}) apply {_x param [1, -1]}) select {((_peers getOrDefault [str _x, []]) param [3, ""]) in ["ok", "incompatible"]};
    // (the host of a hosted game has no admin login: this is their own machine)
    if (hasInterface) then {_admins pushBackUnique clientOwner;};
    {["ACME_networkCompatAdminLine", [_line], _x] call CBA_fnc_ownerEvent;} forEach (_admins - [_owner]);
};
// An admin who logged in from the lobby, or was loading when a line went out, had no chat for it then. His own check
// ends here, so he gets what still stands.
if (_first && {(_users findIf {(_x param [1, -1]) == _owner && {(_x param [8, 0]) == 2}}) >= 0}) then {
    ["admin", _owner] call ACME_fnc_networkCompatAdminLine;
};
