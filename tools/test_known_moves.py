"""Every unit pose of the game that the code names was looked up in a running game (tools/qa/known_moves.txt).

A name the game does not know plays nothing and leaves the unit standing in its default pose, without an error. That is how a
medic holding a head up by hand stood upright beside the casualty until B451.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWN = {l.strip().lower() for l in (ROOT / 'tools/qa/known_moves.txt').read_text(encoding='utf-8').splitlines()
         if l.strip() and not l.startswith('#')}
# a whole state: AmovPknlMstpSnonWnonDnon, with or without what follows
STATE = re.compile(r'(?i)["\'](a(?:mov|inv|inj|idl|cin|swm|unc|dth)p(?:erc|knl|pne)m\w{3}s\w{3}w\w{3}d\w+|acts_\w+)["\']')
# only compared with what the unit plays, never played
COMPARED = {'aidlpknlmstpsnonwnondnon', 'ainvpknlmstpslaywlnrdnon_medic', 'ainvpknlmstpsnonwnondnon_putdown'}


def sources():
    for f in sorted((ROOT / 'addons').rglob('*')):
        if f.suffix in ('.sqf', '.hpp', '.cpp') and '/tools/' not in f.as_posix():
            text = re.sub(r'/\*.*?\*/', lambda m: '\n' * m[0].count('\n'), f.read_text(encoding='utf-8', errors='replace'), flags=re.S)
            yield f, re.sub(r'(?m)(?<![:"\'])//.*$', '', text)


def test_every_named_pose_exists_in_the_game():
    unknown, seen = [], set()
    for f, text in sources():
        for m in STATE.finditer(text):
            name = m[1].lower()
            seen.add(name)
            if name not in KNOWN and name not in COMPARED:
                unknown.append(f'{f.relative_to(ROOT).as_posix()}:{text[:m.start()].count(chr(10)) + 1} {m[1]}')
    assert len(seen) > 30, 'the search finds no poses any more'
    assert not unknown, 'look these up in the game first (see tools/qa/known_moves.txt): ' + '; '.join(unknown)


def test_the_held_up_head_uses_the_reach_itself():
    hold = (ROOT / 'addons/acm_extended/functions/fn_headElevHoldStart.sqf').read_text(encoding='utf-8')
    assert 'AinvPknlMstpSnonWnonDnon_Putdown"' not in hold.replace('AmovPknlMstpSnonWnonDnon_AinvPknlMstpSnonWnonDnon_Putdown"', '')


def test_every_named_action_exists_in_the_game():
    # playActionNow with an action no pose has does nothing at all: "AdvL" never knocked a player over in a blast (B451)
    known = {'acme_carrierreach', 'acme_draggriprelease', 'acme_draghandopen', 'acme_dragheadrest', 'acme_transferhold', 'gestureempty', 'gestureno', 'playercrouch', 'playerprone', 'playerstand', 'putdown'}
    used = {m[1].lower(): f.name for f, text in sources()
            for m in re.finditer(r'(?:playAction(?:Now)?|playGesture|switchGesture|switchAction)\s*(?:\[\s*)?"(\w+)"', text)}
    # eFAST releases the probe arm using ACME's registered empty gesture.
    config = (ROOT / 'addons/acm_extended/config.cpp').read_text(encoding='utf-8')
    assert 'ACME_HangBagArmNone[] = {"GestureEmpty", "Gesture"};' in config
    known.add('acme_hangbagarmnone')
    assert 'playerprone' in used
    assert not {n: f for n, f in used.items() if n not in known}, 'look it up in the game first (CfgMovesMaleSdr >> Actions, CfgGesturesMale >> States)'
