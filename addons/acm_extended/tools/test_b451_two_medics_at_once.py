"""v1.4.1.2: two medics treat one casualty at the same moment on a dedicated server (2026-12-24).

The casualty belongs to a third machine, so each medic's own check still says "free" while the other's needle, airway or
dial is on its way. The checked-out SQF runs in SQF-VM: the owner keeps the first and the second medic gets his item
back. Inventory, events, timers and the network are stand-ins; Arma's own delivery is not simulated here.
"""
import re

import pytest

from test_b156_coagulation_runtime import setup as coag_setup, function as coag_function
from test_b156_procedure_supplies import io_setup, iv_setup, engine_code
from test_b205_network_snapshot_execution import setup as network_setup
from test_b281_flight_scheduler import adapt as engine
from test_chest_entry_timing import setup as chest_setup
from test_historical_medication_retirement import catheter_setup
from test_historical_procedure_trays import source
from test_menu_death_lifecycle import ROOT, adapt, execute, read

PARTS = '["head","body","leftarm","rightarm","leftleg","rightleg"]'


# --- IO needles and IV catheters -----------------------------------------------------------------------------

@pytest.mark.parametrize("iv,site,first,second", [(False, -1, 3, 4), (True, 1, 2, 1)])
def test_owner_keeps_the_first_needle_and_sends_the_second_item_back(iv, site, first, second):
    flag = str(iv).lower()
    execute(catheter_setup() + '''
        private _colleague=missionNamespace;
        _patient setVariable ["ACM_circulation_IV_Placement",[[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0]]];
        _patient setVariable ["ACM_circulation_IO_Placement",[0,0,0,0,0,0]];
    ''' + f'''
        [_medic,_patient,"leftleg",{first},{flag},{site},-1,[_medic,"first item",objNull]] call ACM_circulation_fnc_setIVLocal;
        [count _events==0,"an accepted needle was answered"] call _check;
        private _line=str (_patient getVariable "ACME_medicationLineGenerations");
        _patient setVariable ["ACME_pendingFlush",[["leftleg","drug",2,0,0,{site}]]];
        [_colleague,_patient,"leftleg",{second},{flag},{site},-1,[_colleague,"second item",objNull]] call ACM_circulation_fnc_setIVLocal;
        private _placed=if ({flag}) then {{((_patient getVariable "ACM_circulation_IV_Placement") select 4) select {max(site, 0)}}}
            else {{(_patient getVariable "ACM_circulation_IO_Placement") select 4}};
        [_placed=={first},"the second needle replaced the first"] call _check;
        [str (_patient getVariable "ACME_medicationLineGenerations")==_line
            && {{count (_patient getVariable "ACME_pendingFlush")==1}},"the refused needle disturbed the running line"] call _check;
        [count _events==1,"the second medic was not answered exactly once"] call _check;
        (_events select 0) params ["_to","_operation","_answer"];
        [_to isEqualTo _colleague && {{_operation=="ivSite"}} && {{(_answer select 7) isEqualTo [_colleague,"second item",objNull]}},
            "the item went to the wrong medic"] call _check;
        // Zeus and AI medics place without a paid item: refused as well, but nothing is made out of nothing
        [objNull,_patient,"leftleg",{second},{flag},{site}] call ACM_circulation_fnc_setIVLocal;
        [count _events==1,"a needle nobody paid for was given back"] call _check;
        [_medic,_patient,"leftleg",0,{flag},{site},-1] call ACM_circulation_fnc_setIVLocal;
        [_colleague,_patient,"leftleg",{second},{flag},{site},-1,[_colleague,"second item",objNull]] call ACM_circulation_fnc_setIVLocal;
        [count _events==1,"an emptied site still refuses a needle"] call _check;
    ''')


@pytest.mark.parametrize("cargo", [False, True])
def test_io_request_names_the_item_and_its_real_source(cargo):
    seed = ('_patient setVariable ["fixtureParent",missionNamespace];missionNamespace setVariable ["fixtureCargo",["ACME_IO_FAST"]];'
            if cargo else '_patient setVariable ["fixtureStock",["ACME_IO_FAST"]];')
    execute(io_setup() + seed + '''
        _occupied=false;
        private _native=[_medic,_patient,["ACME_IO_FAST"]] call ace_medical_treatment_fnc_useItem;
        _native params ["_itemUser","_usedItem","_createLitter"];
        call _ioStart;call _ioSuccess;
        private _refund=((_nativePlacements select 0) select 1) param [7,[]];
    ''' + f'[_refund isEqualTo [_patient,"ACME_IO_FAST",{"missionNamespace" if cargo else "objNull"}],"the owner cannot send the kit back to where it came from"] call _check;')


