"""No script reads a local variable that is set nowhere in its file.

The engine only says so when the line runs: B451 lost the "Blast exposure" line of the medical log that way, when the block that
set the threshold was taken out and the last reader stayed.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = {'_this', '_x', '_y', '_foreachindex', '_exception', '_thisevent', '_thiseventhandler', '_thisfnc', '_thisargs',
          '_thisscript', '_thistype', '_thisid', '_fnc_scriptname', '_fnc_scriptnameparent'}
# given by whoever runs the code: ACE's actions, the engine's user actions, CBA's events, a macro that is switched off
GIVEN = {
    'acme_equipment/functions/fn_equipmentInit.sqf': {'_target', '_player'},
    'acme_sked_ace/functions/fn_dragAction.sqf': {'_target', '_player'},
    'acme_tempus/functions/fn_tempusInit.sqf': {'_target', '_player'},
    'acme_tempusls/functions/fn_tempusLsInit.sqf': {'_target', '_player'},
    'acm_extended/functions/fn_expansionRegisterRuntime.sqf': {'_target', '_player'},
    'acm_extended/functions/fn_registerHpmkVisualRuntime.sqf': {'_target'},
    'acm_extended/functions/fn_registerMedicalLitterRuntime.sqf': {'_target', '_player'},
    'acm_extended/functions/fn_registerMegacodeInteractionRuntime.sqf': {'_target', '_player'},
    'core/functions/fnc_treatmentNative.sqf': {'_callbackstart'},
    'core/overrides/fnc_addInventoryActions.sqf': {'_actionid'},
    'core/overrides/fnc_cachedCall.sqf': {'_eventname'},
    'core/overrides/fnc_enteredStateCardiacArrest.sqf': {'_time'},
    'core/overrides/fnc_medicationLocal.sqf': {'_tourniquets'},
}
TOKEN = re.compile(r'"(?:[^"]|"")*"|\'(?:[^\']|\'\')*\'|//[^\n]*|/\*.*?\*/', re.S)


def unknown(text):
    strings = []

    def take(m):
        if m[0][0] == '/':
            return '\n' * m[0].count('\n')
        strings.append(m[0][1:-1].strip())
        return '""' + '\n' * m[0].count('\n')

    code = TOKEN.sub(take, text)
    known = {s.lower() for s in strings if re.fullmatch(r'_\w+', s)}
    known |= {n.lower() for n in re.findall(r'(?<![\w#])(_\w+)\s*=(?!=)', code)}
    known |= {n.lower() for n in re.findall(r'#define\s+(_\w+)', code)}
    known |= {n.lower() for n in re.findall(r'\bprivate\b\s+(_\w+)', code)}
    found = {}
    for m in re.finditer(r'(?<![\w#])(_\w+)', code):
        if m[1].lower() not in known | ENGINE:
            found.setdefault(m[1].lower(), code[:m.start()].count('\n') + 1)
    return found


def test_the_search_finds_a_leftover_name():
    assert unknown('params ["_a"]; private _b = _a; if (_b > _limit) then {hint "_c"}; // _d') == {'_limit': 1}


def test_no_script_reads_a_local_nobody_sets():
    bad = []
    for f in sorted((ROOT / 'addons').rglob('*.sqf')):
        name = f.relative_to(ROOT / 'addons').as_posix()
        if '/tools/' in name:
            continue
        for var, line in unknown(f.read_text(encoding='utf-8', errors='replace')).items():
            if var not in GIVEN.get(name, set()):
                bad.append(f'{name}:{line} {var}')
    assert not bad, '; '.join(bad)
