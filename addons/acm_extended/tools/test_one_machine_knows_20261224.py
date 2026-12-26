"""B451: decisions of one machine about a value that only another machine has.

ACME_providerLocalityEpoch is counted by every machine for itself. On a dedicated server a number sent by a player never
matched the server's own, and coolers, the Golden Hour 4U, a drug mixed into a running bag and the kit after a respawn were
refused to everybody. In single player and in tests with one machine all of it looked right.
"""
import re

import pytest

from test_second_search_20261224 import between, source, swap
from test_menu_death_lifecycle import ROOT, execute

LOCALITY = re.compile(r'getVariable \["ACME_providerLocalityEpoch"')
OURS = "acm_extended/functions/fn_{}.sqf"


@pytest.mark.parametrize("name,who,start,end,pre", [
    ("coolerTake4UBroker", "_owner", "private _admitted={", "};\nprivate _markSource", "_destination = missionNamespace;"),
])
@pytest.mark.parametrize("local,number,good", [(False, 0, True), (False, 5, True), (True, 3, True), (True, 0, False)])
def test_the_server_takes_a_player_whose_count_differs(name, who, start, end, pre, local, number, good):
    code = between(source(OURS.format(name)), start, end)
    code = swap(code, [("local _owner", str(local).lower()), ("alive _owner", "true"), ("!isNull _destination", "true"),
                       ("_destination in [backpackContainer _owner,vestContainer _owner,uniformContainer _owner]", "true")])
    execute(f"""
        private _owner = _medic; private _kit = 2; private _locality = {number};
        _medic setVariable ["ACME_equipmentKitEpoch", 2]; _medic setVariable ["ACME_providerLocalityEpoch", 3];
        private _admitted = {{ {code} }};
        [(call _admitted) isEqualTo {str(good).lower()}, "answer"] call _check;
        _kit = 1; [!(call _admitted), "a request for an older kit was taken"] call _check;
    """)


@pytest.mark.parametrize("nth", [0, 1, 2])
@pytest.mark.parametrize("local,number,refused", [(False, 0, False), (True, 3, False), (True, 0, True), (True, -1, False)])
def test_a_player_sets_down_opens_and_picks_up_a_cooler(nth, local, number, refused):
    """deploy, draw and pack of fn_coolerBoxBroker.sqf"""
    text = source(OURS.format("coolerBoxBroker"))
    found = re.findall(r'if \((\(_kit>=0 && .*?\)\n        \|\| .*?)\) exitWith', text)
    assert len(found) == 3
    code = swap(found[nth], [("local _owner", str(local).lower())])
    execute(f"""
        private _owner = _medic; private _kit = 2; private _locality = {number};
        _medic setVariable ["ACME_equipmentKitEpoch", 2]; _medic setVariable ["ACME_providerLocalityEpoch", 3];
        [({code}) isEqualTo {str(refused).lower()}, "answer"] call _check;
        _kit = 1; [({code}), "a request for an older kit was taken"] call _check;
    """)


@pytest.mark.parametrize("sent,kept", [(4, 4), (0, 0), (-1, 9)])
def test_the_player_compares_his_own_number_when_he_picks_the_cooler_up(sent, kept):
    line = "_record set [9," + between(source(OURS.format("coolerBoxBroker")), "_record set [9,", "\n")
    execute(f"""
        private _owner = _medic; private _locality = {sent}; private _record = [];
        _medic setVariable ["ACME_providerLocalityEpoch", 9]; _medic setVariable ["ACME_equipmentKitEpoch", 2];
        {line}
        [(_record select 9) isEqualTo [2, {kept}], str _record] call _check;
    """)
    assert '(_admission select 1) != (_owner getVariable ["ACME_providerLocalityEpoch",0])' in source(OURS.format("coolerBoxReply"))


@pytest.mark.parametrize("name", ["coolerBoxBroker", "coolerTake4UBroker", "transfusionMixFlowLocal"])
def test_only_the_units_own_machine_compares_the_number(name):
    for line in source(OURS.format(name)).splitlines():
        if LOCALITY.search(line) and "_record set" not in line:
            assert re.search(r"local _(owner|medic)\b", line), line.strip()


def test_the_server_never_compares_a_players_number():
    """every file that runs a request on the server or on the casualty's machine, with the number out of its message"""
    bad = []
    for path in sorted((ROOT / "addons").rglob("*.sqf")):
        if "tools" in path.parts:
            continue
        text = path.read_text(encoding="utf-8-sig")
        if not LOCALITY.search(text) or not re.search(r"if \(!isServer", text):
            continue
        head = re.search(r"params \[(.*?)\];", text, re.S)
        if head and re.search(r'"_locality"', head.group(1)):
            bad += [f"{path.name}: {l.strip()}" for l in text.splitlines()
                    if LOCALITY.search(l) and re.search(r"_locality\s*[!=]=", l) and "local _" not in l]
    assert not bad, bad