def iv_owner():
    has_iv = (ROOT / "addons/circulation/functions/fnc_hasIV.sqf").read_text()
    has_iv = has_iv.replace("GET_IV(_patient)", '(_patient getVariable ["ACM_circulation_IV_Placement",[]])').replace("ALL_BODY_PARTS", PARTS)
    place = source("ivPlacementLocal").replace("_vehicle addItemCargoGlobal [_item, 1]", "[_vehicle,_item] call _addCargo")
    return iv_setup() + '''
        private _colleague=missionNamespace;private _hints=[];private _later=[];
        ace_common_fnc_displayTextStructured={_hints pushBack _this;};
        CBA_fnc_waitAndExecute={_later pushBack _this;};
        ACME_fnc_clinicalEpoch={1};
        _patient setVariable ["ACM_circulation_IV_Placement",[[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0]]];
        CBA_fnc_localEvent={
            _nativePlacements pushBack _this;(_this select 1) params ["_m","_p","_part","_type","_iv","_site"];
            ((_p getVariable "ACM_circulation_IV_Placement") select (''' + PARTS + ''' find _part)) set [_site,_type];
        };
        private _hubRow={params ["_part","_site","_uid","_gauge","_done"];
            [_part,"front",0.5,0.5,"hub","","",_gauge,0,1,_site,0,1,1,_uid,_done,[]]};
    ''' + "ACM_circulation_fnc_hasIV={" + engine_code(has_iv) + "};ACME_fnc_ivPlacementLocal={" + engine_code(place) + "};"


@pytest.mark.parametrize("part,site,mark_part,mark_site", [("leftarm", 1, "leftarm", "middle"), ("head", 0, "ej", "left")])
def test_second_catheter_leaves_the_first_with_its_hub_and_finished_steps(part, site, mark_part, mark_site):
    execute(iv_owner() + f'''
        [_medic,_patient,"{part}",1,{site},1,[]] call ACME_fnc_ivPlacementLocal;
        _patient setVariable ["ACME_IV_Marks",[["{mark_part}","{mark_site}","first",16,[true,true,true,true]] call _hubRow]];
        [_colleague,_patient,"{part}",2,{site},1,[]] call ACME_fnc_ivPlacementLocal;
        // his own hub mark and leak flag come right behind the request
        _patient setVariable ["ACME_IV_Marks",[["{mark_part}","{mark_site}","second",14,[false,false,false,false]] call _hubRow]];
        _patient setVariable ["ACME_ivCompromised_{part}_{site}",true];
        [count _nativePlacements==1,"the second catheter replaced the first"] call _check;
        private _answer=(_dispatches select {{(_x select 1)=="ivSite"}}) select 0;
        [(_answer select 0) isEqualTo _colleague,"the wrong medic was answered"] call _check;
        (_answer select 2) call ACME_fnc_ivPlacementLocal;
        [_refunds isEqualTo [[_colleague,"ACME_IV_14g"]],"the catheter paid at the puncture did not come back once"] call _check;
        [count _hints==1 && {{((_hints select 0) select 2) isEqualTo _colleague}},"the second medic was not told"] call _check;
        {{(_x select 1) call (_x select 0);}} forEach _later;
        private _marks=_patient getVariable "ACME_IV_Marks";
        [count _marks==1 && {{((_marks select 0) select 14)=="first"}} && {{((_marks select 0) select 15) isEqualTo [true,true,true,true]}},
            "the first catheter lost its hub or its finished steps"] call _check;
        [isNil {{_patient getVariable "ACME_ivCompromised_{part}_{site}"}},"the first catheter took over the second one's leak"] call _check;
    ''')


