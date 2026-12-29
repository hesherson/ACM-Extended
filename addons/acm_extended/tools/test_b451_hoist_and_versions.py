"""B451: the loose hoist slings, the version check, the build line and the blast hook.

The real SQF runs in SQF-VM. The litter lies at the world's origin, unturned, so its model coordinates are the world's; the
camera, the hook and the drawn objects are stand-ins. What it costs is counted in script commands, not in time: the frame
rate itself, and how it looks, are for the game to show.
"""
import os
import re
import shutil
import subprocess

import pytest

from source_scan import lex, matching
from test_b207_network_compat_execution import setup
from test_menu_death_lifecycle import ROOT, execute, read

SKED = ROOT / 'addons/acme_sked_ace'
OPTIONAL = ('acme_accuvac', 'acme_atak', 'acme_bloodcooler', 'acme_equipment', 'acme_gloves', 'acme_hpmk', 'acme_sked',
            'acme_sked_ace', 'acme_talon', 'acme_tempus', 'acme_tempusls', 'acme_torso', 'acme_ventway')


def between_marks(source, start, end):
    begin = source.index(start) + len(start)
    return source[begin:source.index(end, begin)]


def names_in(source, start):
    """The names of the first list after `start`."""
    text = re.sub(r'//[^\n]*', '', source[source.index(start):])
    return re.findall(r'"(\w+)"', text[text.index('['):text.index(']')])


# --- Which build does each side run -----------------------------------------------------------------------------------

def versions(server, before='', **more):
    """The handshake, with what it writes in the log kept in _logged."""
    code = setup(server=server, client=2 if server else 11, **more)
    line = 'diag_log format ["[ACME NETWORK COMPAT]'
    assert code.count(line) == 1
    code = code.replace(line, '_logged pushBack format ["[ACME NETWORK COMPAT]')
    return 'private _logged=[]; ACME_fnc_debugEnabled={false};' + before + code + r'''
        private _says = {params ["_text"]; (_logged findIf {(_x find _text) >= 0}) >= 0};
        private _without = {params ["_m", "_name"]; {if ((_x select 0) == _name) then {_x set [1, false]; _x set [2, ""]; _x set [3, 0];};} forEach (_m select 5);};
        private _built = {params ["_m", "_name", "_build"]; {if ((_x select 0) == _name) then {_x set [2, _build];};} forEach (_m select 5);};
    '''


JOIN = r'''
        ["join", 11] call ACME_fnc_networkCompatPeer;
        private _challenge = (ACME_networkCompatPeers get "11") select 0;
        private _hello = {["hello", [11, "session", _challenge, _this]] call ACME_fnc_networkCompatReceive;};
        private _peer = {(ACME_networkCompatPeers get "11") select 3};
'''
REPLY = r'''
        ["probe", ["server:11:1"]] call ACME_fnc_networkCompatReceive;
        private _reply = {["reply", [ACME_networkCompatNonce, "server:11:1", _this]] call ACME_fnc_networkCompatReceive;};
        ACME_fnc_versionWarning = {_visibleNotices pushBack "the big one";};
'''


def test_every_stamped_addon_is_on_both_lists():
    stamped = []
    for config in (ROOT / 'addons').glob('*/config.cpp'):
        text = config.read_text(encoding='utf-8-sig')
        if 'ACME_BUILD_CONFIG(' in text:
            stamped.append(config.parent.name)
    manifest = names_in(read('networkCompatManifest'), 'forEach [')
    compare = read('networkCompatCompare')
    assert len(manifest) == len(stamped) == 32
    assert manifest == names_in(compare, '_expected = [') + names_in(compare, '_optional = [')
    assert tuple(names_in(compare, '_optional = [')) == OPTIONAL
    assert [n for n in manifest if n.startswith('acme_')] == sorted(n for n in stamped if n.startswith('acme_'))


@pytest.mark.parametrize('name', OPTIONAL)
def test_another_build_of_an_equipment_addon_warns_on_both_sides(name):
    execute(versions(True) + JOIN + f'''
        [_clientManifest, "{name}", "B449"] call _built; _clientManifest call _hello;
        [call _peer == "incompatible" && {{["PBO {name} stale/unmarked (B449"] call _says}}, "the server took it: "+str _logged] call _check;
    ''')
    execute(versions(False) + REPLY + f'''
        [_serverManifest, "{name}", "B449"] call _built; _serverManifest call _reply;
        [ACME_networkCompatStatus == "incompatible" && {{count _visibleNotices == 1}}, "the player was not told: "+str _visibleNotices] call _check;
        [(((_visibleNotices select 0) select 0) find "Server PBO {name} stale") >= 0, "he was told something else"] call _check;
    ''')


