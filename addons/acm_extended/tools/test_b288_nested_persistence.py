"""Execute worn-nested checkpoints against the real opaque ledger and importer.

Native cargo, locality, profile flush and CBA transport remain fixtures. The
production source-funded import, grant wait, recursive schema and ledger run.
"""
from test_b288_inventory_persistence import setup as inventory_setup
from test_b288_equipment_persistence import source as equipment_source
from test_b279_inventory_ledger import adapted
from test_menu_death_lifecycle import F, execute


def setup():
    code = inventory_setup() + r'''
    private _wornVest="Vest_A";private _wornContainer=missionNamespace;
    private _rootUniform=objNull;private _rootBackpack=objNull;
    private _testInterface=false;
    private _populateCalls=0;
    _wornContainer setVariable ["children",[["Pocket",_receiver]]];
    _receiver setVariable ["children",[]];
    ACME_fnc_vialCapacity={10};
    ACME_fnc_coolerBagVolume={params ["_class"];if ((_class find "ACM_BloodBag_")==0 || {(_class find "ACM_FreshBloodBag_")==0}) then {500} else {0}};
    ace_common_fnc_getCountOfItem={0};
    ACME_fnc_coolerSnapshot={[1,"holder",[]]};
    ACME_fnc_coolerSnapshotValid={params ["_s"];_s isEqualTo [1,"holder",[]]};
    ACME_fnc_coolerRestore={true};
    ACME_fnc_carrierCargoPopulate={_populateCalls=_populateCalls+1;true};
    ACME_fnc_carrierCargoSnapshot={params ["_o"];
        if (_o isEqualTo objNull) exitWith {[[],[],[],[]]};
        private _children=(_o getVariable ["children",[]]) apply {[_x select 0,false,[_x select 1] call ACME_fnc_carrierCargoSnapshot]};
        [_o getVariable ["items",[]],[_o] call _nativePairs,[],_children]
    };
    '''
    code += 'ACME_fnc_carrierCargoEqual={' + adapted((F / 'fn_carrierCargoEqual.sqf').read_text()) + '};'
    code += ''.join(adapted(equipment_source(n)) for n in [
        'ventDeviceFields', 'openVialStoreCommit', 'equipmentCargoValid',
        'equipmentCargoSnapshot', 'equipmentCargoRestore', 'equipmentSnapshotValid',
        'equipmentSnapshot', 'equipmentRestore',
    ])
    return code


def test_worn_nested_syringe_import_waits_for_actual_grant_and_keeps_identity_and_exact_dose():
    execute(setup() + r'''
    private _row=["Lidocaine",3,1.25,"Nested syringe",0.75,[["Lidocaine",1.25]],"dilutionB13","red","line1","line2","line3","nested-source","flush","inventoryB279"];
    [_receiver,"syringe",[["nested-source",_row]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
    private _oldNative=+(_receiver getVariable "native");
    private _saved=[_medic] call ACME_fnc_equipmentSnapshot;
    [count _saved==6 && {count (_saved select 5)==1},"worn nested syringe metadata omitted"] call _check;
    private _node=(_saved select 5) select 0;
    [(_node select 0)==1 && {(_node select 1)=="Pocket"}
        && {count (_node select 2 select 1 select 1)==1},"nested slot or payload lost"] call _check;
    [!([_medic,_saved] call ACME_fnc_equipmentRestore),"enqueue was treated as an actual native grant"] call _check;
    [(_receiver getVariable "native") isEqualTo [],"saved source tuple was not exchanged"] call _check;
    [isNil {_medic getVariable "ACME_equipmentRestoreReceipt"},"whole checkpoint completed before nested grant"] call _check;
    call _flush;
    [([_medic,_saved] call ACME_fnc_equipmentRestore),"settled nested grant did not complete import"] call _check;
    private _now=+(_receiver getVariable "native");
    [count _now==1 && {_now isNotEqualTo _oldNative},"nested carrier was duplicated or not remapped"] call _check;
    private _record=missionNamespace getVariable [format ["ACME_inventoryToken_%1",_now select 0 select 0],[]];
    [(_record select 3) isEqualTo _receiver && {(_record select 5)=="held"},"nested custody belongs to deleted/wrong holder"] call _check;
    private _actual=+(_record select 2 select 1);_actual set [11,"nested-source"];
    [_actual isEqualTo _row,"nested syringe dose, components or label changed"] call _check;
    private _sequence=missionNamespace getVariable "ACME_inventoryTokenSequence";
    [([_medic,_saved] call ACME_fnc_equipmentRestore),"completed nested replay rejected"] call _check;call _flush;
    [(_receiver getVariable "native") isEqualTo _now && {(missionNamespace getVariable "ACME_inventoryTokenSequence")==_sequence}
        && {_populateCalls==0},"nested replay refilled cargo or issued another identity"] call _check;
    private _again=[_medic] call ACME_fnc_equipmentSnapshot;
    [count _again==6 && {count (_again select 5)==1},"restored nested custody could not be saved again"] call _check;
    ''')


def test_missing_or_duplicated_nested_physical_source_is_rejected_before_any_exchange():
    execute(setup() + r'''
    private _row=["Lidocaine",3,1.25,"Nested syringe",0.75,[["Lidocaine",1.25]],"dilutionB13","red","line1","line2","line3","nested-source","flush","inventoryB279"];
    [_receiver,"syringe",[["nested-source",_row]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
    private _saved=[_medic] call ACME_fnc_equipmentSnapshot;
    (_saved select 5) pushBack (+((_saved select 5) select 0));
    private _before=+(_receiver getVariable "native");
    [!([_medic,_saved] call ACME_fnc_equipmentRestore),"one physical child funded duplicate metadata"] call _check;
    [(_receiver getVariable "native") isEqualTo _before && {count _queue==0}
        && {_populateCalls==0},"failed complete-child binding mutated native custody"] call _check;
    ''')


