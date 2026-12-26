"""B451: a drug or a bag is given once, with its effect, and only when there really was one.

The real SQF runs in SQF-VM. Inventory, config records, networking and UI are explicit stand-ins; what the engine does
with two machines at the same moment is not covered here.
"""
import re

import pytest

import test_bounded_flush_patient_context as flush
from test_historical_medication_rows import iteration_scopes
from test_menu_death_lifecycle import ROOT, adapt, execute, expand_macros, read

ADDONS = ROOT / 'addons'


def swap(text, pairs):
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    return text


# --- What the casualty's machine does with a dose -------------------------------------------------------------------

def route_gate():
    # [route, concentration] of the few drugs used here, as ACM_Medication.hpp and the config of acm_extended have them.
    text = read('medicationRouteAllowed')
    text = text.replace('configFile >> "ACM_Medication" >> "Medications" >> _class', '_class')
    text = text.replace('configFile >> "ACM_Medication" >> "Concentration" >> _source', '_source')
    text = text.replace('isClass _cfg', '(_cfg in _routes)')
    text = text.replace('getNumber (_cfg >> "administrationType")', '(_routes get _cfg)')
    text = re.sub(r'getNumber \(_sourceCfg >> "\w+"\)', '([0, 1] select (_sourceCfg in _vials))', text)
    return adapt(text)


def dose_setup():
    text = (ADDONS / 'core/overrides/fnc_medicationLocal.sqf').read_text()
    # Everything up to the point where an arrived dose starts to act on the body.
    text = text.split('// These two ready-to-push products', 1)[0]
    text = re.sub(r'^(?:#define[^\n]*|\s*TRACE_\d\([^\n]*)$', '', text, flags=re.M)
    text = expand_macros(text, ('HAS_TOURNIQUET_APPLIED_ON', 'GET_TOURNIQUETS', 'VAR_TOURNIQUET',
                                'DEFAULT_TOURNIQUET_VALUES', 'ALL_BODY_PARTS'))
    text = swap(text, [('finite _dose', 'true'),
                       ('linearConversion [1, 10, _needle param [1, 1], 0.1, 0.4]',
                        '([1, 10, _needle param [1, 1], 0.1, 0.4] call _linear)')])
    reverse = adapt(iteration_scopes(read('vesicantReverse').replace('finite _dose', 'true')))
    return '''
        private _routes = createHashMapFromArray [["Adenosine",0],["Adenosine_IV",1],["Ketamine",0],["Ketamine_IV",1],
            ["Phentolamine",0],["Hyaluronidase",0],["Morphine",0],["Paracetamol",2]];
        private _vials = ["Adenosine","Ketamine","Phentolamine","Hyaluronidase","Morphine"];
        private _linear = {params ["_a","_b","_v","_c","_d"]; _c + (_v - _a) * (_d - _c) / (_b - _a)};
        private _systemic = []; private _pain = []; private _cries = 0; private _numb = 0; private _flow = 1;
        ace_medical_treatment_advancedMedication = true;
        ace_medical_status_fnc_getMedicationCount = {_numb};
        ace_medical_fnc_adjustPainLevel = {_pain pushBack (_this select 1);};
        ace_medical_feedback_fnc_playInjuredSound = {_cries = _cries + 1;};
        ACME_fnc_aajtOccludes = {false};
        ACM_circulation_fnc_hasIO = {false};
        ACME_fnc_medicationTransportFlow = {_flow};
        ACME_fnc_clinicalClock = {10};
        ACME_fnc_vesicantRegistryCommit = {};
        private _injury = {
            // One leak on the left arm that this antidote reverses.
            _patient setVariable ["ACME_vesicant_records",[["leak","LeftArm","Norepinephrine"]]];
            _patient setVariable ["leak",["LeftArm","Norepinephrine",2,5,0,0,0,0,_this]];
        };
        private _reversed = {(_patient getVariable "leak") param [12, 0]};
    ''' + 'ACME_fnc_medicationRouteAllowed = {' + route_gate() + '};\n' \
        + 'ACME_fnc_vesicantReverse = {' + reverse + '};\n' \
        + 'ace_medical_treatment_fnc_medicationLocal = {' + adapt(text) \
        + '\n_systemic pushBack [_classname, _dose, _iv, _delivery];};\n'


NARC = '[-2,[],3,"bolus",true,[]]'  # the delivery of a syringe saved in the Narc Box, given into tissue


@pytest.mark.parametrize('drug,reference', [('Phentolamine', 5), ('Hyaluronidase', 150)])
@pytest.mark.parametrize('delivery', [NARC, '[-2,[],3,"bolus",false,[]]'], ids=['narc box', 'native syringe'])
@pytest.mark.parametrize('blocked', ['', '_flow = 0;', '_patient setVariable ["ace_medical_tourniquets",[0,0,1,0,0,0]];'],
                         ids=['flowing', 'arrest', 'tourniquet'])
