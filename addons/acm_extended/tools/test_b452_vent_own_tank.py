"""B452: when the ventilator's tank is empty, out of reach or gone, it goes on with the casualty's own tank.

The whole supply chain runs in SQF-VM as in test_b276_vent_oxygen.py; only cargo, distance and transport are stand-ins.
"""
import pytest

from test_b276_vent_oxygen import setup
from test_menu_death_lifecycle import execute

START = setup() + """
    private _own = [[200],[],[]]; _patient setVariable ["fixtureTanks", _own];
    private _told = {({(_x select 0) == "ace_common_displayTextStructured"} count _events)};
    call _attach; call _prepay;
    private _first = _patient getVariable "ACME_vent_o2Session";
    private _probe = {_serverTime = _serverTime + 5; [_patient] call ACME_fnc_ventOxygenTick; call _roundtrip;};
"""


@pytest.mark.parametrize("lost", [
    "_sourceNear = false; call _probe;",                                             # he walked away with it
    '_medic setVariable ["fixtureTanks", [[], [], []]]; [_patient, 1, 95] call ACME_fnc_ventOxygenUse; [_patient, 1, 95] call ACME_fnc_ventOxygenUse; call _roundtrip;',
    '_patient setVariable ["ACME_vent_o2Source", objNull];',                         # he left the game
])
@pytest.mark.parametrize("shared", ["", "ace_medical_treatment_allowSharedEquipment = 0;", "ace_medical_treatment_allowSharedEquipment = 1;",
                                    "ace_medical_treatment_allowSharedEquipment = 3;"])
def test_it_goes_on_with_the_casualtys_own_tank(lost, shared):
    execute(START + shared + lost + """
        private _paid = _patient getVariable "ACME_vent_o2Credit";
        _serverTime = _serverTime + 5; [_patient] call ACME_fnc_ventOxygenTick;
        [(_patient getVariable "ACME_vent_o2Source") isEqualTo _patient, "not on his own tank"] call _check;
        [(_patient getVariable "ACME_vent_o2Session") != _first && {(_patient getVariable "ACME_vent_o2Credit") == _paid}, "session or paid gas"] call _check;
        call _roundtrip;
        [([_patient] call ACME_fnc_ventOxygenState) select 1, "his own tank is not used"] call _check;
        [call _told == 1, "the medic hears of it once"] call _check;
        private _was = _debits; [_patient, 3, 95] call ACME_fnc_ventOxygenUse; call _roundtrip;
        [_debits == _was + 1 && {(((_patient getVariable "fixtureTanks") select 0) select 0) == 199}, "drawn from another tank"] call _check;
        call _probe; [(_patient getVariable "ACME_vent_o2Session") select [0, 1] != "" && {call _told == 1}, "changed over again"] call _check;
    """)


@pytest.mark.parametrize("state", [
    '_patient setVariable ["fixtureTanks", [[0], [], []]]; _sourceNear = false; call _probe;',      # nothing of his own
    "",                                                                                           # the tank is still good
    '[_patient] call ACME_fnc_ventOxygenClear;',                                                  # taken off on purpose
    '_sourceNear = false; call _probe; _patient setVariable ["ACME_vent_onPatient", false];',
    'ace_medical_treatment_allowSharedEquipment = 2; _sourceNear = false; call _probe;',          # the server keeps a casualty's things his own
])
def test_otherwise_nothing_changes(state):
    execute(START + state + """
        [!([_patient] call ACME_fnc_ventOxygenOwnTank), "changed over"] call _check;
        [!((_patient getVariable "ACME_vent_o2Source") isEqualTo _patient) && {call _told == 0}, "on his own tank"] call _check;
    """)