def test_first_catheter_pulled_in_the_meantime_does_not_come_back():
    execute(iv_owner() + '''
        [_medic,_patient,"leftarm",1,1,1,[]] call ACME_fnc_ivPlacementLocal;
        _patient setVariable ["ACME_IV_Marks",[["leftarm","middle","first",16,[true,true,true,true]] call _hubRow]];
        [_colleague,_patient,"leftarm",2,1,1,[]] call ACME_fnc_ivPlacementLocal;
        _patient setVariable ["ACME_IV_Marks",[]];
        ((_patient getVariable "ACM_circulation_IV_Placement") select 2) set [1,0];
        {(_x select 1) call (_x select 0);} forEach _later;
        [(_patient getVariable "ACME_IV_Marks") isEqualTo [],"a hub without a catheter was drawn"] call _check;
    ''')


def test_open_receipt_is_refunded_once_instead_of_a_second_catheter():
    execute(iv_owner() + '''
        [_colleague,_patient,"leftarm",2,0,1,[]] call ACME_fnc_ivPlacementLocal;
        _medic setVariable ["fixtureStock",["ACME_IV_16g"]];
        uiNamespace setVariable ["ACME_IV_InsFunded",false];
        call _register;
        private _request=((_dispatches select {(_x select 1)=="ivSite"}) select 0) select 2;
        _request call ACME_fnc_ivPlacementLocal;
        private _answer=(_dispatches select {(_x select 1)=="ivSite"}) select 1;
        (_answer select 2) call ACME_fnc_ivPlacementLocal;
        [_refunds isEqualTo [[_medic,"ACME_IV_16g"]],"the catheter came back twice or not at all"] call _check;
        [count (missionNamespace getVariable ["ACME_supplyReceipts",createHashMap])==0,"the receipt stayed open"] call _check;
    ''')


# --- airway adjuncts -----------------------------------------------------------------------------------------

def airway_setup():
    text = (ROOT / "addons/airway/functions/fnc_insertAirwayItem.sqf").read_text()
    for old, new in (("GET_AIRWAY_INFLAMMATION(_patient)", "0"), ("AIRWAY_INFLAMMATION_THRESHOLD_SERIOUS", "50"),
                     ("IS_UNCONSCIOUS(_patient)", "true"), ("serverTime", "_serverClock"),
                     ("!isNull (_this select 1)", "true"),
                     ("netId _medic", '(_medic getVariable "fixtureId")'), ("netId _other", '(_other getVariable "fixtureId")')):
        assert old in text, old
        text = text.replace(old, new)
    return '''
        private _colleague=missionNamespace;private _serverClock=12;private _returned=[];private _later=[];
        ace_common_fnc_addToInventory={_returned pushBack +_this;};
        ace_medical_treatment_fnc_addToTriageCard={};
        CBA_fnc_waitAndExecute={_later pushBack _this;};
        private _oral={_patient getVariable ["ACM_airway_AirwayItem_Oral",""]};
    ''' + "ACM_airway_fnc_insertAirwayItem={" + adapt(text, "airway") + "};"


@pytest.mark.parametrize("mine,his", [("2:10", "3:4"), ("3:4", "2:10")])
def test_exactly_one_of_two_medics_waits_for_the_other(mine, his):
    """Each machine holds the other's work mark, because that one arrived after its own."""
    execute(airway_setup() + f'''
        _medic setVariable ["fixtureId","{mine}"];_colleague setVariable ["fixtureId","{his}"];
        _patient setVariable ["ACME_airwayWork",[_colleague,"i-gel",13]];
        [_medic,_patient,"OPA"] call ACM_airway_fnc_insertAirwayItem;
        private _iWait=count _later==1;
        [_iWait==((call _oral)==""),"waited and inserted, or neither"] call _check;
        // the same moment on the other machine
        _patient setVariable ["ACM_airway_AirwayItem_Oral",""];_later=[];
        _patient setVariable ["ACME_airwayWork",[_medic,"OPA",13]];
        [_colleague,_patient,"SGA"] call ACM_airway_fnc_insertAirwayItem;
        [(count _later==1) isNotEqualTo _iWait,"both went first or both waited"] call _check;
        [count _returned==0,"an item came back before anything was decided"] call _check;
    ''')


