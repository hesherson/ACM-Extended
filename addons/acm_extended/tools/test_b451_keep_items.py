"""B451: saving, rejoining and the list of prepared items.

The real SQF runs in SQF-VM. Inventory, config, the network and the profile are stand-ins: whether Arma's own inventory
and its replication behave this way on a dedicated server is not shown here.
"""
import re

import pytest

import test_b279_inventory_ledger as ledger
import test_b288_world_persistence as world
from test_historical_vial_execution import map_defaults
from test_menu_death_lifecycle import F, adapt, execute, namespace_public_arguments, read

BAG = 'ACME_FreshBloodBag_250_7'


def swap(text, pairs):
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    return text


# --- A fresh whole blood bag in the kit, and ACE's Save Gear ----------------------------------------------------------

def kit():
    return world.setup() + f'''
        missionNamespace setVariable ["ACME_clinicalPersistenceSession","ACME-here"];
        call ACME_fnc_coolerPersistenceInit;
        private _native=[[],[],[],["U",[["{BAG}",1]]],[],[],[],[],[],[]];
        private _save={{private _extended=createHashMap;[_medic,_native,_extended] call (_hooks get "CBA_loadoutGet");_extended}};
    '''


def test_a_kit_with_fresh_blood_keeps_its_drugs_in_the_same_mission():
    execute(kit() + r'''
        _medic setVariable ["nativeLoadout",_native];
        _medic setVariable ["equipment",[1,["opened vial"],[],[],[]]];
        private _kit=call _save;
        [(_kit get "ACME_checkpoint_v1") isEqualTo [1,false],"another save system must not take this for a whole save"] call _check;
        [(_kit get "ACME_checkpointLease_v1")=="","a lease on a kit that is no save"] call _check;
        [(_kit get "ACME_equipment_v1") isEqualTo [1,["opened vial"],[],[],[]],"the opened vial is not in the kit"] call _check;
        [(_kit get "ACME_freshBloodSession_v1")=="ACME-here","the kit does not say which mission it is from"] call _check;
        [[_patient,_kit] call ACME_fnc_persistenceRestoreExtended,"refused in its own mission"] call _check;
        ["equipment" in _restores,"the vial did not come back"] call _check;
    ''')


@pytest.mark.parametrize('session', ['"ACME-next"', '""'])
def test_the_same_kit_is_refused_in_any_other_mission(session):
    execute(kit() + f'''
        _medic setVariable ["nativeLoadout",_native];private _kit=call _save;
        missionNamespace setVariable ["ACME_clinicalPersistenceSession",{session}];
        [!([_patient,_kit] call ACME_fnc_persistenceRestoreExtended),"a donor number of another mission was taken"] call _check;
        [_restores isEqualTo [],"something of it was put back"] call _check;
    ''')


def test_a_save_for_later_still_refuses_fresh_blood_and_a_plain_kit_is_as_before():
    execute(kit() + r'''
        _medic setVariable ["nativeLoadout",_native];
        [([_medic] call ACME_fnc_persistenceSnapshot) isEqualTo [],"a save for another mission took fresh blood"] call _check;
        missionNamespace setVariable ["ACME_clinicalPersistenceSession",""];
        [([_medic,true] call ACME_fnc_persistenceSnapshot) isEqualTo [],"a kit without a mission name"] call _check;
        missionNamespace setVariable ["ACME_clinicalPersistenceSession","ACME-here"];
        _native=[[],[],[],[],[],[],[],[],[],[]];_medic setVariable ["nativeLoadout",_native];
        private _kit=call _save;
        [(_kit get "ACME_checkpoint_v1") isEqualTo [1,true],"a plain kit is not whole any more"] call _check;
        [!("ACME_freshBloodSession_v1" in _kit),"a plain kit is tied to one mission"] call _check;
    ''')


# --- The Persistence module gives items back --------------------------------------------------------------------------

# (in SQF-VM the units are namespaces: nothing is alive or a man there)
OTHER_HANDS = ('{alive _by} && {_by isKindOf "CAManBase"}', '{!(_by isEqualTo objNull)} && {!(_by in _notMen)}')


def client():
    text = swap(read('persistClient'), [
        ('((items _unit) + (assignedItems _unit) + (magazines _unit))', '([_unit] call _carried)'),
        ('[uniformContainer _unit, vestContainer _unit, backpackContainer _unit]', '[_unit]'),
        ('magazinesAmmoCargo _x', '(_x getVariable ["numbered",[]])'),
        ('isClass (configFile >> "CfgMagazines" >> _class)', '(_class in _magazineClasses)'),
        ('getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind")', '(["","a kind"] select (_class in _preparedClasses))'),
        ('{_unit addMagazine _x;}', '{_x call _addNumbered;}'),
        ('_unit addMagazine _class;', '[_class,65535] call _addNumbered;'),
        ('_unit addItem _class;', '_plain pushBack _class;'),
        ('getPlayerUID player', '"uid"'), ('getPlayerUID _unit', '"uid"'), OTHER_HANDS,
    ])
    text = re.sub(r'(?<![\w"])player(?!\w)', '_player', text)
    text = text.replace('alive _unit', '_alive').replace('local _unit', 'true')
    return adapt(map_defaults(text))


