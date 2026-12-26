"""B451: gas, eyes and infection on a server with several players.

The mod's own code runs here in SQF-VM. Units and vehicles are namespaces or plain names; what the engine does (who is found
near a zone, who owns a unit, replication, fleeing) is a stand-in, so none of that is proven here.
"""
import re

import pytest

from source_scan import lex, matching, split_args
from test_menu_death_lifecycle import adapt, execute, read
from test_second_search_20261224 import between, source, swap

CBRN = "cbrn/functions/fnc_{}.sqf"
AGENTS = '["Chemical_CS", "Chemical_Chlorine", "Chemical_Sarin", "Chemical_Lewisite"]'


def recorded(text):
    """Every setVariable with a public flag, literal or not, goes through _setVar, which notes what is sent."""
    tokens = lex(text)
    pairs = matching(tokens)
    edits = []
    for i, token in enumerate(tokens[:-1]):
        if token.kind != "ident" or token.value != "setVariable" or tokens[i + 1].value != "[":
            continue
        closing = pairs[i + 1]
        if len(split_args(tokens, i + 2, closing, pairs)) != 3:
            continue
        assert tokens[i - 1].kind == "ident", "the receiver is not a plain name"
        edits.append((tokens[i - 1].offset, tokens[i + 1].offset + 1, tokens[i - 1].value, tokens[closing].offset + 1))
    for start, bracket, receiver, end in sorted(edits, reverse=True):
        text = f"{text[:start]}[{receiver}, {text[bracket:end]} call _setVar{text[end:]}"
    return text


def real(text, component="CBRN", pairs=()):
    text = swap(text.replace("\r\n", "\n"), pairs)
    for old, new in (
        (r"\[_patient\] call ACME_fnc_patientVehicle", "_vehicleNow"),
        (r"\blocal (?:_patient|_obj)\b", "_isLocal"), (r"\bowner _obj\b", "7"), (r"\balive _patient\b", "_lives"),
        (r"\balive ACE_player\b", "_playerLives"), (r"\bisPlayer _patient\b", "_isPlayer"), (r"\btypeOf _vehicle\b", '"box"'),
        (r"\bisTurnedOut _patient\b", "false"), (r"\b(?:uniform|headgear) _patient\b", '""'), (r"\bgoggles _patient\b", "_face"),
        (r"\bleader _patient\b", "_boss"), (r"_leader skill \"courage\"", "_bossCourage"), (r"\bskill _patient\b", "_skill0"), (r"_patient setSkill ", "_skill0 = "),
        (r"_patient doMove [^;]*;", "_runs = _runs + 1;"), (r"_patient setSpeedMode [^;]*;", ""), (r"\bisNull objectParent _patient\b", "(_vehicleNow isEqualTo objNull)"), (r"\bhasInterface\b", "true"),
        (r"GET_FILTER_CONDITION\(_patient\)", '(_patient getVariable ["ACM_CBRN_Filter_State", 600])'), (r"\bDEFAULT_FILTER_CONDITION\b", "600"),
        (r"GET_AIRWAY_INFLAMMATION\(_patient\)", '(_patient getVariable ["ACM_CBRN_AirwayInflammation", 0])'),
        (r"GET_LUNG_TISSUEDAMAGE\(_patient\)", '(_patient getVariable ["ACM_CBRN_LungTissueDamage", 0])'),
        (r"GET_CAPILLARY_DAMAGE\(_patient\)", '(_patient getVariable ["ACM_CBRN_CapillaryDamage", 0])'),
        (r"IS_BLINDED\(_patient\)", '(_patient getVariable ["ACM_CBRN_Blindness_State", false])'),
        (r"GET_PAIN\(_patient\)", "1"), (r"IS_UNCONSCIOUS\(_patient\)", "true"), (r"QGVAR_BUILDUP\((\w+)\)", r'"ACM_CBRN_\1_Buildup"'),
        (r"\(ALL_BODY_PARTS selectRandomWeighted [^)]*\)", '"body"'), (r"\bfinite (_\w+)", r"(\1 isEqualType 0)"),
        (r"\blinearConversion (\[[^\n;]*?\])", r"(\1 call _linear)"), (r"_patient isEqualTo ACE_player", "_isHimself"),
        (r"\((_\w+) != (_was\w+)\)", r"(!(\1 isEqualTo \2))"),   # (the VM does not compare booleans with !=)
    ):
        text = re.sub(old, lambda m, new=new: m.expand(new), text)
    return adapt(recorded(text), component)