@pytest.mark.parametrize('name', OPTIONAL)
def test_an_equipment_addon_left_out_on_one_side_is_one_log_line_and_no_warning(name):
    execute(versions(True) + JOIN + f'''
        [_clientManifest, "{name}"] call _without; _clientManifest call _hello; _clientManifest call _hello;
        [call _peer == "ok" && {{_logged isEqualTo ["[ACME NETWORK COMPAT] machine 11 client: ok | {name} only on the server"]}}, "server: "+str _logged] call _check;
    ''')
    execute(versions(False) + REPLY + f'''
        [_serverManifest, "{name}"] call _without; _serverManifest call _reply; _serverManifest call _reply;
        [ACME_networkCompatStatus == "ok" && {{_visibleNotices isEqualTo []}}, "the player was warned"] call _check;
        [_logged isEqualTo ["[ACME NETWORK COMPAT] server verification: ok | {name} only on the peer"], "client: "+str _logged] call _check;
    ''')


def test_nothing_is_said_when_both_sides_leave_it_out_or_both_have_all():
    execute(versions(True) + JOIN + r'''
        _clientManifest call _hello;
        [_logged isEqualTo [] && {call _peer == "ok"}, "a matching player was logged"] call _check;
    ''')
    execute(versions(True, before='') .replace('private _missingComponents = [];', 'private _missingComponents = ["acme_atak"];') + JOIN + r'''
        _clientManifest call _hello;
        [_logged isEqualTo [] && {call _peer == "ok"}, "left out on both sides and still logged: "+str _logged] call _check;
    ''')


def test_an_older_build_that_does_not_list_them_is_a_mismatch_without_twelve_more_lines():
    execute(versions(True) + JOIN + r'''
        _clientManifest set [2, "B450"]; (_clientManifest select 5) resize 19;
        { _x set [2, "B450"]; } forEach (_clientManifest select 5);
        _clientManifest call _hello;
        [call _peer == "incompatible" && {count _logged == 1} && {["Build differs: server B207 / peer B450"] call _says}, "older build: "+str _logged] call _check;
        [!(["only on the"] call _says), "guessed what it has"] call _check;
    ''')


def test_a_slow_player_logged_as_unavailable_gets_one_line_that_he_is_fine():
    execute(versions(True) + JOIN + r'''
        call _drain;
        [count _logged == 1 && {["machine 11 unknown: unavailable"] call _says}, "timeout: "+str _logged] call _check;
        _clientManifest call _hello; _clientManifest call _hello;
        [count _logged == 2 && {(_logged select 1) isEqualTo "[ACME NETWORK COMPAT] machine 11 client: ok | "}, "late answer: "+str _logged] call _check;
    ''')


# --- The build line, and the blast hook on a headless client -----------------------------------------------------------

def test_the_build_is_logged_at_every_start():
    source = read('initForkStartupRuntime')
    head = source[:source.index('/*')].replace('diag_log', '_logged pushBack')
    head = re.sub(r'get(?:Text|Number) \(configFile[^;]*\);', lambda m: '"";' if 'getText' in m[0] else '13;', head)
    execute('private _logged=[]; ACME_fnc_debugEnabled={false};' + head + r'''
        [_logged isEqualTo [format ["[ACME BUILD] version=%1 batch=%2 revision=%3",ACME_infusion_version,ACME_buildBatch,ACME_networkAuditRevision]],"without the debug option: "+str _logged] call _check;
    ''')


