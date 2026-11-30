"""Execute prepared Gear rows and ledger transitions with native UI/cargo primitives supplied."""
import os
import re
import shutil
import subprocess

import pytest

from test_b279_inventory_ledger import adapted
from test_b280_prepared_native_pipeline import setup as native_setup
from test_b288_inventory_persistence import source as persistence_source
from test_historical_medication_rows import iteration_scopes
from test_menu_death_lifecycle import ROOT, execute, read


def setup():
    label = read("preparedGearLabel").replace(
        'getText (configFile >> "CfgWeapons" >> _item >> "displayName")', '"Saline (500 mL)"')
    label = label.replace('_prior isKindOf "CAManBase"', '(_prior getVariable ["isUnit",false])')
    for container in ("uniform", "vest", "backpack"):
        label = label.replace(container + "Container _prior", f'(_prior getVariable ["{container}",objNull])')
    refresh = read("preparedGearRefresh")
    for old, new in {
        'findDisplay 602': '_medic',
        '_display displayCtrl _idc': '(_panes getOrDefault [str _idc,objNull])',
        'ctrlShown _list': 'true',
        'lbSize _list': '(count (_list getVariable "data"))',
        '_list lbData _row': '((_list getVariable "data") select _row)',
        'getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind")':
            '([_class] call _kindConfig)',
        '_container isKindOf "CAManBase"': '(_container getVariable ["isUnit",false])',
        'magazinesAmmoCargo _x': '(_x getVariable ["cargo",[]])',
        'configFile >> "CfgMagazines" >> _class': '_class',
        'getText (_cfg >> "displayName")': '"Prepared IV Set"',
        'getText (_cfg >> "descriptionShort")': '"Native description"',
        'private _rows = _y;': 'private _rows = _groups get _x;',
        'forEach _groups;': 'forEach (keys _groups);',
    }.items():
        refresh = refresh.replace(old, new)
    for container in ('uniform', 'vest', 'backpack'):
        refresh = re.sub(container + r'Container (_\w+)',
                         r'(\1 getVariable ["' + container + '",objNull])', refresh)
    for cmd, prop in [('lbText', 'text'), ('lbTooltip', 'tip')]:
        refresh = refresh.replace('_list ' + cmd + ' _x', f'((_list getVariable "{prop}") select _x)')
        refresh = refresh.replace('_list lbSet' + cmd[2:] + ' [', f'(_list getVariable "{prop}") set [')
    return native_setup() + r'''
        private _base="ACME_PreparedIVSet_M51";
        for "_i" from 1 to 31 do {_carrierMass set [format ["%1_G%2",_base,_i],5.1];};
        private _panes=createHashMapFromArray [["633",_uniform],["640",_receiver]];
        uiNamespace setVariable ["ACME_gearSources",[_receiver,objNull]];
        private _setRows={params ["_pane","_classes"];
            _pane setVariable ["data",+_classes];_pane setVariable ["text",_classes apply {"original"}];
            _pane setVariable ["tip",_classes apply {"original tooltip"}];};
        [_uniform,[]] call _setRows;[_receiver,[]] call _setRows;
        private _issueFluid={params ["_id","_label",["_item","ACM_SalineBag_500"],["_action","SalineIV_500"]];
            private _set=[_id,_item,_action,"","","",_label,false,"saline"];
            [_medic,"prepared",[[_id,_set,[]]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
            +((_uniform getVariable "cargo") select ((count (_uniform getVariable "cargo"))-1))};
    ''' + '\n'.join('ACME_fnc_' + name + '={' + adapted(code) + '};' for name, code in [
        ('preparedGearLabel', label), ('preparedGearRefresh', iteration_scopes(refresh))
    ])


def test_native_rows_follow_exact_carriers_across_order_changes_ground_and_contested_copies():
    execute(setup() + r'''
        private _a=["A","Saline 500 mL"] call _issueFluid;
        _sourceMasses set ["ACM_PlasmaBag_500",5];
        private _b=["B","Plasma 500 mL","ACM_PlasmaBag_500","PlasmaIV_500"] call _issueFluid;
        [(_a select 0)==_base && {(_b select 0)==_base+"_G1"},"equal-mass carriers stacked"] call _check;
        [_uniform,[_b select 0,"other",_a select 0]] call _setRows;
        call ACME_fnc_preparedGearRefresh;
        [(_uniform getVariable "text") isEqualTo ["Plasma 500 mL | IV set","original","Saline 500 mL | IV set"],"row order or unrelated item changed"] call _check;
        [([_uniform]+_a call ACME_fnc_preparedGearLabel)=="Saline 500 mL | IV set","external worn container rejected its actual owner's label"] call _check;
        _receiver setVariable ["cargo",[_a]];
        [_receiver,[_a select 0]] call _setRows;call ACME_fnc_preparedGearRefresh;
        [(_receiver getVariable "text") isEqualTo ["Prepared IV Set"],"copy borrowed prior owner's label"] call _check;
        _uniform setVariable ["cargo",[_b]];call ACME_fnc_preparedGearRefresh;
        [(_receiver getVariable "text") isEqualTo ["Saline 500 mL | IV set"],"ground/cargo lost label before adoption"] call _check;
        [((_uniform getVariable "text") select 2)=="Prepared IV Set","vacated row retained stale details"] call _check;
        [_receiver] call ACME_fnc_inventoryLedgerReconcile;call _flush;
        [(_receiver getVariable "cargo") isEqualTo [_a],"adoption changed exact class/ammo"] call _check;
    ''')