def test_an_antidote_reverses_the_leak_once_from_any_syringe(drug, reference, delivery, blocked):
    execute(dose_setup() + f'"{drug.lower()}" call _injury; {blocked}' + f'''
        [_patient,"leftarm","{drug}",{reference / 2},false,false,{delivery}] call ace_medical_treatment_fnc_medicationLocal;
        [abs ((call _reversed) - 0.5) < 0.0001,"half a dose did not reverse the leak by half"] call _check;
        [_systemic isEqualTo [],"the antidote was counted a second time in the body"] call _check;
        [(_patient getVariable ["ACME_medicationPendingFlow",[]]) isEqualTo []
            && {{(_patient getVariable ["ace_medical_occludedMedications",[]]) isEqualTo []}},"the antidote waits to act again"] call _check;
    ''')


def test_a_mixture_gives_each_part_its_own_effect():
    execute(dose_setup() + f'''"phentolamine" call _injury;
        [_patient,"leftarm","Ketamine",50,false,false,{NARC}] call ace_medical_treatment_fnc_medicationLocal;
        [_patient,"leftarm","Phentolamine",5,false,false,{NARC}] call ace_medical_treatment_fnc_medicationLocal;
        [(call _reversed) == 1,"the antidote in a mixture did nothing"] call _check;
        [(_systemic apply {{_x select 0}}) isEqualTo ["Ketamine"],"the other drug of the mixture is lost or doubled"] call _check;
    ''')


def test_hyaluronidase_is_not_accepted_into_a_vein():
    execute(dose_setup() + '''
        [!(["Hyaluronidase",true,true,true] call ACME_fnc_medicationRouteAllowed),"used up in a vein without any effect"] call _check;
        [["Hyaluronidase",false,true,true] call ACME_fnc_medicationRouteAllowed,"refused where it works"] call _check;
        [["Phentolamine",true,true,true] call ACME_fnc_medicationRouteAllowed,"phentolamine by vein was allowed before"] call _check;
        [["Ketamine_IV",true,true,true] call ACME_fnc_medicationRouteAllowed,"other prepared drugs changed"] call _check;
    ''')


def test_the_old_adenosine_autoinjector_gives_one_six_mg_dose():
    # What fnc_medication sends for an autoinjector: the class, one unit, no line and no delivery record.
    execute(dose_setup() + '''
        [_patient,"LeftArm","Adenosine",1,false] call ace_medical_treatment_fnc_medicationLocal;
        [count _systemic == 1,"the autoinjector gave nothing, or gave twice"] call _check;
        (_systemic param [0,["",0,true,[]]]) params ["_class","_dose","_iv","_delivery"];
        [_class == "Adenosine_IV" && {_dose == 6} && {!_iv} && {(_delivery param [4,false]) isEqualTo true},"wrong drug, dose or route"] call _check;
    ''')


def test_a_tourniquet_keeps_the_autoinjector_dose_for_later():
    execute(dose_setup() + '''
        _patient setVariable ["ace_medical_tourniquets",[0,0,1,0,0,0]];
        [_patient,"LeftArm","Adenosine",1,false] call ace_medical_treatment_fnc_medicationLocal;
        private _kept = _patient getVariable ["ace_medical_occludedMedications",[]];
        [_systemic isEqualTo [] && {count _kept == 1},"the dose passed the tourniquet or was lost"] call _check;
        _patient setVariable ["ace_medical_tourniquets",[0,0,0,0,0,0]];
        (_kept select 0) params ["","_class","_dose","_iv","_delivery"];
        [_patient,"LeftArm",_class,_dose,_iv,false,_delivery] call ace_medical_treatment_fnc_medicationLocal;
        [count _systemic == 1 && {((_systemic select 0) select 1) == 6},"the released dose is refused or six times too big"] call _check;
    ''')


@pytest.mark.parametrize('advanced,given', [('true', 'Paracetamol'), ('false', 'Painkillers')])
def test_the_old_ace_painkillers_act_as_paracetamol(advanced, given):
    # ACE's basic medication handles the class itself, so it must stay as it is there.
    execute(dose_setup() + f'''ace_medical_treatment_advancedMedication = {advanced};
        [_patient,"Head","Painkillers",1,false] call ace_medical_treatment_fnc_medicationLocal;
        [count _systemic == 1 && {{((_systemic param [0,[""]]) select 0) == "{given}"}},"the tablets were used up for nothing"] call _check;
        [((_systemic param [0,["",0]]) select 1) == 1,"not one tablet"] call _check;
    ''')


# --- The needle ------------------------------------------------------------------------------------------------------