SYRINGE = 'ACME_PreparedSyringe_10'


def restore(items, inventory, coolers='[]', give='true'):
    return f'''
        private _player=_medic; private _notMen=[]; private _plain=[]; private _full=[]; private _shown=[]; private _asked=[]; private _tick={{}};
        private _mapDefault={{params ["_map","_args"];_args params ["_key","_default"];if (_key in _map) then {{_map get _key}} else {{_default}}}};
        private _preparedClasses=["{SYRINGE}","ACME_CoolerCarrier_CSWB1U","ACME_PreparedIVSet"];
        private _magazineClasses=_preparedClasses+["ACME_OxygenTank"];
        private _addNumbered={{if !((_this select 0) in _full) then {{private _n=+(_medic getVariable "numbered");_n pushBack _this;_medic setVariable ["numbered",_n];}};}};
        private _carried={{_plain+((_medic getVariable "numbered") apply {{_x select 0}})}};
        _medic setVariable ["numbered",[]];
        ace_common_fnc_displayTextStructured={{_shown pushBack (_this select 0);}};
        CBA_fnc_waitUntilAndExecute={{}}; CBA_fnc_serverEvent={{}};
        CBA_fnc_addPerFrameHandler={{_tick=_this;1}}; CBA_fnc_removePerFrameHandler={{_removed pushBack (_this select 0);}};
        ACME_fnc_debugEnabled={{false}}; ACME_fnc_persistBind={{}};
        ACME_fnc_itemDataCanonical={{_this}};
        ACME_fnc_inventorySnapshotValid={{count (_this select 0)==2}}; ACME_fnc_coolerSnapshotValid={{count (_this select 0)==3}};
        ACME_fnc_persistenceRestoreExtended={{_asked pushBack (_this select 1);true}};
        ACME_persist=createHashMapFromArray [["medical",false],["items",true],["restoreItems",{give}]];
        ACME_fnc_persistClient={{{client()}}};
        private _meta=[["ACME_inventory_v1",[1,{inventory}]],["ACME_coolers_v1",[1,"holder",{coolers}]],["ACME_equipment_v1",[1,["vial"],[],[],[]]]];
        private _step={{_nowTime=_nowTime+_this;[_tick select 2,1] call (_tick select 0);}};
        ["apply",["uid","name","",_meta,{items},0]] call ACME_fnc_persistClient;
        private _numbered={{_medic getVariable "numbered"}};
    '''


def syringe(token, name='s'):
    return f'["syringe",{token},"{SYRINGE}",["{name}{token}",[]],[]]'


def test_a_prepared_item_comes_back_with_its_number_and_he_is_told_when_it_is_done():
    execute(restore(f'["{SYRINGE}","ACME_CoolerCarrier_CSWB1U","ACME_OxygenTank","ACME_Vial"]', f'[{syringe(41)}]',
                    '[["c1",37,"ACME_BloodCooler_CSWB1U",0,[]]]') + f'''
        1 call _step; 4 call _step;
        [(call _numbered) find ["{SYRINGE}",41] >= 0,"the syringe has not its number: "+str (call _numbered)] call _check;
        [(call _numbered) find ["ACME_CoolerCarrier_CSWB1U",37] >= 0,"the cooler has not its number"] call _check;
        [(call _numbered) find ["ACME_OxygenTank",65535] >= 0 && {{_plain isEqualTo ["ACME_Vial"]}},"an ordinary item is missing"] call _check;
        [count _asked==1 && {{count (((_asked select 0) get "ACME_inventory_v1") select 1)==1}} && {{count (((_asked select 0) get "ACME_coolers_v1") select 2)==1}},"a row is missing"] call _check;
        [_shown isEqualTo [],"told before it was done"] call _check;
        1 call _step; [_shown isEqualTo [],"told before the items were settled"] call _check;
        _medic setVariable ["ACME_persistenceLastRestoreOK",true];
        1 call _step; 1 call _step; 20 call _step;
        [_shown isEqualTo ["Your ACME items were restored."],"messages: "+str _shown] call _check;
        [count _removed==1,"still watching"] call _check;
    ''')