@pytest.mark.parametrize("busy,lock,flying", [
    ("restore:access:2:3:1", [], True),
    ("", ["restore:access:2:3:1", "chest-access-vest-restore", "", 4, 1100, 1], True),
    ("", ["restore:access:2:3:1", "chest-access-vest-restore", "", 4, 900, 1], False),
    ("", ["access:2:3:1", "chest-access-vest", "", 4, 1100, 1], False),
    ("", [], False),
])
def test_everybody_sees_a_carrier_going_back_on_before_cpr(busy, lock, flying):
    code = between(source("core/overrides/fnc_treatment.sqf"), "private _restoreInFlight =", "private _needsPhysicalPrep")
    code = "private _restoreInFlight =" + code.replace("serverTime", "1000")
    execute(f"""
        private _chestBusy = "{busy}";
        _patient setVariable ["ACME_patientAnimLock", {str(lock).replace("'", '"')}];
        {code}
        [_restoreInFlight isEqualTo {str(flying).lower()}, "restore under way"] call _check;
    """)


@pytest.mark.parametrize("treatment,token,lifts", [("cpr", "", False), ("cpr", "2:3:1", True), ("usestethoscope", "", True)])
def test_nobody_is_lifted_under_running_compressions(treatment, token, lifts):
    line = [l for l in source(OURS.format("chestAccessVestAcquire")).splitlines() if '_treatmentClass == "cpr"' in l]
    assert len(line) == 1
    execute(f"""
        private _treatmentClass = "{treatment}"; private _preparationToken = "{token}";
        [(true {line[0]}) isEqualTo {str(lifts).lower()}, "lift"] call _check;
    """)


@pytest.mark.parametrize("state,since,ends", [("restoring", 9, 1), ("restoring", 3, 0), ("off", 9, 0)])
def test_a_replacement_whose_machine_left_is_finished_by_the_next(state, since, ends):
    text = source(OURS.format("registerManualPlateCarrierRuntime"))
    code = 'if (_state == "restoring"' + between(text, 'if (_state == "restoring"', "if (_state == \"\") then {continue};")
    execute(f"""
        private _p = _patient; private _state = "{state}"; private _calls = [];
        ACME_fnc_manualPlateCarrierAutoReturn = {{ _calls pushBack _this; true }};
        _patient setVariable ["ACME_manualPlateCarrierStartedAt", 1000 - {since}]; _patient setVariable ["ACME_manualPlateCarrierLease", "one"];
        {code.replace("serverTime", "1000")} }};
        [count _calls == {ends}, format ["%1 returns", count _calls]] call _check;
        if ({ends} == 1) then {{ [(_calls select 0) isEqualTo [_patient, "replace-timeout", "one"], str _calls] call _check; }};
    """)
    commit = source(OURS.format("manualPlateCarrierCommit"))
    assert commit.index('"ACME_manualPlateCarrierStartedAt", serverTime, true]') < commit.index('"ACME_manualPlateCarrierState", "restoring", true]')


@pytest.mark.parametrize("holder,held,sent", [("_medic", 41, 41), ("objNull", -1, -1), ("_other", 7, -1)])
def test_the_bag_of_a_medic_who_lost_connection_comes_down(holder, held, sent):
    """The server lets it go under the casualty's number: the medic's own is known on his machine only (here: unknown)."""
    code = between(source(OURS.format("initHangBagRuntime")), 'private _patient = _unit getVariable ["ACME_hang_Patient", objNull];',
                   '_unit setVariable ["ACME_hang_Active", false, true];')
    code = code.replace("!isNull _patient", "true")   # (the harness has namespaces for units)
    execute(f"""
        private _unit = _medic; private _other = _patient; private _sent = [];
        _unit setVariable ["ACME_hang_Patient", _patient];
        _patient setVariable ["ACME_hang_Medic", {holder}]; _patient setVariable ["ACME_hang_Episode", {held}];
        ACME_fnc_ownerDispatch = {{_sent = _this}}; private _later = [];
        CBA_fnc_waitAndExecute = {{_later = _this}};
        private _patient = _unit getVariable ["ACME_hang_Patient", objNull];
        {code}
        [(_sent select 1) isEqualTo "hangBagRelease" && {{(_sent select 2) isEqualTo [_unit, {sent}]}}, str _sent] call _check;
        // (a casualty of his own group was on the machine that went away: asked again, for the same bag only)
        [(_later isEqualTo []) isEqualTo ({sent} < 0), "asked again"] call _check;
        if ({sent} >= 0) then {{
            _sent = []; (_later select 1) call (_later select 0);
            [(_sent select 2) isEqualTo [_unit, {sent}], "the same bag was not asked for again"] call _check;
            _sent = []; _patient setVariable ["ACME_hang_Episode", 99]; (_later select 1) call (_later select 0);
            [_sent isEqualTo [], "a bag raised since was let go"] call _check;
        }};
    """)


def test_the_number_of_a_chest_procedure_reaches_the_next_machine():
    """Raised on one machine only, the machine that took the casualty over during a chest seal never ended the procedure: his
    plate carrier stayed off."""
    begin = source(OURS.format("chestSealPatientBegin"))
    line = next(x for x in begin.splitlines() if x.startswith('_patient setVariable ["ACME_CS_ProcedureGeneration"'))
    assert line.endswith("), true];") or line.endswith("])," + " true];")
    # and one that never got it reads the same number at the start and at the end of the wait
    for name in ("chestSealPatientEnd", "chestAccessVestRestore", "chestSealPatientBegin"):
        text = source(OURS.format(name))
        assert set(re.findall(r'\["ACME_CS_ProcedureGeneration", ?(-?\d+)\]', text)) == {"0"}, name