@pytest.mark.parametrize('machine', ['hasInterface', 'isServer', 'a headless client'])
def test_explosions_are_watched_on_every_machine(machine):
    source = read('initBlastOverpressureRuntime')
    head = source[:source.index('["CAManBase", "init"')]
    for command in ('hasInterface', 'isServer'):
        head = re.sub(rf'\b{command}\b', str(command == machine).lower(), re.sub(r'//[^\n]*', '', head))
    head = head.replace('addMissionEventHandler [', '_mission pushBack [')
    execute('private _mission=[]; private _listens=[]; CBA_fnc_addEventHandler={_listens pushBack (_this select 0);};' + head + r'''
        [count _mission == 1 && {((_mission select 0) select 0) == "ProjectileCreated"},"no hook here"] call _check;
        [_listens isEqualTo ["ACME_blastDetonated"],"does not hear the others"] call _check;
    ''')


def test_the_place_of_an_explosion_is_passed_on_as_the_engine_gives_it():
    """The Explode event gives it above sea level already. Converted again, the blast lay in the air and found nobody."""
    source = re.sub(r'//[^\n]*', '', read('initBlastOverpressureRuntime'))
    assert 'AGLToASL' not in source
    assert '["ACME_blastDetonated", [_ePos, typeOf _proj]] call CBA_fnc_globalEvent;' in source


@pytest.mark.parametrize('case,doses', [
    ('', 1),                                                                       # nobody knows more: the rough answer
    ('_unit setVariable ["ACME_blast_solvedAt", 100];', 0),                          # solved in the same moment
    ('_unit setVariable ["ACME_blast_solvedAt", 100.4];', 0),                        # the answer came over the network, later
    ('_unit setVariable ["ACME_blast_solvedAt", 90];', 1),                           # that was another explosion
    ('_alive = false;', 0),
    ('ACME_sys_blastOverpressure = false;', 0),
])
def test_one_blast_gives_one_dose(case, doses):
    source = re.sub(r'//[^\n]*', '', read('initBlastOverpressureRuntime'))
    body = between_marks(source, '_unit addEventHandler ["Explosion", {', '\n    }];')
    body = body.replace('local _unit', 'true').replace('alive _unit', '_alive').replace('CBA_missionTime', '100')
    execute('ACME_sys_blastOverpressure = true; private _alive = true; private _unit = missionNamespace; private _later = []; private _doses = 0;'
            'CBA_fnc_waitAndExecute = {_later pushBack _this;}; ACME_fnc_blastSolve = {createHashMap}; ACME_fnc_blastApply = {_doses = _doses + 1;};'
            '_unit setVariable ["ACME_blast_solvedAt", -99999];' + ('' if 'solvedAt' in case else case)
            + f'[_unit, 0.4] call {{{body}}}; [_doses == 0, "before the better answer can arrive"] call _check;' + (case if 'solvedAt' in case else '')
            + '{(_x select 1) call (_x select 0)} forEach _later;'
            + f'[_doses == {doses}, str _doses] call _check;')


def test_the_reflections_ace_makes_of_a_blast_add_no_dose():
    """In the game one grenade beside a slope made 65 of them: 65 doses for the man beside it, and 65 script errors."""
    source = re.sub(r'//[^\n]*', '', read('initBlastOverpressureRuntime'))
    body = between_marks(source, 'addMissionEventHandler ["ProjectileCreated", {', '\n}];')
    body = (body.replace('isNull _projectile', 'false').replace('typeOf _projectile', '_projectile')
            .replace('_projectile addEventHandler [', '_watched pushBack [_projectile,')
            .replace('configFile >> "CfgAmmo" >> _cls', '_cls').replace('getNumber (_cfg >> "explosive")', '1')
            .replace('getNumber (_cfg >> "indirectHitRange")', '6')
            .replace('_cls isKindOf ["ace_explosion_reflection_base", configFile >> "CfgAmmo"]', '(_cls find "ace_explosion_reflection_") == 0'))
    execute('ACME_sys_blastOverpressure=true;ACME_blast_explosiveCache=createHashMap;private _watched=[];'
            + f'private _made={{{body}}};'
            + '{[_x] call _made} forEach ["GrenadeHand","ace_explosion_reflection_6_20","ace_explosion_reflection_6_20","GrenadeHand"];'
            + '[(_watched apply {_x select 0}) isEqualTo ["GrenadeHand","GrenadeHand"],str _watched] call _check;')
    # and where only the engine tells the man of it, all it says of one blast is one dose
    body = between_marks(source, '_unit addEventHandler ["Explosion", {', '\n    }];')
    body = body.replace('local _unit', 'true').replace('alive _unit', 'true').replace('CBA_missionTime', '_now')
    execute('ACME_sys_blastOverpressure=true;private _now=100;private _unit=missionNamespace;private _later=[];private _doses=[];'
            'CBA_fnc_waitAndExecute={_later pushBack [_now+0.5,_this];};ACME_fnc_blastSolve={_this select 3};ACME_fnc_blastApply={_doses pushBack (_this select 1);};'
            '_unit setVariable ["ACME_blast_solvedAt",-99999];' + f'private _tell={{{body}}};'
            '{_now=_x select 0;[_unit,_x select 1] call _tell} forEach [[100,0.4],[100.1,0.2],[100.9,0.2],[101.4,0.1],[110,0.3]];'
            '{_now=_x select 0;((_x select 1) select 1) call ((_x select 1) select 0)} forEach _later;'
            '[_doses isEqualTo [0.4,0.3],str _doses] call _check;')


