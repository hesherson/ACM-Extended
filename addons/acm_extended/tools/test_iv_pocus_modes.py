"""Run both POCUS modes through the IV click, live scan and threading paths."""
import re
import pytest

from test_b234_field_iv import ui_source
from test_b33_boa_input import block_after
from test_menu_death_lifecycle import F, adapt, execute, read


def test_difficulty_defaults_to_simple_and_latches_on_open():
    settings = (F.parent / "XEH_preInit.sqf").read_text(encoding="utf-8-sig")
    assert settings.count('"ACME_hc_pocusIV"') == 1
    row = settings.split('"ACME_hc_pocusIV"', 1)[1].split("}]", 1)[0]
    assert '"CHECKBOX"' in row and '"[HARDCORE] POCUS IV"' in row
    assert re.search(r'\["ACME: Systems", "Hardcore"\],\s*false,\s*1,', row)
    init = read("ivUSInit").split("private _unit =", 1)[0]
    execute("private _open={" + adapt(init) + "};" + r'''
        private _d=missionNamespace;
        [_d] call _open;
        [(_d getVariable "ACME_IV_USVariant")==1,"default"] call _check;
        [_d getVariable "ACME_IV_USCenter","simple limb centerline hidden"] call _check;
        uiNamespace setVariable ["ACME_IV_EJMode",true];
        [_d] call _open;
        [_d getVariable "ACME_IV_USCenter","simple neck centerline hidden"] call _check;
        ACME_hc_pocusIV=true;
        [(_d getVariable "ACME_IV_USVariant")==1,"changed during current session"] call _check;
        [_d] call _open;
        [(_d getVariable "ACME_IV_USVariant")==2,"hardcore on next open"] call _check;
        [!(_d getVariable "ACME_IV_USCenter"),"hardcore centerline default"] call _check;
        uiNamespace setVariable ["ACME_IV_EJMode",false];
        [_d] call _open;
        [!(_d getVariable "ACME_IV_USCenter"),"hardcore limb centerline default"] call _check;
        ACME_hc_pocusIV=false;
        [_d] call _open;
        [(_d getVariable "ACME_IV_USVariant")==1,"back to simple"] call _check;
    ''')


def insertion_setup():
    names = ("ivUSCenterVein", "ivUSSlotFree", "ivUSGuidance", "ivUSScan", "ivUSAnatomy",
             "ivVeinDist", "ivUSNeedle", "ivUSAim", "ivUSWall", "ivUSClearance",
             "ivUSCancel", "ivMinigameInsertStart", "ivMinigameInsertAdvance",
             "ivMinigameScroll")
    funcs = "".join(f"ACME_fnc_{name} = {{{ui_source(name)}}};\n" for name in names)
    needle = adapt(block_after(read("ivMinigameClick"), 'case "needle":')[0])
    return funcs + r'''
        private _d=missionNamespace; private _mouse=[0.5,0.5]; private _clicks=0;
        private _write={}; private _zoneW=1; private _zoneH=1; private _pixelW=1; private _pixelH=1;
        private _mapDefault={params ["_map","_args"]; _args select 1};
        private _taken=0; private _messages=[]; private _allowed=true; private _flow=1;
        ACME_fnc_ivLimbBounds={[0.31,0.69]};
        ACME_fnc_ivVeinCatalog={createHashMap};
        ACME_fnc_ivSiteDifficulty={[_flow,0.008,0.0045,1]};
        ACME_fnc_ivUSPerfusion={[1-_flow,false,85]};
        ACME_fnc_ivUSAllowed={_allowed};
        ACME_fnc_treatmentSupplyTake={_taken=_taken+1; ["receipt"]};
        ACME_fnc_treatmentSupplyRefund={};
        ACME_fnc_ivMinigameRefreshBandSlot={};
        ACME_fnc_ivCathPose={[0,0,1,1]}; ACME_fnc_ivCathTex={"frame"};
        private _axis=1;
        ACME_fnc_ivCathSetFrame={}; ACME_fnc_ivCathGeometry={[1,1,[0,0],[0,_axis]]};
        ace_common_fnc_displayTextStructured={_messages pushBack (_this select 0)};
        ACME_iv_cathTravel=0.1;
        {uiNamespace setVariable ["ACME_IV_"+(_x select 0),_x select 1];} forEach [
            ["DLG",_d],["CathCtrl",_d],["BodyRect",[0,0,1,1]],["CathScale",1],
            ["Patient",_patient],["Medic",_medic],["Gauge",16],["InsStage",""]
        ];
        _d setVariable ["ACME_IV_USVariant",1];
        _d setVariable ["ACME_IV_USReady",true];
        private _drag={
            params ["_lateral","_depthChange"];
            _mouse=[0.5+_lateral,0.5+_axis*_depthChange*0.165*0.9/0.68];
            [true] call ACME_fnc_ivMinigameInsertAdvance;
        };
        private _tip={_d getVariable ["ACME_IV_USTip",[]]};
        private _hit={uiNamespace getVariable ["ACME_IV_InsHit",false]};
        private _attempt={params ["_fx","_fy"];private _display=_d;private _af=1;
    ''' + needle + "};"