def test_legacy_shared_classes_include_every_label_and_reset_after_removal():
    execute(setup() + r'''
        private _a=["A","One"] call _issueFluid;private _b=["B","Two"] call _issueFluid;
        private _recordB=missionNamespace getVariable (format ["ACME_inventoryToken_%1",_b select 1]);
        _recordB set [8,_base];_b set [0,_base];
        _uniform setVariable ["cargo",[_a,_b,[_base,65535]]];
        [_uniform,[_base]] call _setRows;call ACME_fnc_preparedGearRefresh;
        [(_uniform getVariable "text") isEqualTo ["Prepared IV Set (mixed contents)"],"ambiguous stack got one patient's label"] call _check;
        [((_uniform getVariable "tip") select 0) == (["One | IV set","Two | IV set","Prepared IV Set"] joinString (toString [10])),"stack contents lost"] call _check;
        _recordB set [5,"reserved"];_uniform setVariable ["cargo",[_b]];
        call ACME_fnc_preparedGearRefresh;
        [(_uniform getVariable "tip") isEqualTo ["Native description"],"stale reserved metadata on row"] call _check;
    ''')


def test_labels_use_exact_y_volumes_cooling_patient_tie_and_mixture():
    execute(setup() + r'''
        private _tuple=["A","O- blood + saline"] call _issueFluid;
        private _r=missionNamespace getVariable (format ["ACME_inventoryToken_%1",_tuple select 1]);
        private _p=_r select 2;private _s=_p select 1;
        _s set [5,"patient"];_s set [7,true];_s set [8,"yset"];_s set [9,212.5];_s set [10,61.25];
        [_uniform,[_base]] call _setRows;call ACME_fnc_preparedGearRefresh;
        [(_uniform getVariable "text") isEqualTo ["O- blood + saline | Y tubing | 212.5 mL fluid | 61.25 mL flush | [Cooled] | Patient-specific"],"Y/remaining volume details"] call _check;
        _s set [8,"saline"];_s set [7,false];_s set [5,""];
        ACME_fnc_formatPreparedLabel={params ["_m"];format ["%1 mg %2",_m select 4,_m select 3]};
        _p set [2,["A","","","Lidocaine",25]];
        call ACME_fnc_preparedGearRefresh;
        [(_uniform getVariable "text") isEqualTo ["25 mg Lidocaine in Saline (500 mL) | IV set"],"new mixture omitted drug or carrier"] call _check;
        _p set [2,[]];_s set [8,"bagOnly"];
        call ACME_fnc_preparedGearRefresh;
        [((_uniform getVariable "text" select 0) find "IV line required")>=0,"unspiked bag gained tubing"] call _check;
    ''')


def test_tagged_bottle_survives_snapshot_exchange_and_relabels_fresh_identity():
    execute(setup() + r'''
        private _nativePairs={params ["_o"];([_o] call _cargoDestination) getVariable ["cargo",[]]};
    ''' + '\n'.join(persistence_source(n) for n in
                    ('inventorySnapshotValid', 'inventorySnapshot', 'inventoryRestore')) + r'''
        private _sid="bottle";private _item="ACM_Vial_Propofol";private _action="ACME_PropofolIV_50";
        private _s=[_sid,_item,_action,"","","","Bottle",false,"propofol",50,0];
        private _m=[_sid,_item,_action,"Propofol",500,1800,20,0,0,1,50,0,_medic,objNull,[["Propofol",500,1]],_sid,50,"propofol-bottle"];
        [_medic,"prepared",[[_sid,_s,_m]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
        private _old=+((_uniform getVariable "cargo") select 0);
        private _snap=[_medic] call ACME_fnc_inventorySnapshot;
        [count _snap==2,"real 18-field bottle cannot be checkpointed"] call _check;
        private _bad=+_snap;(_bad select 1 select 0 select 3 select 2) set [17,"other"];
        [!([_bad] call ACME_fnc_inventorySnapshotValid),"unrecognized medication extension imported"] call _check;
        [([_medic,_snap] call ACME_fnc_inventoryRestore),"bottle restore failed"] call _check;call _flush;
        private _new=(_uniform getVariable "cargo") select 0;
        [(_new select 1)!=(_old select 1) && {count (_uniform getVariable "cargo")==1},"restore duplicated token"] call _check;
        ACME_fnc_formatPreparedLabel={params ["_m"];format ["%1 mg %2",_m select 4,_m select 3]};
        [([_medic]+_new call ACME_fnc_preparedGearLabel)=="500 mg Propofol | IV set","restored bottle lost readable dose"] call _check;
    ''')