@pytest.mark.parametrize('away,doses', [(3, 1), (8, 0), (20, 0), (60, None)])
def test_a_man_too_far_away_for_the_pressure_gets_none_from_the_rough_answer_either(away, doses):
    source = re.sub(r'//[^\n]*', '', read('blastDetonated'))
    source = (source.replace('local _u', 'true').replace('alive _u', 'true').replace('_u isKindOf "CAManBase"', 'true')
              .replace('getPosASL _u', f'[{away},0,0]').replace('configFile >> "CfgAmmo" >> _ammo', '_ammo').replace('isClass _cfg', 'true')
              .replace('getNumber (_cfg >> "indirectHitRange")', '6').replace('getNumber (_cfg >> "indirectHit")', '8')
              .replace('ASLToAGL _pos', '_pos'))
    source = re.sub(r'\(_pos\) nearEntities \["CAManBase", (.*?)\]\);', rf'(if ({away} <= (\1)) then {{[_man]}} else {{[]}}));', source)
    assert 'nearEntities' not in source
    execute('ACME_sys_blastOverpressure=true;private _man=missionNamespace;private _doses=0;CBA_missionTime=100;_man setVariable ["ACME_blast_solvedAt",-1];'
            # (B452: the weight comes from fn_blastCharge.sqf; here the 40 g that these distances were chosen for)
            'ACME_fnc_blastSolve={createHashMap};ACME_fnc_blastApply={_doses=_doses+1;};ACME_fnc_blastCharge={0.04};'
            + f'[[0,0,0],"GrenadeHand"] call {{{source}}};'
            + f'[_doses == {doses or 0},str _doses] call _check;'
            + f'[(_man getVariable "ACME_blast_solvedAt") == {-1 if doses is None else 100},"the rough answer still comes"] call _check;')


def test_a_blast_calls_nothing_in_ace_hearing():
    """ACE hears the same explosion itself. Our call gave it the man for a strength."""
    assert 'ace_hearing_fnc' not in read('blastApply')


def test_a_light_on_the_rifle_is_listed_once():
    """ACE's own list names it already. Asked without the player, ACE named nothing, and the menu showed it twice."""
    source = re.sub(r'//[^\n]*', '', read('lightExtras'))
    source = (source.replace('hasInterface', 'true').replace('configFile >> "CfgWeapons" >> _cls', '_cls').replace('isClass _cfg', 'true')
              .replace('getText (_cfg >> "ACE_Flashlight_Colour")', '(["","white"] select ("light" in _cfg))')
              .replace('getText (_cfg >> "displayName")', '_cfg').replace('getText (_cfg >> "picture")', '""'))
    source = re.sub(r'(primaryWeapon|handgunWeapon|secondaryWeapon) ACE_player', '"gun"', source)
    source = source.replace('primaryWeaponItems ACE_player', '["","rifle_light","grip"]').replace('handgunItems ACE_player', '["pistol_light"]').replace('secondaryWeaponItems ACE_player', '[]')
    execute('ACE_player=missionNamespace;ace_interact_menu_fnc_createAction={_this};ACME_fnc_lightSelect={};'
            'ace_map_fnc_compileFlashlightMenu={params ["","_player"];if (isNil "_player") exitWith {[]};[[["rifle_light","Rifle light","",{},{true}],[],_player]]};'
            + f'private _out=[] call {{{source}}};'
            + '[(_out apply {(_x select 0) select 1}) isEqualTo ["pistol_light"],str (_out apply {(_x select 0) select 1})] call _check;')


