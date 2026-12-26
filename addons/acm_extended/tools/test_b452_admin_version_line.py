"""B452: a player's wrong or unverified ACM Extended is also told to the logged-in admins, in one chat line.

Only the server's log said so. The function runs here in SQF-VM; who is connected and who is logged in as admin is
the engine's own list (allUsers, getUserInfo) and is a list of rows here.
"""
import re

from test_b207_network_compat_execution import setup
from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute

LINE = code(F / "fn_networkCompatAdminLine.sqf")
INIT = code(F / "fn_networkCompatInit.sqf")


def line(steps, server="true", host="false"):
    body = LINE
    for old, new in ((r"\bisServer\b", "_server"), (r"\bhasInterface\b", "_host"), (r"\bclientOwner\b", "2"),
                     (r"\{allUsers apply \{getUserInfo _x\}\}", "{_rows}")):
        assert re.search(old, body), old
        body = re.sub(old, new, body)
    execute(f"""
        private _server = {server}; private _host = {host}; private _sent = [];
        // [id, owner, uid, name, display name, steam name, state, headless, admin state]
        private _rows = [["a", 5, "", "Able", "", "", 0, false, 2], ["b", 7, "", "Baker", "", "", 0, false, 0], ["c", 9, "", "Charlie", "", "", 0, false, 2]];
        CBA_fnc_ownerEvent = {{_sent pushBack [_this select 2, (_this select 1) select 0, _this select 0];}};
        ACME_fnc_networkCompatAdminLine = {{{body}}};
        ACME_networkCompatAdminLines = createHashMap;
        // (the two admins' own checks have ended well)
        ACME_networkCompatPeers = createHashMapFromArray [["5", ["server:5:1", "", "client", "ok", [], []]], ["9", ["server:9:2", "", "client", "ok", [], []]]];
        private _to = {{(_sent apply {{_x select 0}})}};
        {steps}
    """)


def test_a_wrong_version_goes_to_the_logged_in_admins_only():
    line("""
        ["set", 7, "incompatible", ["Build differs: server B452 / peer B451", "more"]] call ACME_fnc_networkCompatAdminLine;
        [(call _to) isEqualTo [5, 9], str _sent] call _check;
        private _text = (_sent select 0) select 1;
        [(_text find "Baker (machine 7)") >= 0 && {(_text find "Build differs: server B452 / peer B451") >= 0} && {(_text find "more") < 0}, _text] call _check;
        [((_sent select 0) select 2) == "ACME_networkCompatAdminLine", "another event"] call _check;
    """)


def test_no_answer_is_told_and_a_late_answer_takes_it_back():
    line("""
        ["set", 7, "unavailable", ["No handshake within 45 seconds"]] call ACME_fnc_networkCompatAdminLine;
        [count _sent == 2 && {(((_sent select 0) select 1) find "did not answer the version check") >= 0}, str _sent] call _check;
        // the same result again: no second line
        ["set", 7, "unavailable", ["No handshake within 45 seconds"]] call ACME_fnc_networkCompatAdminLine;
        [count _sent == 2, "told twice"] call _check;
        ["set", 7, "ok", []] call ACME_fnc_networkCompatAdminLine;
        [count _sent == 4 && {(((_sent select 3) select 1) find "answered the version check after all") >= 0}, str _sent] call _check;
        [count (keys ACME_networkCompatAdminLines) == 0, "the line still stands"] call _check;
    """)


def test_a_player_who_is_fine_gives_no_line():
    line("""
        ["set", 7, "ok", []] call ACME_fnc_networkCompatAdminLine;
        ["set", 7, "pending", []] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [] && {count (keys ACME_networkCompatAdminLines) == 0}, str _sent] call _check;
    """)


def test_an_admin_with_the_wrong_version_is_not_told_about_himself_and_a_client_sends_nothing():
    line("""
        ["set", 5, "incompatible", ["Build differs"]] call ACME_fnc_networkCompatAdminLine;
        [(call _to) isEqualTo [9], str _sent] call _check;
        _sent = []; _server = false;
        ["set", 7, "incompatible", ["Build differs"]] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [], "a client sent it"] call _check;
    """)


def test_the_host_of_a_hosted_game_gets_it():
    line("""
        _rows = [["b", 7, "", "Baker", "", "", 0, false, 0]];
        ["set", 7, "unavailable", []] call ACME_fnc_networkCompatAdminLine;
        [(call _to) isEqualTo [2], str _sent] call _check;
    """, host="true")


