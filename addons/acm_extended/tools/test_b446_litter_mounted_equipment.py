"""v1.4.1.2: suction and Tempus units set on a casualty's litter stay usable.

The server attaches a patient's ACCUVAC and Tempus Pro/LS to his litter
(fn_equipmentTick, ACME_eq_litterMount). The availability checks only accepted
free-standing units, so on a packaged Talon/SKED casualty the suction screen had
no catheter and every Tempus action vanished after the first one.
"""
from pathlib import Path

ADDONS = Path(__file__).resolve().parents[2]


def read(rel):
    return (ADDONS / rel).read_text(encoding="utf-8-sig")


def test_tick_records_litter_mount():
    text = read("acme_equipment/functions/fn_equipmentTick.sqf")
    assert "_o attachTo [_litter,_slot];" in text
    assert '_o setVariable ["ACME_eq_litterMount",_litter,true];' in text


def test_deployed_suction_accepts_litter_mount():
    text = read("acme_equipment/functions/fn_equipmentAvailable.sqf")
    assert '{isNull attachedTo _o || {attachedTo _o isEqualTo (_o getVariable ["ACME_eq_litterMount",objNull])}}' in text
    assert "{isNull attachedTo _o} &&" not in text


def test_tempus_actions_accept_litter_mount():
    text = read("acme_equipment/functions/fn_equipmentMonitorAction.sqf")
    usable = text.split("private _usable = {", 1)[1].split("};", 1)[0]
    assert '(attachedTo _candidate) isEqualTo (_candidate getVariable ["ACME_eq_litterMount",objNull])' in usable
    assert 'ACME_eq_mounted' in usable
