"""B452: a pressor counts every fluid in the vessels and fades with the volume, and the people at the casualty are told."""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

FRACTION = code(F / "fn_tbiVolumeFraction.sqf").replace("isNull _patient", "false")
APPLY = code(F / "fn_tbiApplyPressorMAP.sqf").replace("isNull _patient", "false")
ADEQUATE = code(F / "fn_tbiIsVolumeAdequate.sqf").replace("isNull _patient", "false")
TELL = code(F / "fn_pressorVolumeTell.sqf").replace("isNull _patient", "false")

VOLUMES = ("ACM_circulation_Blood_Volume", "ACM_circulation_Plasma_Volume", "ACM_circulation_Saline_Volume", "ace_medical_bloodVolume")


def casualty(red=None, plasma=None, saline=None, ace=None):
    lines = [f'_patient setVariable ["{name}", nil];' for name in VOLUMES]
    lines += [f'_patient setVariable ["{name}", {value}];' for name, value in zip(VOLUMES, (red, plasma, saline, ace)) if value is not None]
    return "\n".join(lines) + f"\nACME_fnc_tbiVolumeFraction = {{{adapt(FRACTION)}}};\n"


@pytest.mark.parametrize("volumes, share", [
    (dict(red=6), 1), (dict(red=5.1), 1), (dict(red=4.35), 0.5), (dict(red=3.6), 0), (dict(red=3.0), 0),
    # plasma and saline count like blood (before: red cells only, so this casualty got nothing from his pressor)
    (dict(red=4.0, plasma=0.6, saline=0.5), 1), (dict(red=3.6, saline=0.75), 0.5), (dict(red=3.0, plasma=0.6), 0),
    # never more than a full circulation, and what ACE holds when the compartments are not there yet
    (dict(red=5.0, plasma=2.0, saline=2.0), 1), (dict(ace=4.35), 0.5), (dict(), 1),
])
def test_the_share_fades_with_all_the_fluid(volumes, share):
    execute(casualty(**volumes) + f'private _s = [_patient] call ACME_fnc_tbiVolumeFraction; [abs (_s - {share}) < 0.001, str _s] call _check;')


def test_the_two_floors_are_options_and_may_meet():
    setup = casualty(red=4.5) + 'ACME_tbi_volumeAdequateFloor = 4.5; ACME_tbi_volumeEmptyFloor = 4.5;'
    execute(setup + '[([_patient] call ACME_fnc_tbiVolumeFraction) == 1, "at the line"] call _check;')
    execute(casualty(red=4.4) + 'ACME_tbi_volumeAdequateFloor = 4.5; ACME_tbi_volumeEmptyFloor = 5;'
            + '[([_patient] call ACME_fnc_tbiVolumeFraction) == 0, "an empty floor above the other one"] call _check;')
    execute(casualty(red=4.0) + 'ACME_tbi_volumeAdequateFloor = 5; ACME_tbi_volumeEmptyFloor = 3;'
            + '[abs (([_patient] call ACME_fnc_tbiVolumeFraction) - 0.5) < 0.001, "between the two"] call _check;')
    assert '"ACME_tbi_volumeEmptyFloor", "SLIDER"' in (F.parent / "XEH_preInit.sqf").read_text()


@pytest.mark.parametrize("red, asked, rise, none_left", [(6, 10, 10, "false"), (6, 40, 25, "false"), (4.35, 40, 12.5, "false"), (4.35, 10, 5, "false"), (3.6, 40, 0, "true")])
def test_the_rise_is_capped_then_held_back(red, asked, rise, none_left):
    execute(casualty(red=red) + f"""
        private _r = [_patient, {asked}] call {{{adapt(APPLY)}}};
        [abs ((_r select 0) - {rise}) < 0.001 && {{(_r select 1) isEqualTo {none_left}}} && {{count _r == 3}}, str _r] call _check;
    """)


def test_the_optional_penalty_follows_what_is_missing():
    execute(casualty(red=4.35) + f"""
        ACME_tbi_pressorOnEmptyPenalty = 0.2; private _saved = [];
        ACME_fnc_tbiStateRead= {{createHashMapFromArray [["severity", 0.3]]}};
        ACME_fnc_tbiStateCommit = {{_saved pushBack ((_this select 1) get "severity");}};
        [_patient, 40] call {{{adapt(APPLY)}}};
        [count _saved == 1 && {{abs ((_saved select 0) - 0.4) < 0.001}}, str _saved] call _check;
    """)
    execute(casualty(red=6) + f"""
        ACME_tbi_pressorOnEmptyPenalty = 0.2; private _saved = [];
        ACME_fnc_tbiStateRead= {{createHashMapFromArray [["severity", 0.3]]}};
        ACME_fnc_tbiStateCommit = {{_saved pushBack 1;}};
        [_patient, 40] call {{{adapt(APPLY)}}};
        [_saved isEqualTo [], "no penalty with enough volume"] call _check;
    """)