def handler():
    """initHazardUnit as it is, with the numbers of CS (or what the case sets) instead of the config."""
    text = source(CBRN.format("initHazardUnit")).replace("\r\n", "\n")
    text = re.sub(r'getNumber \(_hazardClass >> "(\w+)"\)', r"_n_\1", text)
    text = re.sub(r'isNumber \(_hazardClass >> "\w+"\)', "true", text)
    return real(text, pairs=[
        ('private _hazardClass = configFile >> "ACM_CBRN_Hazards" >> _hazardCategory >> _hazardEntry;', ""),
        ('GET_FUNCTION(_thresholdFunction,_hazardClass >> "thresholdFunction");', "private _thresholdFunction = _effect;"),
        ("private _inArea = [_patient, _hazardType] call _fnc_inArea;", "private _inArea = (toLower _hazardType) in _gas;"),
        ("private _targets = allPlayers inAreaArray [ASLToAGL getPosASL _patient, _distance, _distance, 0, false, _distance];", "private _targets = [];"),
    ][:3]).replace("allPlayers inAreaArray [ASLToAGL getPosASL _patient, _distance, _distance, 0, false, _distance]", "[]")


def function(name, code):
    return f"ACM_CBRN_fnc_{name} = {{{code}}};\n"


SETUP = f"""
    private _isLocal = true; private _lives = true; private _playerLives = true; private _isPlayer = true; private _isHimself = true;
    private _face = ""; private _skill0 = 0.6; private _boss = _medic; private _bossCourage = 0.7; private _vehicleNow = objNull; private _gas = [];
    private _sent = []; private _flee = []; private _runs = 0; private _shown = [];
    private _n_inhalation_rate = 1; private _n_absorption_rate = 1; private _n_elimination_rate = -1; private _n_absorbant_eyes = 1; private _n_absorbant_skin = 1;
    private _effect = {{}};
    private _setVar = {{params ["_o", "_n", "_v", ["_public", false]]; if (_public) then {{_sent pushBack [_n, if (isNil "_v") then {{"nil"}} else {{_v}}];}}; if (isNil "_v") then {{_o setVariable [_n, nil];}} else {{_o setVariable [_n, _v];}};}};
    private _linear = {{params ["_lo", "_hi", "_x", "_a", "_b", ["_clamp", false]]; private _f = (_x - _lo) / (_hi - _lo); if (_clamp) then {{_f = (_f max 0) min 1;}}; _a + _f * (_b - _a)}};
    private _sentOf = {{private _n = toLower _this; (_sent select {{(toLower (_x select 0)) == _n}}) apply {{_x select 1}}}};
    ACM_CBRN_HazardType_Array = {AGENTS};
    ACM_CBRN_HazardType_ThresholdList = createHashMapFromArray (ACM_CBRN_HazardType_Array apply {{[toLower _x, [[0], [1], [1]]]}});
    ACM_CBRN_PPE_List = createHashMapFromArray [["suit", []], ["gasmask", ["mask"]], ["goggles", []], ["mask", []], ["mask_makeshift", []]];
    ACM_CBRN_Vehicle_List = createHashMapFromArray [["cbrn", []], ["sealed", ["box"]]];
    ACM_CBRN_chemicalAffectAISkill = true; ACM_CBRN_CSCauseBlindness = true; ACM_CBRN_chlorineCauseBlindness = true; ACM_CBRN_lewisiteCauseBlindness = true;
    ace_medical_fnc_adjustPainLevel = {{}}; ace_medical_status_fnc_setDead = {{}};
    CBA_fnc_targetEvent = {{if ((_this select 0) == "ace_ai_allowFleeing") then {{_flee pushBack ((_this select 1) select 1);}}; if ((_this select 0) == "ACM_CBRN_showBlindEffect") then {{_shown pushBack ((_this select 1) select 1);}};}};
    private _second = {{
        CBA_missionTime = CBA_missionTime + 1; _nowTime = _nowTime + 1;
        {{if (_x select 2) then {{[_x select 1, _forEachIndex] call (_x select 0);}};}} forEach +_handlers;
    }};
    private _running = {{{{_x select 2}} count _handlers}};
"""


def setup():
    code = SETUP + "ACME_fnc_setVarNet = {" + real(read("setVarNet")) + "};\nACME_fnc_setVarNetApprox = {" + real(read("setVarNetApprox")) + "};\n"
    # (the VM walks no hash map and has no break: the list of agents is a plain one here, walked to its end)
    states = real(source(CBRN.format("updateExposureEffects")), pairs=[("} forEach _y;\n} forEach GVAR(HazardType_List);", '} forEach ["CS", "Chlorine", "Sarin", "Lewisite"];\n} forEach ["Chemical"];'), ("break;", "")])
    code += function("updateExposureEffects", states) + function("initHazardUnit", handler())
    for name in ("setBlind", "canWashEyes", "handleAIEffects", "effectChlorine", "effectLewisite", "effectCS", "handleVehicleDoorOpen"):
        text = source(CBRN.format(name))
        code += function(name, real(text))
    return code