def test_one_item_without_room_does_not_cost_him_the_others():
    execute(restore(f'["{SYRINGE}","ACME_CoolerCarrier_CSWB1U"]', f'[{syringe(41)}]', '[["c1",37,"ACME_BloodCooler_CSWB1U",0,[]]]') + f'''
        _full=["ACME_CoolerCarrier_CSWB1U"];
        1 call _step; 4 call _step;
        [(call _numbered) isEqualTo [["{SYRINGE}",41]],"on him: "+str (call _numbered)] call _check;
        private _m=_asked select 0;
        [count ((_m get "ACME_inventory_v1") select 1)==1 && {{((_m get "ACME_coolers_v1") select 2) isEqualTo []}},"the restore waits for a cooler that is not there"] call _check;
        [(_m get "ACME_equipment_v1") isEqualTo [1,["vial"],[],[],[]],"the opened vial was left out"] call _check;
        _medic setVariable ["ACME_persistenceLastRestoreOK",true]; 1 call _step;
        [_shown isEqualTo ["Some of your ACME items could not be restored."],"messages: "+str _shown] call _check;
    ''')


def test_an_item_that_is_not_in_the_save_stays_out_and_a_restore_that_fails_is_not_called_done():
    execute(restore(f'["{SYRINGE}","{SYRINGE}"]', f'[{syringe(41)}]') + f'''
        1 call _step; 4 call _step;
        [(call _numbered) isEqualTo [["{SYRINGE}",41]],"a dead item was given: "+str (call _numbered)] call _check;
        130 call _step;
        [_shown isEqualTo ["Some of your ACME items could not be restored."],"messages: "+str _shown] call _check;
        [count _removed==1,"still watching"] call _check;
    ''')


def test_what_he_has_already_is_not_given_twice():
    execute(restore(f'["{SYRINGE}","{SYRINGE}"]', f'[{syringe(41)},{syringe(42)}]') + f'''
        _medic setVariable ["numbered",[["{SYRINGE}",42]]];
        1 call _step; 4 call _step;
        [(call _numbered) isEqualTo [["{SYRINGE}",42],["{SYRINGE}",41]],"on him: "+str (call _numbered)] call _check;
    ''')


@pytest.mark.parametrize('record,given', [
    ('["syringe","s41",[],_patient,"","held"]', True),
    ('["syringe","s41",[],_receiver,"","held"]', False),
    ('["syringe","s41",[],_medic,"","spent"]', False),
    ('["syringe","s41",[],objNull,"","held"]', True),
    ('["syringe","s41",[],_medic,"","held"]', True),
    ('["syringe","another",[],_receiver,"","held"]', True),
], ids=['in a box or on a body', 'somebody else has it', 'used up', 'its old owner is gone', 'his own', 'another item'])
def test_one_that_somebody_else_has_now_is_not_made_a_second_time(record, given):
    rows = f'[["{SYRINGE}",41]]' if given else '[]'
    words = 'Your ACME items were restored.' if given else 'Some of your ACME items could not be restored.'
    execute(restore(f'["{SYRINGE}"]', f'[{syringe(41)}]') + f'''
        private _receiver=parsingNamespace; _notMen=[_patient];
        missionNamespace setVariable ["ACME_inventoryToken_41",{record}];
        1 call _step; 4 call _step;
        [(call _numbered) isEqualTo {rows},"on him: "+str (call _numbered)] call _check;
        [count (((_asked select 0) get "ACME_inventory_v1") select 1)=={int(given)},"what the restore waits for"] call _check;
        _medic setVariable ["ACME_persistenceLastRestoreOK",true]; 1 call _step;
        [_shown isEqualTo ["{words}"],"messages: "+str _shown] call _check;
    ''')


def test_without_giving_items_back_nothing_is_added_and_a_given_away_one_is_not_reported():
    # He gave syringe 41 away and left: his list has one syringe, the rows of his last capture still have both.
    execute(restore(f'["{SYRINGE}"]', f'[{syringe(41)},{syringe(42)}]', give='false') + f'''
        _medic setVariable ["numbered",[["{SYRINGE}",42]]];
        1 call _step; 4 call _step;
        [(call _numbered) isEqualTo [["{SYRINGE}",42]],"something was added"] call _check;
        [(((_asked select 0) get "ACME_inventory_v1") select 1) apply {{_x select 1}} isEqualTo [42],"the other row is still asked for"] call _check;
        _medic setVariable ["ACME_persistenceLastRestoreOK",true]; 1 call _step;
        [_shown isEqualTo ["Your ACME items were restored."],"messages: "+str _shown] call _check;
    ''')


# --- He gives something away and disconnects ---------------------------------------------------------------------------

