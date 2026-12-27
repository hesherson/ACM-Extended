"""B453: a downed player is not pushed by people running over him while Enhanced Movement is loaded.

Enhanced Movement ("Forced Walkable Surface", on by default) points whatever stands over or lies under a machine's
player at its helper object (babe_helper), every frame, with disableCollisionWith. The game keeps one such partner
for each object. On a downed player's own machine that took the reference of whoever ran over the middle of him, and
ACME_fnc_downedNoPush left that walker alone as "held by another feature": he pushed the casualty, 3 to 34 cm a pass
in 12 of 12 passes on B452 (three players, 2026-12-26; 6.6 to 12.1 cm with four players on B451, 2026-12-25).

The real every-frame part of fn_downedNoPush.sqf runs here in SQF-VM against a model of the game's rule: one partner
for each object, a new pair leaves the old partner pointing one way, and one of the two pointing at the other is
enough to let them through each other. Objects are names on a line, each at its distance from the casualty; the helper
takes the nearest person over the casualty unless a case says otherwise.

A second casualty on the same machine (a hosted or single-player game, a player who leads AI): someone this code
pointed at that casualty comes over to the player once the player is the nearer, and his list entry goes with him.

The pass is called after the helper's own pass in each frame. Both are "EachFrame" mission event handlers (the game's
BIS_fnc_addStackedEventHandler makes one for each name, read from functions_f_epa.pbo; CBA's per-frame loop is one
more), the game calls them in the order they were added, and this one is added anew each time the player goes down.
So whoever the helper took, the nearest or not (a medic kneels at the casualty and someone else runs over him), is let
through again before the game moves anyone. The cases below run the pass before and after the helper. The order in
the game itself is not something these cases can show: it is measured in the game (rig M:/ACME-work/b453/rig/kneel).
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TEXT = (ROOT / 'addons/acm_extended/functions/fn_downedNoPush.sqf').read_text(encoding='utf-8')
CODE = '\n'.join(line.split('//', 1)[0] for line in TEXT[TEXT.index('*/'):].splitlines())


def every_frame():
    start = 'ACME_noPushNearEH = addMissionEventHandler ["EachFrame", {'
    part = CODE[CODE.index(start) + len(start):]
    part = part[:part.index('\n    }];\n};')]
    for name, value in (('NOPUSH_RANGE', '4'), ('NOPUSH_OVER_THINGS', 'false'), ('NOPUSH_WALK_HELPER', '"babe_helper"')):
        part = part.replace(name, value)
    swaps = (
        (r'removeMissionEventHandler \["EachFrame", ACME_noPushNearEH\];', 't_ended = t_ended + 1;'),
        (r'isNull objectParent (_\w+)', '!(\\1 in t_inside)'), (r'!isNull attachedTo (_\w+)', '(\\1 in t_held)'), (r'\balive (_\w+)', 'true'),
        (r'\((_\w+) getVariable \["ACE_isUnconscious", false\]\)', '(\\1 in t_down)'),
        (r'\(lifeState (_\w+)\) isEqualTo "INCAPACITATED"', 'false'),
        (r'\(collisionDisabledWith (_\w+)\)', '(\\1 call t_partner)'), (r'(_\w+) disableCollisionWith (_\w+)', '[\\1, \\2, true] call t_pair'),
        (r'\(typeOf (_\w+)\)', '(\\1 call t_type)'), (r'(_\w+) isKindOf "CAManBase"', '(\\1 in t_people)'),
        (r'(_\w+) distance (_\w+)', '([\\1, \\2] call t_dist)'), (r'(_\w+) nearEntities \["CAManBase", 4\]', '(t_people select {(_x call t_far) < 4})'),
        (r'\bdiag_frameNo\b', 't_frame'), (r'\bisNull (_\w+)', '(\\1 isEqualTo "")'), (r'\bobjNull\b', '""'), (r'\blocal (_\w+)', 'false'), (r'\bplayer\b', '"P"'),
    )
    for old, new in swaps:
        assert re.search(old, part), old
        part = re.sub(old, new, part)
    for left in ('MissionEventHandler', 'isNull', 'collisionDisabledWith', 'disableCollisionWith', 'typeOf', 'isKindOf', ' distance ', 'distance2D', 'nearEntities', 'lifeState'):
        assert left not in part, left
    return part


SETUP = r'''
private _failed = [];
private _check = {params ["_ok", "_what"]; if (!_ok) then {_failed pushBack _what}};
t_names = ["P", "A", "B", "C", "H", "K"]; t_slots = ["", "", "", "", "", ""];
t_people = ["P", "A", "B", "C"]; t_down = ["P"]; t_held = []; t_inside = []; t_at = [0, 9, 9, 9]; t_commands = 0; t_frame = 41;
t_type = {if (_this isEqualTo "H") exitWith {"babe_helper"}; if (_this isEqualTo "K") exitWith {"ACME_Carrier"}; "B_Soldier_F"};
// (a thing, such as a carrier someone holds, is put at the casualty: the worst place for "which of the two is nearer")
t_far = {private _i = t_people find _this; if (_i < 0) exitWith {0}; t_at select _i};
t_dist = {params ["_a", "_b"]; abs ((_a call t_far) - (_b call t_far))};
t_slot = {t_slots select (t_names find _this)};
t_partner = {private _q = _this call t_slot; [_q, !(_q isEqualTo "") && {(_q call t_slot) isEqualTo _this}]};
// the game's rule: both now point at each other; whoever pointed at one of them before goes on pointing, one way
t_pair = {params ["_a", "_b", ["_ours", false]]; t_slots set [t_names find _a, _b]; t_slots set [t_names find _b, _a]; if (_ours) then {t_commands = t_commands + 1}};
t_through = {((_this call t_slot) isEqualTo "P") || {("P" call t_slot) isEqualTo _this}};
// Enhanced Movement on the casualty's machine: whoever stands over the middle of him, the nearest, is pointed at its helper
t_helper = {
    private _over = ""; private _least = 0.45;
    {if (!(_x isEqualTo "P") && {(_x call t_far) < _least}) then {_least = _x call t_far; _over = _x}} forEach t_people;
    if !(_over isEqualTo "") then {[_over, "H"] call t_pair};
    _over
};
ACME_noPushList = []; ACME_downedNoPush = true; ACME_noPushNearEH = 7; t_ended = 0;
private _frame = {[] call {''' + '%FRAME%' + r'''}};
private _place = {params ["_a", "_b", ["_c", 9]]; t_at = [0, _a, _b, _c]};
private _allThrough = {(t_people select {!(_x isEqualTo "P") && {(_x call t_far) < 4} && {!((_x call t_slot) isEqualTo "K")}}) findIf {!(_x call t_through)} < 0};
'''


def execute(case):
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    code = SETUP.replace('%FRAME%', every_frame()) + case + '\ndiag_log (if (_failed isEqualTo []) then {"B453-PUSH-OK"} else {"B453-PUSH-FAILED " + str _failed});\n'
    with tempfile.TemporaryDirectory(prefix='acme-sqf-test-') as folder:
        path = Path(folder) / 'case.sqf'
        path.write_text(code, encoding='utf-8')
        run = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-execute-print', '--no-work-print', '--input-sqf', str(path)],
                             capture_output=True, text=True, timeout=120)
    out = run.stdout + run.stderr
    assert 'B453-PUSH-OK' in out, out[-3000:]
    assert '[ERR]' not in out, out[-3000:]


def test_two_people_running_over_him_from_opposite_sides_never_meet_him():
    # 40 frames: A runs through the middle of him, B 5 cm beside it from the other side, both there at the same time
    execute(r'''
        private _bad = [];
        for "_k" from 0 to 40 do {
            [abs (3 - 0.15 * _k), 0.05 + abs (3.1 - 0.15 * _k)] call _place;
            call _frame;
            if !(call _allThrough) then {_bad pushBack [_k, "after the frame", +t_slots]};
            call t_helper;
            if !(call _allThrough) then {_bad pushBack [_k, "after the helper", +t_slots]};
        };
        [_bad isEqualTo [], "someone meets him: " + str _bad] call _check;
        [t_commands <= 12, format ["%1 commands in 41 frames", t_commands]] call _check;
    ''')


def test_the_one_over_him_is_let_through_by_the_casualtys_own_reference_before_he_is_there():
    execute(r'''
        [1.5, 3] call _place; call _frame;
        [("P" call t_slot) isEqualTo "A" && {("B" call t_slot) isEqualTo "P"}, "at 1.5 m: " + str t_slots] call _check;
        [0.2, 3] call _place; call _frame;
        private _over = call t_helper;
        [_over isEqualTo "A" && {("A" call t_slot) isEqualTo "H"} && {"A" call t_through}, "over him: " + str t_slots] call _check;
        private _before = t_commands; call _frame; call t_helper; call _frame;
        [t_commands == _before, "commands while nothing changes"] call _check;
    ''')


def test_the_one_who_was_over_him_before_gets_his_own_reference_back():
    # A ran over him and stands 1 m off with his reference still at the helper; B is over him now
    execute(r'''
        [0.2, 3] call _place; call _frame; call t_helper;
        [1, 0.3] call _place; call _frame; call t_helper;
        [("A" call t_slot) isEqualTo "P" && {("P" call t_slot) isEqualTo "B"} && {call _allThrough}, str t_slots] call _check;
    ''')


def test_someone_held_by_another_feature_is_left_alone_and_so_is_a_casualty_fixed_to_a_thing():
    execute(r'''
        ["C", "K"] call t_pair;
        [0.3, 2, 1] call _place; call _frame;
        [("C" call t_slot) isEqualTo "K", "the carrier's operator was taken"] call _check;
        t_slots = ["K", "", "", "", "", "P"]; t_commands = 0;
        call _frame;
        [t_commands == 0 && {("P" call t_slot) isEqualTo "K"}, "a casualty fixed to a thing was taken"] call _check;
        t_slots = ["H", "", "", "", "P", ""]; call _frame;
        [("P" call t_slot) isEqualTo "A", "a casualty the helper points at is not handled"] call _check;
    ''')


def test_it_ends_when_he_is_up_or_the_setting_is_off_and_only_waits_while_he_is_carried():
    execute(r'''
        [0.3, 2] call _place; call _frame; call t_helper; call _frame;
        [(ACME_noPushList apply {_x select 0}) isEqualTo ["B", "A"] && {(ACME_noPushList select 0) isEqualTo ["B", "P", false, true]}, "listed: " + str ACME_noPushList] call _check;
        [ACME_noPushNearOn isEqualTo 41 && {t_ended == 0}, "not marked as at work in this frame"] call _check;
        t_held = ["P"]; private _before = t_commands; call _frame;
        [isNil "ACME_noPushNearOn" && {t_commands == _before} && {t_ended == 0} && {!isNil "ACME_noPushNearEH"}, "on a litter it is at work, or it ended"] call _check;
        t_held = []; t_slots = ["", "", "", "", "", ""]; call _frame;
        [ACME_noPushNearOn isEqualTo 41 && {"A" call t_through}, "does not go on by itself when he is set down: " + str t_slots] call _check;
        t_inside = ["P"]; _before = t_commands; call _frame;
        [isNil "ACME_noPushNearOn" && {t_commands == _before} && {t_ended == 0} && {!isNil "ACME_noPushNearEH"}, "in a vehicle it is at work, or it ended"] call _check;
        t_inside = []; t_slots = ["", "", "", "", "", ""]; call _frame;
        [ACME_noPushNearOn isEqualTo 41 && {"A" call t_through}, "does not go on by itself when he is out of the vehicle: " + str t_slots] call _check;
        t_down = []; _before = t_commands; call _frame;
        [t_ended == 1 && {isNil "ACME_noPushNearEH"} && {isNil "ACME_noPushNearOn"} && {t_commands == _before}, "still there when he is up"] call _check;
        t_down = ["P"]; ACME_noPushNearEH = 7; call _frame; ACME_downedNoPush = false; call _frame;
        [t_ended == 2 && {isNil "ACME_noPushNearEH"} && {isNil "ACME_noPushNearOn"}, "still there with the setting off"] call _check;
    ''')


def test_called_after_the_helper_everyone_is_let_through_whoever_the_helper_took():
    # the order in the game: the helper's pass, then this one. B kneels 0.1 m from his middle and is the nearest all the
    # time; A runs past 0.2 m from the middle, and the helper takes A, not B, in every frame A is within its reach
    execute(r'''
        private _bad = []; private _open = 0; private _taken = 0;
        for "_k" from 0 to 40 do {
            [0.2 + abs (3 - 0.15 * _k), 0.1] call _place;
            if (("A" call t_far) < 0.45) then {
                ["A", "H"] call t_pair; _taken = _taken + 1;
                if !(call _allThrough) then {_open = _open + 1};
            };
            call _frame;
            if !(call _allThrough) then {_bad pushBack [_k, "after this pass", +t_slots]};
            if !(("P" call t_slot) isEqualTo "B") then {_bad pushBack [_k, "his own reference left the nearest", +t_slots]};
        };
        [_taken == 3, format ["the helper took him %1 times", _taken]] call _check;
        [_open == 3, format ["open after the helper and before this pass in %1 of %2 frames: the order is what closes it", _open, _taken]] call _check;
        [_bad isEqualTo [], "someone meets him: " + str _bad] call _check;
        [t_commands <= 10, format ["%1 commands in 41 frames", t_commands]] call _check;
    ''')


def test_someone_pointed_at_another_casualty_comes_over_once_the_player_is_the_nearer():
    # C lies downed 1.5 m from the player on the same machine; A was paired and listed with C
    execute(r'''
        t_down = ["P", "C"]; ["C", "A"] call t_pair; ACME_noPushList = [["A", "C", false, true]];
        [1.2, 9, 1.5] call _place; call _frame;
        [("A" call t_slot) isEqualTo "C" && {t_commands == 0}, "taken from the nearer casualty: " + str t_slots] call _check;
        [0.6, 9, 1.5] call _place; call _frame;
        ["A" call t_through, "nearer to the player and not let through: " + str t_slots] call _check;
        [(ACME_noPushList apply {[_x select 0, _x select 1]}) isEqualTo [["A", "P"]], "listed: " + str ACME_noPushList] call _check;
        [("C" call t_slot) isEqualTo "A", "the other casualty's own reference was lost: " + str t_slots] call _check;
        private _before = t_commands; call _frame;
        [t_commands == _before, "commands while nothing changes"] call _check;
    ''')


@pytest.mark.parametrize('where', ['t_held = ["C"]', 't_inside = ["C"]'], ids=['carried', 'in a vehicle'])
def test_someone_listed_for_a_casualty_who_no_longer_lies_free_comes_over_at_once(where):
    # A carries C, whom he was paired and listed with, past the player (or C sits in a vehicle beside him): C is 0.3 m
    # from A, the player 0.8 m. C no longer lies free, so the quarter-second pass gives A to the player, and leaves the
    # player to this pass
    execute(where + r'''; t_down = ["P", "C"]; ["C", "A"] call t_pair; ACME_noPushList = [["A", "C", false, true]];
        [0.8, 9, 0.5] call _place; call _frame;
        ["A" call t_through, "listed for a casualty who does not lie free, and not let through: " + str t_slots] call _check;
        [(ACME_noPushList apply {[_x select 0, _x select 1]}) isEqualTo [["A", "P"]], "listed: " + str ACME_noPushList] call _check;
    ''')


def test_someone_another_feature_points_at_a_carried_casualty_is_left_alone():
    # a provider held free at a casualty who is on a litter: that feature set his reference, this code never listed him
    execute(r'''
        t_down = ["P", "C"]; t_held = ["C"]; ["C", "A"] call t_pair;
        [0.8, 9, 0.5] call _place; call _frame;
        [("A" call t_slot) isEqualTo "C" && {t_commands == 0}, "taken from the feature that holds him: " + str t_slots] call _check;
    ''')


def test_a_pair_made_while_he_is_listed_for_another_casualty_takes_that_entrys_place():
    # the helper took A, who is listed for C: without the new entry nothing would give collision back when the player is up
    execute(r'''
        t_down = ["P", "C"]; ACME_noPushList = [["A", "C", false, true]]; ["A", "H"] call t_pair;
        [0.3, 9, 1.5] call _place; call _frame;
        ["A" call t_through, "not let through: " + str t_slots] call _check;
        [ACME_noPushList isEqualTo [["A", "P", false, true]], "listed: " + str ACME_noPushList] call _check;
    ''')


def test_the_helper_taking_someone_who_is_not_the_nearest_is_put_right_at_the_next_frame():
    execute(r'''
        [0.3, 0.4] call _place; call _frame;
        [("P" call t_slot) isEqualTo "A" && {("B" call t_slot) isEqualTo "P"}, "before: " + str t_slots] call _check;
        ["B", "H"] call t_pair; call _frame;
        [call _allThrough && {("P" call t_slot) isEqualTo "A"}, "after the helper took the other one: " + str t_slots] call _check;
    ''')


def test_the_walk_helper_is_nobodys_holder_in_the_quarter_second_pass():
    flat = re.sub(r'\s+', ' ', CODE)
    assert '#define NOPUSH_WALK_HELPER "babe_helper"' in TEXT
    # it is added only on a player's machine, for its own downed player lying free, where a walk helper exists (Enhanced
    # Movement's, or the Rework's), whenever it is not at work there: so anew each time he goes down
    assert ('if (hasInterface && {player in _downed} && {diag_frameNo - (missionNamespace getVariable ["ACME_noPushNearOn", -99]) >= 3} '
            '&& {!isNull (missionNamespace getVariable ["babe_em_help", objNull]) '
            '|| {!isNull (missionNamespace getVariable ["emr_main_walkableSurface", objNull])}}) then {') in flat
    # ... as a mission event handler of its own, which the helper's loop is too: it is called after that loop for as
    # long as it was added later. (That the game calls them in adding order is measured in the game, not here.)
    assert ('if (!isNil "ACME_noPushNearEH") then {removeMissionEventHandler ["EachFrame", ACME_noPushNearEH];}; '
            'ACME_noPushNearEH = addMissionEventHandler ["EachFrame", {') in flat
    # (it takes itself out by its number first, and forgets the number after)
    assert 'removeMissionEventHandler ["EachFrame", ACME_noPushNearEH]; ACME_noPushNearEH = nil; ACME_noPushNearOn = nil; };' in flat
    assert flat.count('addMissionEventHandler') == 1 and flat.count('removeMissionEventHandler ["EachFrame", ACME_noPushNearEH];') == 2
    assert 'BIS_fnc_addStackedEventHandler' not in CODE and 'CBA_fnc_addPerFrameHandler' not in CODE
    # ... and the slower pass leaves that casualty to it while it is at work, which it tells by the frame it last was:
    # should the game stop calling it, the slower pass takes the casualty back
    assert 'ACME_noPushNearOn = diag_frameNo;' in flat and flat.count('ACME_noPushNearOn = nil;') == 2
    assert ('if (_p isEqualTo player && {diag_frameNo - (missionNamespace getVariable ["ACME_noPushNearOn", -99]) < 3}) '
            'then {continue};') in flat
    # a pair whose walker the helper took is still ours, and collision comes back for both when he is up
    assert 'if !(_wp isEqualTo _p || {(typeOf _wp) == NOPUSH_WALK_HELPER}) then {continue};' in flat
    assert 'if !(_wp isEqualTo _p) then {_p disableCollisionWith _w;}; _w enableCollisionWith _p;' in flat
    # a walker or a casualty the helper points at is free to be paired
    assert 'if (!isNull _cur && {(typeOf _cur) != NOPUSH_WALK_HELPER} && {_i < 0' in flat
    assert '{!(_pc isKindOf "CAManBase")} && {(typeOf _pc) != NOPUSH_WALK_HELPER} && {!(missionNamespace getVariable ["ACME_noPushOverThings"' in flat
    assert flat.count('NOPUSH_WALK_HELPER') == 6
