"""Exercise the server clock, optional downstream Y warmer and physical IV kit."""
import re

import pytest

from test_menu_death_lifecycle import ROOT, adapt, execute, read
from test_b156_procedure_supplies import supply_setup


def test_server_clinical_clock_preserves_age_across_rate_changes():
    tick = adapt(read("clinicalClockTick"))
    tick = tick.replace("serverTime", "_nowTime").replace("timeMultiplier", "_multiplier")
    tick = tick.replace("accTime", "1").replace("isMultiplayer", "true")
    tick = tick.replace('_next remoteExecCall ["ACME_fnc_clinicalTimingSync",-2,"ACME_clinicalClockAnchor"]', "_publications pushBack +_next")
    execute("private _tick={" + tick + "};" + '''
        private _publications=[];private _multiplier=4;
        CBA_missionTime=10;_nowTime=100;
        missionNamespace setVariable ["ACME_clinicalTiming",[1,true,true,true,24,24,48,4,24,4,21,1]];
        call _tick;
        private _blood=[] call ACME_fnc_clinicalClock;
        private _med=[true] call ACME_fnc_clinicalClock;
        _nowTime=130;CBA_missionTime=40;
        [([] call ACME_fnc_clinicalClock)-_blood==120 && {([true] call ACME_fnc_clinicalClock)-_med==120},"4x did not apply to both domains"] call _check;
        _multiplier=2;call _tick;call _tick;
        [([] call ACME_fnc_clinicalClock)-_blood==120 && {count _publications==2},"rate transition jumped time or republished"] call _check;
        _nowTime=160;
        [([] call ACME_fnc_clinicalClock)-_blood==180 && {([true] call ACME_fnc_clinicalClock)-_med==180},"new rate did not carry prior age"] call _check;
        missionNamespace setVariable ["ACME_clinicalTiming",[]];
        call _tick;_nowTime=170;
        [([] call ACME_fnc_clinicalClock)-_blood==190,"wall time did not advance one second per second"] call _check;
    ''')


@pytest.mark.parametrize("fluid", ["Blood", "FreshBlood", "Plasma", "ACME_SalineY"])
def test_y_set_on_io_requires_a_physical_warmer(fluid):
    lookup = adapt(read("lineWarmer")).replace(
        "_lines getOrDefault [_key, false]", "if (_key in _lines) then {_lines get _key} else {false}")
    execute("private _warm={" + lookup + "};" + f'private _fluid="{fluid}";' + """
        private _key="rightarm#false#0";
        _patient setVariable ["ACME_yAutoWarmers",createHashMapFromArray [[_key,true]]];
        _patient setVariable ["ACME_YLines",[_key]];
        private _bags=createHashMapFromArray [["rightarm",[[_fluid,300,1,0,false],["ACME_SalineY",75,1,0,false]]]];
        _patient setVariable ["ACM_circulation_IV_Bags",_bags];
        private _io=[_patient,"rightarm",false,0];
        [!(_io call _warm),"fresh or legacy Y set warmed without equipment"] call _check;
        private _installed=createHashMapFromArray [[_key,true]];
        _patient setVariable ["ACME_lineWarmers",_installed];
        [_io call _warm,"fitted device missing"] call _check;
        [!([_patient,"leftarm",false,0] call _warm),"other IO warmed"] call _check;
        _installed deleteAt _key;
        [!(_io call _warm),"saline or blood kept warming after removal"] call _check;
    """)


KIT = '"ACME_IVStartKit_18g"'
NEEDLE = '"ACME_IV_18g"'
CONTENTS = '["ACME_IV_18g","ACME_IV_18g","ACME_NARBOA","ACME_AlcoholPrepPad","ACME_Tegaderm","ACME_SalineLock","ACME_IVExtension","ACME_SalineFlush_10"]'