def leaving():
    text = read('persistServer')
    text = text[text.index('case "left": {') + len('case "left": {'):text.index('    case "died": {')].rstrip()
    assert text.endswith('};')
    text = swap(text[:-2], [
        ('(items _unit) + (assignedItems _unit) + (magazines _unit)', '((_unit getVariable "plain")+((_unit getVariable "numbered") apply {_x select 0}))'),
        ('[uniformContainer _unit, vestContainer _unit, backpackContainer _unit]', '[_unit]'),
        ('magazinesAmmoCargo _x', '(_x getVariable ["numbered",[]])'),
        ('_unit isEqualType objNull', '_unit isEqualType uiNamespace'), ('alive _unit', '_alive'),
        ('uniform _unit', '(_unit getVariable "uniform")'), ('vest _unit', '""'), ('backpack _unit', '""'), OTHER_HANDS,
        ('getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind")',
         '(["","a kind"] select ((_class find "ACME_Prepared")==0 || {(_class find "ACME_CoolerCarrier_")==0}))'),
    ])
    return f'''
        private _mapDefault={{params ["_map","_args"];_args params ["_key","_default"];if (_key in _map) then {{_map get _key}} else {{_default}}}};
        private _notMen=[];
        _medic setVariable ["uniform","U"]; _medic setVariable ["plain",["ACME_Vial"]]; _medic setVariable ["numbered",[["{SYRINGE}",42]]];
        _medic setVariable ["acme_sked_gear",[]]; _medic setVariable ["ACME_inventoryEscrow",createHashMap];
        ACME_persistItemUnits=createHashMapFromArray [["uid",_medic]];
        private _rows=[["ACME_inventory_v1",[1,[{syringe(41)},{syringe(42)}]]],["ACME_coolers_v1",[1,"holder",[["c1",37,"ACME_BloodCooler_CSWB1U",0,[]]]]]];
        ACME_persistPlayers=createHashMapFromArray [["uid",["uid","name","json",_rows,["ACME_Vial","acme_vial","{SYRINGE}","{SYRINGE}","ACME_CoolerCarrier_CSWB1U"],5]]];
        private _left={{params ["_a","_b"]; {adapt(map_defaults(text))} }};
        private _list={{(ACME_persistPlayers get "uid") select 4}};
        private _saved={{((ACME_persistPlayers get "uid") select 3) apply {{((_x select 1) select ([1,2] select ((_x select 0)=="ACME_coolers_v1"))) apply {{_x select 1}}}}}};
        private _before=str (ACME_persistPlayers get "uid");
    '''


def test_what_he_gave_away_comes_off_his_list_and_the_right_syringe_stays():
    execute(leaving() + f'''
        [_medic,"uid"] call _left;
        [(call _list) isEqualTo ["ACME_Vial","{SYRINGE}"],"list: "+str (call _list)] call _check;
        [(call _saved) isEqualTo [[42],[]],"rows: "+str (call _saved)] call _check;
        // more on him than he reported: never raised
        _medic setVariable ["plain",["ACME_Vial","ACME_Vial","ACME_New"]]; [_medic,"uid"] call _left;
        [(call _list) isEqualTo ["ACME_Vial","{SYRINGE}"],"the list grew: "+str (call _list)] call _check;
    ''')


def test_a_syringe_he_is_just_using_stays_his():
    execute(leaving() + f'''
        _medic setVariable ["ACME_inventoryEscrow",createHashMapFromArray [["r",[41,[],"syringe","r",0,false]]]];
        missionNamespace setVariable ["ACME_inventoryToken_41",["syringe","s41",[],_medic,"r","reserved",1,true,"{SYRINGE}"]];
        [_medic,"uid"] call _left;
        [(call _list) isEqualTo ["ACME_Vial","{SYRINGE}","{SYRINGE}"],"list: "+str (call _list)] call _check;
        [((call _saved) select 0) isEqualTo [41,42],"rows: "+str (call _saved)] call _check;
    ''')


def test_the_rounds_of_a_magazine_are_not_the_number_of_a_syringe():
    # A rifle magazine or an oxygen cylinder with 41 in it is not syringe 41, which he gave away.
    execute(leaving() + f'''
        _medic setVariable ["numbered",[["30Rnd_556x45_Stanag",41],["ACME_OxygenTank_425",37],["{SYRINGE}",42]]];
        [_medic,"uid"] call _left;
        [(call _saved) isEqualTo [[42],[]],"rows: "+str (call _saved)] call _check;
    ''')


def test_an_iv_set_whose_class_has_changed_is_still_his():
    row = lambda number, kind: f'["prepared",{number},"{kind}",["p{number}",[],[]],[]]'
    execute(leaving() + f'''
        _rows=[["ACME_inventory_v1",[1,[{row(51, 'ACME_PreparedIVSet_M50')},{row(52, 'ACME_PreparedIVSet_M90')},{row(53, 'ACME_PreparedIVSet_M50')}]]]];
        ACME_persistPlayers=createHashMapFromArray [["uid",["uid","name","json",_rows,["ACME_PreparedIVSet_M50","ACME_PreparedIVSet_M90","ACME_PreparedIVSet_M50"],5]]];
        _medic setVariable ["numbered",[["ACME_PreparedIVSet_M90",51],["ACME_PreparedIVSet_M90",52]]];   // 53 was given away
        [_medic,"uid"] call _left;
        private _now=+(call _list); _now sort true;
        [_now isEqualTo ["ACME_PreparedIVSet_M50","ACME_PreparedIVSet_M90"],"list: "+str (call _list)] call _check;
        [(call _saved) isEqualTo [[51,52]],"rows: "+str (call _saved)] call _check;
    ''')