# --- The loose slings --------------------------------------------------------------------------------------------------

def paths():
    text = (SKED / 'hoistPaths.hpp').read_text()
    return {m[1]: m[2].replace('{', '[').replace('}', ']') for m in re.finditer(r'^(\w+)\[\] = (.*);$', text, re.M)}


PATHS = paths()
NOT_A_COMMAND = {'private', 'then', 'else', 'do', 'true', 'false', 'objNull'}
OPERATORS = {'+', '-', '*', '/', '==', '!=', '<', '>', '<=', '>=', '&&', '||', '!', '#', '%', '^', '>>', '['}


def counted(source):
    """The same code with a counter at the head of each block: how many script commands and operators the block runs."""
    tokens = lex(source)
    own, inside = {None: 0}, [None]
    for i, token in enumerate(tokens):
        if token.kind == 'symbol' and token.value == '{':
            inside.append(i)
            own[i] = 0
        elif token.kind == 'symbol' and token.value == '}':
            inside.pop()
        elif token.kind == 'ident':
            own[inside[-1]] += not (token.value in NOT_A_COMMAND or token.value.startswith('_')
                                    or re.match(r'(?:acme|cba)_', token.value, re.I))
        elif token.kind == 'symbol' and token.value in OPERATORS:
            own[inside[-1]] += 1
    for i in sorted((k for k in own if k is not None), reverse=True):
        at = tokens[i].offset + 1
        source = f'{source[:at]}_commands=_commands+{own[i]};{source[at:]}'
    return f'_commands=_commands+{own[None]};' + source


def world_at_origin(source):
    """The engine's answers for a litter at the world's origin, and stand-ins for camera, hook and drawn objects."""
    source = re.sub(r'//[^\n]*', '', source)
    for old, new in (
            (r'configFile >> "ACME_HoistPaths"', '""'),
            (r'getArray \((?:_cfg|"") >> "(\w+)"\)', lambda m: PATHS[m[1]]),
            (r'getArray \(_cfg >> _x\)', '(_paths get _x)'),
            (r'positionCameraToWorld \[0,0,0\] distance _litter', 'vectorMagnitude _camera'),
            (r'positionCameraToWorld \[0,0,0\]', '_camera'),
            (r'\(AGLToASL positionCameraToWorld \[0,0,1\]\)', '(_camera vectorAdd _look)'),
            (r'\b(?:AGLToASL|ASLToAGL) ', ''),
            (r'\bgetObjectFOV cameraOn\b', '_view'),
            (r'\bvisibleMap\b', '_map'),
            (r'\bdiag_tickTime\b', '_clock'),
            (r'\b_litter (?:worldToModelVisual|vectorWorldToModelVisual|vectorModelToWorldVisual|modelToWorldVisualWorld) ', ''),
            (r'_hook modelToWorldVisual _pin', '_hookAt'),
            (r'_crown modelToWorldVisual _socket', '_hookAt vectorAdd _socket'),
            (r'getPosWorldVisual _litter', '[0,0,0]'),
            (r'vectorDirVisual _(?:litter|hardware)', '[0,1,0]'),
            (r'vectorUpVisual _(?:litter|hardware)', '[0,0,1]'),
            (r'attachedTo (?:_crown|\(_pool#0\))', '(_glue select 0)'),
            (r'_crown attachTo \[_hook,_pin\];', '_glue set [0,_hook];'),
            (r'_\w+ (?:setVectorDirAndUp|setPosWorld) [^;]*;', ''),
            (r'createSimpleObject \[[^\]]*\]', '"object"'),
            (r'\bdeleteVehicle _x', '_gone=_gone+1'),
            (r'_span animate ', '_moved=_moved+1; private _set='),
            (r'isNull _(?:litter|hook)\b', 'false')):
        source = re.sub(old, new, source)
    return source