# --- 1: somebody joins ------------------------------------------------------------------------------------------------

def test_a_joining_player_changes_nobodys_detector():
    execute(setup() + f"""
        private _init = {{{real(source(CBRN.format("initUnit")))}}};
        [_patient] call _init;
        [_patient getVariable "ACM_CBRN_Detector_Alarm_State", "the alarm is not on from the start"] call _check;
        _patient setVariable ["ACM_CBRN_Detector_State", true]; _patient setVariable ["ACM_CBRN_Detector_Alarm_State", false];
        {{_isLocal = _x; [_patient] call _init;}} forEach [true, false];
        [_patient getVariable "ACM_CBRN_Detector_State", "the detector went off"] call _check;
        [!(_patient getVariable "ACM_CBRN_Detector_Alarm_State"), "the alarm is loud again"] call _check;
        [_sent isEqualTo [], "sent: " + str _sent] call _check;
    """)
    for reader in ("detectorPFH",):
        assert "QGVAR(Detector_State), false]" in source(CBRN.format(reader))


# --- 2, 8, 20: the zone -----------------------------------------------------------------------------------------------

def zone():
    text = source(CBRN.format("initHazardZone")).replace("\r\n", "\n")
    code = between(text, "private _PFH = [{\n", "}, 1, [_originObject")
    code = re.sub(r"\bisNull _originObject", "_gone", code)
    code = re.sub(r"deleteVehicle (_\w+);", r'_deleted pushBack "\1";', code)
    code = code.replace("_x getVariable [(format [\"ACM_CBRN_%1_PFH\", toLower _hazardType]), -1]", "(_pfhs getOrDefault [_x, -1])")
    return real(code, pairs=[
        ("nearestObjects [getPosATL _hazardRadius, [\"CAManBase\"], _scanRadius]", "+_onFoot"),
        ('_hazardRadius nearEntities [["LandVehicle", "Air", "Ship"], _scanRadius + 20]', "_vehicles"), ("crew _x", "_x"),
        ("unitIsUAV _x", '(_x == "drone pilot")'), ("_x distance _hazardRadius", "(_far getOrDefault [_x, 0])"),
        ("_nearHumans inAreaArray _hazardRadius", "_nearHumans select {!(_x in _outside)}"),
        ("(allPlayers select {alive _x}) inAreaArray _hazardRadius", "_players select {alive _x}"),
        ("(getPosATL _hazardRadius) params", "[0, 0, 0] params"), ("_originObject setPos [_radiusPosX, _radiusPosY, 0];", ""),
        ("objectParent _x", "(_rides getOrDefault [_x, objNull])"),   # (B452: who rides in which vehicle)
    ]).replace("alive _x", "!(_x in _dead)")


def zone_case(affect_ai="true"):
    return setup() + f"""
        private _onFoot = []; private _vehicles = []; private _players = []; private _dead = []; private _outside = []; private _gone = false;
        private _far = createHashMap; private _pfhs = createHashMap; private _deleted = []; private _reached = []; private _rides = createHashMap;
        CBA_fnc_targetEvent = {{_reached pushBack (_this select 2);}};
        private _origin = _patient; _origin setVariable ["ACM_CBRN_affectAI", {affect_ai}]; _origin setVariable ["ACM_CBRN_effectTimeout", -1];
        private _zonePass = {{[[_origin, 2, _medic, true, false, [5, 5, 0, false, -1], "Chemical_CS"], 0] call {{{zone()}}};}};
        _handlers pushBack [{{}}, [], true];
    """


def test_gas_reaches_the_crews_too_and_each_person_once():
    execute(zone_case() + """
        _onFoot = ["on foot", "in both", "dead one"]; _dead = ["dead one", "dead driver"]; _outside = ["beside it"];
        _vehicles = [["driver", "in both", "dead driver", "beside it", "tail gunner"], ["drone pilot"]]; _far set ["tail gunner", 9];
        call _zonePass;
        [_reached isEqualTo ["on foot", "in both", "driver"], str _reached] call _check;
        _pfhs set ["driver", 4]; _reached = []; call _zonePass;
        [!("driver" in _reached), "asked again while it runs"] call _check;
    """)