def neck_setup(side="left", target="pij"):
    return insertion_setup() + f'private _side="{side}"; private _target="{target}";' + r'''
        private _anchor=[0.44,0.56] select (_side=="left"); private _pv=0.505;
        ACME_fnc_ivSiteData={["neck","",0,0,_anchor,0.505,"External jugular"]};
        {uiNamespace setVariable ["ACME_IV_"+(_x select 0),_x select 1];} forEach [
            ["BodyPart","ej"],["View","neck"],["EJMode",true],["NeedleFrame","_ej"],
            ["EJVeinL",[0.56,_pv]],["EJVeinR",[0.44,_pv]]
        ];
        // Sweep the actual slice until the desired vein is on the centerline.
        // The patient anchor stays fixed as the probe moves.
        private _scan=[_anchor,_pv] call ACME_fnc_ivUSScan;
        private _index=(_scan select 2) findIf {((_x param [6,6])==7) isEqualTo (_target=="pij")};
        private _vessel=(_scan select 2) select _index;
        private _depth=_vessel select 1;
        private _neighbor=((_scan select 2) select (1-_index)) select 1;
        private _pu=_anchor+((_vessel select 0)-0.5)*(_scan select 1);
        _d setVariable ["ACME_IV_USLock",[_pu,_pv,"ej","neck",_side]];
        private _u=_pu-0.02*tan (_scan select 15);
        private _v=_pv-0.02;
    '''


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("target", ["ej", "pij"])
@pytest.mark.parametrize("recover", [True, False])
def test_simple_neck_centers_tip_and_threads_at_current_depth(side, target, recover):
    expected = ("pij" if recover else "pijmiss") if target == "pij" else ""
    execute(neck_setup(side, target) + f'private _recover={str(recover).lower()}; private _siteExpected="{expected}";' + r'''
        // A small lateral entry error is allowed, but cannot steer the beam.
        [_u+0.005,_v] call _attempt;
        [_taken==1 && {_messages isEqualTo []},"one paid puncture"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsSite")=="usneck","unguided puncture"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsEJSide")==_side,"wrong side"] call _check;
        [!(call _hit) && {(call _tip) isEqualTo [0.5,0.04,1]},"skin entry"] call _check;
        [0.10,0] call _drag;
        [(call _tip) isEqualTo [0.5,0.04,1],"sideways motion displaced the tip"] call _check;
        [-0.08,_depth-0.04] call _drag;
        [((call _tip) select 0)==0.5 && {abs (((call _tip) select 1)-_depth)<0.0001},"vertical motion"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsAngle")==0,"handle pivoted"] call _check;
        [call _hit && {(_d getVariable "ACME_IV_USChoice")==_target},"no live flashback"] call _check;
        // Passing the target or backing out until the other vein is closer
        // should allow a miss on the centered route, never switch access.
        [0.07,_neighbor-_depth] call _drag;
        [!(call _hit) && {(uiNamespace getVariable "ACME_IV_InsStage")=="advance"},"hit latched"] call _check;
        if (_recover) then {[-0.06,_depth-_neighbor] call _drag;};
        private _seated=+(call _tip);
        [[1] call ACME_fnc_ivMinigameScroll,"thread failed"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsSite")==_siteExpected,"wrong route"] call _check;
        [(call _hit) isEqualTo _recover,"wrong seated outcome"] call _check;
        [0.1,0.1] call _drag;
        [(call _tip) isEqualTo _seated && {_taken==1},"tip moved after threading"] call _check;
    ''')