def test_an_admin_who_logs_in_later_gets_what_still_stands():
    line("""
        _rows = [["b", 7, "", "Baker", "", "", 0, false, 0]];
        ["set", 7, "unavailable", []] call ACME_fnc_networkCompatAdminLine;
        ["set", 8, "incompatible", ["Build differs"]] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [], "nobody was logged in"] call _check;
        ["clear", 8] call ACME_fnc_networkCompatAdminLine;
        ["admin", 5] call ACME_fnc_networkCompatAdminLine;
        [(call _to) isEqualTo [5] && {(((_sent select 0) select 1) find "Baker") >= 0}, str _sent] call _check;
        // many: 6 lines and one that says how many more
        _sent = [];
        for "_i" from 20 to 29 do {["set", _i, "unavailable", []] call ACME_fnc_networkCompatAdminLine;};
        _sent = [];
        ["admin", 5] call ACME_fnc_networkCompatAdminLine;
        [count _sent == 7 && {(((_sent select 6) select 1) find "and 5 more") >= 0}, str _sent] call _check;
    """)


def test_a_good_check_looks_nobody_up():
    # (the usual case at mission start, once per player: no list of everybody is built for it)
    line("""
        _rows = "not asked";
        ["set", 7, "ok", []] call ACME_fnc_networkCompatAdminLine;
        ["set", 9, "ok", [], true] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [], str _sent] call _check;
    """)
    assert LINE.index('if (!_changed && {!_first || {count _lines == 0}}) exitWith {};') < LINE.index("private _users = call _fnc_users;")
    assert LINE.count("allUsers apply {getUserInfo _x}") == 1


def test_an_admin_who_logged_in_from_the_lobby_gets_what_stands_when_his_own_check_ends():
    line("""
        // Charlie logged in from the lobby and is still loading: his own check has not ended, his machine shows no chat yet
        (ACME_networkCompatPeers get "9") set [3, "pending"];
        ["set", 7, "incompatible", ["Build differs"]] call ACME_fnc_networkCompatAdminLine;
        [(call _to) isEqualTo [5], "sent to a machine that cannot show it: " + str _sent] call _check;
        // his game has loaded and his check ends well: he gets what stands, once
        (ACME_networkCompatPeers get "9") set [3, "ok"];
        ["set", 9, "ok", [], true] call ACME_fnc_networkCompatAdminLine;
        [(call _to) isEqualTo [5, 9] && {(((_sent select 1) select 1) find "Baker (machine 7)") >= 0}, str _sent] call _check;
        // a later answer of the same machine is not its first: nothing again
        _sent = [];
        ["set", 9, "ok", [], false] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [], str _sent] call _check;
        // a player who is no admin gets nothing, and an admin is not told about himself
        ["set", 7, "incompatible", ["Build differs"], true] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [], str _sent] call _check;
        (ACME_networkCompatPeers get "5") set [3, "incompatible"];
        ["set", 5, "incompatible", ["Build differs"], true] call ACME_fnc_networkCompatAdminLine;
        [((call _to) - [9]) isEqualTo [5] && {{(_x select 0) == 5 && {((_x select 1) find "Able") >= 0}} count _sent == 0}, str _sent] call _check;
    """)