def fly(body, tmp_path):
    """Run `body` with the drawing loop of one litter ready: `[seconds, path] call _go` moves the hook along a path."""
    draw, slack = (SKED / 'functions/fn_hoistDraw.sqf').read_text(), (SKED / 'functions/fn_hoistSlack.sqf').read_text()
    table = ','.join(f'["{k}",{PATHS[k]}]' for k in ('bare', 'covered', 'bareSurface', 'coveredSurface'))
    sockets = PATHS['sockets']
    case = tmp_path / 'hoist.sqf'
    case.write_text(rf'''
        private _commands=0; private _paths=createHashMapFromArray [{table}]; private _sockets={sockets};
        private _clock=100; private _camera=[3,0,1.6]; private _look=[-1,0,0]; private _view=.75; private _map=false;
        private _hookAt=[.25,-.1,.8]; private _glue=[""]; private _gone=0; private _moved=0; private _loop=[]; private _depths=[];
        CBA_fnc_addPerFrameHandler={{_loop=_this;1}}; CBA_fnc_removePerFrameHandler={{}}; acme_sked_fnc_hoistReach={{}};
        private _litter=missionNamespace; _litter setVariable ["acme_hoistHook","hook"]; _litter setVariable ["acme_hoistVisual","linked"];
        private _solver={{{counted(slack)}}};
        acme_sked_fnc_hoistSlack={{_depths pushBack (_this param [7,8]);_this call _solver}};
        [_litter] call {{{world_at_origin(counted(draw))}}};
        private _sway={{[.25+.1*sin(_this*120),-.1+.08*cos(_this*90),.8+.06*sin(_this*150)]}};
        private _still={{[.33,-.06,.82]}};
        // [drawings a second, commands a second]
        private _go={{params ["_seconds","_path"]; _commands=0; _depths=[];
            for "_i" from 1 to round (_seconds*25) do {{_clock=_clock+.04; _hookAt=(_i*.04) call _path; [_loop select 2,1] call (_loop select 0);}};
            [count _depths/4/_seconds,_commands/_seconds]}};
        private _chains={{(_loop select 2) select 8}};
        // how far the drawn ends are from the hook, and by how much the longest run is longer than it was sewn
        private _behind={{private _d=0; {{_d=_d max (((_x select 0) select 16) distance (_hookAt vectorAdd (_sockets select _forEachIndex)))}} forEach (call _chains); _d}};
        private _stretch={{private _s=0; {{_x params ["_p","","_l"]; private _a=0; private _b=0; {{_b=_b+_x;_a=_a+((_p select _forEachIndex) distance (_p select (_forEachIndex+1)))}} forEach _l; _s=_s max (_a/_b-1)}} forEach (call _chains); _s}};
        private _check={{if !(_this select 0) then {{diag_log ("WRONG " + (_this select 1))}}}};
        {body}
        diag_log "DONE";
    ''')
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    result = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-work-print', '--no-execute-print', '--input-sqf',
                             str(case)], capture_output=True, text=True, timeout=60)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and '[ERR]' not in output and 'DONE' in output and 'WRONG' not in output, output[-3000:]
    return output


def test_near_by_every_step_is_drawn_and_costs_less_than_before(tmp_path):
    # Until B451: 45,500 commands for each drawing, 25 times a second (1,157,000 a second), whoever looked and from where.
    fly(r'''
        private _r=[3,_sway] call _go;
        [(_r select 0)==25,"drawings a second: "+str _r] call _check;
        [(_r select 1)<930000,"commands a second: "+str _r] call _check;
        [_depths findIf {_x!=8}<0,"solved in short in front of him"] call _check;
        [_moved==75*408,"parts of the picture were left out"] call _check;
        [call _behind==0,"the ends lag behind the hook"] call _check;
    ''', tmp_path)


@pytest.mark.parametrize('metres,most_drawings,most_commands', [(20, 13, 480000), (30, 9, 280000), (45, 6, 150000), (60, 5, 110000), (90, 5, 110000)])
def test_the_farther_the_less_often_and_the_shorter(tmp_path, metres, most_drawings, most_commands):
    fly(rf'''
        _camera=[{metres},0,1.6]; [2,_sway] call _go;
        private _worst=0; private _r=[4,{{private _h=(_this+2) call _sway; _hookAt=_h; _worst=_worst max (call _behind); _h}}] call _go;
        [(_r select 0)>=3 && {{(_r select 0)<={most_drawings}}} && {{(_r select 1)<{most_commands}}},"drawings and commands a second: "+str _r] call _check;
        // (a pixel at 1080 lines is 1.4 mm for each metre)
        [_worst<.0014*1.5*{metres},"an end hangs back by "+str _worst] call _check;
        [call _stretch<.13,"the webbing is drawn too long: "+str (call _stretch)] call _check;
    ''', tmp_path)