@pytest.mark.parametrize("offset,route", [(0.035, "ej"), (0.06, "pij")])
def test_overlapping_neck_targets_keep_the_better_aligned_route(offset, route):
    # High on the neck both veins can cross one vertical beam. Advancing
    # into the other vein should never reassign the selected access.
    execute(neck_setup("left", route) + f'private _offset={offset};' + r'''
        _v=_pv-0.05;
        _u=_anchor-0.05*tan (_scan select 15)-_offset*(_scan select 1);
        _d setVariable ["ACME_IV_USLock",[_u,_v,"ej","neck","left"]];
        private _slice=([_u,_v] call ACME_fnc_ivUSScan) select 2;
        [({_x select 2 > abs ((_x select 0)-0.5)} count _slice)==2,"expected overlap"] call _check;
        [_u,_v] call _attempt;
        [0,_neighbor-0.04] call _drag;
        [[1] call ACME_fnc_ivMinigameScroll && {!(call _hit)},"switched vessels at depth"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsSite")==(["","pijmiss"] select (_target=="pij")),"wrong miss route"] call _check;
    ''')


@pytest.mark.parametrize("change", [
    '_d setVariable ["ACME_IV_USReady",false];',
    '_patient setVariable ["ACM_circulation_IV_Placement",[[0,0,5]]];',
    '_u=0.44;',
    '_u=_u+0.02;',
    '_v=0.56;',
    '_allowed=false;',
    'uiNamespace setVariable ["ACME_IV_View","other"];',
    '_u=0.59; _d setVariable ["ACME_IV_USLock",[0.59,_pv,"ej","neck","left"]];',
])
def test_invalid_ij_does_not_spend_stock_or_fall_back_to_ej(change):
    execute(neck_setup() + change + r'''
        [_u,_v] call _attempt;
        [_taken==0 && {count _messages==1} && {(uiNamespace getVariable "ACME_IV_InsStage")==""},"bad lock accepted"] call _check;
    ''')


@pytest.mark.parametrize("target", ["ej", "pij"])
def test_simple_neck_uses_free_slot_and_rechecks_it_before_threading(target):
    execute(neck_setup("left", target) + r'''
        _flow=0.25;
        _patient setVariable ["ACM_circulation_IV_Placement",[[[1,0] select (_target=="ej"),0,[1,0] select (_target=="pij")]]];
        [_u,_v] call _attempt;
        [0,_depth-0.04] call _drag;
        [_taken==1 && {call _hit},"free route blocked"] call _check;
        _patient setVariable ["ACM_circulation_IV_Placement",[[1,0,1]]];
        [!([1] call ACME_fnc_ivMinigameScroll) && {!(call _hit)},"occupied slot accepted"] call _check;
    ''')


def test_simple_neck_losing_a_live_lock_cancels_without_seating():
    execute(neck_setup() + r'''
        [_u,_v] call _attempt;
        [0,_depth-0.04] call _drag;
        [call _hit,"never hit"] call _check;
        _d setVariable ["ACME_IV_USLock",[]];
        [!([1] call ACME_fnc_ivMinigameScroll),"threaded stale guide"] call _check;
        [(call _tip) isEqualTo [] && {(uiNamespace getVariable "ACME_IV_InsStage")==""},"tip survived cancel"] call _check;
    ''')


