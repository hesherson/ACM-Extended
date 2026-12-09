"""Exercise pole custody in SQF-VM with engine cargo and locality boundaries mocked."""
from pathlib import Path

from test_menu_death_lifecycle import adapt, execute, read


FUNCTIONS = Path(__file__).resolve().parents[1] / "functions"


def source(name):
    return (FUNCTIONS / f"fn_{name}.sqf").read_text(encoding="utf-8-sig")


def test_pole_capacity_and_release_from_either_hook():
    pole_class = '_stand isKindOf "Land_IntravenStand_01_base_F"'
    free = adapt(source("ivStandFreeSlots")).replace(pole_class, "true")
    pair = adapt(source("ivRigPair")).replace(pole_class, "true")
    execute("ACME_fnc_ivStandFreeSlots={" + free + "};private _pair={" + pair + "};" + '''
        private _stand=parsingNamespace;
        {
            private _slot=_x;
            private _other=1-_slot;
            [([_stand,true] call ACME_fnc_ivStandFreeSlots) isEqualTo [0,1],"empty pole"] call _check;
            private _staged=[[],[]];_staged set [_other,["saline"]];
            _stand setVariable ["ACME_ivStand_staged",_staged];
            [([_stand] call ACME_fnc_ivStandFreeSlots) isEqualTo [_slot],"one free hook"] call _check;
            [([_stand,true] call ACME_fnc_ivStandFreeSlots) isEqualTo [],"no space for blood"] call _check;
            [!([_stand,true,true,_slot] call _pair),"occupied companion"] call _check;
            _stand setVariable ["ACME_ivStand_staged",[[],[]]];
            [[_stand,true,false,_slot] call _pair,"reserve both hooks"] call _check;
            _staged=[[],[]];_staged set [_slot,["blood"]];
            _stand setVariable ["ACME_ivStand_staged",_staged];
            [([_stand] call ACME_fnc_ivStandFreeSlots) isEqualTo [],"blood occupies whole pole"] call _check;
            [_stand,false,false,_other] call _pair;
            [(_stand getVariable "ACME_ivStand_hookIndices") isEqualTo [_slot],"only owner can release"] call _check;
            [_stand,false,false,_slot] call _pair;
            _stand setVariable ["ACME_ivStand_staged",[[],[]]];
        } forEach [0,1];
        [([_stand,true] call ACME_fnc_ivStandFreeSlots) isEqualTo [0,1],"both hooks restored"] call _check;
    ''')


def test_full_container_placement_and_repeated_delivery():
    code = adapt(source("ivStandPlace"))
    for name in ("uniform", "vest", "backpack"):
        code = code.replace(f"{name}Container _actor", f"_{name}")
    code = (code.replace("magazinesAmmoCargo _x", "_cargo")
            .replace("magazinesAmmoCargo _container", "_cargo")
            .replace("_x canAdd [_class, 1]", "false")
            .replace("maxLoad _container", "_max")
            .replace("loadAbs _container", "_load")
            .replace('getNumber (configFile >> "CfgMagazines" >> _class >> "mass")', "12")
            .replace("_container setMaxLoad ", "_max = ")
            .replace("_container addMagazineAmmoCargo [_class, 1, _token]",
                     'if (_max >= _load + 12) then {_cargo pushBack [_class,_token]}'))
    execute("private _place={" + code + "};" + '''
        private _uniform=objNull;private _vest=objNull;private _backpack=objNull;
        private _max=20;private _load=25;private _cargo=[["same",12]];
        private _give={[_medic,"same",99] call _place};
        [!(call _give),"no worn container"] call _check;
        _vest=parsingNamespace;
        [call _give,"overloaded vest"] call _check;
        [call _give,"replay"] call _check;
        [_max==20 && {_cargo isEqualTo [["same",12],["same",99]]},"exact token once, limit restored"] call _check;
    ''')