def test_the_needle_hurts_once_where_the_casualty_is_simulated():
    needle = '[-2,[],3,"bolus",false,["needle",10]]'
    execute(dose_setup() + f'''_flow = 0;
        [_patient,"leftarm","Morphine",10,false,false,{needle}] call ace_medical_treatment_fnc_medicationLocal;
        [count _pain == 1 && {{abs ((_pain select 0) - 0.4) < 0.0001}} && {{_cries == 1}},"the needle did not hurt once"] call _check;
        private _waiting = (_patient getVariable ["ACME_medicationPendingFlow",[]]) param [0,[]];
        [((_waiting param [4,[]]) param [5,[]]) isEqualTo [],"a dose that arrives later would hurt again"] call _check;
        _numb = 1; _flow = 1;
        [_patient,"leftarm","Morphine",10,false,false,{needle}] call ace_medical_treatment_fnc_medicationLocal;
        [count _pain == 1 && {{count _systemic == 1}},"a numbed limb hurt, or the drug was lost"] call _check;
    ''')


def test_a_dose_the_casualty_machine_refuses_does_not_hurt():
    execute(dose_setup() + '''
        [_patient,"leftarm","Amiodarone",10,false,false,[-2,[],3,"bolus",false,["needle",10]]] call ace_medical_treatment_fnc_medicationLocal;
        [_pain isEqualTo [] && {_cries == 0} && {_systemic isEqualTo []},"a refused injection hurt"] call _check;
    ''')


def inject_setup():
    text = (ADDONS / 'circulation/functions/fnc_Syringe_Inject.sqf').read_text()
    text = swap(text, [
        ('uniformContainer _medic', '_medic'), ('vestContainer _medic', 'objNull'), ('backpackContainer _medic', 'objNull'),
        ('magazinesAmmoCargo _x', '_magazines'),
        ('getNumber (configFile >> "ACM_Medication" >> "Concentration" >> _classname >> "concentration")', '10'),
        ('_x addMagazineAmmoCargo [_itemClassname, -1, _count];', '_magazines deleteAt (_magazines find [_itemClassname,_count]);'),
    ])
    text = re.sub(r'localize \(format \[[^\]]*\]\)', '_classname', text)
    return '''
        private _magazines = [["ACME_Syringe_10_Morphine",200]];
        private _asked = []; private _hints = []; private _pain = 0; private _accept = true;
        ACME_fnc_medicationRouteAllowed = {true};
        ACM_circulation_fnc_hasIV = {true}; ACM_circulation_fnc_hasIO = {true};
        ACME_fnc_narcStoreCommit = {};
        ACME_fnc_medicationRequest = {_asked pushBack _this; _accept};
        ace_common_fnc_displayTextStructured = {_hints pushBack (_this select 0);};
        ace_medical_status_fnc_getMedicationCount = {0};
        ace_medical_fnc_adjustPainLevel = {_pain = _pain + 1;};
        ace_medical_feedback_fnc_playInjuredSound = {_pain = _pain + 1;};
    ''' + 'private _inject = {' + adapt(iteration_scopes(text), 'circulation') + '};\n'


@pytest.mark.parametrize('iv', ['true', 'false'])
@pytest.mark.parametrize('accepted', ['true', 'false'])
def test_the_medic_machine_never_hurts_the_casualty_itself(iv, accepted):
    execute(inject_setup() + f'''_accept = {accepted};
        [_medic,_patient,"leftarm","Morphine",10,{iv},false] call _inject;
        [count _asked == 1 && {{_magazines isEqualTo []}},"one syringe is one request"] call _check;
        [_pain == 0,"the medic's machine applied pain, also for an injection that was refused"] call _check;
        [count _hints == ([1,0] select _accept),"a refusal must be told, an accepted dose needs no message"] call _check;
        private _row = ((_asked select 0) select 3) select 0;
        [(_row param [6,[]]) isEqualTo ([["needle",2],[]] select {iv}) && {{!(_row param [5,false])}},"the needle or the route is wrong"] call _check;
    ''')


@pytest.mark.parametrize('iv', ['true', 'false'])
def test_a_syringe_from_the_narc_box_hurts_once_too(iv):
    text = read('skInjectSite')
    rows = text[text.index('{_x pushBack _pushSec;'):text.index('if (!_valid) exitWith {')]
    execute(f"""
        // a mixture of two drugs is still one needle
        private _iv = {iv}; private _pushSec = 3; private _virtual = true; private _amt = 2;
        private _doses = [["Ketamine",50,_iv,"Ketamine"],["Morphine",5,_iv,"Morphine"]];
        {adapt(rows)}
        [((_doses select 0) param [6,[]]) isEqualTo ([["needle",2],[]] select _iv),"the first drug: " + str _doses] call _check;
        [count (_doses select 1) == 6,"the second drug brought another needle"] call _check;
    """)