def test_waiting_medic_gets_the_item_back_or_inserts_after_a_cancel():
    execute(airway_setup() + '''
        _medic setVariable ["fixtureId","3:4"];_colleague setVariable ["fixtureId","2:10"];
        _patient setVariable ["ACME_airwayWork",[_colleague,"i-gel",13]];
        [_medic,_patient,"OPA"] call ACM_airway_fnc_insertAirwayItem;
        [((_later select 0) select 2)==1,"did not wait until the colleague is done"] call _check;
        _patient setVariable ["ACM_airway_AirwayItem_Oral","SGA"];
        (_later select 0) params ["_code","_args"];_args call _code;
        [(call _oral)=="SGA" && {_returned isEqualTo [[_medic,"ACME_OPA"]]},"the later item replaced the first or was lost"] call _check;
        // the colleague broke off: the slot is still empty, and a second look never waits again
        _patient setVariable ["ACM_airway_AirwayItem_Oral",""];_returned=[];
        _args call _code;
        [(call _oral)=="OPA" && {count _later==1} && {count _returned==0},"a colleague's cancelled try blocked the airway"] call _check;
    ''')


@pytest.mark.parametrize("work", ['[]', '[_medic,"OPA",13]', '[_colleague,"i-gel",11]', '[objNull,"i-gel",13]'])
def test_one_medic_alone_never_waits(work):
    execute(airway_setup() + f'''
        _medic setVariable ["fixtureId","3:4"];_colleague setVariable ["fixtureId","2:10"];
        _patient setVariable ["ACME_airwayWork",{work}];
        [_medic,_patient,"OPA"] call ACM_airway_fnc_insertAirwayItem;
        [(call _oral)=="OPA" && {{count _later==0}} && {{count _returned==0}},"an ordinary insertion was held up"] call _check;
    ''')


# --- ventilator dials ----------------------------------------------------------------------------------------

def dial_setup():
    text = read("ventPanelInit")
    text = text.split('_dlg displayAddEventHandler ["MouseZChanged", {', 1)[1].split("\n}];", 1)[0]
    for old, new in (("allPlayers", "_players"), ("_x distance _target < 10", '_x getVariable "near"'),
                     ("netId _x", '(_x getVariable "fixtureId")'), ("netId player", "_myId"),
                     ("_target setVariable [_name, _shown, true]", "[_name,_shown] call _send")):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return '''
        private _later=[];private _sent=[];
        private _replicaA=profileNamespace;private _replicaB=missionNamespace;
        uiNamespace setVariable ["fixtureId","2:10"];uiNamespace setVariable ["near",true];
        parsingNamespace setVariable ["fixtureId","3:4"];parsingNamespace setVariable ["near",true];
        private _players=[parsingNamespace,uiNamespace];private _myId="2:10";
        CBA_fnc_waitAndExecute={_later pushBack _this;};
        ACME_fnc_minigameInputMouse={false};
        ACME_fnc_ventPanelKnob={
            private _t=uiNamespace getVariable "ACME_vent_target";
            _t setVariable ["ACME_vent_peep",(_t getVariable ["ACME_vent_peep",5])+(_this select 0)];
        };
        // a public write reaches every machine
        private _send={_sent pushBack _this;{_x setVariable _this;} forEach [_replicaA,_replicaB];};
        {_x setVariable ["ACME_vent_peep",5];} forEach [_replicaA,_replicaB];
        uiNamespace setVariable ["ACME_vent_target",_replicaA];
        private _run={params ["_row"];(_row select 1) call (_row select 0);};
    ''' + "ACME_fnc_ventDeviceFields={" + adapt(read("ventDeviceFields")) + "};private _wheel={" + adapt(text) + "};"


def test_one_medic_turning_the_dial_sends_nothing_extra():
    execute(dial_setup() + '''
        {_nowTime=_x;[objNull,1] call _wheel;} forEach [10,10.1,10.2];
        {[_x] call _run;} forEach +_later;
        [count _later==3 && {count _sent==0},"a dial turned by one medic made more traffic"] call _check;
    ''')


def test_two_medics_on_one_dial_end_on_the_same_setting():
    execute(dial_setup() + '''
        _nowTime=10;[objNull,1] call _wheel;                       // medic A: 6
        private _atA=uiNamespace getVariable "ACME_vent_turnedAt_ACME_vent_peep";
        uiNamespace setVariable ["ACME_vent_target",_replicaB];
        _nowTime=10.05;[objNull,-1] call _wheel;                   // medic B: 4, before A's 6 arrives
        _replicaA setVariable ["ACME_vent_peep",4];_replicaB setVariable ["ACME_vent_peep",6]; // each gets the other's
        private _first=+_later;_later=[];
        _myId="3:4";[_first select 1] call _run;
        uiNamespace setVariable ["ACME_vent_turnedAt_ACME_vent_peep",_atA];
        _myId="2:10";[_first select 0] call _run;
        [count _later==2,"both medics must notice the other's value"] call _check;
        private _waits=_later apply {_x select 2};
        [abs ((_waits select 0)-(_waits select 1))>0.6,"both would send again in the same moment"] call _check;
        private _order=if ((_waits select 0)<(_waits select 1)) then {[0,1]} else {[1,0]};
        {[_later select _x] call _run;} forEach _order;
        [(_replicaA getVariable "ACME_vent_peep")==(_replicaB getVariable "ACME_vent_peep"),"the two panels still differ"] call _check;
        [count _sent==1,"more than one message settled it"] call _check;
    ''')