def test_a_contaminated_vehicle_ridden_through_the_gas_is_not_airing_out():
    # B452: the look at such vehicles comes every 30 s; the zone's own look, once a second, starts its count again
    execute(zone_case() + """
        private _car = _medic; _car setVariable ["ACM_CBRN_Vehicle_CleanAirSince", 400];
        _onFoot = ["on foot"]; _vehicles = [["driver", "beside it"]]; _outside = ["beside it"];
        _rides set ["beside it", _car]; call _zonePass;
        [(_car getVariable "ACM_CBRN_Vehicle_CleanAirSince") == 400, "its rider is not inside the zone"] call _check;
        _rides set ["driver", _car]; call _zonePass;
        [(_car getVariable "ACM_CBRN_Vehicle_CleanAirSince") == -1, str (_car getVariable "ACM_CBRN_Vehicle_CleanAirSince")] call _check;
        [("ACM_CBRN_Vehicle_CleanAirSince" call _sentOf) isEqualTo [], "the count is the server's own"] call _check;
    """)


def test_a_dead_player_in_the_gas_is_left_alone():
    execute(zone_case("false") + """
        _players = ["one", "two"]; _dead = ["two"]; _vehicles = [["an AI"]]; call _zonePass;
        [_reached isEqualTo ["one"], str _reached] call _check;
    """)


@pytest.mark.parametrize("ends", ["_gone = true;", '_origin setVariable ["ACM_CBRN_effectTimeout", 1];'])
def test_a_zone_that_zeus_deleted_leaves_the_list(ends):
    execute(zone_case() + f"""
        missionNamespace setVariable ["ACM_CBRN_chemical_cs_HazardZones", createHashMapFromArray [[2, [1]], [3, [1]]]];
        {ends} _origin setVariable ["ACM_CBRN_hazardType", nil]; call _zonePass;
        [keys (missionNamespace getVariable "ACM_CBRN_chemical_cs_HazardZones") isEqualTo [3], "the dead entry stayed"] call _check;
        ["_hazardRadius" in _deleted && {{!((_handlers select 0) select 2)}}, "still running"] call _check;
        [count ("ACM_CBRN_chemical_cs_HazardZones" call _sentOf) == 1, "nobody was told"] call _check;
    """)
    text = source(CBRN.format("initHazardZone"))
    for local in ("zoneID), _zoneID]", "affectAI), _affectAI]", "effectTimeout), _effectTimeOutTime]"):
        assert f"QGVAR({local};" in text
    assert "QGVAR(hazardType), _hazardType, true]" in text and "+_radiusDimensions, _hazardType]]" in text


# --- 3: the sealed vehicle --------------------------------------------------------------------------------------------

VEHICLE = """
    private _box = _medic; _vehicleNow = _box; private _exposed = {_box getVariable ["ACM_CBRN_Vehicle_Exposed_State", false]};
    private _door = {[_patient, "driver", _box, ""] call ACM_CBRN_fnc_handleVehicleDoorOpen; _box getVariable ["ACM_CBRN_Vehicle_Contaminated_State", false]};
"""


def test_a_sealed_vehicle_that_left_the_gas_stays_clean():
    execute(setup() + VEHICLE + """
        _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second; call _second;
        [call _exposed && {(_patient getVariable "ACM_CBRN_chemical_cs_Buildup") == 0}, "in the gas, doors shut"] call _check;
        _gas = []; call _second;
        [!(call _exposed), "still counts as in the gas"] call _check;
        [!(call _door), "contaminated far away"] call _check;
        [count ("ACM_CBRN_Vehicle_Exposed_State" call _sentOf) == 2, str _sent] call _check;
    """)


def test_a_door_in_the_gas_still_lets_it_in_and_is_told_once():
    execute(setup() + VEHICLE + """
        _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second;
        [call _door && {call _door}, "the door let nothing in"] call _check;
        [count ("ACM_CBRN_Vehicle_Contaminated_State" call _sentOf) == 1, "told again at each door"] call _check;
        call _second; [(_patient getVariable "ACM_CBRN_chemical_cs_Buildup") > 0, "contaminated and still protecting"] call _check;
    """)


def test_leaving_one_agent_for_another_is_not_leaving_the_gas():
    execute(setup() + VEHICLE + """
        _gas = ["chemical_cs", "chemical_sarin"];
        {[_patient, _x] call ACM_CBRN_fnc_initHazardUnit;} forEach ["Chemical_CS", "Chemical_Sarin"]; call _second;
        _gas = ["chemical_sarin"]; call _second; call _second;
        [call _exposed, "clean in the middle of the other agent"] call _check;
        [count ("ACM_CBRN_Vehicle_Exposed_State" call _sentOf) == 1, "back and forth"] call _check;
    """)


