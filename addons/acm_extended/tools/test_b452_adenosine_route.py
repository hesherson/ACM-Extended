"""B452: adenosine works on the rhythm only when it is pushed into a vein or a bone."""
from test_b451_hands_free import code
from test_historical_medication_effects import exposure_setup
from test_menu_death_lifecycle import F, execute

ADDONS = F.parents[1]


def episodes():
    return '(_patient getVariable ["ACME_adenosineEpisodes", []])'


def test_into_a_vein_it_acts_on_the_rhythm():
    execute(exposure_setup() + f'''
        [_patient, "Adenosine_IV", 6, true, 6, [-1, [], 3, "bolus", true]] call ACME_fnc_medicationExposure;
        [count {episodes()} == 1 && {{(({episodes()} select 0) select 0) == 1}}, str {episodes()}] call _check;
    ''')


def test_into_a_muscle_it_does_nothing_for_the_rhythm():
    # how the Narc Box and the old autoinjector give it into a muscle: the same class, no line
    execute(exposure_setup() + f'''
        [_patient, "Adenosine_IV", 6, false, 6, [-1, [], 3, "bolus", true]] call ACME_fnc_medicationExposure;
        [{episodes()} isEqualTo [], str {episodes()}] call _check;
        [((_patient getVariable "ACME_medicationAdmitted") get "Adenosine_IV") == 6, "the dose is still counted as given"] call _check;
        [_patient, "Adenosine_IV", 12, false, 6, [-1, [], 3, "bolus", true]] call ACME_fnc_medicationExposure;
        [{episodes()} isEqualTo [], "a double dose into a muscle"] call _check;
    ''')


def test_a_drip_stays_too_slow_to_end_the_rhythm():
    execute(exposure_setup() + f'''
        [_patient, "Adenosine_IV", 6, true, 6, [-1, [], 3, "infusion"]] call ACME_fnc_medicationExposure;
        [count {episodes()} == 1 && {{abs ((({episodes()} select 0) select 0) - 0.1) < 0.001}}, str {episodes()}] call _check;
    ''')


def test_the_one_who_gave_it_is_told_once_it_is_given():
    local = code(ADDONS / "core/overrides/fnc_medicationLocal.sqf")
    given = local.index("call ACME_fnc_medicationExposure;")
    tell = local.index('if (_classname == "Adenosine_IV" && {!_iv} && {!isNull _medic}) then {')
    # after the dose was really taken (a dose behind a tourniquet or held in the line left earlier), and only for a muscle
    assert given < tell < given + 400
    assert 'a vein or a bone."] call ACME_fnc_clinicalNotice;' in local[tell:tell + 300]
    # the old autoinjector is such a dose (it becomes 6 mg into a muscle here), and its path names the giver too
    assert '_classname = "Adenosine_IV";' in local.split("call ACME_fnc_medicationExposure;", 1)[0]
    item = code(ADDONS / "core/overrides/fnc_medication.sqf")
    assert "[_patient, _bodyPart, _classname, _dose, _iv, false, [], [], _medic], _patient] call CBA_fnc_targetEvent;" in item
    assert item.split("params [", 1)[1].split("];", 1)[0].startswith('"_medic", "_patient"')


def test_the_game_test_knows_both_ways():
    lib = (ADDONS.parent / "tools/qa/missions/sp/medications.VR/lib.sqf").read_text(encoding="utf-8")
    assert '" into a muscle leaves the fast rhythm (SVT)"' in lib and '" ends the fast rhythm (SVT)"' in lib