@pytest.mark.parametrize('record,kept', [
    ('["syringe","s41",[],_patient,"","held"]', '[42]'),
    ('["syringe","s41",[],_medic,"","spent"]', '[42]'),
    ('["syringe","s41",[],objNull,"","held"]', '[41,42]'),
    ('["syringe","another",[],_patient,"","held"]', '[41,42]'),
], ids=['somebody else has it', 'used up', 'unknown', 'another item'])
def test_a_syringe_he_swapped_for_another_of_its_kind_is_not_saved_for_him(record, kept):
    execute(leaving() + f'''
        _medic setVariable ["numbered",[["{SYRINGE}",42],["{SYRINGE}",77]]];
        missionNamespace setVariable ["ACME_inventoryToken_41",{record}];
        [_medic,"uid"] call _left;
        [((call _saved) select 0) isEqualTo {kept},"rows: "+str (call _saved)] call _check;
    ''')


@pytest.mark.parametrize('why', [
    '_medic setVariable ["uniform",""];',
    '_medic setVariable ["acme_sked_gear",[1]];',
    '_patient setVariable ["ACME_carrierPatient",_medic]; _medic setVariable ["ACME_carrierCargo",_patient];',
    'ACME_persistItemUnits=createHashMap;',
    '_alive=false;',
], ids=['nothing on him', 'undressed on a litter', 'plate carrier off', 'his items were not back yet', 'dead'])
def test_the_list_stays_when_his_kit_says_nothing_about_what_he_owns(why):
    execute(leaving() + why + r'''
        [_medic,"uid"] call _left;
        [str (ACME_persistPlayers get "uid")==_before,"the save was changed"] call _check;
    ''')


def test_the_leaving_player_is_looked_at_before_the_save():
    text = read('persistServer')
    handler = text[text.index('addMissionEventHandler ["HandleDisconnect"'):]
    handler = handler[:handler.index('}];')]
    assert handler.index('["left", _unit, _uid]') < handler.index('["saveSoon"]')
    assert 'params ["_unit", "", "_uid"];' in handler and handler.rstrip().endswith('false')


# --- The numbers --------------------------------------------------------------------------------------------------------

def end_of_mission():
    text = read('inventoryLedgerInit')
    start = text.index('        addMissionEventHandler [_x, {') + len('        addMissionEventHandler [_x, {')
    body = text[start:text.index('        }];\n    } forEach ["MPEnded", "Ended"];', start)]
    return 'private _missionEnd={' + ledger.adapted(body) + '};'


NEXT = '(call ACME_fnc_inventoryLedgerNextToken)'
HIGH = '(profileNamespace getVariable "ACME_inventoryTokenHighWater_v1")'
RESTART = '''missionNamespace setVariable ["ACME_inventoryTokenReservedThrough",nil];missionNamespace setVariable ["ACME_inventoryTokenBlock",8];
    missionNamespace setVariable ["ACME_inventoryTokenSequence",0];'''


def test_blocks_start_small_and_grow():
    execute(ledger.setup() + f'''
        missionNamespace setVariable ["ACME_inventoryTokenBlock",8];
        private _marks=[];
        for "_i" from 1 to 1100 do {{private _n={NEXT}; [_n==_i,"number skipped or used twice"] call _check; _marks pushBackUnique {HIGH};}};
        [_marks isEqualTo [16,48,112,240,496,752,1008,1264],"blocks: "+str _marks] call _check;
        [_profileWrites==8,"profile written "+str _profileWrites] call _check;
    ''')


def test_the_end_of_a_mission_gives_the_unused_numbers_back_and_never_a_used_one():
    execute(ledger.setup() + end_of_mission() + f'''
        missionNamespace setVariable ["ACME_inventoryTokenBlock",8];
        for "_i" from 1 to 5 do {{{NEXT}}};
        call _missionEnd; [{HIGH}==5,"not given back: "+str {HIGH}] call _check;
        private _writes=_profileWrites; call _missionEnd; [_profileWrites==_writes,"the second end event wrote again"] call _check;
        // an item made after that reserves again before it has its number
        private _late={NEXT}; [_late==6 && {{{HIGH}>=6}},"a number that is not reserved: "+str [_late,{HIGH}]] call _check;
        call _missionEnd; {RESTART}
        [{NEXT}==7,"the next mission used a number twice, or lost some"] call _check;
    ''')