def test_a_syringe_in_another_inventory_is_refused_with_a_message():
    execute(inject_setup() + '''_magazines = [];
        [_medic,_patient,"leftarm","Morphine",10,false,false] call _inject;
        [_asked isEqualTo [] && {count _hints == 1},"no syringe, but a dose or no message"] call _check;
    ''')


def taken_in_setup(volumes, loose):
    """The Narc Box holds registered syringes of the same drug and size with these volumes, in the order they were taken in."""
    rows = ','.join(
        f'["Morphine",10,{ml},"",0,[],"","","","","","syringe{n}","","inventoryB279"]' for n, ml in enumerate(volumes))
    other = '["Morphine",10,9,"",0,[],"dilutionB13","","","","","mixed","","inventoryB279"],["Morphine",5,4,"",0,[],"","","","","","small","","inventoryB279"]'
    return inject_setup() + f'''_magazines = {loose};
        private _claims = []; private _reserved = [];
        ACME_fnc_skInventoryInjectClaim = {{}};
        ACME_fnc_inventoryLedgerClaim = {{_claims pushBack _this;}};
        ACME_fnc_skInventoryReserveSoon = {{
            params ["_owner","_row","_code","_args"];
            _reserved pushBack (_row select 11);
            [_args,"request1"] call _code;
        }};
        _medic setVariable ["ACME_narcStore",[{rows},{other}]];
        _medic setVariable ["ACME_syringeTakenIn",[["syringe{len(volumes) - 1}",_nowTime - 2],["mixed",_nowTime - 1],["small",_nowTime]]];
    '''


@pytest.mark.parametrize('volumes', [[2, 6], [6, 2], [1, 5, 3], [4]])
def test_the_syringe_the_action_was_offered_for_is_pushed(volumes):
    """The Narc Box took the loose syringe in while the push played. It pushed the oldest one of that drug and size instead."""
    execute(taken_in_setup(volumes, '[]') + f'''
        [_medic,_patient,"leftarm","Morphine",10,true,true] call _inject;
        [_reserved isEqualTo ["syringe{len(volumes) - 1}"],"pushed " + str _reserved] call _check;
        [count _claims == 1 && {{_asked isEqualTo []}},"one push is one delivery"] call _check;
        private _args = (_claims select 0) select 3;
        [((_args select 3) select 0) select [0,3] isEqualTo ["Morphine_IV",{10 * volumes[-1]},true],"dose " + str (_args select 3)] call _check;
        [((_args select 5) select 11) isEqualTo (_reserved select 0) && {{(_args select 8) == "request1"}},"another syringe is taken off"] call _check;
        [(_args select 9) isEqualTo ["ACME_Syringe_10"] && {{(_args select 4) == -2}},"the empty syringe or the line"] call _check;
    ''')


def test_a_loose_syringe_goes_before_the_registered_ones():
    execute(taken_in_setup([2, 6], '[["ACME_Syringe_10_Morphine",300]]') + '''
        [_medic,_patient,"leftarm","Morphine",10,true,true] call _inject;
        [_reserved isEqualTo [] && {_claims isEqualTo []},"a registered syringe was pushed as well"] call _check;
        [(((_asked select 0) select 3) select 0) select 1 == 30,"dose " + str _asked] call _check;
    ''')


@pytest.mark.parametrize('taken', ['[]', '[["syringe1",_nowTime - 30]]', '[["another",_nowTime]]'])
def test_no_other_syringe_is_pushed_for_one_in_a_vehicle_or_the_casualty_kit(taken):
    """The action is also offered for those. His own syringe of that drug from the Narc Box, with another dose, went in instead."""
    execute(taken_in_setup([2, 6], '[]') + f'''_medic setVariable ["ACME_syringeTakenIn",{taken}];
        [_medic,_patient,"leftarm","Morphine",10,true,true] call _inject;
        [_reserved isEqualTo [] && {{_claims isEqualTo []}} && {{_asked isEqualTo []}} && {{count _hints == 1}},"another syringe was pushed, or he is not told"] call _check;
    ''')


@pytest.mark.parametrize('iv', ['true', 'false'])
def test_a_syringe_just_taken_in_hurts_like_a_loose_one(iv):
    execute(taken_in_setup([2, 6], '[]') + f'''
        [_medic,_patient,"leftarm","Morphine",10,{iv},true] call _inject;
        private _row = (((_claims select 0) select 3) select 3) select 0;
        [(_row param [6,[]]) isEqualTo ([["needle",6],[]] select {iv}) && {{!(_row param [5,false])}},"the needle: " + str _row] call _check;
    ''')