def test_hardcore_neck_retains_manual_steering():
    execute(neck_setup() + r'''
        _d setVariable ["ACME_IV_USVariant",2];
        [_u,_v] call _attempt;
        [0.08,_depth-0.04] call _drag;
        [abs (((call _tip) select 0)-0.5)>0.05,"manual steering disabled"] call _check;
        [abs (((call _tip) select 1)-_depth)<0.0001,"steering changed depth"] call _check;
    ''')


def limb_setup(part="leftarm", tier="middle", pattern="m", branch=0):
    names = ("ivVeinSet", "ivVenousPhenotype", "ivVeinNearest")
    funcs = "".join(f"ACME_fnc_{name} = {{{ui_source(name)}}};\n" for name in names)
    return (insertion_setup() + funcs.replace("finite _off", "(_off isEqualType 0)")
            + f'private _part="{part}"; private _tier="{tier}"; private _branch={branch};'
            + f'_patient setVariable ["ACME_iv_phenotype","{pattern}"];' + r'''
        _axis=-1;
        _patient setVariable ["ACME_iv_phenotypeSide",1];
        private _pv=0.4;
        private _face=["front","rear"] select (
            (_part in ["leftarm","rightarm"] && {_tier=="upper"}) ||
            (_part in ["leftleg","rightleg"] && {_tier=="middle"})
        );
        ACME_fnc_ivSiteAtPoint={_tier};
        ACME_fnc_ivSiteData={[_face,"",0.5,0.32,0.5,0.4,"vein"]};
        ACME_fnc_skSiteName={"vein"};
        {uiNamespace setVariable ["ACME_IV_"+(_x select 0),_x select 1];} forEach [
            ["BodyPart",_part],["View",_face],["EJMode",false],["StripHalf",0.045],
            ["BandOn",true],["Site","upper"]
        ];
        private _live=[_patient,_part,_tier,0.5,_pv] call ACME_fnc_ivVeinSet;
        private _u=(_live select _branch) select 0;
        private _v=_pv+0.01;
        private _slice=([_u,_pv] call ACME_fnc_ivUSScan) select 2;
        private _index=_slice findIf {abs ((_x select 0)-0.5)<0.0001};
        [_index>=0,"patient branch missing at probe"] call _check;
        private _depth=(_slice select _index) select 1;
        _d setVariable ["ACME_IV_USLock",[_u,_pv,_part,_face,_tier]];
        private _occupy={
            private _slots=[[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0]];
            (_slots select (["ej","body","leftarm","rightarm","leftleg","rightleg"] find _part))
                set [["upper","middle","lower"] find _tier,5];
            _patient setVariable ["ACM_circulation_IV_Placement",_slots];
        };
    ''')


@pytest.mark.parametrize("part", ["leftarm", "rightarm", "leftleg", "rightleg"])
@pytest.mark.parametrize("tier", ["upper", "middle", "lower"])
@pytest.mark.parametrize("recover", [True, False])
def test_simple_limb_scores_current_depth_in_the_punctured_tier(part, tier, recover):
    execute(limb_setup(part, tier) + f'private _recover={str(recover).lower()};' + r'''
        [_u+0.005,_v] call _attempt;
        [_taken==1 && {_messages isEqualTo []},"single puncture"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsSite")=="uslimb","limb not guided"] call _check;
        [0.08,0] call _drag;
        [(call _tip) isEqualTo [0.5,0.04,1] && {!(call _hit)},"skin entry or lateral drift"] call _check;
        [-0.09,_depth-0.04] call _drag;
        [((call _tip) select 0)==0.5 && {abs (((call _tip) select 1)-_depth)<0.0001},"tip depth"] call _check;
        [call _hit && {(_d getVariable "ACME_IV_USChoice")=="limb"},"no live flashback"] call _check;
        [0.07,0.10] call _drag;
        [!(call _hit) && {(uiNamespace getVariable "ACME_IV_InsStage")=="advance"},"hit latched"] call _check;
        if (_recover) then {[-0.06,-0.10] call _drag;};
        private _seated=+(call _tip);
        [[1] call ACME_fnc_ivMinigameScroll,"threading blocked"] call _check;
        [(call _hit) isEqualTo _recover,"wrong seated outcome"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsSite")==_tier,"band replaced puncture tier"] call _check;
        [0.08,-0.1] call _drag;
        [(call _tip) isEqualTo _seated && {_taken==1},"tip moved or extra stock consumed"] call _check;
    ''')


