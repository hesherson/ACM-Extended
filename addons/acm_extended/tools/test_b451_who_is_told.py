"""Who is told, and what is written down: antidotes, a refused needle, the casualty card of a medic who passes out."""
import pytest
import test_b291_cards as cards
import test_b451_medication_loopholes as med
from test_b451_two_medics_at_once import iv_owner
from test_b156_procedure_supplies import io_setup
from test_historical_medication_retirement import catheter_setup
from test_menu_death_lifecycle import adapt, execute, read
from pathlib import Path

ADDONS = Path(__file__).resolve().parents[2]

@pytest.mark.parametrize('state', ['_medic setVariable ["ACE_isUnconscious",true];', '_alive=false;'], ids=['unconscious', 'dead'])
def test_card_text_survives_a_medic_who_passes_out(state):
    execute(cards.setup() + state + r'''
        ACE_player=_medic;
        _display setVariable ["fixtureText", createHashMapFromArray [[1107, "Unit A"]]];
        [_display] call _closeDisplay;     // ACE: while {dialog} do {closeDialog 0}
        private _saves = _events select {(_x select 0) isEqualTo "LNX_DD1380_Save"};
        [count _saves == 1, "no save sent"] call _check;
        ((_saves select 0) select 1) call DD1380_card_fnc_receiveData;
        [(_patient getVariable ["DD1380_Revision",0]) == 1, "entries refused"] call _check;
        [((_patient getVariable ["DD1380_Text", createHashMap]) get 1107) isEqualTo "Unit A", "entries lost"] call _check;
    ''')

def test_owner_logs_only_the_catheter_that_stays():
    execute(iv_owner() + r'''
        private _logs=[];ace_medical_treatment_fnc_addToLog={_logs pushBack _this;};
        ace_common_fnc_getName={"Medic"};
        uiNamespace setVariable ["ACME_IV_InsFunded",true];
        call _register;
        private _request=((_dispatches select {(_x select 1)=="ivSite"}) select 0) select 2;
        _request call ACME_fnc_ivPlacementLocal;
        [count _logs==1,"first medic: "+str count _logs] call _check;
        private _second=+_request;_second set [0,_colleague];
        // the second medic's request as his own machine sends it
        _dispatches=[];call _register;
        private _r2=((_dispatches select {(_x select 1)=="ivSite"}) select 0) select 2;
        _r2 call ACME_fnc_ivPlacementLocal;
        [count _logs==1,"a refused medic is in the log: "+str count _logs] call _check;
    ''')

@pytest.mark.parametrize('iv,site', [(False, -1), (True, 1)])
def test_needle_log_follows_the_owners_decision(iv, site):
    flag = str(iv).lower()
    execute(catheter_setup() + r'''
        private _logs=[];ace_medical_treatment_fnc_addToLog={_logs pushBack _this;};
        private _colleague=missionNamespace;
        _patient setVariable ["ACM_circulation_IV_Placement",[[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0]]];
        _patient setVariable ["ACM_circulation_IO_Placement",[0,0,0,0,0,0]];
    ''' + f'''
        [_medic,_patient,"leftleg",3,{flag},{site},-1,[],[_patient,"activity","first",[]]] call ACM_circulation_fnc_setIVLocal;
        [_colleague,_patient,"leftleg",3,{flag},{site},-1,[],[_patient,"activity","second",[]]] call ACM_circulation_fnc_setIVLocal;
        [count _logs==1 && {{((_logs select 0) select 2)=="first"}},"log: "+str (count _logs)] call _check;
        // and out again: both take it out, the second one finds the site empty
        [_medic,_patient,"leftleg",0,{flag},{site},-1,[],[_patient,"activity","out",[]]] call ACM_circulation_fnc_setIVLocal;
        [_colleague,_patient,"leftleg",0,{flag},{site},-1,[],[_patient,"activity","out twice",[]]] call ACM_circulation_fnc_setIVLocal;
        [count _logs==2 && {{((_logs select 1) select 2)=="out"}},"log after taking it out: "+str (count _logs)] call _check;
    ''')

