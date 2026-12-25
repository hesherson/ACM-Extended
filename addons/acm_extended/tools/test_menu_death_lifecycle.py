"""Execute multiplayer menu and hold lifetimes in SQF-VM.

Engine UI, animation and networking commands are mocked; actual session,
reservation, interpolation and cancellation code runs in the VM.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import pytest
from source_scan import lex, matching, split_args

ROOT = Path(__file__).resolve().parents[3]
F = ROOT / 'addons/acm_extended/functions'


def read(name):
    return (F / f'fn_{name}.sqf').read_text()


def namespace_public_arguments(source):
    """Strip only a top-level literal public flag for namespace engine stand-ins.

    Tokenization ignores comments/strings and preserves nested values, including
    two-argument setVariable calls whose value ends with a Boolean.
    """
    ts=lex(source); pairs=matching(ts); edits=[]
    for i,t in enumerate(ts[:-1]):
        if t.kind!='ident' or t.value!='setVariable' or ts[i+1].value!='[':continue
        opening=i+1
        assert opening in pairs, 'unclosed setVariable in test input'
        closing=pairs[opening]; args=split_args(ts,opening+1,closing,pairs)
        if len(args)!=3 or len(args[-1])!=1 or args[-1][0].value not in ('true','false'):continue
        commas=[]; j=opening+1
        while j<closing:
            if ts[j].value in ('[','{','(') and j in pairs:j=pairs[j]+1;continue
            if ts[j].value==',':commas.append(j)
            j+=1
        assert len(commas)==2
        edits.append((ts[commas[-1]].offset,ts[closing].offset))
    # CBA input handlers also compile literal/format code. Adapt only those
    # executable strings, never ordinary UI labels or diagnostics.
    for i,t in enumerate(ts):
        if t.kind!='string':continue
        direct=i>=1 and ts[i-1].value in ('compile','compileFinal')
        formatted=i>=3 and [v.value for v in ts[i-3:i]] in (
            ['compile','format','['],['compileFinal','format','['])
        if not (direct or formatted):continue
        q=source[t.offset]; end=t.offset+1
        while end<len(source):
            if source[end]==q:
                if end+1<len(source) and source[end+1]==q:end+=2;continue
                end+=1;break
            end+=1
        replacement=namespace_public_arguments(t.value)
        if replacement!=t.value:edits.append((t.offset,end,q+replacement.replace(q,q+q)+q))
    for change in sorted(edits,reverse=True):
        start,end=change[:2]; replacement=change[2] if len(change)==3 else ''
        source=source[:start]+replacement+source[end:]
    return source


def adapt(s, component='core'):
    # (the vehicle a casualty is in, seat or cabin floor: here his seat, as the engine answers below. The function itself:
    # test_cabin_floor_20261224.py)
    s = re.sub(r'\[(_\w+)\] call ACME_fnc_patientVehicle', r'objectParent \1', s)
    s = re.sub(r'^#include.*$', '', s, flags=re.M)
    # HEMTT consumes this static-analysis annotation before Arma compilation;
    # SQF-VM otherwise warns about the tool-specific pragma. No runtime code changes.
    s = re.sub(r'^#pragma hemtt ignore_variables[^\n]*$', '', s, flags=re.M)
    for macro, prefix, quote in [('QACEGVAR', 'ace', True), ('QEGVAR', 'ACM', True), ('EGVAR', 'ACM', False), ('ACEGVAR', 'ace', False)]:
        s = re.sub(r'\b' + macro + r'\((\w+),\s*(\w+)\)', lambda m: ('"' if quote else '') + f'{prefix}_{m[1]}_{m[2]}' + ('"' if quote else ''), s)
    for macro, suffix, quote in [('QGVAR', '', True), ('GVAR', '', False), ('FUNC', 'fnc_', False)]:
        s = re.sub(r'\b' + macro + r'\((\w+)\)', lambda m: ('"' if quote else '') + f'ACM_{component}_{suffix}{m[1]}' + ('"' if quote else ''), s)
    for macro, prefix in [('ACEFUNC', 'ace'), ('EFUNC', 'ACM')]:
        s = re.sub(r'\b' + macro + r'\((\w+),\s*(\w+)\)', lambda m: f'{prefix}_{m[1]}_fnc_{m[2]}', s)
    s = re.sub(r'\b(?:LLSTRING|LSTRING|ACELLSTRING)\([^)]*\)', '"text"', s)
    for old, new in {
        'IS_UNCONSCIOUS(_medic)': '_unconscious',
        'alive _medic': '_alive', 'alive _m': '_alive',
        'alive _viewer': '_alive', 'alive _patient': '_patientAlive', 'alive _target': '_patientAlive', 'alive _custodyTarget': '_patientAlive', 'alive _provider': '_alive', 'alive _p': '_patientAlive',
        'local _medic': 'true', 'local _m': 'true', 'local _patient': 'true', 'local _p': 'true',
        'local _viewer': 'true',
        'owner _medic': '_ownerNum',
        'vest _patient': '""', 'objectParent _medic': 'objNull', 'objectParent _patient': 'objNull', 'objectParent _p': 'objNull',
        '_patient distance2D _medic': '_distance', '_medic distance _patient': '_distance',
        'stance _medic': '"CROUCH"', 'stance _patient': '"PRONE"', 'stance _p': '"PRONE"',
        'animationState _patient': '"unconscious"', 'lifeState _p': '"DEAD"',
        'currentWeapon _medic': '""',
        'closeDialog 0;': '_dialog = false;', 'hasInterface': 'true', 'isServer': 'true',
        'findDisplay 46': 'objNull', 'displayNull': 'objNull', 'controlNull': 'objNull',
        'name _patient': '"Test Patient"', 'netId _patient': '"casualty"', 'clientOwner': '7',
        'toLowerANSI': 'toLower', 'diag_tickTime': '_nowTime', 'vest _p': '""',
        'addMissionEventHandler ["HandleDisconnect",': '_disconnect = (["HandleDisconnect",',
    }.items():
        # Match command/identifier boundaries on both sides. In particular,
        # `stance _p` must not match the tail of `_m distance _p`.
        s = re.sub(r'(?<!\w)' + re.escape(old) + (r'\b' if old[-1].isalnum() else ''), lambda _: new, s)
    s = re.sub(r'\bobjNull\s*,\s*\[objNull\]', 'objNull, [profileNamespace]', s)
    # Objects are namespace stand-ins here. This SQF-VM returns nil for missing
    # typed-object param values instead of Arma's objNull fallback; adapt only
    # that engine type boundary, preserving the actual default and lease logic.
    s = re.sub(r'(\bparam\s*\[\s*\d+\s*,\s*objNull)\s*,\s*\[(?:objNull|profileNamespace)\](\s*\])', r'\1\2', s)
    s = s.replace('ACME_CS_sessions getOrDefault', 'ACME_CS_sessions getVariable')
    s = s.replace('ACME_CS_sessions set ', 'ACME_CS_sessions setVariable ')
    s = re.sub(r'\bisNull (\(uiNamespace getVariable \[[^\n]*?\]\))', r'(\1 isEqualTo objNull)', s)
    s = re.sub(r'\bisNull (_\w+)', r'(\1 isEqualTo objNull)', s)
    s = re.sub(r'"ACM_[^"]+" cut(?:Rsc|Text) \[[^;]*;', '', s)
    s = re.sub(r'private (_ctrl\w+) = _display displayCtrl \w+;', r'private \1 = objNull;', s)
    s = re.sub(r'_ctrl\w+ ctrlSetText [^;]*;', '', s)
    s = s.replace('_medic setUnitPos "AUTO";', '_stanceFreed = true;')
    # Explicit native animation-speed boundary; generation and scheduling code still executes.
    s = re.sub(r'_\w+ setAnimSpeedCoef ([^;]+);', r'_testAnimationSpeed = (\1);', s)
    s = re.sub(r'getAnimSpeedCoef _\w+', '_testAnimationSpeed', s)
    s = s.replace('finite _rate', 'true').replace('finite _visiblePhase', 'true')
    s = re.sub(r'\bdialog\b', '_dialog', s)
    s = s.replace('    false\n}];', '    false\n}] select 1);')
    # ... and one that is registered inside an `if (isServer)`
    s = re.sub(r'(_disconnect = \(\["HandleDisconnect",(?:(?!_disconnect = \().)*?\n([ \t]+)[ ]{4}false\n\2\}\]);', r'\1 select 1);', s, flags=re.S)
    return namespace_public_arguments(s)


PREAMBLE = r'''
private _ok = true;
private _medic = uiNamespace;
private _patient = profileNamespace;
private _alive = true;
private _patientAlive = true;
private _unconscious = false;
// Extracted native-animation excerpts in historical tests represent non-dressing procedures.
// Full native treatment computes its own local predicate from the actual class/body part.
private _torsoDressing = false;
private _ownerNum = 7;
private _distance = 1;
private _dialog = false;
private _stanceFreed = false;
private _testAnimationSpeed = 1;
ACME_fnc_choreographyRate = {1.5};
// Retained lifecycle fixtures already provide a completed native holster. B290 separately executes
// logical/visible empty-hands readiness and busy/timeout/cancellation cases at this engine boundary.
ACME_fnc_medicAnimationReady = {true};
private _moves = [];
private _removed = [];
private _keys = [];
private _handlers = [];
private _waits = [];
private _events = [];
private _disconnect = {};
private _track = {};
private _nowTime = 10;
CBA_missionTime = 10;
ACE_player = _medic;
ACME_fnc_controlledProvider = {ACE_player};
// Historical feature fixtures supply a valid native panel; B288 executes the
// complete captured-device predicate and invalidation cases separately.
ACME_fnc_ventPanelContext = {true};
ACME_fnc_ivStartKitStock = {[]};
ACME_fnc_ivStartKitUnpack = {objNull};
ACME_fnc_ivInteractionValid = {true};
// Two in one place as far as vehicles go; test_same_cabin_20261224 runs the real rule.
ACME_fnc_sameCabin = {true};
ace_medical_gui_maxDistance = 3;
ACM_core_ContinuousAction_Active = false;
private _check = {if !(_this select 0) then {_ok = false; diag_log ("MENU_FIX_FAIL " + (_this select 1));};};
CBA_fnc_addKeyHandler = {private _id = format ["key%1",count _keys]; _keys pushBack [_id,_this select 2]; _id};
CBA_fnc_removeKeyHandler = {_removed pushBack (_this select 0);};
CBA_fnc_addPerFrameHandler = {_handlers pushBack [_this select 0,_this select 2,true]; count _handlers - 1};
CBA_fnc_removePerFrameHandler = {(_handlers select (_this select 0)) set [2,false];};
CBA_fnc_waitAndExecute = {_waits pushBack [_this select 0,_this select 1];};
CBA_fnc_waitUntilAndExecute = {_waits pushBack [_this select 1,_this select 2,_this select 0,_this param [4,{}]];};
CBA_fnc_addEventHandler = {_track = _this select 1;};
CBA_fnc_serverEvent = {_events pushBack _this; (_this select 1) call _track;};
CBA_fnc_targetEvent = {_events pushBack _this;};
CBA_fnc_ownerEvent = {_events pushBack _this;};
CBA_fnc_localEvent = {};
CBA_fnc_globalEvent = {};
ace_common_fnc_doAnimation = {_moves pushBack (_this select 1);};
ace_common_fnc_displayTextStructured = {};
ace_common_fnc_getName = {"Provider"};
ace_common_fnc_isBeingDragged = {false};
ace_common_fnc_isBeingCarried = {false};
ace_medical_treatment_fnc_addToLog = {};
ace_interaction_fnc_showMouseHint = {};
ACME_fnc_chestSealGenHoles = {};
ACME_fnc_chestSealActualSide = {_actualSide};
ACME_fnc_chestSealRoll = {};
ACME_fnc_ownerDispatch = {_events pushBack _this;};
ACME_fnc_procedureAllowed = {true};
ACME_fnc_ecgJostleRequest = {};
private _tick = {private _id = ACM_core_ContinuousAction_PFH; if (_id < 0) exitWith {}; private _h = _handlers select _id; if (_h select 2) then {[_h select 1,_id] call (_h select 0);};};
'''


# These historical fixtures contain no removed carrier. Execute the production
# custody reader/debit early-exit rather than silently replacing the new boundary.
PREAMBLE += "\nACME_fnc_carrierInventoryGet={" + adapt(read('carrierInventoryGet')) + "};"
PREAMBLE += "\nACME_fnc_carrierSupplyTake={" + adapt(read('carrierSupplyTake')) + "};"
# Default engine-clock adapter; suites with independent server clocks override
# this helper with that same clock while retaining the production decisions.
PREAMBLE += "\nACME_fnc_chestAccessLeaseRetire={" + adapt(read('chestAccessLeaseRetire').replace('objNull, [objNull]', 'objNull').replace('serverTime', 'CBA_missionTime')) + "};"


# Shared new dependencies run as production SQF, not constant-return stubs.
# ventMaskSelected is a read-only settings predicate with no engine operations.
PREAMBLE += "\nACME_fnc_ventMaskSelected={" + adapt(read('ventMaskSelected')) + "};"
PREAMBLE += "\nACME_fnc_ventRecoveryNear={" + adapt(read('ventRecoveryNear')) + "};"
PREAMBLE += "\nACME_fnc_ventSyncMask={" + adapt(read('ventSyncMask')) + "};"
PREAMBLE += "\nACME_fnc_ventDeviceFields={" + adapt(read('ventDeviceFields')) + "};"
PREAMBLE += "\nACME_fnc_ventDialsSettle={" + adapt(read('ventDialsSettle')) + "};"


PREAMBLE += "\nACME_fnc_stethoscopePressureRelease={" + adapt(read("stethoscopePressureRelease")) + "};"

# B226 pure production dependencies used by full treatment/IV code in historical fixtures.
PREAMBLE += "\nACME_fnc_isTorsoBandage={" + adapt(read("isTorsoBandage")) + "};"
PREAMBLE += "\nACME_fnc_yBagReplaceEmpty={" + adapt(read("yBagReplaceEmpty")) + "};"


PREAMBLE += "\nACME_fnc_bloodSpoiledClass={" + adapt(read("bloodSpoiledClass")) + "};"
for _blood_dependency in ("clinicalClock", "bloodTiming", "bloodWarmLimit", "bloodUseClock", "bloodUseRow", "bloodUseSeed", "bloodRecipientKey", "usedBloodRecipient"):
    _blood_source = adapt(read(_blood_dependency)).replace('serverTime','_nowTime')
    # VM has no finite command; its fixture scalars are ordinary finite values.
    _blood_source = re.sub(r'\bfinite (_\w+)', r'(\1 isEqualType 0)', _blood_source)
    _blood_source = re.sub(r'\bfinite (\([^()]*\))', r'(\1 isEqualType 0)', _blood_source)
    _blood_source = _blood_source.replace('_out select [12]', '_out select [12,count _out]')
    PREAMBLE += f'\nACME_fnc_{_blood_dependency}={{' + _blood_source + '};'
PREAMBLE += "\nACME_fnc_freshBloodResolve={[]};"
# Inject the engine hash-map primitive for fixtures using the automatic Y warmer.
_y_auto = adapt(read("yAutoWarmer"))
for _receiver, _key, _default in (("_warmers", "_key", "false"), ("_bagMap", "_partKey", "[]")):
    _y_auto = _y_auto.replace(f"{_receiver} getOrDefault [{_key},{_default}]",
        f"(if ({_key} in {_receiver}) then {{{_receiver} get {_key}}} else {{{_default}}})")
PREAMBLE += '\nACME_fnc_isYLineAccess={false};ACME_fnc_yAutoWarmer={' + _y_auto + '};'


# The scene blur behind the transfusion menu is an engine post-process with no SQF-VM equivalent.
PREAMBLE += "ACME_fnc_transfusionGlass={};"
# Pure slot math for the in-place card action menus, used by the card renderer and the layout.
PREAMBLE += "ACME_fnc_transfusionMenuSlots={" + adapt(read("transfusionMenuSlots")) + "};"
PREAMBLE += "ACME_fnc_transfusionCardWindow={" + adapt(read("transfusionCardWindow")) + "};"

GROUND_CONTACT_SOURCE = adapt(read('patientInteractionContact'))
GROUND_CONTACT_SOURCE = re.sub(r'\bfinite (_\w+)',r'(\1 isEqualType 0)',GROUND_CONTACT_SOURCE)
PREAMBLE += 'ACME_fnc_patientInteractionDistance={'+adapt(read('patientInteractionDistance'))+'};'
PREAMBLE += 'ACME_fnc_flightAirframe={objNull};ACME_fnc_patientInteractionContact={'+GROUND_CONTACT_SOURCE+'};'


# New read-only aspiration authority is executed by retained production paths.
# Delayed import inside execute avoids the fixture module's intentional import of this adapter.

def vm_fallbacks(code):
    """Engine commands this SQF-VM build does not implement, where a test left them in.

    Applied to the finished case, after every test's own substitutions, so a test that models one of these
    (an attachment, a mouse position) keeps its model. What is left gets the neutral engine answer: nothing is
    attached, the game window has focus, a string table key stands for its text.
    """
    code = re.sub(r'\blocalize\s+(?=["(_])', '', code)
    code = re.sub(r'\battachedTo\s+_\w+', 'objNull', code)
    code = re.sub(r'\bisGameFocused\b', 'true', code)
    code = re.sub(r'\bgetMousePosition\b', '[0.5, 0.5]', code)
    code = re.sub(r'\beyePos\s+_\w+', '[0, 0, 0]', code)
    code = re.sub(r'\bhashValue\b', 'str', code)
    # The stand-in units are namespaces: they are people (and nothing else), and they are players, so nothing
    # written for an AI casualty with nobody near (B407) applies unless a test sets that up itself.
    code = re.sub(r'\b(_\w+|ACE_player|player) isKindOf ("[^"]+")', r'(\2 in ["CAManBase","Man"])', code)
    code = re.sub(r'\bisPlayer\s+_\w+', 'true', code)
    # A display's control list (v1.4.1.2 Dismantle Set confirm hooks): the stand-in displays have no native controls.
    code = re.sub(r'\ballControls\s+_\w+', '[]', code)
    return hashmap_defaults(code)


VM_GET_OR_DEFAULT = 'ACME_vm_getOrDefault = {params ["_m", "_k", "_d"]; if (_k in _m) then {_m get _k} else {_d}};\n'


def hashmap_defaults(code):
    """`map getOrDefault [key, default]` through `get`, which this SQF-VM build has.

    Handles a variable or a parenthesised expression on the left; anything else is left as it is.
    """
    pairs = {')': '(', ']': '['}
    for match in reversed(list(re.finditer(r'\bgetOrDefault\b', code))):
        end = match.end()
        while code[end].isspace():
            end += 1
        if code[end] != '[':
            continue
        depth, stop = 1, end + 1
        while depth and stop < len(code):
            depth += {'[': 1, ']': -1}.get(code[stop], 0)
            stop += 1
        start = match.start()
        while start and code[start - 1].isspace():
            start -= 1
        if start and code[start - 1] == ')':
            depth, start = 1, start - 1
            while depth and start:
                start -= 1
                depth += {')': 1, '(': -1}.get(code[start], 0)
        else:
            left = re.search(r'\w+$', code[:start])
            if not left:
                continue
            start = left.start()
        if depth:
            continue
        receiver = code[start:match.start()].strip()
        code = f'{code[:start]}([{receiver}] + {code[end:stop]} call ACME_vm_getOrDefault){code[stop:]}'
    return code


MACRO_HEADERS = ('include/z/ace/addons/medical_engine/script_macros_medical.hpp', 'addons/main/script_macros.hpp')


def expand_macros(text, names):
    """Expand the named #define macros of the shipped headers, so that no fixture keeps its own copy of a threshold.

    Only one-line macros. The second header redefines some of the first one's, as it does in the mod.
    """
    defines = {}
    for header in MACRO_HEADERS:
        for name, params, body in re.findall(r'^#define[ \t]+(\w+)(?:\(([^)\n]*)\))?[ \t]+([^\n]+?)[ \t]*$',
                                             re.sub(r'//[^\n]*', '', (ROOT / header).read_text()), re.M):
            defines[name] = ([p.strip() for p in params.split(',')] if params else [], body)
    for _ in names:  # a macro can name another one
        for name in names:
            params, body = defines[name]
            call = r'\b' + name + (r'\(' + r',\s*'.join([r'([^(),]+)'] * len(params)) + r'\)' if params else r'\b')
            text = re.sub(call, lambda m: re.sub(r'\w+', lambda w: m[params.index(w[0]) + 1].strip()
                                                if w[0] in params else w[0], body), text)
    assert not re.search(r'\b(?:' + '|'.join(names) + r')\b', text), 'macro left in the fixture'
    return text


def arrest_map():
    """The real MAP the low-pressure arrest checks compare (blood-loss arrest settings, v1.4.1.2)."""
    source = (ROOT / 'addons/circulation/functions/fnc_arrestMAP.sqf').read_text()
    return adapt(expand_macros(source, ('ACM_CUSTOM_BLOOD_LOSS_ARREST', 'ACM_BLOOD_LOSS_CHANCE', 'ACM_BLOOD_LOSS_THRESHOLD',
                                        'GET_BLOOD_VOLUME', 'VAR_BLOOD_VOL', 'DEFAULT_BLOOD_VOLUME',
                                        'BLOOD_VOLUME_CLASS_3_HEMORRHAGE', 'GET_MAP')), 'circulation')


def execute(code):
    vm = os.environ.get('SQFVM') or shutil.which('sqfvm')
    if not vm:
        pytest.skip('SQF-VM required')
    # A complete production bridge can exceed both Windows and Linux argument limits.
    # A temporary input file preserves every source byte without truncation or weakening assertions.
    with tempfile.TemporaryDirectory(prefix="acme-sqf-test-") as directory:
        source_path = Path(directory) / "case.sqf"
        from b282_aspiration_fixture import definitions as aspiration_definitions
        resource_dependencies = ""
        if "ACME_fnc_resourceReturnProducts" in code or "ACME_fnc_resourceReturnSource" in code or "ACME_fnc_resourceReturnReceive" in code:
            from b288_resource_return_fixture import definitions as resource_definitions
            resource_dependencies = resource_definitions()
        if "ACME_fnc_tbiStateRead" in code and "ACME_fnc_tbiStateRead=" not in code:
            resource_dependencies += "\nACME_fnc_tbiStateRead={" + adapt(read("tbiStateRead")) + "};"
        # B407 worker scheduler: every registered patient is due in every tick unless a test schedules itself
        # (the scheduler has its own tests, test_b407_worker_scheduler).
        # reconcileProviderContinuousPose (B418) recovers a provider stuck in a treatment pose nobody owns; the
        # stand-in providers hold no pose, so there is nothing to recover unless a test supplies its own.
        # aedAdopt goes on with a LifePak's readings on a new owner (v1.4.1.2): no LifePak on them either.
        for scheduler, passthrough in (("sliceDue", "{call (_this select 3)}"), ("sliceRun", "{call (_this select 1)}"),
                                       ("reconcileProviderContinuousPose", "{false}"), ("aedAdopt", "{false}")):
            if f"ACME_fnc_{scheduler}" in code and not re.search(rf"ACME_fnc_{scheduler}\s*=", code):
                resource_dependencies += f"\nACME_fnc_{scheduler}={passthrough};"
        for helper in ("rememberTransfusionReceipt", "oxygenTankFamily", "oxygenTankTypes", "debugEnabled", "bvmVentilating", "clinicalEpoch",
                       "providerStoreItem", "preparedDismantleParts", "breathingQuality", "respirationRate", "manualPlateCarrierOnFeet"):
            # breathingQuality counts with respirationRate, which asks whether he is bagged: a test that uses the words
            # gets the real rate rules with them.
            wanted = helper in ("respirationRate", "bvmVentilating") and "ACME_fnc_breathingQuality" in code
            if f"ACME_fnc_{helper}" in code or wanted:
                # The VM has no finite command; the fixtures only use ordinary numbers.
                helper_source = re.sub(r'\bfinite (_\w+)', r'(\1 isEqualType 0)', adapt(read(helper)))
                resource_dependencies += f"\nACME_fnc_{helper}={{" + helper_source + "};"
        # What takes the hands of a medic (v1.4.1.2). The stand-in medic is a namespace, on this machine and alive, with no
        # window open; giving the stance back does nothing here unless a test supplies its own.
        for helper in ("providerManeuver", "bothHandsCare"):
            if f"ACME_fnc_{helper}" in code and not re.search(rf"ACME_fnc_{helper}\s*=", code):
                helper_source = read(helper)
                for old, new in (("!local _medic", "false"), ("alive _medic", "true"), ("findDisplay (_x select 0)", "displayNull")):
                    helper_source = helper_source.replace(old, new)
                resource_dependencies += f"\nACME_fnc_{helper}={{" + adapt(helper_source) + "};"
        if "ACME_fnc_providerStanceFree" in code and not re.search(r"ACME_fnc_providerStanceFree\s*=", code):
            resource_dependencies += "\nACME_fnc_providerStanceFree={false};"
        if "ACM_circulation_fnc_arrestMAP" in code and not re.search(r"ACM_circulation_fnc_arrestMAP\s*=", code):
            resource_dependencies += "\nACM_circulation_fnc_arrestMAP={" + arrest_map() + "};"
        # ivPreparedContents reads bag pictures from config for the prepared-set list; the VM has no config
        # and the pictures are presentation only, so a set shows no pictures unless a test supplies its own.
        if "ACME_fnc_ivPreparedContents" in code and not re.search(r"ACME_fnc_ivPreparedContents\s*=", code):
            resource_dependencies += "\nACME_fnc_ivPreparedContents={[]};"
        source_path.write_text(VM_GET_OR_DEFAULT + vm_fallbacks(PREAMBLE + aspiration_definitions() + resource_dependencies + code) + '\ndiag_log (if (_ok) then {"MENU_FIX_OK"} else {"MENU_FIX_FAIL"});', encoding="utf-8")
        result = subprocess.run([vm, '--automated', '--suppress-welcome', '--no-execute-print', '--no-work-print', '--input-sqf', str(source_path)], capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and '[ERR]' not in output and '[FAT]' not in output, output
    assert 'MENU_FIX_OK' in output and 'MENU_FIX_FAIL' not in output, output


def core(name):
    source = (ROOT / 'addons/core/functions' / f'fnc_{name}.sqf').read_text()
    if name == 'beginContinuousAction':
        # Native graph state is an engine boundary; this fixture already fixes stance to CROUCH.
        # The B212 native-provider suite supplies independent prone/UNDEFINED graph-state inputs.
        source = source.replace('animationState _medic', '"amovpknlmstpsnonwnondnon"')
        # SQF-VM keeps a nil key on the namespace standing in for the medic.
        # Arma deletes it, so the next hold reads the supplied default. Keep
        # the real timer comparison and one-shot clear in the code under test.
        source = source.replace(
            '_medic getVariable ["ACME_standEntryUntil", -1]',
            'if (isNil {_medic getVariable "ACME_standEntryUntil"}) then {-1} '
            'else {_medic getVariable "ACME_standEntryUntil"}',
        )
    return adapt(source)


def test_engine_adapter_does_not_replace_command_suffixes():
    source = '_m distance _p; stance _p; _patient distance2D _medic; mydiag_tickTime; diag_tickTime;'
    assert adapt(source) == '_m distance _p; "PRONE"; _distance; mydiag_tickTime; _nowTime;'


def test_shared_arrest_map_is_the_real_one():
    execute('''
        private _map = {[_patient,_this] call ACM_circulation_fnc_arrestMAP};
        ACME_fnc_bpCompute = {if (_this select 4) then {[80,120]} else {[0,0]}};
        _patient setVariable ["ace_medical_bloodVolume",3];
        [(14 call _map) == 14,"default settings changed the stock MAP"] call _check;
        ACM_circulation_bloodLossArrestChance = 0;
        [(14 call _map) == 55 && {(60 call _map) == 60},"custom settings still count the blood loss"] call _check;
        _patient setVariable ["ace_medical_bloodVolume",4.2];
        [(14 call _map) == 14,"another cause of a low pressure hidden"] call _check;
    ''')


def test_shared_breathing_quality_and_carrier_checks_are_the_real_ones():
    execute('''
        ACM_airway_fnc_getAirwayState = {1}; ACM_breathing_fnc_getBreathingState = {1};
        _patient setVariable ["ACM_airway_AirwayReflex_State",true];
        _patient setVariable ["ACM_breathing_RespirationRate",30];
        [([_patient] call ACME_fnc_breathingQuality) isEqualTo ["STR_ACM_Breathing_CheckBreathing_Rapid","STR_ACM_Breathing_CheckBreathing_Rapid_Short"],"wrong quality"] call _check;
        // The stand-in casualty lies prone, so he does not pick his plate carrier up.
        [([_patient] call ACME_fnc_manualPlateCarrierOnFeet) isEqualTo false,"prone casualty is on his feet"] call _check;
    ''')


def test_three_chest_viewers_join_and_leave_independently():
    execute('private _session = {' + adapt(read('chestSealSession')) + '};' + '''
        ACME_CS_sessions = missionNamespace;
        {[_patient,_x select 0,"join",_x select 1] call _session;} forEach [["one","a"],["two","b"],["three","c"]];
        [count ((ACME_CS_sessions getVariable "casualty") select 1) == 3,"third viewer lost"] call _check;
        [_patient,"two","leave","b"] call _session;
        [(((ACME_CS_sessions getVariable "casualty") select 1) apply {_x select 0}) isEqualTo ["one","three"],"another viewer removed"] call _check;
        [_patient,"two","join","new"] call _session;
        [_patient,"two","leave","b"] call _session;
        [count ((ACME_CS_sessions getVariable "casualty") select 1) == 3,"old leave removed replacement"] call _check;
    ''')


def test_duplicate_open_attempts_share_one_pending_request():
    # Exercise the current owned pending PFH; native panel creation remains an engine boundary.
    from test_chest_entry_timing import setup
    execute(setup() + '''
        [_medic,_patient,"body"] call ACME_fnc_chestSealOpen;
        private _token = uiNamespace getVariable "ACME_CS_SessionToken";
        private _pending = uiNamespace getVariable ["ACME_CS_EntryPFH",-1];
        [_medic,_patient,"body"] call ACME_fnc_chestSealOpen;
        [count _handlers == 1 && {count _capturedKeys==2},"duplicate open queued"] call _check;
        [(uiNamespace getVariable "ACME_CS_SessionToken") == _token,"pending token overwritten"] call _check;
        uiNamespace setVariable ["ACME_CS_SessionToken","replacement"];
        [_pending] call _poseTick;
        [count _opened == 0 && {_pending in _removed},"old callback opened replacement"] call _check;
    ''')


@pytest.mark.parametrize('elapsed', [0, .016, .1])
def test_drag_retains_resistance_with_duplicate_timestamp(elapsed):
    s = read('chestSealTick')
    s = s[s.index('private _now = diag_tickTime;'):s.index('_py = _py + (_lagY * _f);') + len('_py = _py + (_lagY * _f);')]
    execute('''
        private _mx = 1; private _my = 1; private _bh = 1;
        private _isFiniteNumber = {(_this select 0) isEqualType 0};
        private _resetDragFrame = {};
        uiNamespace setVariable ["ACME_CS_DragLast",10];
        uiNamespace setVariable ["ACME_CS_DragPt",[0,0]];
    ''' + f'_nowTime = 10 + {elapsed};' + adapt(s) + '''
        [_px < 0.3 && {_py < 0.3},"resistance bypassed"] call _check;
    ''' + ('[_px == 0 && {_py == 0},"zero-time update moved finger"] call _check;' if elapsed == 0 else '[_px > 0,"finger failed to move"] call _check;'))


def test_last_viewer_restore_cannot_clear_reopened_workspace():
    execute('private _begin = {' + adapt(read('chestSealPatientBegin').replace('serverTime', 'CBA_missionTime')) + '}; private _end = {' + adapt(read('chestSealPatientEnd').replace('serverTime', 'CBA_missionTime')) + '};' + '''
        ACME_fnc_chestSealCanPhysicalRoll = {false};
        private _acquires=0;
        ACME_fnc_chestAccessVestAcquire = {_acquires=_acquires+1;};
        _patient setVariable ["ACME_CS_ProcedureActive",true];
        _patient setVariable ["ACME_CS_PreProcedureState",["front",false,false,false,""]];
        _patient setVariable ["ACME_CS_ProcedureGeneration",1];
        _patient setVariable ["ACME_CS_ProcedureTokens",["first","second","third"]];
        [_patient,"second"] call _end;
        [(_patient getVariable "ACME_CS_ProcedureTokens") isEqualTo ["first","third"],"other viewers released"] call _check;
        [_patient,"third"] call _end;
        private _actualSide = "front";
        _patient setVariable ["ACME_CS_vestBusy","park:existing"];
        [_patient,"first"] call _end;
        [count _waits == 1,"last viewer did not schedule restore"] call _check;
        [_patient,"new"] call _begin;
        [_acquires==1 && {count _waits==2},"reopened workspace did not restart preparation"] call _check;
        private _w = _waits select 0;
        (_w select 1) call (_w select 0);
        [_patient getVariable "ACME_CS_ProcedureActive","old restore ended new workspace"] call _check;
        [(_patient getVariable "ACME_CS_PreProcedureState") isEqualTo ["front",false,false,false,""],"new viewer lost original restore state"] call _check;
    ''')


def test_final_corpse_viewer_restores_workspace_without_rolling_body():
    execute('private _end = {' + adapt(read('chestSealPatientEnd').replace('serverTime', 'CBA_missionTime')) + '};' + '''
        private _actualSide = "front";
        _patientAlive = false;
        _patient setVariable ["ACME_CS_ProcedureActive",true];
        _patient setVariable ["ACME_CS_ProcedureGeneration",1];
        _patient setVariable ["ACME_CS_ProcedureTokens",["last"]];
        [_patient,"last"] call _end;
        [!(_patient getVariable "ACME_CS_ProcedureActive"),"corpse workspace stranded"] call _check;
        [count _waits == 0,"corpse rolled"] call _check;
    ''')


def hold_setup(runtime=False):
    s = 'ACM_core_fnc_continuousHoldRelease = {' + core('continuousHoldRelease') + '};\n'
    if runtime:
        s += core('registerContinuousRuntime')
    s += 'ACME_fnc_animSpeedRelease = {' + adapt(read('animSpeedRelease')) + '};\nif (isNil "CBA_fnc_remoteEvent") then {CBA_fnc_remoteEvent = {};}; if (isNil "ACME_fnc_providerAnimSpeedOwned") then {ACME_fnc_providerAnimSpeedOwned = {false};};\n'
    s += 'ACM_core_fnc_beginContinuousAction = {' + core('beginContinuousAction') + '};\n'
    s += 'private _start = {' + adapt((ROOT / 'addons/airway/functions/fnc_beginHeadTiltChinLift.sqf').read_text(), 'airway') + '};\n'
    return s


@pytest.mark.parametrize('ending', ['ACM_core_ContinuousAction_Active = false;', '_alive = false;', '_unconscious = true;', 'ACE_player = missionNamespace;'])
def test_head_tilt_cancels_with_string_handlers_on_stop_death_and_respawn(ending):
    execute(hold_setup() + '''
        [_medic,_patient] call _start;
        [_patient getVariable "ACM_airway_HeadTilt_State","head tilt did not start"] call _check;
    ''' + ending + '''
        call _tick;
        [!ACM_core_ContinuousAction_Active,"global gate stranded"] call _check;
        [!(_patient getVariable "ACM_airway_HeadTilt_State"),"patient hold stranded"] call _check;
        [count _removed == 2,"string key cleanup failed"] call _check;
    ''')


def test_standing_entry_is_consumed_once_before_another_hold():
    execute(hold_setup() + '''
        _medic setVariable ["ACME_standEntryUntil", CBA_missionTime + 1];
        [_medic,_patient] call _start;
        [ACM_core_ContinuousAction_Active && {_moves isEqualTo []},"standing entry knelt"] call _check;
        [isNil {_medic getVariable "ACME_standEntryUntil"},"entry marker retained"] call _check;
        ACM_core_ContinuousAction_Active = false; call _tick;
        _moves = [];
        [_medic,_patient] call _start;
        [_moves isEqualTo ["ACM_GenericContinuous"],"next hold lost normal crouch"] call _check;
        ACM_core_ContinuousAction_Active = false; call _tick;
        [!(_patient getVariable "ACM_airway_HeadTilt_State"),"second hold stranded"] call _check;
    ''')


def test_patient_death_keeps_head_tilt_usable_and_releasable():
    execute(hold_setup() + '''
        [_medic,_patient] call _start;
        _patientAlive = false; call _tick;
        [ACM_core_ContinuousAction_Active,"patient death broke manual hold"] call _check;
        ACM_core_ContinuousAction_Active = false; call _tick;
        [!(_patient getVariable "ACM_airway_HeadTilt_State") && {_stanceFreed},"corpse release failed"] call _check;
        [_medic,_patient] call _start;
        [ACM_core_ContinuousAction_Active,"could not restart on corpse"] call _check;
    ''')


@pytest.mark.parametrize('ending', ['_alive = false;', '_ownerNum = 9;', 'CBA_missionTime = 30;', '[_medic] call _disconnect;'])
def test_abandoned_head_tilt_is_released_by_server(ending):
    execute(hold_setup(True) + '''
        [_medic,_patient] call _start;
        [[],0] call ((_handlers select 0) select 0);
        CBA_missionTime = 14;
    ''' + ending + '''
        private _watchdog = _handlers select 0;
        [[],0] call (_watchdog select 0);
        [!(_patient getVariable "ACM_airway_HeadTilt_State"),"server retained abandoned hold"] call _check;
        call _tick; call _tick;
        [!ACM_core_ContinuousAction_Active,"client did not observe server release"] call _check;
    ''')


def test_old_hold_cleanup_preserves_replacement_and_recovery_position():
    execute('ACM_core_fnc_continuousHoldRelease = {' + core('continuousHoldRelease') + '};' + '''
        _patient setVariable ["ACM_airway_HeadTilt_State",true];
        _patient setVariable ["ACM_airway_HeadTilt_State_Session",[_medic,2]];
        [_medic,_patient,1,"ACM_airway_HeadTilt_State"] call ACM_core_fnc_continuousHoldRelease;
        [_patient getVariable "ACM_airway_HeadTilt_State","old cleanup cleared new hold"] call _check;
        _patient setVariable ["ACM_airway_RecoveryPosition_State",true];
        [_medic,_patient,2,"ACM_airway_HeadTilt_State"] call ACM_core_fnc_continuousHoldRelease;
        [_patient getVariable "ACM_airway_HeadTilt_State","recovery head tilt erased"] call _check;
        [(_patient getVariable "ACM_airway_HeadTilt_State_Session") isEqualTo [],"manual reservation retained"] call _check;
    ''')


@pytest.mark.parametrize('dead', [False, True])
def test_connected_vent_panel_opens_on_alive_or_dead_patient(dead):
    execute('private _open = {' + adapt(read('ventPanelOpen')) + '};' + f'_patientAlive = {str(not dead).lower()};' + '''
        _patient setVariable ["ACME_vent_onPatient",true];
        _patient setVariable ["ACME_vent_custodyId","device-1"];
        _patient setVariable ["ACME_vent_configured",true];
        _patient setVariable ["ACME_vent_powerOn",true];
        _patient setVariable ["ACME_vent_hasBooted",true];
        [_patient] call _open;
        [count _waits == 1,"device view rejected"] call _check;
        [(uiNamespace getVariable "ACME_vent_target") isEqualTo _patient,"panel rebound to provider"] call _check;
        [!(uiNamespace getVariable "ACME_vent_presetMode"),"corpse changed panel to presets"] call _check;
        [!(_patient getVariable ["ACME_vent_recovering",false]),"view changed custody"] call _check;
        [_patient] call _open;
        [count _waits == 1,"duplicate vent open queued"] call _check;
    ''')


def test_vent_recovery_gate_requires_an_actual_recovery():
    execute('private _open = {' + adapt(read('ventPanelOpen')) + '};' + '''
        _patient setVariable ["ACME_vent_onPatient",true];
        _patient setVariable ["ACME_vent_recovering",true];
        [_patient] call _open;
        [count _waits == 0,"actual recovery ignored"] call _check;
    ''')


@pytest.mark.parametrize('name,key', [('chestSealClose','ACME_CS_DLG'), ('ventPanelClose','ACME_vent_dlg')])
def test_late_panel_unload_cannot_clear_current_panel(name, key):
    execute('private _close = {' + adapt(read(name)) + '};' + f'''
        uiNamespace setVariable ["{key}",missionNamespace];
        uiNamespace setVariable ["ACME_CS_SessionToken","new-token"];
        uiNamespace setVariable ["ACME_vent_openSerial",8];
        [profileNamespace] call _close;
        [(uiNamespace getVariable "{key}") isEqualTo missionNamespace,"new panel closed"] call _check;
        [(uiNamespace getVariable "ACME_CS_SessionToken") == "new-token","new workspace released"] call _check;
        [(uiNamespace getVariable "ACME_vent_openSerial") == 8,"new open cancelled"] call _check;
    ''')


@pytest.mark.parametrize('name,boundary', [('ventPanelTick','// Refresh a visible panel'), ('ventPanelNavClick','playSound "ACME_VentClick";')])
def test_dead_patient_stays_accessible_after_panel_is_open(name, boundary):
    s = read(name).split(boundary)[0]
    execute('''
        ACME_fnc_ventFlipKeyHint = {};
        private _allowed = false;
        missionNamespace setVariable ["ACME_vent_viewer",_medic];
        uiNamespace setVariable ["ACME_vent_dlg",missionNamespace];
        uiNamespace setVariable ["ACME_vent_target",_patient];
        uiNamespace setVariable ["ACME_vent_powered",true];
        _patient setVariable ["ACME_vent_onPatient",true];
        _patientAlive = false;
    ''' + 'private _gate = {' + adapt(s) + '_allowed = true;}; ["home"] call _gate;' + '''
        [_allowed,"death closed or disabled device panel"] call _check;
    ''')


def test_heartbeat_expiry_uses_server_receive_time():
    execute(hold_setup(True) + '''
        [_medic,_patient] call _start;
        _medic setVariable ["ACM_core_ContinuousAction_LastSeen",-500];
        [[],0] call ((_handlers select 0) select 0);
        CBA_missionTime = 14;
        [[],0] call ((_handlers select 0) select 0);
        [_patient getVariable "ACM_airway_HeadTilt_State","client clock offset expired active hold"] call _check;
    ''')


def test_repeated_pulse_start_removes_string_escape_handler():
    s = (ROOT / 'addons/circulation/functions/fnc_feelPulse.sqf').read_text().split('private _oldMain')[0]
    execute('private _start = {' + adapt(s) + '};' + '''
        uiNamespace setVariable ["ACME_PulseEscKey","old-pulse-key"];
        [_medic,_patient,"head"] call _start;
        ["old-pulse-key" in _removed,"pulse startup aborted on string id"] call _check;
    ''')


def test_stethoscope_start_removes_previous_continuous_action_string_handlers():
    s = read('beginStethoscopeAction').split('if (dialog)')[0]
    execute('private _start = {' + adapt(s) + '};' + '''
        ACM_core_ContinuousAction_OpenMedicalMenu_ID = "old-open-key";
        ACM_core_ContinuousAction_Cancel_EscapeID = "old-escape-key";
        [[_medic,_patient,"head"],{},{},{}] call _start;
        [_removed isEqualTo ["old-open-key","old-escape-key"],"scope startup aborted on string id"] call _check;
    ''')


def test_carry_assist_releases_after_provider_death():
    execute('ACM_core_fnc_continuousHoldRelease = {' + core('continuousHoldRelease') + '}; ACM_core_fnc_beginContinuousAction = {' + core('beginContinuousAction') + '}; private _start = {' + core('beginCarryAssist') + '};' + '''
        [_medic,_patient] call _start;
        [_patient getVariable "ACM_core_CarryAssist_State","carry assist failed to start"] call _check;
        _alive = false; call _tick;
        [!(_patient getVariable "ACM_core_CarryAssist_State"),"carry assist stranded after provider death"] call _check;
        [!ACM_core_ContinuousAction_Active && {count _removed == 2},"carry assist cleanup aborted"] call _check;
    ''')

# Transfusion display presence is an engine UI boundary; dedicated B228 tests execute its predicate.
PREAMBLE += "\nACME_fnc_transfusionInputOwned={false};"