STOPS = [('_journal = [];', None), ('_blood = true;', 'blood is in that line'), ('_far = 9;', 'too far'),
         ('_medic setVariable ["ACE_isUnconscious",true];', 'Nothing was given. The syringe'), ('_epoch = 8;', 'Nothing was given. The syringe'),
         ('_line = [];', 'line is gone'), ('_accepted = false;', 'Nothing was given. The syringe'),
         ('_medic setVariable ["ACME_narcStore",[]];', 'Nothing was given. The syringe')]


@pytest.mark.parametrize('change,told', STOPS)
def test_a_push_from_the_narc_box_that_gives_nothing_says_so(change, told):
    """The push has played. Blood in the line, a line pulled out or a step back returned the syringe without a word."""
    text = swap(read('skInventoryInjectClaim'), [('hasInterface', 'true'), ('_medic isEqualTo ACE_player', '_own'), ('alive _medic', '_alive')])
    execute('private _claim = {' + adapt(text) + '};' + '''
        private _own = true; private _alive = true; private _accepted = true; private _far = 1; private _epoch = 7; private _blood = false;
        private _line = [0,"line1"]; private _journal = [[0,"line1"],7]; private _sent = []; private _hints = [];
        ACME_fnc_medicationLineIdentity = {_line}; ACME_fnc_clinicalEpoch = {_epoch}; ACME_fnc_patientInteractionDistance = {_far};
        ACME_fnc_medicationLineBloodBusy = {_blood}; ACME_fnc_narcStoreCommit = {true};
        ACME_fnc_syringeDeliveryRequest = {_sent pushBack (_this select 0); true};
        ACME_fnc_inventoryLedgerSettle = {_sent pushBack "settle";};
        ace_common_fnc_displayTextStructured = {_hints pushBack (_this select 0);};
        private _row = ["Morphine",10,6,"",0,[],"","","","","","syringe1","","inventoryB279"];
        _medic setVariable ["ACME_narcStore",[+_row]];
    ''' + change + '''
        [_accepted,[_medic,_patient,"leftarm",[["Morphine_IV",60,true,"Morphine",3]],0,_row,[],_row,"request1",[],_journal]] call _claim;
    ''' + (f'''
        [count _hints == 1 && {{((_hints select 0) find "{told}") >= 0}},"told " + str _hints] call _check;
        [!("batch" in _sent),"a dose went out: " + str _sent] call _check;
    ''' if told else '''
        [_hints isEqualTo [] && {_sent isEqualTo ["begin"]},"the normal way: " + str [_hints,_sent]] call _check;
    '''))


def test_the_narc_box_remembers_what_it_has_just_taken_in():
    text = read('skInventoryCommit')
    code = text[text.index('private _takenIn = '):text.index('_owner setVariable ["ACME_syringeTakenIn",_takenIn,false];')]
    execute('''private _owner = _medic; private _sid = "new";
        _medic setVariable ["ACME_syringeTakenIn",[["old",_nowTime - 11],["recent",_nowTime - 3]]];
    ''' + adapt(code) + '''
        [(_takenIn apply {_x select 0}) isEqualTo ["recent","new"],str _takenIn] call _check;
    ''')


def test_a_syringe_captured_by_the_drawing_window_is_never_replaced():
    execute(taken_in_setup([2, 6], '[]') + '''
        [_medic,_patient,"leftarm","Morphine",10,true,true,["ACME_Syringe_10_Morphine",300,"nativePush:1"]] call _inject;
        [_reserved isEqualTo [] && {_claims isEqualTo []} && {_asked isEqualTo []} && {count _hints == 1},"another syringe was pushed"] call _check;
    ''')


# --- Hanging a bag from an inventory ------------------------------------------------------------------------------

BAG = 'ACME_SalineBag_500'