def kit_runtime(stock):
    config = (ROOT / 'addons/acm_extended/config.cpp').read_text()
    recipes = re.findall(r'class (ACME_IVStartKit_\d+g)\s*:[^{]+\{[^}]*?ACME_ivStartKitContents\[\] = \{([^}]+)\}', config)
    assert len(recipes) == 4
    cases = ' '.join(f'case "{kit}": {{[{contents}]}};' for kit, contents in recipes)
    lookup = 'getArray (configFile >> "CfgWeapons" >> {} >> "ACME_ivStartKitContents")'
    unpack = adapt(read('ivStartKitUnpack'))
    for native, fixture in (
        ('uniformContainer _unit', '_unit'), ('vestContainer _unit', 'objNull'),
        ('backpackContainer _unit', 'objNull'), ('itemCargo _container', '(_container call _cargoFor)'),
        ('itemCargo _destination', '(_destination call _cargoFor)'),
        ('_x canAdd _class', '(_class != _cannotFit)'),
        ('_destination canAdd _class', '(_class != _cannotFit)'),
        ('_container addItemCargoGlobal [_kit, -1]', '[_container, _kit, -1] call _adjust'),
        ('_destination addItemCargoGlobal [_class, 1]', '[_destination, _class, 1] call _adjust'),
        ('(_x select 0) addItemCargoGlobal [_x select 1, -1]', '[_x select 0, _x select 1, -1] call _adjust'),
        ('_container addItemCargoGlobal [_kit, 1]', '[_container, _kit, 1] call _adjust'),
    ):
        assert native in unpack
        unpack = unpack.replace(native, fixture)
    stock_check = adapt(read('ivStartKitStock')).replace('local _unit', '(!(_unit isEqualTo _remote))')
    stock_check = stock_check.replace('alive _unit', 'true').replace('uniformContainer _unit', '_unit').replace('vestContainer _unit','objNull').replace('backpackContainer _unit','objNull')
    stock_check = stock_check.replace('getItemCargo _x', '[(_x call _cargoFor), (_x call _cargoFor) apply {1}]')
    stock_check = stock_check.replace(lookup.format('_x'), '(_x call _recipeFor)')
    unpack = unpack.replace(lookup.format('_kit'), '(_kit call _recipeFor)')
    return supply_setup() + f'''
        private _recipeFor = {{switch (_this) do {{{cases} default {{[]}};}}}};
        private _cannotFit="";
        private _remote=objNull;
        private _failSecond=false;
        _medic setVariable ["fixtureCargo",{stock}];
        private _adjust = {{
            params ["_container","_class","_amount"];
            private _cargo=+(_container call _cargoFor);
            private _i=_cargo find _class;
            if (_amount < 0) exitWith {{_cargo deleteAt _i;_container setVariable ["fixtureCargo",_cargo];}};
            if (!(_failSecond && {{_class=={NEEDLE}}} && {{_i>=0}})) then {{
                _cargo pushBack _class;
                _container setVariable ["fixtureCargo",_cargo];
            }};
        }};
        ACME_fnc_ivStartKitStock={{{stock_check}}};
        ACME_fnc_ivStartKitUnpack={{{unpack}}};
    '''


@pytest.mark.parametrize("gauge", [14, 16, 18, 20])
def test_sealed_kit_counts_without_materializing_and_opens_once(gauge):
    selected = f'"ACME_IVStartKit_{gauge}g"'
    needle = NEEDLE.replace("18g", f"{gauge}g")
    contents = CONTENTS.replace("18g", f"{gauge}g")
    execute(kit_runtime(f'[{selected},{selected}]') + f'''
        private _count=[_medic,_patient,{needle}] call ACME_fnc_treatmentSupplyCount;
        [_count==4 && {{(_medic call _cargoFor) isEqualTo [{selected},{selected}]}}, "counting unsealed a kit or missed a needle"] call _check;
        [[_medic,_patient,"ACM_IV_16g"] call ACME_fnc_treatmentSupplyCount==0, "legacy class issued wrong gauge"] call _check;
        [([_medic,_patient,["ACM_IV_16g"]] call ACME_fnc_treatmentSupplyTake) isEqualTo [], "unrelated debit opened kit"] call _check;
        private _receipt=[_medic,_patient,[{needle}]] call ACME_fnc_treatmentSupplyTake;
        [count _receipt==4 && {{(_receipt select 2) isEqualTo objNull}}, "worn cargo leaked into network receipt"] call _check;
        private _left={contents}; _left deleteAt 0;
        [(_medic call _cargoFor) isEqualTo ([{selected}]+_left), "first use changed sealed quantity or lost leftovers"] call _check;
        [([_receipt,false] call ACME_fnc_treatmentSupplyRefund), "commit failed"] call _check;
        [!([_receipt] call ACME_fnc_treatmentSupplyRefund), "replay minted another catheter"] call _check;
    ''')


@pytest.mark.parametrize("class_name", ["ACME_Tegaderm", "ACME_SalineLock", "ACME_IVExtension", "ACME_SalineFlush_10"])
def test_loose_supply_goes_first_and_rejected_attempt_returns_to_inventory(class_name):
    execute(kit_runtime(f'[{KIT}]') + f'''
        private _item="{class_name}";
        _patient setVariable ["fixtureStock",[_item]];
        [([_medic,_patient,_item] call ACME_fnc_treatmentSupplyCount)==2, "sealed and loose counts did not combine"] call _check;
        private _loose=[_medic,_patient,[_item]] call ACME_fnc_treatmentSupplyTake;
        [(_loose select 0) isEqualTo _patient && {{(_medic call _cargoFor) isEqualTo [{KIT}]}}, "kit opened ahead of loose supply"] call _check;
        [_loose,false] call ACME_fnc_treatmentSupplyRefund;
        private _packed=[_medic,_patient,[_item]] call ACME_fnc_treatmentSupplyTake;
        private _left={CONTENTS};_left deleteAt (_left find _item);
        [(_medic call _cargoFor) isEqualTo _left, "disposable did not take exactly one item"] call _check;
        [_packed] call ACME_fnc_treatmentSupplyRefund;
        [_packed] call ACME_fnc_treatmentSupplyRefund;
        [(_medic call _cargoFor) isEqualTo (_left+[_item]), "refund failed to return exactly one loose supply"] call _check;
    ''')