def test_first_save_takes_the_persons_own_syringe_as_it_lies_in_his_carrier():
    """B451: his plate carrier is off and beside him, a prepared syringe in it is still written down as his. A save made only
    once (ACE's "Save Gear" at his death) took it out of the carrier to enroll it there, came back empty and lost the kit."""
    execute(setup() + r"""
    private _row=["Lidocaine",3,1.25,"In the carrier",0.75,[["Lidocaine",1.25]],"dilutionB13","red","line1","line2","line3","his-source","flush","inventoryB279"];
    [_medic,"syringe",[["his-source",_row]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
    // the same magazine, now in the container (the carrier's cargo, or a pouch)
    private _tuples=+(_medic getVariable "native");
    _receiver setVariable ["native",+_tuples];_medic setVariable ["native",[]];
    private _token=_tuples select 0 select 0;
    if (_token isEqualType "") then {_token=_tuples select 0 select 1;};
    private _saved=[_medic] call ACME_fnc_equipmentSnapshot;
    [count _saved==6 && {count (_saved select 5)==1},"the first save came back empty"] call _check;
    [count ((((_saved select 5) select 0) select 2) select 1 select 1)==1,"the syringe is not in it"] call _check;
    [(_receiver getVariable "native") isEqualTo _tuples,"the save took the syringe out of the carrier"] call _check;
    [count _queue==0 && {count (_receiver getVariable ["ACME_inventoryEscrow",createHashMap])==0},"the save asked the server for it"] call _check;
    private _record=missionNamespace getVariable [format ["ACME_inventoryToken_%1",_token],[]];
    [(_record select 3) isEqualTo _medic && {(_record select 5)=="held"},"the save changed whose it is"] call _check;
    // and it comes back: one syringe, the same dose
    _receiver setVariable ["native",+_tuples];
    [_medic,_saved] call ACME_fnc_equipmentRestore;call _flush;
    [([_medic,_saved] call ACME_fnc_equipmentRestore) && {count (_receiver getVariable "native")==1},"it did not come back"] call _check;
    """)


def test_first_save_counts_another_medics_syringe_in_the_carrier_too():
    """Another medic put one of his into the carrier beside the casualty: the record still names that medic. It took the
    casualty's own syringes down with it: enrolled together, the save at his death empty."""
    execute(setup() + r"""
    private _row=["Lidocaine",3,1.25,"Another medic's",0.75,[["Lidocaine",1.25]],"dilutionB13","red","line1","line2","line3","other-source","flush","inventoryB279"];
    private _own=+_row;_own set [3,"His own"];_own set [11,"his-source"];
    [_medic,"syringe",[["other-source",_row],["his-source",_own]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
    private _both=+(_medic getVariable "native");
    [count _both==2,"fixture: two syringes"] call _check;
    // (the stand-in of the other medic: one of the two is written down to him)
    parsingNamespace setVariable ["native",[]];
    (missionNamespace getVariable (format ["ACME_inventoryToken_%1",_both select 0 select 0])) set [3,parsingNamespace];
    _receiver setVariable ["native",+_both];_medic setVariable ["native",[]];
    private _saved=[_medic] call ACME_fnc_equipmentSnapshot;
    [count _saved==6 && {count (((_saved select 5) select 0) select 2 select 1 select 1)==2},"both syringes belong into the save"] call _check;
    [(_receiver getVariable "native") isEqualTo _both && {count _queue==0},"the save took them out of the carrier"] call _check;
    """)


def test_a_syringe_its_holder_still_has_on_him_too_is_not_saved_twice():
    execute(setup() + r"""
    private _row=["Lidocaine",3,1.25,"Twice",0.75,[["Lidocaine",1.25]],"dilutionB13","red","line1","line2","line3","twice","flush","inventoryB279"];
    [_medic,"syringe",[["twice",_row]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
    _receiver setVariable ["native",+(_medic getVariable "native")];
    private _before=+(_receiver getVariable "native");
    missionNamespace setVariable ["ACME_inventoryTracked",[]];
    [([_receiver,0,true] call ACME_fnc_equipmentCargoSnapshot) isEqualTo [],"one syringe in two places was saved"] call _check;
    [(_receiver getVariable "native") isEqualTo _before && {count _queue==0},"taken out at once: the plain kit would lack it"] call _check;
    [_receiver in (missionNamespace getVariable "ACME_inventoryTracked"),"nobody settles it afterwards"] call _check;
    """)


def test_a_box_or_vehicle_is_enrolled_before_it_is_saved_as_before():
    execute(setup() + r"""
    private _row=["Lidocaine",3,1.25,"In a box",0.75,[["Lidocaine",1.25]],"dilutionB13","red","line1","line2","line3","box","flush","inventoryB279"];
    [_medic,"syringe",[["box",_row]]] call ACME_fnc_inventoryLedgerCommit;call _flush;
    _receiver setVariable ["native",+(_medic getVariable "native")];_medic setVariable ["native",[]];
    [([_receiver] call ACME_fnc_equipmentCargoSnapshot) isEqualTo [] && {count (_receiver getVariable ["ACME_inventoryEscrow",createHashMap])==1},"not enrolled"] call _check;
    call _flush;
    [([_receiver] call ACME_fnc_equipmentCargoSnapshot) isNotEqualTo [],"not saveable once enrolled"] call _check;
    """)