def bag_setup():
    text = (ADDONS / 'circulation/functions/fnc_TransfusionMenu_AddBag.sqf').read_text()
    text = swap(text, [
        ('_display displayCtrl IDC_TRANSFUSIONMENU_RIGHTLISTPANEL', 'objNull'),
        ('lbCurSel _ctrlInventoryPanel', '0'),
        ('_ctrlInventoryPanel lbData _targetIndex', f'"{BAG}|SalineIV_500"'),
        ('(_itemClassname in FBTK_ARRAY) || {_actionClassname in FBTK_ARRAY_DATA}', 'false'),
        ('getNumber (_itemCfg >> "uniqueBag")', '0'),
        ('getText (configFile >> "CfgWeapons" >> _itemClassname >> "displayName")', '"bag"'),
        ('configFile >> "CfgWeapons" >> _itemClassname', '_itemClassname'),
        ('objectParent _medic', '_medicVehicle'), ('local _target', '_targetLocal'), ('diag_frameNo', '_frame'),
        ('itemCargo _vehicle', '_cargo'),
        ('_vehicle addItemCargoGlobal [_itemClassname, -1];', '_cargo deleteAt (_cargo find _itemClassname);'),
        ('_vehicle addItemCargoGlobal [_itemClassname, 1];', '_cargo pushBack _itemClassname;'),
    ])
    text = re.sub(r'(?:LLSTRING|LSTRING)\(\w+\)', '"%1"', text)
    return f'''
        private _bag = "{BAG}";
        private _cargo = []; private _medicItems = []; private _patientItems = [];
        private _medicVehicle = missionNamespace; private _targetLocal = true; private _access = true;
        private _frame = 100; uiNamespace setVariable ["ACM_circulation_AddBagFrame",-1];
        private _bars = []; private _hung = []; private _hints = []; private _relisted = 0; private _reopened = 0;
        ACM_circulation_TransfusionMenu_Medic = _medic; ACM_circulation_TransfusionMenu_Target = _patient;
        ACM_circulation_TransfusionMenu_Selected_BodyPart = "leftarm";
        ACM_circulation_TransfusionMenu_SelectIV = true;
        ACM_circulation_TransfusionMenu_Selected_AccessSite = 0;
        uiNamespace setVariable ["ACME_yRefillActive",[]];
        private _itemsOf = {{if ((_this select 0) isEqualTo _medic) then {{_medicItems}} else {{_patientItems}}}};
        ACME_fnc_itemCount = {{private _list = _this call _itemsOf; private _want = _this select 1; {{_x == _want}} count _list}};
        ACME_fnc_itemTake = {{
            private _list = _this call _itemsOf; private _at = _list find (_this select 1);
            if (_at < 0) exitWith {{false}};
            _list deleteAt _at;
            // The new count of another machine's casualty is not there yet, so this cannot say that it worked.
            _targetLocal
        }};
        ace_common_fnc_addToInventory = {{(_this call _itemsOf) pushBack (_this select 1);}};
        ace_common_fnc_displayTextStructured = {{_hints pushBack (_this select 0);}};
        ACME_fnc_bloodUseSeed = {{[]}}; ACME_fnc_bloodUseRow = {{[]}};
        ACME_fnc_transfusionAccessValid = {{_access}};
        ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory = {{_relisted = _relisted + 1;}};
        ACM_circulation_fnc_openTransfusionMenu = {{_reopened = _reopened + 1;}};
        ace_medical_treatment_fnc_ivBag = {{_hung pushBack (_this select 5);}};
        ACM_core_fnc_progressBarAction = {{_bars pushBack _this;}};
        private _finish = {{((_bars select 0) select 0) call ((_bars select 0) select 1);}};
        private _stop = {{((_bars select 0) select 0) call ((_bars select 0) select 2);}};
    ''' + 'private _addBag = {' + adapt(text, 'circulation') + '};\n'


SOURCES = [(0, '_medicItems'), (1, '_patientItems'), (2, '_cargo')]


@pytest.mark.parametrize('mode,items', SOURCES)
def test_a_bag_that_is_gone_is_not_hung_and_not_handed_back(mode, items):
    # The list still shows the bag that was dropped, or that another medic took a moment ago.
    execute(bag_setup() + f'''ACM_circulation_TransfusionMenu_Selected_Inventory = {mode};
        call _addBag;
        [_bars isEqualTo [],"a bag nobody has was being hung"] call _check;
        [count _hints == 1 && {{_relisted == 1}},"the medic was not told, or still sees the old list"] call _check;
        [{items} isEqualTo [],"a bag appeared from nowhere"] call _check;
    ''')


@pytest.mark.parametrize('mode,items', SOURCES)
@pytest.mark.parametrize('end', ['stop', 'finish', 'line pulled'])
@pytest.mark.parametrize('local', ['true', 'false'])
def test_one_bag_stays_one_bag(mode, items, end, local):
    execute(bag_setup() + f'''ACM_circulation_TransfusionMenu_Selected_Inventory = {mode}; _targetLocal = {local};
        {items} pushBack _bag;
        call _addBag;
        [count _bars == 1 && {{{items} isEqualTo []}},"the bag was not taken while it is being hung"] call _check;
        ACM_circulation_TransfusionMenu_Selected_Inventory = {(mode + 1) % 3};
    ''' + {
        'stop': 'call _stop;', 'finish': 'call _finish;', 'line pulled': '_access = false; call _finish;',
    }[end] + f'''
        private _isHung = {str(end == 'finish').lower()};
        [count _hung == ([0,1] select _isHung),"hung on no line, or not hung"] call _check;
        [{items} isEqualTo ([[_bag],[]] select _isHung),"the bag was lost, doubled or put somewhere else"] call _check;
        [count _medicItems + count _patientItems + count _cargo == ([1,0] select _isHung),"another inventory got a bag"] call _check;
    ''' + ('[count _hints == 1 && {_reopened == 1},"the medic was not told that the line is gone"] call _check;' if end == 'line pulled' else ''))