@pytest.mark.parametrize("screen,flipped,painted", [("params", False, 1), ("alerts2", False, 1), ("live", False, 0), ("params", True, 0)])
def test_page_shows_the_settled_number_and_keeps_its_row(screen, flipped, painted):
    """PARAMS and ALERTS write their numbers only when the page opens or this medic turns the dial."""
    execute(dial_setup() + f'''
        private _painted=[];
        ACME_fnc_ventPanelShowScreen={{_painted pushBack [_this select 0,_replicaA getVariable "ACME_vent_peep"];
            {{uiNamespace setVariable [_x,0];}} forEach ["ACME_vent_selIdx","ACME_vent_editingParam"];}};
        ACME_fnc_ventPanelListRefresh={{}};
        {{uiNamespace setVariable _x;}} forEach [["ACME_vent_screen","{screen}"],["ACME_vent_powered",true],
            ["ACME_vent_flipped",{str(flipped).lower()}],["ACME_vent_selIdx",2],["ACME_vent_editingParam",2]];
        _nowTime=10;[objNull,1] call _wheel;                       // this medic: 6
        _replicaA setVariable ["ACME_vent_peep",4];                // the other medic's value arrives
        [_later select 0] call _run;
        _replicaA setVariable ["ACME_vent_peep",7];                // and he has settled it before this medic's turn
        [_later select 1] call _run;
        [count _sent==0,"a settled value was overwritten"] call _check;
        [count _painted=={painted} && {{_painted isEqualTo [] || {{((_painted select 0) select 1)==7}}}},"the panel keeps an old number"] call _check;
        [(uiNamespace getVariable "ACME_vent_selIdx")==2 && {{(uiNamespace getVariable "ACME_vent_editingParam")==2}},
            "the medic was thrown off the row he is turning"] call _check;
    ''')


def test_ventilator_taken_off_meanwhile_gets_no_empty_setting():
    # ACME_fnc_ventPatientClear removes the settings; SQF-VM keeps a removed variable as nil, so its default is written
    execute(dial_setup() + '''
        _nowTime=10;[objNull,1] call _wheel;
        _replicaA setVariable ["ACME_vent_peep",""];
        {[_x] call _run;} forEach +_later;
        [count _later==1 && {count _sent==0},"a removed setting came back as an empty text"] call _check;
    ''')


def test_a_dial_that_is_still_turning_is_left_alone():
    execute(dial_setup() + '''
        _nowTime=10;[objNull,1] call _wheel;
        _replicaA setVariable ["ACME_vent_peep",9];
        [_later select 0] call _run;
        [count _later==2,"another medic's value was not noticed"] call _check;
        _replicaA setVariable ["ACME_vent_peep",10];
        [_later select 1] call _run;
        [count _sent==0,"an old value was sent over a dial that is being turned"] call _check;
    ''')


# --- cooling after an owner change ---------------------------------------------------------------------------

def cooling_setup():
    text = read("hypothermiaTick")
    text = text[text.index("    private _bv = _u getVariable"):text.index("    // the injury-driven cold load")]
    return coag_setup() + network_setup() + coag_function("hypothermiaTemperatureCommit") + r'''
        ace_medical_status_fnc_getBloodPressure={[80,120]};ace_medical_status_fnc_getBloodLoss={1};
        private _bloodNormal=6;private _hpmkOn=false;
        private _lossPackets={count (_packets select {(_x select 0)=="acme_hypo_cumloss"})};
        private _step={params ["_volume"];private _u=_patient;_patient setVariable ["ACM_circulation_Blood_Volume",_volume];
    ''' + engine(text) + "};"


