"""Exercise the draw list and vial bindings with the SQF-VM engine boundaries."""
from test_historical_medication_rows import row_setup, execute
from test_historical_vial_execution import session_setup
from test_menu_death_lifecycle import ROOT


def test_full_box_uses_snapshot_including_when_empty_and_keeps_open_remainders():
    execute(row_setup() + """
        private _stock=createHashMapFromArray [["ACM_Vial_Ketamine",3],["ACM_Vial_Fentanyl",2]];
        _medic setVariable ["ACME_infusion_openVials",createHashMapFromArray [["EmptyLabel",1.5]]];
        private _all=[false,_stock] call ACME_fnc_medicationSourceRows;
        [count _all == 3, "full catalog omitted stock"] call _check;
        ACME_infusion_allowedMedications=["Fentanyl"];
        private _filtered=[true,_stock] call ACME_fnc_medicationSourceRows;
        [(_filtered apply {_x select 1}) isEqualTo ["Fentanyl"], "infusion filter lost"] call _check;
        private _partial=[false,createHashMap] call ACME_fnc_medicationSourceRows;
        [(_partial apply {_x select 1}) isEqualTo ["EmptyLabel"], "empty inventory or open vial misread"] call _check;
        [_countReads isEqualTo [], "UI rescanned individual classes"] call _check;
    """)


def test_repeated_previews_and_limits_count_physical_vials_once_per_binding():
    execute(session_setup() + """
        private _reads=0; ACME_fnc_vialItemCount={_reads=_reads+1;2};
        for "_i" from 1 to 50 do {
            ["limit","Ketamine",0,_display] call ACME_fnc_vialSession;
            ["preview","Ketamine",0,_display] call ACME_fnc_vialSession;
        };
        [_reads==1,"recounted bound stock"] call _check;
        ["clear","",0,_display] call ACME_fnc_vialSession;
        ["limit","Ketamine",0,_display] call ACME_fnc_vialSession;
        [_reads==2,"new binding did not recheck"] call _check;
    """)


def test_mobile_arm_hold_retires_menu_and_releases_kneel_before_raising():
    directory=ROOT/"addons/acm_extended/functions"
    hold=(directory/"fn_hangBagActivate.sqf").read_text()
    stage=hold.split("if (_gestureMode) then {",1)[1].split("} else {",1)[0]
    assert stage.index("call ACME_fnc_menuPoseStop") < stage.index('setUnitPos "AUTO"') < stage.index("call ACME_fnc_hangBagGesture")
    assert '"acm_genericcontinuous"' in stage and '"AmovPknlMstpSnonWnonDnon"' in stage
    keys=(directory/"fn_hangBagInputLock.sqf").read_text()
    assert '_blockedKeys = _blockedKeys - _movement;' in keys
    assert 'call ACME_fnc_ivSetLine;' in hold  # the shared line builder (replaced ivLineCreate here)


def test_conscious_casualty_drag_eligibility():
    source=(ROOT/"addons/acme_sked_ace/functions/fn_dragCasualtyDown.sqf").read_text()
    for native, value in [("lifeState _patient","_lifeState"),("stance _patient","_stance"),("toLowerANSI animationState _patient","_anim")]:
        source=source.replace(native,value)
    execute("private _down={"+source+"};"+"""
        private _lifeState="HEALTHY"; private _stance="STAND"; private _anim="idle";
        [!([_patient] call _down),"healthy upright"] call _check;
        _patient setVariable ["ACM_core_Lying_State",true];
        [[_patient] call _down,"awake lying casualty"] call _check;
        _patient setVariable ["ACM_core_Lying_State",false];
        _lifeState="INJURED"; _stance="PRONE";
        [[_patient] call _down,"injured prone casualty"] call _check;
        _stance="UNDEFINED"; _anim="acme_drag_limp";
        [[_patient] call _down,"lost drag during animation"] call _check;
        _stance="STAND"; _anim="idle";
        [!([_patient] call _down),"walking injured casualty"] call _check;
        _lifeState="INCAPACITATED";
        [[_patient] call _down,"unconscious casualty"] call _check;
    """)