def test_the_last_bag_of_a_vehicle_is_hung_by_one_medic_only():
    execute(bag_setup() + '''ACM_circulation_TransfusionMenu_Selected_Inventory = 2;
        _cargo pushBack _bag;
        call _addBag; _frame = 101; call _addBag;
        [count _bars == 1 && {_cargo isEqualTo []},"one bag was hung twice"] call _check;
        call _stop;
        [_cargo isEqualTo [_bag],"stopping gave back more than was taken"] call _check;
    ''')


def test_a_double_click_in_one_frame_hangs_one_bag():
    execute(bag_setup() + '''ACM_circulation_TransfusionMenu_Selected_Inventory = 0;
        _medicItems pushBack _bag; _medicItems pushBack _bag;
        call _addBag; call _addBag;
        [count _bars == 1 && {_medicItems isEqualTo [_bag]},"two bags for one double click"] call _check;
        _frame = 140; call _addBag;
        [count _bars == 2 && {_medicItems isEqualTo []},"the next bag is hung as usual"] call _check;
    ''')


def test_a_refused_bag_hands_the_y_line_claim_back():
    execute(bag_setup() + '''ACM_circulation_TransfusionMenu_Selected_Inventory = 0;
        uiNamespace setVariable ["ACME_yRefillActive",[_patient,"claim","saline","leftarm",true,0,1,"",""]];
        call _addBag;
        [_bars isEqualTo [] && {(uiNamespace getVariable "ACME_yRefillActive") isEqualTo []},"the claim stays open"] call _check;
        [({(_x select 1) == "yRefill" && {((_x select 2) select 2) == "cancel"}} count _events) == 1,"the casualty's machine still waits for a bag"] call _check;
    ''')


# --- Flush and draw ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('accepted', ['true', 'false'])
def test_a_flush_is_logged_by_the_casualty_machine_only(accepted):
    execute(flush.setup() + f'''private _hints = [];
        ACME_fnc_medicationRequest = {{_requests pushBack _this; {accepted}}};
        ace_common_fnc_displayTextStructured = {{_hints pushBack (_this select 0);}};
        uiNamespace setVariable ["ACME_SK_SiteIdx",0];
        ["leftarm"] call ACME_fnc_skFlushSite;
        [count _requests == 1 && {{_logs isEqualTo []}},"a second log entry, also for a flush that was refused"] call _check;
        [count _hints == ([1,0] select {accepted}),"a refused flush must be told"] call _check;
    ''')
    assert '"flushed %1"' in read('medicationLineLocal')


def test_a_failed_draw_does_not_say_that_the_drug_was_drawn():
    text = (ADDONS / 'circulation/functions/fnc_Syringe_Draw_Button.sqf').read_text()
    drawn = text.index('localize "STR_ACM_Circulation_Syringe_Drawn"')
    assert text.rindex('if (_prepared) then {', 0, drawn) > text.rindex('call ACME_fnc_skAfterSaveOpenBody', 0, drawn)
    assert text.count('Nothing was drawn.') == 2


# --- The casualty is taken away while the bar runs --------------------------------------------------------------------

def bar(more):
    text = (ADDONS / 'core/overrides/fnc_progressBar.sqf').read_text()
    text = text[text.index('[{\n    (_this select 0) params') + 1:text.index('        //Update Progress Bar')] + '    };\n}'
    text = swap(text, [('isNull (uiNamespace getVariable [QACEGVAR(common,ctrlProgressBar), controlNull])', '!_open'),
                       ('(call ACME_fnc_controlledProvider) != _player || !alive _player', 'false'),
                       ('ACEFUNC(common,canInteractWith)', '{true}'), ('closeDialog 0;', '_open = false;'),
                       ('ACEFUNC(common,displayTextStructured)', '{_hints pushBack (_this select 0)}'),
                       ('isNull _target', '_lost'), ('!_dialog && {dialog}', 'false')])
    text = re.sub(r'QACEGVAR\(common,(\w+)\)', r'"\1"', text)
    text = re.sub(r'"progressBarDisplay" cutText [^;]+;', '', text)
    execute('''private _open = true; private _lost = false; private _away = 1; private _hints = []; private _end = [];
        private _removed = 0;
        ACME_fnc_patientInteractionDistance = {_away}; CBA_fnc_removePerFrameHandler = {_removed = _removed + 1;};
        private _bar = [["a"], {_end pushBack "done"}, {_end pushBack "stopped"}, {true}, _medic, 0, 5, [], "", true, [_patient, 6]];
        private _tick = ''' + adapt(text) + ''';
        private _at = {CBA_missionTime = _this; if (_end isEqualTo []) then {[_bar, 9] call _tick;};};
    ''' + more)