@pytest.mark.parametrize("pattern,branch", [("n", 2), ("m", 1), ("separate", 1), ("dominant", 2)])
def test_centered_branch_can_be_off_the_catalogue_anchor(pattern, branch):
    execute(limb_setup("rightarm", "middle", pattern, branch) + r'''
        _flow=0.25;
        _d setVariable ["ACME_IV_USCenter",false];
        [_u,_v] call _attempt;
        [0.08,_depth-0.04] call _drag;
        [call _hit && {((call _tip) select 0)==0.5},"hidden centerline changed branch"] call _check;
        [count (_d getVariable "ACME_IV_USShape")==count _slice,"neighboring branches lost"] call _check;
        call _occupy;
        [!([1] call ACME_fnc_ivMinigameScroll) && {!(call _hit)},"occupied slot accepted"] call _check;
    ''')


@pytest.mark.parametrize("change", [
    'call _occupy;',
    '_allowed=false;',
    '_u=_u+0.025;',
    '_d setVariable ["ACME_IV_USLock",[_u,_pv,"rightarm",_face,_tier]];',
    '_d setVariable ["ACME_IV_USLock",[_u,_pv,_part,_face,"upper"]];',
    '_d setVariable ["ACME_IV_USLock",[_u,_pv,_part,"other",_tier]];',
    '_d setVariable ["ACME_IV_USLock",[0.5,_pv,_part,_face,_tier]]; _u=0.5;',
    # The centered short M branch ends just above this entry. Others continue.
    '_v=_pv-0.023;',
])
def test_invalid_limb_entry_cannot_spend_stock_or_switch_branches(change):
    execute(limb_setup() + change + r'''
        [_u,_v] call _attempt;
        [_taken==0 && {(uiNamespace getVariable "ACME_IV_InsStage")==""},"invalid lock accepted"] call _check;
    ''')


def test_simple_limb_can_back_out_of_an_arterial_path_and_thread():
    execute(limb_setup("rightleg", "middle") + r'''
        private _arteries=(([_u,_pv] call ACME_fnc_ivUSScan) select 3) select {(_x select 4)==1};
        private _deep=(_arteries select 0) select 1;
        [_u,_v] call _attempt;
        [0,_deep-0.04] call _drag;
        [!([1] call ACME_fnc_ivMinigameScroll) && {!(call _hit)},"threaded through artery"] call _check;
        [0,_depth-_deep] call _drag;
        [[1] call ACME_fnc_ivMinigameScroll && {call _hit},"withdrawal did not restore route"] call _check;
    ''')


def test_simple_limb_without_probe_keeps_ordinary_push():
    execute(limb_setup("leftleg", "upper") + r'''
        _d setVariable ["ACME_IV_USLock",[]];
        [_u,_v] call _attempt;
        [0,0.6] call _drag;
        [(call _tip) isEqualTo [] && {call _hit},"unexpected guidance"] call _check;
        [(uiNamespace getVariable "ACME_IV_InsStage")=="thread","ordinary push lost"] call _check;
    ''')


def test_hardcore_limb_still_steers():
    execute(limb_setup("rightleg", "lower") + r'''
        _d setVariable ["ACME_IV_USVariant",2];
        [_u,_v] call _attempt;
        [0.1,_depth-0.04] call _drag;
        [abs (((call _tip) select 0)-0.5)>0.04,"manual steering disabled"] call _check;
    ''')