def test_no_answer_waits_until_the_player_is_in_the_game():
    late = """
        private _jobs = []; CBA_fnc_waitAndExecute = {_jobs pushBack _this;};
        private _next = {private _job = _jobs deleteAt 0; (_job select 1) call (_job select 0);};
        ACME_networkCompatPeers set ["7", ["server:7:1", "", "client", "unavailable", ["No handshake within 45 seconds"], []]];
        ["late", 7, "server:7:1", [], false, 0] call ACME_fnc_networkCompatAdminLine;
    """
    # still loading (state 8): it waits, look after look, 15 s apart, and says nothing
    line(late + """
        (_rows select 1) set [6, 8];
        for "_i" from 1 to 5 do {call _next;};
        [_sent isEqualTo [] && {count _jobs == 1} && {((_jobs select 0) select 2) == 15}, str [_sent, _jobs]] call _check;
        // in the game now (state 10): one more wait, and then it is said
        (_rows select 1) set [6, 10];
        call _next; [_sent isEqualTo [], "said at once"] call _check;
        call _next;
        [(call _to) isEqualTo [5, 9] && {(((_sent select 0) select 1) find "did not answer the version check") >= 0} && {_jobs isEqualTo []}, str _sent] call _check;
    """)
    # the slow player answers while it waits: no line at all
    line(late + """
        (_rows select 1) set [6, 10];
        call _next;
        (ACME_networkCompatPeers get "7") set [3, "ok"];
        call _next;
        [_sent isEqualTo [] && {_jobs isEqualTo []}, str [_sent, _jobs]] call _check;
    """)
    # he left, or joined anew (another challenge): the wait ends
    line(late + """
        ACME_networkCompatPeers deleteAt "7"; call _next;
        [_sent isEqualTo [] && {_jobs isEqualTo []}, "it went on"] call _check;
        ACME_networkCompatPeers set ["7", ["server:7:2", "", "client", "unavailable", [], []]];
        ["late", 7, "server:7:1", [], false, 3] call ACME_fnc_networkCompatAdminLine;
        [_sent isEqualTo [] && {_jobs isEqualTo []}, "an older connection spoke"] call _check;
    """)
    # in the lobby (state 4), however long: nothing is known about him, so nothing is said until he is in the game
    line(late + """
        (_rows select 1) set [6, 4];
        for "_i" from 1 to 130 do {call _next;};
        [_sent isEqualTo [] && {count _jobs == 1}, str [_sent, count _jobs]] call _check;
        (_rows select 1) set [6, 10];
        call _next; call _next;
        [(call _to) isEqualTo [5, 9] && {_jobs isEqualTo []}, str _sent] call _check;
    """)
    # a machine that is not listed at all: said after ten minutes
    line(late + """
        _rows deleteAt 1;
        for "_i" from 1 to 40 do {call _next;};
        [_sent isEqualTo [] && {count _jobs == 1}, str (count _jobs)] call _check;
        call _next;
        [(call _to) isEqualTo [5, 9] && {(((_sent select 0) select 1) find "machine 7") >= 0}, str _sent] call _check;
    """)


def test_the_server_tells_it_at_the_end_of_a_check_and_forgets_who_left():
    execute(setup(server=True, interface=False, client=2) + r'''
        ["join", 11] call ACME_fnc_networkCompatPeer;
        private _challenge = (ACME_networkCompatPeers get "11") select 0;
        ["probe", 11, _challenge, 3] call ACME_fnc_networkCompatPeer;
        // (the line itself waits until that machine is in the game: test_no_answer_waits_until_the_player_is_in_the_game)
        [_adminLines isEqualTo [["late", 11, _challenge, [], false, 0]], str _adminLines] call _check;
        // the slow player answers after all, with the same build: the first end of his check
        ["hello", [11, "late-client", _challenge, _clientManifest]] call ACME_fnc_networkCompatReceive;
        [(_adminLines select 1) isEqualTo ["set", 11, "ok", [], true], str _adminLines] call _check;
        // a second answer of the same machine is not the first any more
        ["hello", [11, "late-client", _challenge, _clientManifest]] call ACME_fnc_networkCompatReceive;
        [count _adminLines == 2 || {(_adminLines select 2) isEqualTo ["set", 11, "ok", [], false]}, str _adminLines] call _check;
        _adminLines resize 2;
        ["leave", 11] call ACME_fnc_networkCompatPeer;
        [(_adminLines select 2) isEqualTo ["clear", 11], str _adminLines] call _check;
    ''')


def test_the_line_is_a_chat_line_on_a_player_s_machine_and_a_later_login_is_heard():
    assert '["ACME_networkCompatAdminLine", {if (hasInterface) then {systemChat (_this param [0, "", [""]]);};}] call CBA_fnc_addEventHandler;' in INIT
    assert INIT.count('addMissionEventHandler ["OnUserAdminStateChanged"') == 1
    assert INIT.index("if (isServer) then {") < INIT.index('addMissionEventHandler ["OnUserAdminStateChanged"') < INIT.index("} else {")
    assert "class networkCompatAdminLine {};" in (F.parent / "config.cpp").read_text(encoding="utf-8")
    # no sound, no log line of its own
    assert not re.search(r"playSound|say3D|diag_log", LINE)