def test_through_a_scope_it_is_drawn_as_near_as_it_looks(tmp_path):
    fly(r'''
        _camera=[60,0,1.6]; _view=.1; private _r=[2,_sway] call _go;
        [(_r select 0)==25 && {_depths findIf {_x!=8}<0},"zoomed in: "+str _r] call _check;
        _view=0; _r=[2,_sway] call _go;
        [(_r select 0)<6,"no answer from the engine: "+str _r] call _check;
    ''', tmp_path)


@pytest.mark.parametrize('away', ['_look=[1,0,0];', '_map=true;', '_camera=[0,0,18]; _look=[0,1,0];'])
def test_who_cannot_see_it_draws_nothing_and_finds_it_right_when_he_looks(tmp_path, away):
    fly(rf'''
        private _eye=_camera; [2,_sway] call _go;
        {away} private _r=[5,{{(_this+2) call _sway}}] call _go;
        [(_r select 0)==0 && {{(_r select 1)<5000}},"unseen: "+str _r] call _check;
        _camera=_eye; _look=[-1,0,0]; _map=false; _r=[.04,{{[.05,.1,.95]}}] call _go;
        [count _depths==4 && {{call _behind==0}},"not there when he looks"] call _check;
        [call _stretch<.2,"pulled out like rubber: "+str (call _stretch)] call _check;
    ''', tmp_path)


@pytest.mark.parametrize('metres', [3, 30, 60])
def test_at_rest_it_ends_on_the_hook_solved_in_full_and_then_costs_nothing(tmp_path, metres):
    fly(rf'''
        _camera=[{metres},0,1.6]; [3,_sway] call _go; [14,_still] call _go;
        // (as many full steps from afar as near by: with fewer the slings stayed hanging, up to 9 cm above where they lie)
        private _drawn=count _depths/4;
        [_drawn>=35 && {{_drawn<=48}},"drawings until it rested: "+str _drawn] call _check;
        [(_depths select [count _depths-140,140]) findIf {{_x!=8}}<0,"the last of it was solved in short"] call _check;
        [call _behind==0,"it rests beside the hook: "+str (call _behind)] call _check;
        // (near by it is 4.5 percent)
        [call _stretch<.05,"it rests longer than it does near by: "+str (call _stretch)] call _check;
        private _r=[2,_still] call _go; [(_r select 0)==0 && {{(_r select 1)<7000}},"at rest: "+str _r] call _check;
        // the hook creeps on by less than can be seen from afar, and stops: the ends still come to it
        [2,{{[.33+.004,-.06,.82]}}] call _go; [5,{{[.33+.004,-.06,.82]}}] call _go;
        [call _behind==0,"the last of the way is missing"] call _check;
    ''', tmp_path)


# Where three points of each sling were after 60 steps, solved by the code of before B451 (six digits, as SQF writes them).
BEFORE = {
    ('bare', False): '[[[-0.249017,0.453546,0.212039],[0.00698899,0.218219,0.248897],[0.11296,-0.0973891,0.28257]],[[0.269976,0.424617,0.155188],[0.338797,0.111974,0.0419209],[0.209832,-0.0845662,0.26584]],[[-0.143336,-0.51886,0.0373744],[0.0261551,-0.34991,0.24181],[0.116759,-0.254977,0.299576]],[[0.236084,-0.58825,0.13153],[0.328745,-0.292032,0.0696637],[0.196483,-0.223484,0.265551]]]',
    ('bare', True): '[[[-0.249017,0.453546,0.212039],[0.00698899,0.218219,0.248897],[0.11296,-0.0973891,0.28257]],[[0.280223,0.402571,0.156616],[0.215743,0.324829,0.198676],[0.189767,-0.00993965,0.281167]],[[-0.143336,-0.51886,0.0373744],[0.0261551,-0.34991,0.24181],[0.116759,-0.254977,0.299576]],[[0.230214,-0.55362,0.156527],[0.325831,-0.336978,0.0777065],[0.194986,-0.228348,0.265574]]]',
    ('covered', False): '[[[-0.25094,0.455979,0.216574],[0.00309211,0.224936,0.302829],[0.124391,-0.0869149,0.304089]],[[0.262486,0.445024,0.156354],[0.338115,0.137912,0.0438015],[0.216825,-0.0770861,0.273467]],[[-0.166374,-0.528886,0.149816],[0.0275085,-0.318103,0.275473],[0.126482,-0.25879,0.316287]],[[0.219775,-0.528325,0.0655798],[0.326947,-0.293369,0.0746267],[0.199056,-0.223304,0.270373]]]',
    ('covered', True): '[[[-0.25094,0.455979,0.216574],[0.00309211,0.224936,0.302829],[0.124391,-0.0869149,0.304089]],[[0.32907,0.492289,0.068767],[0.247349,0.345686,0.210448],[0.196811,0.00925809,0.289192]],[[-0.166374,-0.528886,0.149816],[0.0275085,-0.318103,0.275473],[0.126482,-0.25879,0.316287]],[[0.262089,-0.579659,0.149406],[0.329231,-0.334743,0.0683215],[0.198664,-0.228199,0.27043]]]',
}