def test_patient_owner_cuts_and_restores_exact_set_once():
    cut = adapt(source("ivStandTakeLocal"))
    cut = (cut.replace("alive _actor", "true")
           .replace("[_actor,_stand] call ACME_fnc_ivStandInReach", "(_distance <= 3)").replace("_patient distance _stand", "_distance")
           .replace("[uniformContainer _actor,vestContainer _actor,backpackContainer _actor]", "_worn"))
    restore = adapt(source("ivStandRestore")).replace("_map getOrDefault [_part,[]]", "if (_part in _map) then {_map get _part} else {[]}")
    execute("private _cut={" + cut + "};private _restore={" + restore + "};"
            + "ACME_fnc_ivRunningBag={" + adapt(read("ivRunningBag")) + "};" + '''
        private _stand=parsingNamespace;private _line=[2,false,"running"];private _part="rightarm";
        private _main=["Blood",73.5,2,2,false,4,500,-1,"running"];
        private _reserve=["ACME_SalineY",12.25,2,2,false,-1,250,-1,"flush"];
        private _other=["Plasma",200,1,2,true,-1,250,-1,"other"];
        private _map=createHashMapFromArray [[_part,[_other,_reserve,_main]]];
        _patient setVariable ["ACM_circulation_IV_Bags",_map];
        _stand setVariable ["ACME_ivStand_bound",[["hook",_part,_line],[]]];
        private _worn=[objNull,objNull,objNull];private _isLineY=true;
        private _writes=0;private _doseWrites=0;
        ACME_infusion_bodyParts=[_part];ACME_fnc_clinicalEpoch={3};
        ACM_circulation_fnc_formatFluidBagName={"testBlood"};
        ACME_fnc_bloodUseRow={[]};ACME_fnc_isYLineAccess={_isLineY};
        ACME_fnc_yLinesCommit={_isLineY=(_this select 1) isNotEqualTo []};
        ACME_fnc_ivBagsCommit={_writes=_writes+1;_patient setVariable ["ACM_circulation_IV_Bags",_this select 1]};
        ACME_fnc_infusionMedicationStateCommit={_patient setVariable ["ACME_infusion_BagMedications",_this select 1]};
        ACME_fnc_infusionDeliver={_doseWrites=_doseWrites+1};
        ACM_circulation_fnc_updateActiveFluidBags={};ACM_circulation_fnc_getAccessType={3};
        ACME_fnc_resumeSiteFlow={};ACME_fnc_infusionFlow={};ACME_infusion_activePatients=[];
        private _med=["e",_part,2,"Blood",2,false,4,500,-1,500,73.5,"test","test_IV",50,7.25,1,0,0,0,600,20,60,-1,"running"];
        _patient setVariable ["ACME_infusion_BagMedications",[_med]];
        private _args=[_stand,0,_patient,_medic,_part,_line,"hook",123,3];
        _args call _cut;
        [_writes==0 && {!((_patient getVariable "ACME_poleCut_123") select 0)},"no container spent source"] call _check;
        _worn=[_medic,objNull,objNull];_args set [7,124];
        _args set [6,"old hook"];_args call _cut;
        [_writes==0,"old hook took its replacement"] call _check;
        _args set [6,"hook"];_args set [7,125];
        _stand setVariable ["ACME_poleGrant_0",["hook",125,_medic]];
        _args call _cut;_args call _cut;
        [_writes==1 && {_doseWrites==1},"duplicate debit"] call _check;
        private _set=(_patient getVariable "ACME_poleCut_125") select 1;
        [(_set select [9,2]) isEqualTo [73.5,12.25],"exact main and reserve"] call _check;
        [((_patient getVariable "ACM_circulation_IV_Bags") get _part) isEqualTo [_other],"wrong IV/IO row removed"] call _check;
        private _new=[_patient,"leftleg",true,0,_set,"new"] call _restore;
        private _bags=(_patient getVariable "ACM_circulation_IV_Bags") get "leftleg";
        [_new!="" && {(_bags apply {_x select 0}) isEqualTo ["Blood","ACME_SalineY"]}
            && {(_bags apply {_x select 1}) isEqualTo [73.5,12.25]}
            && {((_bags select 0) select 5)==4} && {_isLineY},"restored contents"] call _check;
        private _dose=(_patient getVariable "ACME_infusion_BagMedications") select 0;
        [(_dose select 14)==7.25 && {(_dose select 23)==_new},"remaining dose and new identity"] call _check;
        [[_patient,"leftleg",true,0,_set,"retry"] call _restore == "","occupied destination"] call _check;
    ''')