def test_the_numbers_are_left_alone_when_another_server_went_on_or_none_was_used():
    execute(ledger.setup() + end_of_mission() + f'''
        missionNamespace setVariable ["ACME_inventoryTokenReservedThrough",0];
        call _missionEnd; [{HIGH}==0 && {{_profileWrites==0}},"written without a number used"] call _check;
        private _n={NEXT}; profileNamespace setVariable ["ACME_inventoryTokenHighWater_v1",900];
        call _missionEnd; [{HIGH}==900,"the other server's numbers were given back"] call _check;
    ''')


def test_a_saved_game_does_not_use_numbers_that_went_back_when_its_mission_ended():
    loaded = re.search(r'addMissionEventHandler \["Loaded", \{(.*?)\}\];', read('inventoryLedgerInit')).group(1)
    execute(ledger.setup() + f'''
        // saved with 5 used and 16 reserved; its mission ended, and others have used the numbers up to 40 since
        missionNamespace setVariable ["ACME_inventoryTokenSequence",5]; missionNamespace setVariable ["ACME_inventoryTokenReservedThrough",16];
        missionNamespace setVariable ["ACME_inventoryTokenBlock",16]; profileNamespace setVariable ["ACME_inventoryTokenHighWater_v1",40];
        {ledger.adapted(loaded)}
        private _n={NEXT}; [_n==41,"a number of another mission: "+str _n] call _check;
        [{HIGH}>=41,"not reserved: "+str {HIGH}] call _check;
    ''')


@pytest.mark.parametrize('kind,word', [('syringe', 'syringe'), ('prepared', 'IV set'), ('cooler', 'blood cooler')])
def test_he_is_told_once_that_an_item_could_not_be_registered(kind, word):
    execute(ledger.setup() + f'''
        private _shown=[];ace_common_fnc_displayTextStructured={{_shown pushBack (_this select 0);}};
        missionNamespace setVariable ["ACME_inventoryBlockedTold",[]];
        private _refuse={{
            _medic setVariable ["ACME_inventoryPending",createHashMapFromArray [["{kind}:x",["{kind}","x",[],0,"",0,"pending"]]]];
            ["register",_medic,"{kind}","x",0,"",false] call ACME_fnc_inventoryLedgerReply;
        }};
        call _refuse; call _refuse; ["register",_medic,"{kind}","x",0,"",false] call ACME_fnc_inventoryLedgerReply;
        [_shown isEqualTo ["The server could not register this {word}, so it cannot be used. Please tell the server admin."],"told: "+str _shown] call _check;
        [((((_medic getVariable "ACME_inventoryPending") get "{kind}:x")) select 6)=="blocked","not kept as blocked"] call _check;
        _shown=[]; missionNamespace setVariable ["ACME_inventoryBlockedTold",[]]; ACE_player=_patient; call _refuse;
        [_shown isEqualTo [],"told to somebody else"] call _check;
    ''')


# --- The number of one item goes out, not the list of all --------------------------------------------------------------

def sent():
    """The ledger with every public missionNamespace write of the server written down, in order."""
    text = ledger.setup()
    broker = re.sub(r'missionNamespace setVariable \[([^;\n]*?),true\];', r'[\1] call _publish;', read('inventoryLedgerBroker'))
    assert '_publish' in broker
    return r'''
        private _sent=[]; private _publish={params ["_name","_value"];_sent pushBack [_name,_value];missionNamespace setVariable [_name,_value];};
        private _join={ // a machine that has only what was sent: the engine gives a late joiner the last value of each
            _serverList=missionNamespace getVariable "ACME_inventoryLedgerIndex"; missionNamespace setVariable ["ACME_inventoryLedgerIndex",createHashMap];
            {missionNamespace setVariable [_x select 0,0];} forEach (_sent select {((_x select 0) find "ACME_inventoryId_")==0});
            {missionNamespace setVariable _x;} forEach _sent;
        };
        private _serverList=createHashMap;
        private _flushJoined={ // the list is there for the server's own work only
            while {count _queue>0 || {count _replies>0}} do {
                missionNamespace setVariable ["ACME_inventoryLedgerIndex",_serverList]; call _broker;
                missionNamespace setVariable ["ACME_inventoryLedgerIndex",createHashMap]; call _reply;
            };
        };
    ''' + text + 'ACME_fnc_inventoryLedgerBroker={' + ledger.adapted(broker) + '};' + r'''
        private _payload2=+_payload;_payload2 set [0,"set2"];(_payload2 select 1) set [0,"set2"];(_payload2 select 2) set [0,"set2"];(_payload2 select 2) set [15,"set2"];
        private _names={_sent apply {_x select 0}};
    '''