@pytest.mark.parametrize('kind,boots', sorted(BEFORE))
def test_the_leaner_solver_gives_the_very_same_picture(tmp_path, kind, boots):
    planted = '[[[.55,-.1,.03],[-1,0,0]],[[.5,.25,.03],[-1,0,0]]]' if boots else '[]'
    output = fly(rf'''
        private _states=[[],[],[],[]];
        for "_i" from 0 to 59 do {{
            private _h=(_i*.04) call _sway;
            {{[_x,_h vectorAdd (_sockets select _forEachIndex),.6,_paths get "{kind}Surface",_states select _forEachIndex,.04,{planted}] call _solver}} forEach (_paths get "{kind}");
        }};
        diag_log ("POINTS "+str (_states apply {{private _p=_x select 0; [2,7,12] apply {{_p select _x}}}}));
    ''', tmp_path)
    assert re.search(r'POINTS (\S+)', output)[1] == BEFORE[kind, boots]


# --- The ground under a SKED on the hook --------------------------------------------------------------------------------

def test_the_ground_is_looked_at_ten_times_a_second_only_while_it_hangs_high():
    link = (SKED / 'functions/fn_hoistLink.sqf').read_text()
    look = link[link.index('    private _support = _args#11;'):link.index('    private _pivot = _litter getVariable ["acme_hoistPivot",objNull];\n    private _bearing')]
    start = re.search(r'\},0,\[_litter,_hook,_heli,_apex,_yaw,_ground,\[\],_legs,-1,-1,\[0,0,0\],(.*?)\]\] call', link)[1]
    execute(rf'''
        private _looks=[]; private _land=100; private _litter="litter"; private _heli="heli"; private _ground=[0,0,100];
        private _args=[0,0,0,0,0,0,0,0,0,0,0,{start}];
        acme_sked_fnc_dragSupport={{_looks pushBack (_this select 1);[_land,[0,0,1]]}};
        private _now=50; private _held=true;
        private _frame={{private _base=[0,0,_this]; _now=_now+.02; {re.sub(r"\btime\b", "_now", look)} _floor}};
        // (the first look, whatever the height)
        130 call _frame; [count _looks==1,"it lifted off without a look"] call _check;
        _looks=[]; for "_i" from 1 to 100 do {{130 call _frame}};
        [count _looks>=16 && {{count _looks<=21}},"looks in two seconds up high: "+str count _looks] call _check;
        // down past a roof edge between two looks: the roof under where it hung is found
        _land=100; 107 call _frame; for "_i" from 1 to 10 do {{107 call _frame}}; _looks=[];
        for "_i" from 1 to 5 do {{(107-_i*.1) call _frame}};
        [selectMax _looks>=106.9,"looked from below where it had been"] call _check;
        _looks=[]; for "_i" from 1 to 50 do {{104.9 call _frame}};
        [count _looks==50,"near the ground: "+str count _looks] call _check;
        _held=false; _looks=[]; for "_i" from 1 to 50 do {{130 call _frame}};
        [count _looks==50,"not on the hook yet: "+str count _looks] call _check;
        _held=true; _land=121; 130 call _frame; for "_i" from 1 to 6 do {{130 call _frame}};
        [(130 call _frame)==121+.012,"a roof below went unseen"] call _check;
    ''')
