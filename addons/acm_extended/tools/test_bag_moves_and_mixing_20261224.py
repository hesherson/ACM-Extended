"""Bag moves, mixing and prepared sets that are interrupted (second review of 2026-12-24).

A bag whose move was refused or given up stayed "already being moved" for everybody; the mixing window stayed open, with the
line stopped, when the casualty was taken away; a prepared set or a warmer was lost with a casualty who left the game; and in
one vehicle a bag could be moved, not pulled, from a seat more than 3 m away.
"""
import re

import pytest

import test_b275_warmer_transactions as warmer
import test_b288_flow_pause as pause
from test_b275_piggyback import move_setup
from test_b289_piggyback_fluids import request_chain_setup
from test_b451_medication_loopholes import _close_handlers
from test_owner_changes_20261224 import body
from test_menu_death_lifecycle import ROOT, adapt, execute, read

ADDONS = ROOT / "addons"
STUBS = """
    private _notices=[]; ACME_fnc_clinicalNotice={_notices pushBack (_this select 1);};
    private _log=[]; ace_medical_treatment_fnc_addToLog={_log pushBack (_this select 2);};
    ace_common_fnc_getName={"Medic"}; ACM_core_fnc_getBodyPartString={"arm"};
    ACM_circulation_fnc_formatFluidBagName={"bag"}; ACM_circulation_fnc_getFluidBagString={"Saline"};
"""


# ---------------------------------------------------------------- moving a bag

@pytest.mark.parametrize("refusal,mended", [
    ("_accessValid=false;", "_accessValid=true;"),
    ('_map set ["rightarm",[["Saline",100,1,0,true,-1,100,-1,"other"]]];', '_map set ["rightarm",[]];'),
])
def test_a_refused_place_leaves_the_bag_free_for_the_next_try(refusal, mended):
    execute(move_setup() + STUBS + f"""
        call _reserve; {refusal} call _place;
        [count (_patient getVariable "ACME_bagMoves")==0, "still reserved after the refusal"] call _check;
        [count _notices==1 && {{count _log==0}}, "a refused move told nobody, or was logged as done"] call _check;
        {mended}
        call _reserve; call _place;
        [count ((_patient getVariable "ACM_circulation_IV_Bags") get "rightarm") > 0, "the second try did not move it"] call _check;
        [_log isEqualTo ["STR_ACM_Circulation_GUI_MovedTransfusing"], "log " + str _log] call _check;
    """)


def test_a_place_without_a_claim_moves_nothing_and_says_so():
    execute(move_setup() + STUBS + """
        private _before=str (_patient getVariable "ACM_circulation_IV_Bags");
        call _place;
        [_before==str (_patient getVariable "ACM_circulation_IV_Bags"), "moved without a claim"] call _check;
        [count _notices==1 && {count _log==0}, "nobody was told"] call _check;
    """)


@pytest.mark.parametrize("armed,placing,target,cancels", [
    (True, False, "_patient", 1),      # Move Bag pressed, window closed: given up
    (False, True, "_patient", 0),      # Place pressed: its own bar goes on, and cancels itself
    (False, False, "_patient", 0),
    (True, False, "objNull", 0),
])
def test_leaving_the_window_gives_up_an_armed_move(armed, placing, target, cancels):
    code = next(text for name, _, text in _close_handlers() if name == "fnc_openTransfusionMenu.sqf" and "ACM_TX_PFH" in text)
    code = re.sub(r"QGVAR\((\w+)\)", r'"ACM_circulation_\1"', code)
    code = re.sub(r"\bE?G?FUNC\((\w+)\)", r"ACM_circulation_fnc_\1", re.sub(r"\bGVAR\((\w+)\)", r"ACM_circulation_\1", code))
    code = code.replace("!isNull ACM_circulation_TransfusionMenu_Target", "!(ACM_circulation_TransfusionMenu_Target isEqualTo objNull)")
    execute(f"""
        private _cancelled=[]; ACM_circulation_fnc_TransfusionMenu_MoveBag_Cancel={{_cancelled pushBack (_this select 0);}};
        CBA_fnc_removePerFrameHandler={{true}}; CBA_fnc_removeKeyHandler={{true}};
        ACM_circulation_TransfusionMenu_Generation=3; uiNamespace setVariable ["ACM_TX_Generation",3];
        ACM_circulation_TransfusionMenu_CloseID=-1;
        ACM_circulation_TransfusionMenu_Move_Active={str(armed).lower()};
        ACM_circulation_TransfusionMenu_Move_Active_Moving={str(placing).lower()};
        ACM_circulation_TransfusionMenu_Target={target};
        private _answer=[uiNamespace] call {{{code}}};
        [count _cancelled=={cancels}, "cancelled " + str count _cancelled] call _check;
        [_answer isEqualTo false, "older close handlers are skipped"] call _check;
    """)