def test_healthy_casualty_sends_nothing_and_bleeding_sends_quarter_liters():
    execute(cooling_setup() + r'''
        for "_i" from 1 to 20 do {[6] call _step;};
        [(call _lossPackets)==0,"an unhurt soldier was published"] call _check;
        for "_i" from 1 to 40 do {[6-0.05*_i] call _step;};
        [abs ((_patient getVariable "ACME_hypo_cumLoss")-2)<0.001,"the owner lost count of the blood"] call _check;
        [(call _lossPackets)<=9,"every tick was sent"] call _check;
        [abs ((parseNumber (_wire get "acme_hypo_cumloss"))-2)<0.26,"a new owner would start far off"] call _check;
    ''')


def test_new_and_returning_owner_go_on_without_a_false_loss():
    execute(cooling_setup() + r'''
        [6] call _step;[5] call _step;
        private _told=parseNumber (_wire get "acme_hypo_cumloss");
        // the next machine: it knows only what was sent and has no reading of its own (SQF-VM keeps a cleared
        // variable as nil, so the missing period is written as its default)
        _patient setVariable ["ACME_hypo_cumLoss",_told];_patient setVariable ["ACME_hypo_lastBV",99];
        _patient setVariable ["ACME_hypo_lastBVPeriod",-1];_patient setVariable ["ACME_providerLocalityEpoch",1];
        [4.9] call _step;[4.8] call _step;
        [(_patient getVariable "ACME_hypo_cumLoss")>0.7,"cooling from blood loss began at zero again"] call _check;
        // back on the first machine: its last reading (5 l) is old, the liter in between is counted already
        private _before=_patient getVariable "ACME_hypo_cumLoss";
        _patient setVariable ["ACME_hypo_lastBV",5];_patient setVariable ["ACME_hypo_lastBVPeriod",0];
        _patient setVariable ["ACME_providerLocalityEpoch",2];
        [3.8] call _step;
        [abs ((_patient getVariable "ACME_hypo_cumLoss")-_before)<0.001,"an old reading counted the loss twice"] call _check;
        [3.7] call _step;
        [abs ((_patient getVariable "ACME_hypo_cumLoss")-_before-0.1)<0.001,"the returning owner stopped counting"] call _check;
    ''')


# --- chest seal preparation ----------------------------------------------------------------------------------

@pytest.mark.parametrize("before,after,interrupted", [("[2,1]", "[3,1]", True), ("[]", "[2,0]", False), ("[2,1]", "[2,1]", False)])
def test_chest_preparation_ends_only_for_a_real_owner_change(before, after, interrupted):
    execute(chest_setup() + f'''
        private _told=[];ACME_fnc_netNotice={{_told pushBack _this;}};
        _patient setVariable ["ACME_vent_batterySwapOwnerPeriod",{before}];
        [_medic,_patient] call ACME_fnc_chestSealOpen;
        call _entryTick;
        _patient setVariable ["ACME_vent_batterySwapOwnerPeriod",{after}];
        call _entryTick;
        [((uiNamespace getVariable ["ACME_CS_SessionToken",""])=="") isEqualTo {str(interrupted).lower()},"wrong reaction to the owner's period"] call _check;
        [count _told=={int(interrupted)},"the medic was not told, or told for nothing"] call _check;
    ''')


def test_chest_preparation_does_not_ask_a_client_for_the_owner_number():
    code = "\n".join(line.split("//", 1)[0] for line in read("chestSealOpen").splitlines())
    assert not re.search(r"\bowner\s+_", code)


# --- ventilator: the medic leaves the game before his machine answers ---------------------------------------------