def test_an_open_vehicle_is_not_marked():
    execute(setup() + VEHICLE + """
        ACM_CBRN_Vehicle_List set ["sealed", []]; _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second;
        [!(call _exposed) && {(_patient getVariable "ACM_CBRN_chemical_cs_Buildup") > 0}, "an open truck"] call _check;
    """)


# --- 4: washing eyes --------------------------------------------------------------------------------------------------

def test_washed_eyes_are_done_until_the_gas_comes_back():
    execute(setup() + """
        private _wash = {[_patient] call ACM_CBRN_fnc_canWashEyes}; _n_absorbant_eyes = 1;
        [!(call _wash), "never in the gas"] call _check;
        _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second;
        [call _wash, "not offered after the gas"] call _check;
        _patient setVariable ["ACM_CBRN_EyesWashed", true]; _gas = []; call _second; call _second; call _second;
        [!(call _wash), "offered again right after washing"] call _check;
        _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second; call _second;
        [call _wash, "not offered after the next gas"] call _check;
        [("ACM_CBRN_EyesWashed" call _sentOf) isEqualTo [false], str _sent] call _check;
        _patient setVariable ["ACM_CBRN_EyesWashed", true]; _face = "mask"; call _second;
        [!(call _wash), "a gas mask keeps it out of his eyes"] call _check;
    """)


@pytest.mark.parametrize("agent", ["Chlorine", "Lewisite"])
def test_the_burning_agents_can_be_washed_out_in_the_first_life_too(agent):
    execute(setup() + f"""
        private _wash = {{[_patient] call ACM_CBRN_fnc_canWashEyes}};
        _patient setVariable ["ACM_CBRN_Chemical_{agent}_WasExposed", true]; [call _wash, "no full heal yet"] call _check;
        _patient setVariable ["ACM_CBRN_Chemical_{agent}_Blindness", true]; [!(call _wash), "water does not cure this"] call _check;
    """)


# --- 7: the cough handler ---------------------------------------------------------------------------------------------

def test_no_handler_is_left_when_the_gas_is_out_of_him_and_the_next_whiff_starts_one():
    execute(setup() + """
        private _whiff = {_gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; [(call _running) == 2, "handlers in the gas"] call _check; call _second; _gas = []; call _second; call _second; call _second;};
        call _whiff; [(call _running) == 0, "left running: " + str (call _running)] call _check;
        [(_patient getVariable "ACM_CBRN_LocalHandlers") isEqualTo [] && {(_patient getVariable "ACM_CBRN_CoughPFH") == -1}, "marks"] call _check;
        call _whiff; [(call _running) == 0 && {count _handlers == 4}, "the second time"] call _check;
    """)


# --- 9: what goes over the network ------------------------------------------------------------------------------------

def test_a_minute_in_chlorine():
    execute(setup() + """
        _effect = ACM_CBRN_fnc_effectChlorine; _gas = ["chemical_chlorine"]; [_patient, "Chemical_Chlorine"] call ACM_CBRN_fnc_initHazardUnit;
        for "_i" from 1 to 60 do {call _second;};
        private _count = {count (("ACM_CBRN_" + _this) call _sentOf)};
        [(_patient getVariable "ACM_CBRN_AirwayInflammation") == 60, "his own is exact"] call _check;
        {_x params ["_n", "_most"]; [(_n call _count) > 0 && {(_n call _count) <= _most}, _n + ": " + str (_n call _count)] call _check;} forEach
            [["AirwayInflammation", 13], ["SkinIrritation", 12], ["LungTissueDamage", 6], ["Blindness_State", 1], ["Chemical_Chlorine_Blindness", 1], ["Exposed_State", 1], ["Contaminated_State", 1], ["BreathingAbility_State", 1], ["BreathingAbility_Increase_State", 1]];
        _gas = []; call _second;
        {private _last = (("ACM_CBRN_" + _x) call _sentOf); _last = _last select (count _last - 1); [_last isEqualTo (_patient getVariable ("ACM_CBRN_" + _x)), "the others hold an old " + _x] call _check;} forEach ["AirwayInflammation", "SkinIrritation", "LungTissueDamage", "Exposed_State", "Contaminated_State"];
        _sent = []; for "_i" from 1 to 5 do {call _second;};
        [{!("Buildup" in (_x select 0))} count _sent == 0, "out of the gas: " + str _sent] call _check;
    """.replace('{!("Buildup" in (_x select 0))} count _sent == 0', '({((_x select 0) find "Buildup") < 0} count _sent) == 0'))