# ---------------------------------------------------------------- how far the medic may be

def test_no_answer_goes_by_the_bare_distance_inside_one_vehicle():
    """Two seats of one aircraft are more than 3 m apart; the menu opens there, so its buttons must work too."""
    for name in ("transfusionPullCommit", "transfusionRemoveBagCommit", "yRefillCommit", "rehangUsedBagCommit", "discardYTubingCommit", "ventHardStopCommit"):
        text = read(name)
        assert "([_medic,_patient] call ACME_fnc_patientInteractionDistance) > ace_medical_gui_maxDistance" in text, name
        assert not re.search(r"distance _patient\) *> *ace_medical_gui_maxDistance", text), name


@pytest.mark.parametrize("seated,contact,closes", [(True, True, False), (True, False, True), (False, False, False)])
def test_the_transfusion_window_stays_on_a_litter_in_the_cabin(seated, contact, closes):
    text = (ADDONS / "circulation/functions/fnc_openTransfusionMenu.sqf").read_text()
    rule = re.search(r"_vehicleCondition = _inVehicle[^\n]+", text).group(0)
    execute(f"""
        private _inVehicle={str(seated).lower()}; private _display=objNull; private _vehicleCondition=false;
        ACME_fnc_windowContact={{{str(contact).lower()}}};
        {rule}
        [_vehicleCondition isEqualTo {str(closes).lower()}, "closes: " + str _vehicleCondition] call _check;
    """)


@pytest.mark.parametrize("same,seated,contact,goes_on", [
    (True, True, False, True), (False, True, True, True), (False, True, False, False), (False, False, True, False)])
def test_a_bag_bar_goes_on_beside_a_litter_in_the_cabin(same, seated, contact, goes_on):
    text = (ADDONS / "core/functions/fnc_progressBarAction.sqf").read_text()
    rule = text[text.index("private _vehicleCondition"):text.index("private _distanceCondition")]
    rule = rule.replace("(objectParent _medic isEqualTo objectParent _patient)", str(same).lower()).replace("ACEGVAR(medical_gui,maxDistance)", "3")
    execute(f"""
        private _inVehicle={str(seated).lower()}; ACME_fnc_patientInteractionContact={{{str(contact).lower()}}};
        {rule}
        [_vehicleCondition isEqualTo {str(goes_on).lower()}, "goes on: " + str _vehicleCondition] call _check;
    """)


# ---------------------------------------------------------------- a casualty who leaves the game

def test_a_prepared_piggyback_set_comes_back_when_the_casualty_is_gone():
    execute(request_chain_setup() + STUBS + """
        ACME_fnc_ownerDispatch={};
        ["set1"] call ACME_fnc_piggybackAttachRequest;
        private _id=(keys (missionNamespace getVariable "ACME_piggybackRequests")) select 0;
        [_id] call ACME_fnc_piggybackRetry;
        [count (_medic getVariable "ACME_piggybackEscrow")==1 && {count _inventorySettlements==0}, "given back while he may still answer"] call _check;
        (((missionNamespace getVariable "ACME_piggybackRequests") get _id) select 0) set [1,objNull];
        [_id] call ACME_fnc_piggybackRetry; [_id] call ACME_fnc_piggybackRetry;
        [count _inventorySettlements==1 && {!(_inventorySettlements select 0 select 2)}, "not given back exactly once"] call _check;
        [count (_medic getVariable "ACME_piggybackEscrow")==0 && {count (missionNamespace getVariable "ACME_piggybackRequests")==0}, "still held"] call _check;
    """)