def test_enough_volume_is_the_whole_share():
    for volumes, enough in ((dict(red=4.0, plasma=0.6, saline=0.5), "true"), (dict(red=5.0), "false")):
        execute(casualty(**volumes) + f'[([_patient] call {{{adapt(ADEQUATE)}}}) isEqualTo {enough}, "adequate"] call _check;')


def tell(steps, players='[[2, true, false]]'):
    """steps: [mmHg asked for, share, seconds since the mission began] one after the other; players: [distance, alive, out cold]."""
    body = TELL
    for old, new in (("forEach allPlayers", "forEach _players"), ("alive _x", "(_x select 1)"), ("(_x distance _patient)", "(_x select 0)"),
                     ('!(_x getVariable ["ACE_isUnconscious", false])', "!(_x select 2)"), ("_x isNotEqualTo _patient", "!(_x param [3, false])")):
        assert old in body, old
        body = body.replace(old, new)
    return f"""
        private _players = {players}; private _said = []; private _answers = [];
        ACME_fnc_clinicalNotice = {{_said pushBack [(_this select 0) select 0, _this select 1];}};
        {{
            CBA_missionTime = _x select 2;
            _answers pushBack ([_patient, _x select 0, _x select 1] call {{{adapt(body)}}});
        }} forEach {steps};
    """


def test_the_people_at_him_are_told_once():
    execute(tell("[[20, 0.5, 100], [20, 0.5, 101], [20, 0.4, 400]]")
            + '[_answers isEqualTo [true, false, false] && {count _said == 1} && {"does little" in ((_said select 0) select 1)}, str [_answers, _said]] call _check;')


def test_with_no_volume_at_all_it_says_nothing_gets_through():
    execute(tell("[[20, 0, 100]]") + '[count _said == 1 && {"does nothing" in ((_said select 0) select 1)}, str _said] call _check;')


@pytest.mark.parametrize("steps, told", [
    ("[[20, 1, 100]]", 0),  # enough volume
    ("[[20, 0.9, 100]]", 0),  # nearly all of it gets through
    ("[[1, 0, 100]]", 0),  # no pressor to speak of
    ("[[20, 0.5, 100], [20, 1, 300], [20, 0.5, 600]]", 2),  # filled up, then low again
    ("[[20, 0.5, 100], [0, 0.5, 300], [20, 0.5, 600]]", 2),  # pressor off, then on again
    ("[[20, 0.5, 100], [20, 1, 110], [20, 0.5, 150]]", 1),  # back and forth within two minutes
    ("[[20, 0.5, 100], [20, 1, 110], [20, 0.5, 150], [20, 0.5, 230]]", 2),  # ... and told when the two minutes are over
])
def test_when_it_is_told_again(steps, told):
    execute(tell(steps) + f'[count _said == {told}, str [_answers, _said]] call _check;')


def test_only_those_who_are_near_and_awake():
    execute(tell("[[20, 0.5, 100]]", '[[2, true, false], [9, true, false], [3, true, true], [1, false, false], [5.9, true, false]]')
            + '[(_said apply {_x select 0}) isEqualTo [2, 5.9], str _said] call _check;')
    # nobody there: remembered all the same, so that a medic who walks up later is not told about old news
    execute(tell("[[20, 0.5, 100], [20, 0.5, 101]]", '[[9, true, false]]') + '[_answers isEqualTo [false, false] && {_said isEqualTo []}, str _answers] call _check;')


def test_an_awake_casualty_is_not_told_about_himself():
    # players: [distance, alive, out cold, he is the casualty]
    execute(tell("[[20, 0.5, 100]]", '[[0, true, false, true], [2, true, false]]') + '[count _said == 1, str _said] call _check;')
    execute(tell("[[20, 0.5, 100]]", '[[0, true, false, true]]') + '[_answers isEqualTo [false] && {_said isEqualTo []}, str [_answers, _said]] call _check;')
    # (the text keeps the usual box: a third value would be its height, not its time)
    assert "[_x, _text] call ACME_fnc_clinicalNotice;" in TELL


def test_a_mission_can_switch_the_notice_off():
    execute('ACME_pressorVolumeTell = false;' + tell("[[20, 0.5, 100]]") + '[_said isEqualTo [], str _said] call _check;')


def test_the_circulation_step_passes_the_share_on():
    step = code(F / "fn_circHandle.sqf")
    assert '_pres params ["_pressorEff", "_pressorGated", ["_pressorVolume", 1]];' in step
    assert "[_patient, _requestedPressor, _pressorVolume] call ACME_fnc_pressorVolumeTell;" in step
    # nothing about it goes over the network from here: the notice itself is the only message
    assert "true" not in [part.strip() for part in TELL.split("setVariable")[1].split("];")[0].split(",")[2:]]
    registered = (F.parent / "config.cpp").read_text()
    assert "class tbiVolumeFraction {};" in registered and "class pressorVolumeTell {};" in registered