def test_a_lewisite_casualty_sends_capillary_damage_in_steps_and_its_end_exactly():
    execute(setup() + """
        private _step = {params ["_from", "_to"]; for "_b" from _from to _to step ([1, -1] select (_to < _from)) do {CBA_missionTime = CBA_missionTime + 1; _nowTime = _nowTime + 1; [_patient, _b, false, false, [false, false, false, 0]] call ACM_CBRN_fnc_effectLewisite;};};
        [51, 69] call _step; [count ("ACM_CBRN_CapillaryDamage" call _sentOf) == 1, "zero, every second: " + str _sent] call _check;
        [70, 95] call _step; private _sends = "ACM_CBRN_CapillaryDamage" call _sentOf; [count _sends <= 8 && {(_patient getVariable "ACM_CBRN_CapillaryDamage") > 20}, str _sends] call _check;
        [95, 51] call _step; _sends = "ACM_CBRN_CapillaryDamage" call _sentOf; [(_sends select (count _sends - 1)) == 0, "the end"] call _check;
    """)


def test_a_filter_is_used_up_for_the_next_owner_too():
    execute(setup() + """
        _face = "mask"; _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit;
        for "_i" from 1 to 65 do {call _second;};
        [(_patient getVariable "ACM_CBRN_Filter_State") == 535, "wear: " + str (_patient getVariable "ACM_CBRN_Filter_State")] call _check;
        [("ACM_CBRN_Filter_State" call _sentOf) isEqualTo [599, 569, 539], str ("ACM_CBRN_Filter_State" call _sentOf)] call _check;
        _patient setVariable ["ACM_CBRN_Filter_State", 3]; for "_i" from 1 to 5 do {call _second;};
        private _all = "ACM_CBRN_Filter_State" call _sentOf; [(_all select (count _all - 1)) == 0, "used up, and nobody was told: " + str _all] call _check;
    """)


@pytest.mark.parametrize("local,held,active,sends", [
    ("true", "false", "false", 0), ("true", "true", "true", 0), ("true", "false", "true", 1), ("true", "true", "false", 1), ("true", "nil", "false", 0),
    ("false", "false", "false", 1),   # washed by a medic: only the owner knows for sure
])
def test_blindness_is_sent_when_it_changes(local, held, active, sends):
    execute(setup() + f"""
        _isLocal = {local}; {f'_patient setVariable ["ACM_CBRN_Blindness_State", {held}];' if held != "nil" else ""} [_patient, {active}] call ACM_CBRN_fnc_setBlind;
        [count ("ACM_CBRN_Blindness_State" call _sentOf) == {sends} && {{_shown isEqualTo [{active}]}}, str [_sent, _shown]] call _check;
    """)


# --- 10, 18: a new body, a full heal ----------------------------------------------------------------------------------

def cbrn_reset():
    return real(source(CBRN.format("resetVariables")), pairs=[
        ("} forEach _y;\n} forEach GVAR(HazardType_List);", '} forEach ["CS", "Chlorine", "Sarin", "Lewisite"];\n} forEach ["Chemical"];')])


def infection_reset():
    return real(source("infection/functions/fnc_resetVariables.sqf"), "infection")


def eye_reset():
    return real(source("ophthalmology/functions/fnc_fullHealLocal.sqf"), "ophthalmology", [("TRACE_1(\"fullHealLocal\",_patient);", "")])


RESETS = {"cbrn": cbrn_reset, "infection": infection_reset, "eyes": eye_reset}


@pytest.mark.parametrize("which", RESETS)
def test_a_healthy_unit_that_spawns_or_respawns_sends_nothing(which):
    execute(setup() + f"""
        ACM_CBRN_fnc_clearBlindEffect = {{}}; ACM_ophthalmology_fnc_removeEyeShieldLocal = {{}}; ACM_ophthalmology_fnc_resetVisualEffects = {{}};
        ACM_infection_activePatients = [_patient]; ACM_ophthalmology_activePatients = [_patient];
        for "_i" from 1 to 2 do {{[_patient] call {{{RESETS[which]()}}};}};
        [_sent isEqualTo [], "sent: " + str _sent] call _check;
    """)