def test_stock_snapshot_combines_worn_containers_kits_carrier_and_vehicle():
    from test_historical_medication_rows import F, config_code
    code = (F / "fn_vialStockSnapshot.sqf").read_text()
    for engine, stand_in in {
        "uniformContainer _holder": "_uniform", "vestContainer _holder": "_vest", "backpackContainer _holder": "_pack",
        "getItemCargo _container": '_container getVariable ["cargo",[[],[]]]',
        '_holder isKindOf "CAManBase"': "_isPerson", "local _holder": "_local", "alive _holder": "true",
        'getArray (configFile >> "CfgWeapons" >> _x >> "ACME_ivStartKitContents")': '["VialA","VialA"]',
        'getNumber (configFile >> "CfgWeapons" >> _x >> "ACM_isVial")': '1',
        '{_counts set [_x, (_counts getOrDefault [_x,0]) + _y]} forEach _kitCounts;':
            '{_counts set [_x, (_counts getOrDefault [_x,0]) + (_kitCounts get _x)]} forEach keys _kitCounts;',
    }.items():
        assert engine in code
        code = code.replace(engine, stand_in)
    execute("""
        private _mapDefault={params ["_map","_args"];_args params ["_key","_default"]; if (_key in _map) then {_map get _key} else {_default}};
        private _uniform="Thing" createVehicle [0,0,0];
        private _vest="Thing" createVehicle [0,0,0]; private _pack=objNull;
        private _carrier="Thing" createVehicle [0,0,0];
        _uniform setVariable ["cargo",[["VialA","ACME_IVStartKit_Test"],[3,2]]];
        _vest setVariable ["cargo",[["VialA","VialB"],[1,2]]];
        _carrier setVariable ["cargo",[["VialA"],[5]]];
        ACME_fnc_carrierInventoryGet={_carrier}; private _local=true; private _isPerson=true;
        private _snapshot={""" + config_code(code) + """};
        private _m=([_medic] call _snapshot) select 0;
        [(_m get "VialA")==13 && {(_m get "VialB")==2},"worn/kit/carrier quantities"] call _check;
        efak_medical_fnc_countItem={7};
        [([_medic] call _snapshot) isEqualTo [],"partial EFAK interface fallback"] call _check;
        efak_medical_fnc_listItems={["VialA","VialB"]};
        _m=([_medic] call _snapshot) select 0;
        [(_m get "VialA")==16 && {(_m get "VialB")==7},"double-counted loose stock or lost kit stock"] call _check;
        _local=false; _m=([_medic] call _snapshot) select 0;
        [(_m get "VialA")==12,"remote kit rule"] call _check;
        _isPerson=false; _m=([_carrier] call _snapshot) select 0;
        [count _m==1 && {(_m get "VialA")==5},"vehicle used worn inventory"] call _check;
    """)


def test_exported_litter_pose_preserves_neck_and_ankle_angles_of_lying_pose():
    import importlib.util
    import numpy as np
    spec=importlib.util.spec_from_file_location("litter_poses", ROOT/"tools/build_litter_poses.py")
    poses=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(poses)
    def frame(path):
        bones, frames = poses.read_rtm(path)
        return dict(zip((name.lower() for name in bones), frames[0]))
    source=frame(poses.SOURCE)
    actual=frame(poses.OUTPUT/"acme_litter_side.rtm")
    def relative(pose,parent,child):
        return np.linalg.inv(pose[parent]) @ pose[child]
    for parent,child in [("spine3","neck"),("neck","neck1"),("neck1","head"),
                         ("leftleg","leftfoot"),("rightleg","rightfoot"),
                         ("leftfoot","lefttoebase"),("rightfoot","righttoebase")]:
        np.testing.assert_allclose(relative(actual,parent,child),relative(source,parent,child),atol=2e-5)
    assert poses.joint(actual,"head")[2] < poses.joint(source,"head")[2]