@pytest.mark.parametrize("failure", ['_cannotFit="ACME_SalineFlush_10";', '_failSecond=true;'])
def test_failed_materialization_keeps_kit_and_existing_stock(failure):
    execute(kit_runtime(f'[{KIT},"ACME_Tegaderm"]') + failure + f'''
        [([_medic,"ACME_NARBOA",false] call ACME_fnc_ivStartKitUnpack) isEqualTo objNull, "failed unpack reported success"] call _check;
        [(_medic call _cargoFor) isEqualTo ["ACME_Tegaderm",{KIT}], "rollback lost the kit or changed loose stock"] call _check;
        _cannotFit="";_failSecond=false;
        [([_medic,"ACME_NARBOA",false] call ACME_fnc_ivStartKitUnpack) isEqualTo _medic, "BOA could not open the kit"] call _check;
        [(_medic call _cargoFor) isEqualTo (["ACME_Tegaderm"]+{CONTENTS}), "BOA use should keep all supplies, including the reusable band"] call _check;
    ''')


def test_frozen_or_remote_inventory_does_not_fund_treatment():
    execute(kit_runtime(f'[{KIT}]') + f'''
        _medic setVariable ["ACME_persistenceFrozen",true];
        [([_medic,_patient,[{NEEDLE}]] call ACME_fnc_treatmentSupplyTake) isEqualTo [], "frozen inventory was mutated"] call _check;
        _medic setVariable ["ACME_persistenceFrozen",false];
        _remote=_medic;
        [([_medic,_patient,{NEEDLE}] call ACME_fnc_treatmentSupplyCount)==0, "remote kit supplied unavailable materials"] call _check;
        [([_medic,_patient,[{NEEDLE}]] call ACME_fnc_treatmentSupplyTake) isEqualTo [] && {{(_medic call _cargoFor) isEqualTo [{KIT}]}}, "remote kit was opened"] call _check;
    ''')


def test_inventory_and_tray_selection_have_no_unpack_hook():
    config = (ROOT / 'addons/acm_extended/config.cpp').read_text()
    assert 'registerIVStartKitRuntime' not in config
    assert 'registerIVStartKitRuntime' not in read('postInit')
    for name in ('ivMinigameGrabBand', 'ivMinigameGrabNeedle', 'ivFinishGrab'):
        source = read(name)
        assert 'ivStartKitUnpack' not in source
        assert 'treatmentSupplyTake' not in source
    assert read('ivMinigameClick').index('ivStartKitUnpack') > read('ivMinigameClick').index('case "band"')
    assert read('ivMinigameInsertStart').index('treatmentSupplyTake') < read('ivMinigameInsertStart').index('ctrlCreate')
    assert 'ACME_IV_InsFunded' in read('ivMinigameSaveState')
    assert 'ACME_IV_InsFunded' in read('ivMinigameRestoreState')

@pytest.mark.parametrize("fluid", ["Blood", "Plasma"])
@pytest.mark.parametrize("add_row,remove_row", [("product","saline"), ("saline","product")])
def test_y_io_warmer_round_trip(fluid, add_row, remove_row):
    from test_b275_warmer_transactions import setup
    execute(setup() + f'private _fluid="{fluid}";private _add="{add_row}";private _remove="{remove_row}";' + """
        private _rows = [[_fluid,400,1,0,false,-1,500,-1,"product"],["ACME_SalineY",75,1,0,false,-1,100,-1,"saline"]];
        _patient setVariable ["ACM_circulation_IV_Bags",createHashMapFromArray [["leftarm",_rows]]];
        _patient setVariable ["ACME_yAutoWarmers",createHashMapFromArray [["leftarm#false#0",true]]];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_SelectIV",false];
        private _io=[_patient,"leftarm",false,0];
        [!(_io call ACME_fnc_lineWarmer),"free IO warmer"] call _check;
        ["add",_add] call ACME_fnc_lineWarmerRequest;
        ["yes",_add] call ACME_fnc_lineWarmerRequest;
        call _send;call _send;(call _ack) call ACME_fnc_lineWarmerAck;
        [(_io call ACME_fnc_lineWarmer) && {call _stock==0},"failed to fit exactly one warmer"] call _check;
        private _ui=[_patient,"leftarm",false,0,_remove,_medic,true] call ACME_fnc_lineWarmerActionState;
        [(_ui select 0) && {_ui select 1},"remove action hidden on second branch"] call _check;
        ["remove",_remove] call ACME_fnc_lineWarmerRequest;call _send;call _send;
        private _returns=call _returnEvents;
        [count _returns==1,"incorrect number of return receipts"] call _check;
        (_returns select 0 select 1) call ACME_fnc_lineWarmerReturn;
        (_returns select 0 select 1) call ACME_fnc_lineWarmerReturn;
        [!(_io call ACME_fnc_lineWarmer) && {call _stock==1},"warmer not recovered exactly once"] call _check;
    """)