@pytest.mark.parametrize("which,held", [
    ("cbrn", {"Exposed_State": "true", "BreathingAbility_State": "0.5", "EyesWashed": "true", "AirwaySpasm": "true", "Detector_Alarm_State": "false", "IsImmune": "true",
              "AirwayInflammation": "40", "SkinIrritation": "[1,2,3,4,5,6]", "Filter_State": "12", "chemical_cs_Buildup": "30", "chemical_cs_WasExposed": "true", "Blindness_State": "true"}),
    ("infection", {"Infection_Stage": "2", "Infection_Site": '"body"', "Fever_Offset": "1.6", "Coag_Mult": "1.2", "Sepsis_Permanent": "true", "Infection_EligibleTime": "77"}),
    ("eyes", {"dustInjuryLight": "2", "eyeInjuries": "[0,1]", "eyeInjurySevere": "true", "ocularPermanent": "true", "eyeShieldItem": '"x"', "eyeShieldIndex": "1"}),
])
def test_a_sick_one_is_reset_everywhere_once(which, held):
    addon = {"cbrn": "CBRN", "infection": "infection", "eyes": "ophthalmology"}[which]
    good = {"Exposed_State": "false", "BreathingAbility_State": "1", "EyesWashed": "false", "AirwaySpasm": "false", "Detector_Alarm_State": "true", "IsImmune": "false",
            "AirwayInflammation": "0", "SkinIrritation": "[0,0,0,0,0,0]", "Filter_State": "600", "chemical_cs_Buildup": "0", "chemical_cs_WasExposed": "false", "Blindness_State": "false",
            "Infection_Stage": "0", "Infection_Site": '""', "Fever_Offset": "0", "Coag_Mult": "1", "Sepsis_Permanent": "false", "Infection_EligibleTime": "-1",
            "dustInjuryLight": "0", "eyeInjuries": "[1,1]", "eyeInjurySevere": "false", "ocularPermanent": "false", "eyeShieldItem": '""', "eyeShieldIndex": "-1"}
    execute(setup() + f"""
        ACM_CBRN_fnc_clearBlindEffect = {{}}; ACM_ophthalmology_fnc_removeEyeShieldLocal = {{}}; ACM_ophthalmology_fnc_resetVisualEffects = {{}};
        ACM_infection_activePatients = [_patient]; ACM_ophthalmology_activePatients = [_patient];
        {"".join(f'_patient setVariable ["ACM_{addon}_{k}", {v}];' for k, v in held.items())}
        for "_i" from 1 to 2 do {{[_patient] call {{{RESETS[which]()}}};}};
        {"".join(f'''[(_patient getVariable "ACM_{addon}_{k}") isEqualTo {good[k]} && {{("ACM_{addon}_{k}" call _sentOf) isEqualTo [{good[k]}]}}, "{k}: " + str ("ACM_{addon}_{k}" call _sentOf)] call _check;''' for k in held)}
        [count _sent == {len(held)}, str _sent] call _check;
    """)


def test_a_drive_the_others_hold_an_older_step_of_is_still_reset():
    """His own value has come down to 0 already, the last small step was not sent yet."""
    execute(setup() + f"""
        ACM_infection_activePatients = [];
        [_patient, "ACM_infection_HR_Adjust", 0.04, 0.05, 5] call ACME_fnc_setVarNetApprox; [_patient, "ACM_infection_HR_Adjust", 0, 0.05, 5] call ACME_fnc_setVarNetApprox;
        [("ACM_infection_HR_Adjust" call _sentOf) isEqualTo [0.04], "the case"] call _check;
        [_patient] call {{{infection_reset()}}};
        [("ACM_infection_HR_Adjust" call _sentOf) isEqualTo [0.04, 0], str _sent] call _check;
    """)


@pytest.mark.parametrize("himself,player_lives,cleared", [("true", "true", 1), ("false", "true", 0), ("false", "false", 1)])
def test_healing_an_ai_does_not_give_the_blinded_player_his_sight(himself, player_lives, cleared):
    """The last case is a respawn: ACE_player can still be the dead body when the new one is reset."""
    execute(setup() + f"""
        private _clears = 0; ACM_CBRN_fnc_clearBlindEffect = {{_clears = _clears + 1;}};
        _isHimself = {himself}; _playerLives = {player_lives}; [_patient] call {{{cbrn_reset()}}};
        [_clears == {cleared}, str _clears] call _check;
    """)


# --- 16: the cloud ----------------------------------------------------------------------------------------------------

def test_each_machine_makes_and_removes_its_own_cloud():
    text = source(CBRN.format("spawnChemicalMist")).replace("\r\n", "\n")
    assert '"#particlesource" createVehicleLocal getPosATL _object;' in text and "createVehicle getPos" not in text
    watch = between(text, "[{\n", "}, 1, [_object, _mistObject]] call CBA_fnc_addPerFrameHandler;")
    assert "exitWith" not in text[text.index("createVehicleLocal"):text.index("[{\n")]     # nothing leaves between making and watching
    watch = real(watch.replace("isNull _object", "_gone").replace("deleteVehicle _mistObject;", "_deleted = _deleted + 1;"))
    execute(setup() + f"""
        private _gone = false; private _deleted = 0; _patient setVariable ["ACM_CBRN_hazardType", "chemical_cs"]; _handlers pushBack [{{{watch}}}, [_patient, _medic], true];
        call _second; call _second; [_deleted == 0, "gone too early"] call _check;
        _gone = true; call _second; call _second; [_deleted == 1 && {{(call _running) == 0}}, "stayed"] call _check;
    """)