@pytest.mark.parametrize("supplier,marked,left,asked,mark", [
    ("", "vent:1", 0, 0, ""),              # gone: the request ends and the casualty is free again
    ("", "vent:2", 0, 0, "vent:2"),        # another request holds the casualty by now: its mark stays
    ("medic", "vent:1", 1, 1, "vent:1"),   # he is there: he is asked again
])
def test_a_ventilator_request_ends_with_the_medic_who_left(supplier, marked, left, asked, mark):
    code = read("ventCustodyTick")
    code = 'if (_phase == "taking") then {' + code.split('if (_phase == "taking") then {', 1)[1].split('    if (_phase == "returning")', 1)[0]
    code = code.replace("isNull _supplier", '(_supplier isEqualTo "")').replace("isNull _patient", "false")
    execute(f"""
        private _now=10; private _patient=missionNamespace; private _asked=0;
        _patient setVariable ["ACME_vent_custodyId","{marked}"];
        CBA_fnc_targetEvent={{_asked=_asked+1;}};
        private _records=createHashMapFromArray [["vent:1",createHashMapFromArray [["supplier","{supplier}"],["phase","taking"],["lastSent",-100]]]];
        {{
            private _id=_x; private _r=_records get _id; private _phase=_r get "phase";
            {adapt(code)}
        }} forEach (keys _records);
        [count _records=={left},"requests left: "+str count _records] call _check;
        [_asked=={asked},"asked "+str _asked] call _check;
        [(_patient getVariable "ACME_vent_custodyId")=="{mark}","mark "+(_patient getVariable "ACME_vent_custodyId")] call _check;
    """)


@pytest.mark.parametrize("phase,on_patient,gone,since,sent,now_phase,items", [
    ("returning", True, False, -1, 90, "returning", 0),       # it begins: the time is noted
    ("returning", True, False, 60, 90, "returning", 0),       # 40 s: he may still come back
    ("returning", True, False, 30, 99, "returning", 0),       # an answer to the last send may still be on its way
    ("returning", True, False, 30, 90, "attached", 0),        # it is on the casualty again, for anybody to take off
    ("refund", False, False, 30, -100, "finalizing", 1),      # never put on: it lies beside him
    ("returning", True, True, 30, 90, "finalizing", 1),       # the casualty is gone: it lies where he was
    ("attached", True, False, 30, 90, "attached", 0),
    ("attached", True, True, 30, -100, "finalizing", 1),      # he was deleted with it and nobody came: it lies there
    ("attached", True, True, 60, -100, "attached", 0),        # its owner still has time to come for it
])
def test_a_ventilator_is_not_lost_with_the_medic_who_took_it_off(phase, on_patient, gone, since, sent, now_phase, items):
    code = read("ventCustodyTick")
    code = code[code.index('if (_phase in ["refund", "returning"] ||'):code.index('if (_phase == "finalizing") then {')]
    code = (code.replace('createVehicle ["GroundWeaponHolder", ASLToAGL _where, [], 0, "CAN_COLLIDE"]', "_holder").replace("_seat setPosASL _where", "_placed = _where")
                .replace('_seat addItemCargoGlobal ["ACME_Ventilator", 1]', "_items = _items + 1"))
    execute(f"""
        private _now = 100; private _patient = missionNamespace; private _holder = parsingNamespace; private _items = 0; private _placed = [];
        private _id = "vent:1"; private _gone = {str(gone).lower()}; private _phase = "{phase}";
        _patient setVariable ["ACME_vent_custodyId", "vent:1"]; _patient setVariable ["ACME_vent_onPatient", {str(on_patient).lower()}];
        _patient setVariable ["ACME_vent_recovering", true]; _patient setVariable ["ACME_vent_circuit", false];
        ACME_fnc_ventCanAttach = {{true}};
        private _r = createHashMapFromArray [["phase", _phase], ["lastSent", {sent}], ["lastPos", [1, 2, 3]], ["lastVehicle", objNull], ["waitsSince", {since}]];
        call {{ {adapt(code)} }};
        [(_r get "phase") == "{now_phase}" && {{_phase == "{now_phase}"}}, "phase " + (_r get "phase")] call _check;
        [_items == {items}, "items " + str _items] call _check;
        [(_patient getVariable "ACME_vent_recovering") isEqualTo {str(not (phase == "returning" and now_phase == "attached")).lower()}, "blocked"] call _check;
        [(_patient getVariable "ACME_vent_circuit") isEqualTo {str(phase == "returning" and now_phase == "attached").lower()}, "circuit"] call _check;
        if ("{phase}" == "attached" && {{!_gone}}) then {{[(_r get "waitsSince") == -1, "the time runs on"] call _check;}};
    """)