def test_staged_source_and_selection_bindings():
    server = source("ivStandServer").split('case "unstage":', 1)[1].split('case "watch":', 1)[0]
    assert server.index("_expected !=") < server.index("call ACME_fnc_ivStandPlace") < server.index("_cargo deleteAt _i")
    assert "!([_medic,_stand] call ACME_fnc_ivStandInReach)" in server
    assert "GroundWeaponHolder" not in source("ivStandGive") + source("ivStandPlace")
    assert "ACME_fnc_inventoryLedgerMarkIncoming" not in source("ivStandGive")
    assert "ACME_fnc_ivStandRows" in source("hangPreparedSet")
    assert "_intent isNotEqualTo [_display,_route]" in source("ivStandGive")


def test_nearby_rows_keep_hook_identity_and_skip_duplicates():
    rows = (adapt(source("ivStandRows"))
            .replace('nearestObjects [_actor,["Land_IntravenStand_01_base_F","ACME_IVCarabiner"],9]', '(call _discover)')
            .replace('[_actor,_stand] call ACME_fnc_ivStandInReach', 'true').replace('_stand distance _target', '_distance').replace('netId _target', '"casualty"')
            .replace('name _patient', '"Patient"'))
    # Empty hooks use the same objNull identity as engine objects.
    execute("private _rows={" + rows + "};ACME_fnc_ivRunningBag={" + adapt(read("ivRunningBag")) + "};" + '''
        ACM_circulation_fnc_formatFluidBagName={"ACE_bloodIV"};
        ACME_fnc_ivPreparedContents={[[ "fluid",500,"fixture/bag.paa" ]]};
        ACME_fnc_ivCompanionBag={[]};
        ACME_fnc_ivCordReach={false};  // B417: this stand is a pole, not a 550 cord
        private _stand=parsingNamespace;private _target=_patient;
        private _scans=0;private _discover={_scans=_scans+1;[_stand,_stand]};
        _stand setVariable ["ACME_ivStand_slots",[_patient,objNull]];
        _stand setVariable ["ACME_ivStand_bound",[["run:1","leftarm",[1,true,"uid"]],[]]];
        _stand setVariable ["ACME_ivStand_staged",[[],["setA","mag",14,"Plasma","plasma",500,"stage:14:3"]]];
        _patient setVariable ["ACM_circulation_IV_Bags",createHashMapFromArray [["leftarm",[["Blood",18,1,1,true,4,500,-1,"uid"]]]]];
        missionNamespace setVariable ["ACME_inventoryToken_14",["prepared","setA",["setA",["setA","bag","","","",""],[]]]];
        private _list={[_medic,_patient] call _rows};
        private _paint={[_medic,_patient,_medic] call _rows};
        call _paint;call _paint;
        [_scans==1,"paint rescanned nearby objects"] call _check;
        private _found=call _list;
        [_scans==2,"action reused display discovery cache"] call _check;
        [(_found apply {_x select 8}) isEqualTo [["fixture/bag.paa"],["fixture/bag.paa"]],"both row kinds retain their item artwork"] call _check;
        _nowTime=_nowTime+0.6;call _paint;
        [_scans==3,"discovery cache did not expire"] call _check;
        [count _found==2 && {(_found select 0 select 0)=="pole:active:run:1"}
            && {(_found select 1 select 0)=="pole:staged:stage:14:3"}
            && {((_found select 1 select 1) find "[P]")==0},"hook identities and duplicate search results"] call _check;
        _medic setVariable ["ACME_preparedIVSets",[["setA"]]];
        [count (call _list)==1,"duplicated carried and staged set"] call _check;
        _medic setVariable ["ACME_preparedIVSets",[]];_distance=5;
        [count (call _list)==1,"staged set beyond line reach"] call _check;
        _patient setVariable ["ACME_IV_DisconnectedBagUIDs",["uid"]];
        [(call _list) isEqualTo [],"stale connected line"] call _check;
    ''')


