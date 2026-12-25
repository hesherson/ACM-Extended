"""Code that runs later sees only what it is given.

A block handed to CBA_fnc_waitAndExecute, a progress bar, an event handler and so on does not see the local variables of
the function around it. Two such mistakes went unnoticed for months, because the engine only skips the line: ketamine's
blur on a player's screen never ended (circulation/fnc_handleAnestheticEffects.sqf), and midazolam never steadied the aim
of a player with sarin in him (cbrn/XEH_postInit.sqf). Every such block in the mod is read here: a local variable that
nothing in the block sets, and that its caller does not provide, fails."""
from pathlib import Path
import re

ADDONS = Path(__file__).resolve().parents[2]
LATER = re.compile(r'\]\s*call\s+(?:CBA_fnc_(?:waitAndExecute|waitUntilAndExecute|addPerFrameHandler|execNextFrame|execAfterNFrames|'
                   r'add\w*EventHandler\w*|addKeybind)|\w+_fnc_(?:progressBar|progressBarAction|addSwayFactor)|'
                   r'\w*FUNC\((?:common|core),\s*(?:progressBar|progressBarAction|addSwayFactor)\))', re.I)
ENGINE = re.compile(r'\b(?:addEventHandler|ctrlAddEventHandler|displayAddEventHandler|addMissionEventHandler|addMPEventHandler)\s*\[', re.I)
SPAWN = re.compile(r'\bspawn\s*\{', re.I)
# what the game or CBA puts there itself
GIVEN = {'_this', '_x', '_y', '_foreachindex', '_exception', '_thisscript', '_thisevent', '_thiseventhandler', '_thisid',
         '_thistype', '_thisargs', '_thisfsm'}
# (interact menu: its own code blocks inside a delayed block get these two)
MENU = {'_target', '_player'}
# CBA's event function runs the handler inside itself, and ACE's cache reads the event's name from there (ACE's own line)
KNOWN = {('core/overrides/fnc_cachedCall.sqf', '_eventname')}


def clean(text):
    """Comments out, line numbers kept."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith('//', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
        elif text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append('\n' * text.count('\n', i, j))
            i = j
        elif text[i] in '"\'':
            j = text.find(text[i], i + 1)
            j = n if j < 0 else j + 1
            out.append(text[i:j])
            i = j
        else:
            out.append(text[i])
            i += 1
    return ''.join(out)


def close(text, i):
    """The bracket that ends the one at i."""
    pair, depth, n = {'{': '}', '[': ']', '(': ')'}, [], len(text)
    while i < n:
        c = text[i]
        if c in '"\'':
            i = text.find(c, i + 1)
            if i < 0:
                return -1
        elif c in pair:
            depth.append(pair[c])
        elif c in '}])':
            if not depth or depth.pop() != c:
                return -1
            if not depth:
                return i
        i += 1
    return -1


def pairs(text):
    """end of every [ ... ] -> its start"""
    out, stack, i = {}, [], 0
    while i < len(text):
        c = text[i]
        if c in '"\'':
            j = text.find(c, i + 1)
            if j < 0:
                break
            i = j
        elif c == '[':
            stack.append(i)
        elif c == ']' and stack:
            out[i] = stack.pop()
        i += 1
    return out


def blocks(text, start, end):
    """The code blocks that are elements of the array from start to end (not those of an if in between)."""
    i = start + 1
    while i < end:
        c = text[i]
        if c == '{':
            j = close(text, i)
            if j < 0:
                return
            if not re.search(r'\b(?:then|else|do|count|apply|select|findIf|forEach|call)\s*$', text[max(0, i - 12):i]):
                yield i, text[i + 1:j]
            i = j
        elif c in '[(':
            i = close(text, i)
            if i < 0:
                return
        elif c in '"\'':
            i = text.find(c, i + 1)
        i += 1


def loose(block):
    given = {x.lower() for x in re.findall(r'["\'](_\w+)["\']', block)}
    given |= {x.lower() for x in re.findall(r'(_\w+)\s*=(?!=)', block)}
    code = re.sub(r'"[^"]*"|\'[^\']*\'', '""', block)
    used = {x.lower() for x in re.findall(r'(?<![\w#])(_\w+)\b(?!\()', code)}     # (a name with ( is a macro)
    left = used - given - GIVEN
    return left - MENU if 'interact_menu' in block else left


def check(name, text):
    text = clean(text)
    found = []

    def look(i, block, what):
        for var in sorted(loose(block)):
            if (name, var) not in KNOWN:
                found.append(f'{name}:{text.count(chr(10), 0, i) + 1}: {var} in the code for {what} is set by nobody')
    starts = pairs(text)
    for m in LATER.finditer(text):
        a = starts.get(m.start())
        if a is not None:
            for i, block in blocks(text, a, m.start()):
                look(i, block, m.group(0)[1:].split()[-1])
    for m in ENGINE.finditer(text):
        a = m.end() - 1
        e = close(text, a)
        if e > 0:
            for i, block in blocks(text, a, e):
                look(i, block, m.group(0)[:-1].strip())
    for m in SPAWN.finditer(text):
        i = m.end() - 1
        j = close(text, i)
        if j > 0:
            look(i, text[i + 1:j], 'spawn')
    return found


def test_the_check_sees_the_two_mistakes_it_was_written_for():
    ketamine = '[{params ["_patient"]; alive _patient}, {}, [_patient], 5, {\n _patient setVariable ["a", true];}] call CBA_fnc_waitUntilAndExecute;'
    assert check('x.sqf', ketamine) == ['x.sqf:1: _patient in the code for CBA_fnc_waitUntilAndExecute is set by nobody']
    sway = '["multiplier", {if (([_patient, "Midazolam"] call f) > 1) exitWith {1}; 2}, "me"] call ACEFUNC(common,addSwayFactor);'
    assert len(check('x.sqf', sway)) == 1
    good = '[{params ["_a"]; private _b = _a; _b}, [_c], if (_d) then {_e} else {1}] call CBA_fnc_waitAndExecute;'
    assert check('x.sqf', good) == []


def test_code_that_runs_later_uses_only_what_it_is_given():
    found, read = [], 0
    for path in sorted(ADDONS.rglob('*.sqf')):
        rel = path.relative_to(ADDONS)
        if 'tools' in rel.parts:
            continue
        read += 1
        found += check(rel.as_posix(), path.read_text(encoding='utf-8', errors='replace'))
    assert read > 1000
    assert not found, '\n'.join(found)