@pytest.mark.parametrize("phase,recipient,late,ends", [
    ("returning", "me", "", True),        # as always
    ("returning", "other", "", False),
    ("attached", "", "me", True),         # his machine hung: he has it, so it is no longer on the casualty
    ("attached", "", "other", False),
    ("attached", "", "", False),
])
def test_a_late_answer_does_not_double_the_ventilator(phase, recipient, late, ends):
    code = read("ventCustodyAck")
    code = code[code.index('if (_op == "give" && {_ok}) then {'):].replace("isNull _medic", "false")
    execute(f"""
        private _op = "give"; private _ok = true; private _medic = "me"; private _ticks = 0;
        ACME_fnc_ventCustodyTick = {{_ticks = _ticks + 1;}};
        private _r = createHashMapFromArray [["phase", "{phase}"], ["recipient", "{recipient}"], ["lateRecipient", "{late}"], ["lastSent", 0]];
        {adapt(code)}
        [((_r get "phase") == "finalizing") isEqualTo {str(ends).lower()}, "phase " + (_r get "phase")] call _check;
        [_ticks == {int(ends)}, "ticks"] call _check;
    """)


def test_a_change_of_owner_adds_no_bleeding():
    # the vitals loop counts from the last time on the owner's own machine, 5 s at the most
    vitals = (ROOT / "addons/core/overrides/fnc_handleUnitVitals.sqf").read_text(encoding="utf-8-sig")
    assert "private _deltaT = _elapsed min 5;" in vitals and "QACEGVAR(medical_vitals,lastTimeUpdated)" in vitals
    taken = read("ownerInit").split('["CAManBase", "Local", {', 1)[1].split("if (_isLocal) then {", 1)[1].split("};", 1)[0]
    assert '[_unit, [["vitalsLastTimeUpdated", CBA_missionTime]]] call ACM_core_fnc_setAceMedicalState;' in taken
    bridge = (ROOT / "addons/core/functions/fnc_setAceMedicalState.sqf").read_text(encoding="utf-8")
    assert 'case "vitalsLastTimeUpdated": {"ace_medical_vitals_lastTimeUpdated"};' in bridge


def test_back_on_a_machine_that_had_him_the_drugs_do_not_fall_twice():
    before = read("circHandle")
    assert "if (!_resumed && {_pkOwner == clientOwner}) then {(_pkNow - _pkLast) max 0} else {0}" in before
    change = read("ownerInit").split('["CAManBase", "Local", {', 1)[1]
    for name in ("ACME_medicationTickOwner", "ACME_vent_battLastT"):
        assert f'_unit setVariable ["{name}", nil, false];' in change
    assert "if (_last < 0) exitWith {};" in read("ventBatteryTick")


@pytest.mark.parametrize("waited,sent", [(0, 1), (49, 1), (50, 0), (58, 0)])
def test_the_last_ventilator_is_sent_ten_seconds_before_it_goes_back(waited, sent):
    code = read("ventCustodyTick")
    code = code[code.index('    if (_phase == "returning") then {\n        private _recipient ='):code.index("} forEach (keys _records);")]
    execute(f"""
        private _now = 100; private _id = "vent:1"; private _phase = "returning"; private _patient = missionNamespace; private _sends = [];
        private _r = createHashMapFromArray [["phase", _phase], ["recipient", _medic], ["recipientUID", ""], ["waitsSince", {100 - waited}], ["settings", []], ["lastPos", []], ["lastVehicle", objNull], ["lastSent", -100]];
        ACME_fnc_ventRecoveryNear = {{true}}; CBA_fnc_targetEvent = {{_sends pushBack (_this select 1);}};
        {adapt(code.replace("serverTime", "200").replace("alive _recipient", "true")).replace("continue;", "")}
        [count _sends == {sent}, "sends " + str count _sends] call _check;
        if (_sends isNotEqualTo []) then {{[((_sends select 0) select 7) == 210, "good until " + str _sends] call _check;}};
    """)


@pytest.mark.parametrize("until,taken", [("-1", True), ("205", True), ("199", False)])
def test_a_game_that_hung_does_not_take_a_ventilator_that_went_elsewhere(until, taken):
    code = read("ventInventoryLocal")
    code = code[code.index("if (_goodUntil >= 0"):code.index("private _ok = false;")]
    execute(f"""
        private _goodUntil = {until}; private _went = false;
        call {{ {adapt(code.replace("serverTime", "200"))} _went = true; }};
        [_went isEqualTo {str(taken).lower()}, "taken " + str _went] call _check;
    """)
    line = read("ventInventoryLocal").split("params [", 1)[1].split("];\n", 1)[0]
    assert line.count(",") and line.rstrip().endswith('["_goodUntil", -1]')