# --- 19: an AI after the gas ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("seconds", [1, 12])
def test_an_ai_is_himself_again_after_the_gas(seconds):
    execute(setup() + f"""
        _isPlayer = false; _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit;
        for "_i" from 1 to {seconds} do {{call _second;}};
        [_skill0 == 0 && {{(_flee select 0) == 1}}, "in the gas"] call _check;
        _gas = []; for "_i" from 1 to {seconds + 2} do {{call _second;}};
        [_skill0 == 0.6, "skill " + str _skill0] call _check;
        [abs ((_flee select (count _flee - 1)) - 0.3) < 0.001, "still flees: " + str _flee] call _check;
        [isNil {{_patient getVariable "ACM_CBRN_AISkill_BeforeGas"}} && {{isNil {{_patient getVariable "ACM_CBRN_AIFlees"}}}}, "marks"] call _check;
        [count ("ACM_CBRN_AISkill_BeforeGas" call _sentOf) == 2 && {{count ("ACM_CBRN_AIFlees" call _sentOf) == 2}}, "sent once each way"] call _check;
    """)


@pytest.mark.parametrize("place,runs", [("", True), ("ACM_CBRN_Vehicle_List set [\"sealed\", []]; _vehicleNow = _medic;", False)])
def test_gas_in_a_vehicle_moves_nobody_out_of_his_seat(place, runs):
    """The zones reach the crews now. They choke and lose their nerve; only who is on foot is told to run."""
    execute(setup() + f"""
        _isPlayer = false; {place} _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second;
        [_skill0 == 0 && {{(_flee select 0) == 1}}, "not reached"] call _check; [_runs == {int(runs)}, str _runs] call _check;
    """)


def test_a_leader_who_is_still_in_the_gas_does_not_make_his_men_flee():
    execute(setup() + """
        _isPlayer = false; _boss setVariable ["ACM_CBRN_AISkill_BeforeGas", 0.8]; _bossCourage = 0;
        _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second; _gas = []; call _second; call _second; call _second;
        [abs ((_flee select (count _flee - 1)) - 0.2) < 0.001, str _flee] call _check;
    """)


def test_an_ai_with_a_second_agent_in_him_waits_for_that_one():
    execute(setup() + """
        _isPlayer = false; _gas = ["chemical_cs", "chemical_sarin"]; {[_patient, _x] call ACM_CBRN_fnc_initHazardUnit;} forEach ["Chemical_CS", "Chemical_Sarin"]; call _second;
        _gas = ["chemical_sarin"]; call _second; call _second; call _second; [_skill0 == 0, "too early"] call _check;
        _gas = []; for "_i" from 1 to 6 do {call _second;}; [_skill0 == 0.6, "never: " + str _skill0] call _check;
    """)


def test_an_ai_that_never_fled_keeps_what_the_mission_set():
    """A training patient with an absorbed dose is told never to flee (allowFleeing 0); no gas of a zone reaches him."""
    execute(setup() + """
        _isPlayer = false; _patient setVariable ["ACM_CBRN_chemical_sarin_Buildup", 8]; [_patient, "Chemical_Sarin"] call ACM_CBRN_fnc_initHazardUnit;
        for "_i" from 1 to 12 do {call _second;}; [_flee isEqualTo [] && {_skill0 == 0.6}, str [_flee, _skill0]] call _check;
    """)


def test_an_ai_that_respawns_or_is_healed_in_the_gas_has_his_own_skill():
    execute(setup() + f"""
        ACM_CBRN_fnc_clearBlindEffect = {{}}; private _reset = {{[_patient] call {{{cbrn_reset()}}};}};
        _isPlayer = false; _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second;
        [_skill0 == 0, "the case"] call _check; call _reset; [_skill0 == 0.6, "not given back"] call _check;
        for "_i" from 1 to 6 do {{call _second;}}; [_skill0 == 0, "healed, and still in the gas"] call _check;
        _gas = []; for "_i" from 1 to 9 do {{call _second;}}; [_skill0 == 0.6, "after it: " + str _skill0] call _check;
    """)


def test_a_dead_ai_and_one_that_left_this_machine_get_nothing():
    for gone in ("_lives = false;", "_isLocal = false;"):
        execute(setup() + f"""
            _isPlayer = false; _gas = ["chemical_cs"]; [_patient, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit; call _second;
            {gone} call _second; call _second; [_skill0 == 0 && {{(call _running) == 0}}, "given back here"] call _check;
        """)