def test_the_server_sends_the_number_of_the_item_before_its_record_and_no_list():
    execute(sent() + r'''
        call _issue;
        private _n=call _names;
        [!("ACME_inventoryLedgerIndex" in _n),"the whole list goes out"] call _check;
        private _id=_n find "ACME_inventoryId_prepared:set1"; private _rec=_n find "ACME_inventoryToken_1";
        [_id>=0 && {_rec>_id},"order: "+str _n] call _check;
        [(_sent select _id) isEqualTo ["ACME_inventoryId_prepared:set1",1],"number: "+str (_sent select _id)] call _check;
        [{_x=="ACME_inventoryId_prepared:set1"} count _n==1,"sent more than once"] call _check;
    ''')
    for name in ('inventoryLedgerBroker', 'coolerBoxBroker', 'ivStandServer'):
        text = read(name)
        assert not re.search(r'"ACME_inventoryLedgerIndex",_index,true', text), name
        assert text.count('setVariable ["ACME_inventoryLedgerIndex",_index]') == len(re.findall(r'setVariable \["ACME_inventoryId_[^;]*,true\];', text)), name


def test_nobody_but_the_server_reads_the_list():
    readers = {path.stem[3:] for path in F.glob('fn_*.sqf') if 'ACME_inventoryLedgerIndex' in path.read_text(encoding='utf-8')}
    assert readers == {'inventoryLedgerBroker', 'coolerBoxBroker', 'ivStandServer', 'persistenceJournalsReady'}


def test_two_registrations_at_once_keep_both():
    execute(sent() + r'''
        [_medic,"prepared",[_payload,_payload2]] call ACME_fnc_inventoryLedgerCommit;
        [_medic,"prepared",[_payload,_payload2]] call ACME_fnc_inventoryLedgerCommit; call _flush;
        private _a=missionNamespace getVariable ["ACME_inventoryId_prepared:set1",0]; private _b=missionNamespace getVariable ["ACME_inventoryId_prepared:set2",0];
        [_a>0 && {_b>0} && {_a!=_b},"numbers: "+str [_a,_b]] call _check;
        [count (_medic getVariable "native")==2 && {(missionNamespace getVariable "ACME_inventoryTokenSequence")==2},"an item too many or too few"] call _check;
    ''')


def test_a_late_joiner_can_use_an_item_that_was_made_before_he_came():
    execute(sent() + r'''
        call _issue; call _join;
        _receiver setVariable ["native",_medic getVariable "native"];_medic setVariable ["native",[]];
        [_receiver] call ACME_fnc_inventoryLedgerReconcile; call _flushJoined;
        [(_receiver getVariable "ACME_preparedIVSets") isEqualTo [_set],"the set he was handed has no contents"] call _check;
        private _receipt=[_receiver,"prepared","set1","use1"] call ACME_fnc_inventoryLedgerReserve;
        [count _receipt==2,"he cannot use it"] call _check;
        [count (_receiver getVariable "native")==0,"it is still in his kit while he uses it"] call _check;
    ''')


def test_a_machine_without_the_number_yet_makes_no_second_item_and_loses_none():
    execute(sent() + r'''
        call _issue;
        missionNamespace setVariable ["ACME_inventoryId_prepared:set1",0];   // not here yet
        [([_medic,"prepared","set1","early"] call ACME_fnc_inventoryLedgerReserve) isEqualTo [],"used without its number"] call _check;
        [count (_medic getVariable "native")==1,"the item was taken off him"] call _check;
        [_medic,"prepared",[_payload]] call ACME_fnc_inventoryLedgerCommit; call _flush;
        [count (_medic getVariable "native")==1 && {(missionNamespace getVariable "ACME_inventoryTokenSequence")==1},"a second item"] call _check;
        [_medic] call ACME_fnc_inventoryLedgerReconcile; call _flush;
        [(_medic getVariable "ACME_preparedIVSets") isEqualTo [_set],"its contents are gone"] call _check;
        call _join;
        [count ([_medic,"prepared","set1","now"] call ACME_fnc_inventoryLedgerReserve)==2,"never usable again"] call _check;
    ''')


def test_an_answer_before_the_record_waits_for_it():
    execute(sent() + r'''
        [_medic,"prepared",[_payload]] call ACME_fnc_inventoryLedgerCommit; call _broker;
        private _record1=missionNamespace getVariable "ACME_inventoryToken_1";
        missionNamespace setVariable ["ACME_inventoryToken_1",[]]; missionNamespace setVariable ["ACME_inventoryId_prepared:set1",0];
        _waits=[]; call _reply;
        [count (_medic getVariable "native")==0 && {count _waits==1},"acted without the record"] call _check;
        call _join;
        ((_waits select 0) select 1) call ((_waits select 0) select 0); call _flush;
        [count (_medic getVariable "native")==1,"the item never came"] call _check;
        ((_waits select 0) select 1) call ((_waits select 0) select 0); call _flush;
        [count (_medic getVariable "native")==1,"the item came twice"] call _check;
    ''')


# --- The manikin, the medical chest and the blood collection kit --------------------------------------------------------