def test_delayed_connection_checks_actor_display_patient_and_site():
    # Invoke the real wait callback with two menus and two actor identities.
    give = source("ivStandGive")
    callback = give.split("}, {", 1)[1].split("}, [_actor,_setId", 1)[0]
    callback = adapt(callback.replace("findDisplay 86000", "_openDisplay")
                     .replace("local _actor", "true")
                     .replace("[_actor,_stand] call ACME_fnc_ivStandInReach", "(_distance <= 3)")
                     .replace("_patient distance _stand", "_distance"))
    execute("private _finish={" + callback + "};" + '''
        private _openDisplay=parsingNamespace;private _controlled=_medic;private _hangs=[];
        ACME_fnc_controlledProvider={_controlled};ACME_fnc_clinicalEpoch={7};
        ACME_fnc_hangPreparedSet={_hangs pushBack (_this select 0)};
        private _route=[_patient,"rightleg",false,1,7,"generation"];
        private _args=[_medic,"wanted",_patient,_patient,_route,_openDisplay];
        _medic setVariable ["ACME_poleSelection",[_openDisplay,_route]];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Target",_medic];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Selected_BodyPart","rightleg"];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_SelectIV",false];
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",1];
        _args call _finish;
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Target",_patient];
        _controlled=_patient;_args call _finish;_controlled=_medic;
        _openDisplay=_medic;_args call _finish;_openDisplay=parsingNamespace;
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",0];_args call _finish;
        [_hangs isEqualTo [],"delayed hook action followed changed presentation"] call _check;
        missionNamespace setVariable ["ACM_circulation_TransfusionMenu_Selected_AccessSite",1];
        _args call _finish;_args call _finish;
        [_hangs isEqualTo ["wanted"],"exact set must hang once"] call _check;
    ''')


def test_server_rejects_stale_unstage_and_replay_after_hook_reuse():
    server = source("ivStandServer")
    unstage = server.split('case "unstage": {', 1)[1].split('    };\n    case "watch":', 1)[0]
    unstage = adapt(unstage.replace("[_medic,_stand] call ACME_fnc_ivStandInReach", "(_distance <= 3)").replace("_stand distance _patient", "1")
                    .replace("netId _stand", '"stand"').replace("magazinesAmmoCargo _holder", "_contents")
                    .replace("clearMagazineCargoGlobal _holder", "_contents=[]")
                    .replace("_holder addMagazineAmmoCargo [_x select 0, 1, _x select 1]", "_contents pushBack _x"))
    execute("private _unstage={" + unstage + "};" + '''
        private _stand=parsingNamespace;private _gear=false;private _received=[];private _notice="";
        private _entry=["set","same",42,"Actual set","blood",500,"stage:42:1"];
        private _other=["other","same",8,"Other set","plasma",500,"stage:8:1"];
        _stand setVariable ["ACME_ivStand_staged",[_entry,_other]];
        _stand setVariable ["ACME_ivStand_holder",_stand];
        private _contents=[["same",42],["same",8]];
        missionNamespace setVariable ["ACME_inventoryToken_42",["prepared","set",[],_stand,"","held",1,[],"same"]];
        private _noGear="wear a container";private _leash=3;
        private _message={_notice=_this select 1};
        private _custody={};CBA_fnc_globalEventJIP={};CBA_fnc_targetEvent={};
        ACME_fnc_ivStandPlace={if (!_gear) exitWith {false};_received pushBack (_this select [1,2]);true};
        private _args=[_stand,0,_medic,_patient,"stage:42:1",[]];
        call _unstage;
        [_notice==_noGear && {count _contents==2} && {((_stand getVariable "ACME_ivStand_staged") select 0) isEqualTo _entry},"no gear released hook"] call _check;
        _gear=true;_distance=4;call _unstage;
        _distance=1;_args set [4,"old"];call _unstage;
        [_received isEqualTo [],"stale or distant unstage paid"] call _check;
        _args set [4,"stage:42:1"];call _unstage;
        // Same token legitimately occupies the original hook again.
        _entry set [6,"stage:42:3"];_stand setVariable ["ACME_ivStand_staged",[_entry,_other]];
        call _unstage;
        [_received isEqualTo [["same",42]] && {_contents isEqualTo [["same",8]]},"replay took another set"] call _check;
    ''')