def test_a_dose_does_not_go_in_after_the_casualty_was_driven_off():
    bar('''1 call _at; _away = 40; 2 call _at; 2.3 call _at;
        [_end isEqualTo [] && {_open},"a unit that jumps for a moment ends nothing"] call _check;
        2.6 call _at;
        [_end isEqualTo ["stopped"] && {!_open} && {_removed == 1} && {count _hints == 1},"stopped, and he is told"] call _check;
    ''')


def test_a_short_jump_does_not_stop_a_treatment():
    bar('''1 call _at; _away = 40; 2 call _at; _away = 1; 2.2 call _at; _away = 40; 2.6 call _at; _away = 1; 3 call _at; 5 call _at;
        [_end isEqualTo ["done"] && {_hints isEqualTo []},"finished as usual"] call _check;''')


def test_the_bar_does_not_finish_while_he_is_away():
    bar('''4.8 call _at; _away = 40; 5 call _at; 5.2 call _at;
        [_end isEqualTo [],"not at the last moment either"] call _check;
        5.6 call _at; [_end isEqualTo ["stopped"],"but it ends"] call _check;''')


def test_a_casualty_who_is_gone_stops_the_treatment():
    bar('''1 call _at; _lost = true; 1.5 call _at; 2.1 call _at;
        [_end isEqualTo ["stopped"],"deleted, or his player left"] call _check;''')


def test_other_bars_keep_no_distance():
    bar('''_bar set [10, []]; _away = 400; _lost = true; 1 call _at; 5 call _at;
        [_end isEqualTo ["done"],"packing a litter has no casualty"] call _check;''')


def test_every_treatment_of_another_person_has_the_leash():
    text = (ADDONS / 'core/functions/fnc_treatmentNative.sqf').read_text()
    assert '[[_patient, (ACEGVAR(medical_gui,maxDistance) max 3) + 3], []] select (_isSelf || _isInZeus)' in text


# ---------------------------------------------------------------- closing a window

def _close_handlers():
    """(file, line, body) of every close handler the mod adds to a window."""
    found = []
    for path in sorted((ROOT / "addons").rglob("*.sqf")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for start in re.finditer(r'display(?:Add|Set)EventHandler\s*\[\s*"unload"\s*,\s*\{', text, re.I):
            depth, at = 1, start.end()
            while depth:
                depth += {"{": 1, "}": -1}.get(text[at], 0)
                at += 1
            body = re.sub(r"/\*.*?\*/|//[^\n]*", "", text[start.end():at - 1], flags=re.S)
            found.append((path.name, text.count("\n", 0, start.start()) + 1, re.sub(r"\s+", " ", body).strip()))
    return found


# What these answer was read (nothing): they may stand last in a close handler.
ANSWERS_NOTHING = ("ACME_fnc_skClose", "ACME_fnc_reactMedicalClose", "ACME_fnc_minigameVisionClear", "ACME_fnc_menuPoseStop", "CBA_fnc_waitAndExecute")


def test_no_close_handler_can_answer_true():
    """The game stops at a close handler that answers true, and the older ones (the window's own cleanup) never run."""
    handlers = _close_handlers()
    assert len(handlers) >= 12
    for name, line, body in handlers:
        last = re.search(r"call (\w+);?[\s}]*;?$", body)
        assert last is None or last.group(1) in ANSWERS_NOTHING, f"{name}:{line} answers what {last.group(1)} answers"
        assert not re.search(r"(^|[;{}\s])true;?[\s}]*;?$", body), f"{name}:{line} answers true"


def test_closing_the_mixing_window_lets_the_narc_box_clean_up():
    body = next(body for name, _, body in _close_handlers() if name == "fn_patchDrawDialog.sqf")
    execute(f"""
        private _removed = []; CBA_fnc_removePerFrameHandler = {{_removed pushBack (_this select 0); true}};
        uiNamespace setVariable ["ACME_infusionStockPFH", 7];
        private _answer = [uiNamespace] call {{{body}}};
        [_removed isEqualTo [7], "the list's worker runs on"] call _check;
        [!isNil "_answer" && {{_answer isEqualTo false}}, "the older close handlers are skipped"] call _check;
    """)


def test_hanging_moving_and_taking_a_bag_stop_when_the_casualty_is_gone():
    """Add Bag, Move Bag and Remove Bag all run through this bar; the casualty's side refuses beyond 5 m."""
    text = (ADDONS / 'core/functions/fnc_progressBarAction.sqf').read_text()
    assert ('true, [[_patient, 5 max ACEGVAR(medical_gui,maxDistance)], []] select (isNull _patient || {_patient isEqualTo _medic})]'
            ' call ACEFUNC(common,progressBar);') in text
    for name in ('AddBag', 'MoveBag', 'RemoveBag'):
        menu = (ADDONS / f'circulation/functions/fnc_TransfusionMenu_{name}.sqf').read_text()
        assert re.search(r'\[\[_medic, *_patient\b', menu), name