def test_io_request_carries_the_line_and_writes_none():
    execute(io_setup() + r'''
        private _logs=[];ace_medical_treatment_fnc_addToLog={_logs pushBack _this;};
        _patient setVariable ["fixtureStock",["ACME_IO_FAST"]];_occupied=false;
        private _native=[_medic,_patient,["ACME_IO_FAST"]] call ace_medical_treatment_fnc_useItem;
        _native params ["_itemUser","_usedItem","_createLitter"];
        call _ioStart;call _ioSuccess;
        [count _logs==0,"written before the owner decided"] call _check;
        [count (((_nativePlacements select 0) select 1) param [8,[]])==4,"line not sent"] call _check;
    ''')

@pytest.mark.parametrize('leak,word', [('phentolamine', 'reversing'), ('hyaluronidase', 'not the antidote')])
def test_the_medic_who_gave_the_antidote_is_told(leak, word):
    execute(med.dose_setup() + f'''
        private _told=[];private _shown=[];
        ACME_fnc_netNotice={{_told pushBack _this;}};ACME_fnc_bodyPartName={{"Left Arm"}};
        ace_common_fnc_displayTextStructured={{_shown pushBack _this;}};
        private _giver=missionNamespace;
        "{leak}" call _injury;
        [_patient,"leftarm","Phentolamine",5,false,false,{med.NARC},[],_giver] call ace_medical_treatment_fnc_medicationLocal;
        [_shown isEqualTo [],"shown on the casualty's machine"] call _check;
        [count _told==1 && {{((_told select 0) select 2) isEqualTo _giver}} && {{(((_told select 0) select 0) find "{word}")>=0}},"the medic was not told"] call _check;
    ''')

def refused():
    text = read('ivMinigameClick')
    text = text[text.index('            private _stickU = _fx;'):text.index('            } else {\n                // The exact U/V are retained')] + '} else {_stuck=true;};'
    return adapt(text)

@pytest.mark.parametrize('neck,kind,v,told,stuck', [
    ('false', 'hub', 0.5, 'already used', False),
    ('false', 'removed', 0.4, 'Go above', False), ('false', 'removed', 0.6, '', True),   # a limb drains upwards
    ('true', 'removed', 0.4, '', True), ('true', 'removed', 0.6, 'Go below', False),     # the neck drains down
])
def test_refused_stick_is_told(neck, kind, v, told, stuck):
    execute(f'''
        private _told=[];ace_common_fnc_displayTextStructured={{_told pushBack _this;}};
        private _stuck=false;private _af=0.5625;private _isEJc={neck};private _bpStick="leftarm";private _viewStick="front";
        private _patientStick=_patient;private _fx=0.5;private _fy=0.5;
        uiNamespace setVariable ["ACME_IV_Medic",_medic];uiNamespace setVariable ["ACME_IV_EJAnatomicalSide","middle"];
        _patient setVariable ["ACME_IV_Marks",[["leftarm","front",0.5,{v},"{kind}","","",16,-1,1,"middle"]]];
        {refused()}
        [_stuck isEqualTo {str(stuck).lower()},"stick accepted or refused wrongly"] call _check;
        [count _told=={int(not stuck)},"told "+str count _told] call _check;
        [_stuck || {{(((_told select 0) select 0) find "{told}")>=0}},"told: "+str _told] call _check;
    ''')


def test_what_the_owner_finds_out_is_told_to_the_medic():
    for path, text in (("acm_extended/functions/fn_hpmkUnwrap.sqf", "HPMK unwrapped.\""),
                       ("acm_extended/functions/fn_headElevateStart.sqf", "Head is already elevated.\""),
                       ("airway/functions/fnc_setRecoveryPosition.sqf", "RecoveryPosition_Cancelled"),
                       ("airway/functions/fnc_setRecoveryPosition.sqf", "RecoveryPosition_Established"),
                       ("acm_extended/functions/fn_ventBatteryTick.sqf", "Ventilator has shut down: battery exhausted.")):
        lines = [line for line in (ADDONS / path).read_text(encoding="utf-8-sig").splitlines() if text in line and "_ActionLog" not in line and "addToLog" not in line]
        assert lines and all("call ACME_fnc_netNotice" in line for line in lines), (path, lines)
    battery = (ADDONS / "acm_extended/functions/fn_ventBatteryTick.sqf").read_text(encoding="utf-8-sig")
    assert '_pat getVariable ["ACME_vent_operator", objNull]] call ACME_fnc_netNotice' in battery