def test_a_manikin_that_went_to_another_machine_is_fetched_back():
    text = read('megacodeWatch')
    text = text[:text.index('// re-assert the immortality')]
    text = swap(text, [('local _d', '_here'), ('group _d', '_patient'), ('isPlayer leader _group', '_led'),
                       ('_group setGroupOwner 2;', '_fetched=_fetched+1;'),
                       ('!isNull (_d getVariable ["bis_fnc_moduleRemoteControl_owner", objNull])',
                        '!((_d getVariable ["bis_fnc_moduleRemoteControl_owner", objNull]) isEqualTo objNull)')])
    execute(f'''
        private _here=false; private _led=false; private _fetched=0; private _ran=0;
        _medic setVariable ["ACME_MC_fetchAt",0];
        private _watch={{[[_medic],1] call {{{adapt(text)} _ran=_ran+1;}};}};
        call _watch; call _watch; [_fetched==1,"asked twice at once"] call _check;
        CBA_missionTime=CBA_missionTime+5; call _watch; [_fetched==2 && {{_ran==0}},"not asked again"] call _check;
        CBA_missionTime=CBA_missionTime+5; _led=true; call _watch; [_fetched==2,"taken out of a player's group"] call _check;
        _led=false; _medic setVariable ["bis_fnc_moduleRemoteControl_owner",_patient]; call _watch; [_fetched==2,"taken from the Zeus who steers it"] call _check;
        _here=true; call _watch; [_ran==1 && {{_fetched==2}},"the keeper does not run here"] call _check;
    ''')
    spawn = read('megacodeSpawn')
    mark = spawn.index('"acex_headless_blacklist", true, true')
    assert spawn.index('createUnit') < mark < spawn.index('_u setPosATL _pos;')
    assert 'forEach [_grp, _u]' in spawn


def test_an_open_chest_goes_with_its_cabinet_after_two_looks():
    text = read('medicalChestInit')
    start = text.index('                private _cabinet = _chest getVariable')
    body = text[start:text.index('                // what Zeus or a script would have moved', start)]
    body = swap(body, [('isNull attachedTo _chest', '!_carried'), ('deleteVehicle _chest;', '_deleted=_deleted+1;')])
    execute(f'''
        private _carried=false; private _deleted=0; private _chest=_medic;
        private _look={{if (true) then {{{adapt(body)}}};}};
        private _reset={{_chest setVariable ["ACME_medicalChestCabinet",_this];_chest setVariable ["ACME_medicalChestGone",false];_deleted=0;}};
        _chest setVariable ["ACME_medicalChestState",[3,true]]; objNull call _reset;
        call _look; [_deleted==0,"deleted at the first look"] call _check;
        call _look; [_deleted==1,"left behind"] call _check;
        objNull call _reset; call _look; _chest setVariable ["ACME_medicalChestCabinet",_patient]; call _look;
        _chest setVariable ["ACME_medicalChestCabinet",objNull]; call _look; [_deleted==0,"two looks that were not in a row"] call _check;
        objNull call _reset; _chest setVariable ["ACME_medicalChestState",[4,false]]; call _look; call _look; [_deleted==0,"a closed chest"] call _check;
        _chest setVariable ["ACME_medicalChestState",[5,true]]; _carried=true; objNull call _reset; call _look; call _look; [_deleted==0,"a chest somebody carries"] call _check;
    ''')


@pytest.mark.parametrize('patient,refund,words', [
    ('objNull', 'true', 'The casualty is gone. The kit was given back.'),
    ('_patient', 'false', 'Collection request timed out. Recheck the line.'),
], ids=['the casualty is gone', 'the casualty is there'])
def test_the_collection_kit_comes_back_only_when_the_casualty_is_gone(patient, refund, words):
    execute(f'''
        private _serverTime=100; private _settled=[]; private _shown=[]; private _again=0;
        ACME_fnc_treatmentSupplyRefund={{_settled pushBack _this;true}};
        ace_common_fnc_displayTextStructured={{_shown pushBack (_this select 0);}};
        ACME_fnc_ownerDispatch={{_again=_again+1;}};
        ACME_fnc_fbtkHangRetry={{{adapt(read('fbtkHangRetry').replace('serverTime', '_serverTime').replace('isNull (_p select 0)', '((_p select 0) isEqualTo objNull)'))}}};
        _medic setVariable ["ACME_fbtkPending",[{patient},"t",["receipt"],[0,0,0,0,0,0,99],0]];
        [_medic,"t"] call ACME_fnc_fbtkHangRetry; [_again==1 && {{_settled isEqualTo []}},"settled while the server may still answer"] call _check;
        _serverTime=102; [_medic,"t"] call ACME_fnc_fbtkHangRetry; [_medic,"t"] call ACME_fnc_fbtkHangRetry;
        [_settled isEqualTo [[["receipt"],{refund}]],"kit: "+str _settled] call _check;
        [_shown isEqualTo ["{words}"],"told: "+str _shown] call _check;
    ''')