def test_a_warmer_comes_back_when_the_casualty_is_gone():
    execute(warmer.setup() + """
      ["add","blood"] call ACME_fnc_lineWarmerRequest;["yes","blood"] call ACME_fnc_lineWarmerRequest;
      [call _stock==0,"not taken"] call _check;
      private _escrow=_medic getVariable "ACME_lineWarmerEscrow";
      private _row=_escrow get ((keys _escrow) select 0);
      (_row select 0) set [0,objNull];
      private _sentBefore=count _sent;
      [_medic] call ACME_fnc_lineWarmerRecover;[_medic] call ACME_fnc_lineWarmerRecover;
      [call _stock==1,"stock " + str (call _stock)] call _check;
      [count _sent==_sentBefore,"still asks a casualty who is gone"] call _check;
    """)


# ---------------------------------------------------------------- a line stopped for mixing

def test_the_next_owner_looks_after_a_line_stopped_for_mixing():
    code = body("acm_extended/functions/fn_ownerResumeWorkers.sqf")
    start = code.index("private _mixing = ")
    code = code[start:code.index("forEach (keys _mixing);") + len("forEach (keys _mixing);")]
    execute(pause.fixture() + f"""
        _pause call ACME_fnc_transfusionMixFlowLocal;
        [call _readFlow==0, "not stopped"] call _check;
        _medic setVariable ["ACME_infusionMixFlowInput",[]];
        {code}
        [call _readFlow==1, "the line stays stopped on the new owner"] call _check;
        private _asked=count _commands;
        {code}
        [count _commands==_asked, "asks again about a closed pause"] call _check;
    """)


@pytest.mark.parametrize("known,now,player,stays", [
    (7, 7, False, True), (7, 9, True, False),        # both numbers known: they decide
    (0, 7, True, True), (0, 7, False, False),        # taken over by the server from another machine
    (7, 0, True, True), (0, 0, False, False),        # on a player's machine nobody's number is known
])
def test_a_pause_goes_on_only_while_the_medic_is_there(known, now, player, stays):
    execute(pause.fixture() + f"""
        _medic setVariable ["ACME_infusionMixFlowInput",["mix-flow:7:10:1",_patient,4]];
        ace_common_fnc_isPlayer={{{str(player).lower()}}};
        _pause call ACME_fnc_transfusionMixFlowLocal;
        private _leases=_patient getVariable "ACME_infusionMixFlowLeases";
        (_leases get "mix-flow:7:10:1") set [11,{known}]; _ownerNum={now};
        private _watch=+(_waits select 0);(_watch select 1) call (_watch select 0);
        [(call _readFlow==0) isEqualTo {str(stays).lower()}, "stopped: " + str (call _readFlow==0)] call _check;
    """)


@pytest.mark.parametrize("context,contact,closes", [
    ('["active",_patient]', True, False), ('["active",_patient]', False, True), ('["prepared"]', False, False), ("[]", False, False)])
def test_the_mixing_window_ends_when_the_casualty_is_taken_away(context, contact, closes):
    text = read("patchDrawDialog")
    rule = text[text.index("private _mixing = "):text.index("[] call ACME_fnc_infusionDrawStock;\n    }, 0.1")]
    execute(f"""
        ACE_player=_medic; ACME_infusion_pendingContext={context}; private _display=uiNamespace; private _closed=0;
        ACME_fnc_windowContact={{{str(contact).lower()}}};
        call {{{adapt(rule).replace("_display closeDisplay 2", "_closed=_closed+1")}}};
        [_closed=={int(closes)}, "closed " + str _closed] call _check;
        [(uiNamespace getVariable ["ACME_SK_suppressReturn",false]) isEqualTo {str(closes).lower()}, "goes back to his menus"] call _check;
    """)


@pytest.mark.parametrize("key,back", [(1, True), (28, False)])
def test_escape_from_the_clamp_goes_back_to_the_transfusion_window(key, back):
    text = read("queueInfusionClamp")
    code = re.search(r'displayAddEventHandler \["KeyDown", \{(.*?)\n    \}\];', text, re.S).group(1)
    execute(f"""
        private _closed=0; ACME_fnc_closeClamp={{_closed=_closed+1;}};
        private _answer=[objNull,{key}] call {{{code}}};
        [_closed=={int(back)} && {{_answer isEqualTo {str(back).lower()}}}, "closed " + str _closed] call _check;
    """)
    assert text.index('createDialog "ACME_RollerClamp_Dialog"') < text.index("displayAddEventHandler")
