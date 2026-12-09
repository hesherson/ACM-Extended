"""B430: the held bag carries its drip set, arm line ends follow bones that are not memory points, the transfusion
card pass cannot run inside itself, and a second bag goes up in the other hand."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / 'addons/acm_extended'
FUN = EXT / 'functions'


def read(name):
    return (FUN / name).read_text()


def test_held_bag_rides_on_the_provider_so_its_drip_set_follows():
    grip = read('fn_hangBagGrip.sqf')
    pose = grip[grip.index('private _pose = {'):]
    assert '_bag attachTo [_medic,_medic worldToModelVisual (ASLToAGL' in pose
    assert '_bag setPosWorld' not in grip
    assert '["_left",false]' in grip and '"LeftHand"' in grip


def test_line_end_follows_a_bone_that_is_not_a_memory_point():
    anchor = read('fn_ivLineAnchor.sqf')
    assert '_parent selectionNames "Memory"' in anchor
    assert '_anchor attachTo [_parent, _offset, _bone, true];' in anchor
    assert '_anchor attachTo [_parent, _spot];' in anchor and 'CBA_fnc_addPerFrameHandler' in anchor
    assert '["_anchor", objNull]' in anchor
    for name in ('fn_hangBagTuneUpdate.sqf', 'fn_hangBagVisualSync.sqf'):
        assert '[_patient, _lineEnd, _bone, _anchor] call ACME_fnc_ivLineAnchor' in read(name)


def test_card_pass_cannot_run_inside_itself():
    render = read('fn_updateTransfusionCards.sqf')
    guard = render.index('ACME_txCardsPass')
    assert guard < render.index('ctrlCreate') and 'CBA_fnc_execNextFrame' in render
    assert render.rstrip().count('_display setVariable ["ACME_txCardsPass",-1];') == 1
    assert not re.search(r'ctrlAddEventHandler \["(?:SetFocus|KillFocus|MouseEnter|MouseExit)",\{[^}]*call ACME_fnc_updateTransfusionCards', render)
    assert 'isEqualTo _on}) exitWith' in read('fn_transfusionCardFlag.sqf')


def test_second_bag_has_its_own_state_gestures_and_observer_slot():
    config = (EXT / 'config.cpp').read_text()
    for name in ('hangBagArms', 'hangBagSecond', 'hangBagSecondDrop', 'transfusionCardFlag'):
        assert f'class {name} {{}};' in config and (FUN / f'fn_{name}.sqf').is_file()
    for stance in ('', 'K'):
        for state in ('LArmHold', 'LArmDown', '2Hold', '2Down', '2LUp', '2RUp', '2LDown', '2RDown'):
            name = f'ACME_HangBag{state}{stance}'
            assert f'{name}[] = {{"{name}", "Gesture"}};' in config
            body = config[config.index(f'class {name}:'):]
            file = re.search(r'file = "\\acm_extended\\animations\\(\w+\.rtm)";', body[:body.index('};')]).group(1)
            assert (EXT / 'animations' / file).is_file()
    assert 'ACME_HangBagArmL[] = {' in config and 'ACME_HangBagArms[] = {' in config
    second = read('fn_hangBagSecond.sqf')
    assert '"ACME_hang2_Rope"' in second and '"That bag is already up."' in second
    assert '[_medic, _visualEpoch, "show", _visualData, clientOwner, 1]' in second
    sync = read('fn_hangBagVisualSync.sqf')
    assert '["_slot", 0]' in sync and '["ACME_hang_", "ACME_hang2_"] select _slot' in sync
    assert 'call ACME_fnc_hangBagSecondDrop' in read('fn_hangBagStop.sqf')
    assert read('fn_hangBagTick.sqf').count('call ACME_fnc_hangBagSecondDrop') == 4
    assert '"ACME_hang2_"' in read('fn_lineTension.sqf')
    assert 'ACME_fnc_hangBagSecond' in read('fn_hangBagFromMenu.sqf')