def test_every_slot_inherits_the_original_mass_class_and_only_prepared_carriers_get_slots():
    addon = ROOT / "addons/acm_extended"
    config = (addon / "config.cpp").read_text()
    header = (addon / "CfgPreparedGearSlots.hpp").read_text()
    assert '#include "CfgPreparedGearSlots.hpp"' in config
    parents = re.findall(r'class (ACME_(?:PreparedIVSet|UnspikedBag)_M\w+):', config)
    assert re.findall(r'^ACME_GEAR_SLOTS\((\w+)\)', header, re.M) == ["ACME_PreparedIVSet", *parents]
    assert 'class BASE##_G##N: BASE {};' in header
    assert list(map(int, re.findall(r'ACME_GEAR_SLOT\(BASE,(\d+)\)', header))) == list(range(1, 32))

    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required for config preprocessing")
    expanded = subprocess.run([vm, "--automated", "--suppress-welcome", "-E", str(addon / "CfgPreparedGearSlots.hpp")],
                              capture_output=True, text=True, check=True).stdout
    children = re.findall(r"class (\w+): (\w+) \{\};", expanded)
    assert children == [(f"{base}_G{n}", base) for base in ["ACME_PreparedIVSet", *parents] for n in range(1, 32)]

def test_slot_pool_reuses_retired_classes_and_overflow_keeps_exact_custody():
    execute(setup() + r'''
        _medic setVariable ["containerMax",300];
        private _tuples=[];
        for "_i" from 1 to 33 do {
            _tuples pushBack ([str _i,"Set "+str _i] call _issueFluid);
        };
        private _classes=(_tuples select [0,32]) apply {_x select 0};
        [count (_classes arrayIntersect _classes)==32,"issued a shared class before pool capacity"] call _check;
        private _overflow=_tuples select 32;
        [(_overflow select 0) in _classes && {(_overflow select 1)!=(_tuples select 0 select 1)},"overflow changed native identity"] call _check;
        private _receipt=[_medic,"prepared","1","retire"] call ACME_fnc_inventoryLedgerReserve;
        [count _receipt==2,"could not remove exact token"] call _check;
        [_medic,"retire",{},[]] call ACME_fnc_inventoryLedgerClaim;call _flush;
        [_medic,"retire",true] call ACME_fnc_inventoryLedgerSettle;call _flush;
        private _next=["34","New"] call _issueFluid;
        [(_next select 0)==(_tuples select 0 select 0) && {(_next select 1)!=(_tuples select 0 select 1)},"retired class/token reuse"] call _check;
        private _b=_tuples select 1;
        private _r=[_medic,"prepared","2","edit"] call ACME_fnc_inventoryLedgerReserve;
        [_medic,"edit",{},[]] call ACME_fnc_inventoryLedgerClaim;call _flush;
        private _payload=+(_r select 1);(_payload select 1) set [6,"Edited"];
        [_medic,"edit",false,_payload] call ACME_fnc_inventoryLedgerSettle;call _flush;
        [_b in (_uniform getVariable "cargo") && {([_medic]+_b call ACME_fnc_preparedGearLabel)=="Edited | IV set"},"edit failed to relabel the same tuple"] call _check;
    ''')

def test_same_size_unique_donor_bags_keep_separate_native_names_and_metadata():
    execute(setup() + r'''
        _carrierMass set ["ACME_PreparedIVSet_M130_G1",13];
        private _sets=[];
        {
            private _class=format ["ACME_FreshBloodBag_500_%1",_x];
            _sourceMasses set [_class,12.9];
            private _id=format ["fresh-%1",_x];
            private _name=format ["Fresh blood (500 mL) [%1]",_x];
            private _s=[_id,_class,format ["FreshBloodBag_500_%1",_x],"","","",_name,false,"blood",0,0,["freshV1",true,12,_forEachIndex]];
            _sets pushBack [_id,_s,[]];
        } forEach [17,29];
        [_medic,"prepared",_sets] call ACME_fnc_inventoryLedgerCommit;call _flush;
        private _cargo=_uniform getVariable "cargo";
        private _classes=_cargo apply {_x select 0};
        [count (_classes arrayIntersect _classes)==2,"same-size donor bags collapsed"] call _check;
        [_uniform,_classes] call _setRows;call ACME_fnc_preparedGearRefresh;
        {
            private _r=missionNamespace getVariable (format ["ACME_inventoryToken_%1",_x select 1]);
            private _p=_r select 2;private _s=_p select 1;
            [_p in _sets && {((_uniform getVariable "text") select _forEachIndex)==(_s select 6)+" | IV set"},"donor name crossed tokens or donor metadata changed"] call _check;
        } forEach _cargo;
    ''')
