"""Run the B456 treatment and callback regressions with the existing SQF-VM fixtures."""
import pytest

from test_b209_syringe_preparation import setup as draw_setup
from test_b228_line_service_network_audit import refill_setup
from test_b451_medication_loopholes import bag_setup
from test_menu_death_lifecycle import execute
from test_menu_speed_20261224 import run


def test_treatment_checks_usable_kit_stock_on_a_loose_inventory_miss():
    run('[["allowedSelections", ["Head"]], ["items", ["ACME_IGel"]]]', """
        private _checks = 0;
        private _stock = true;
        ace_medical_treatment_fnc_hasItem = {
            _checks = _checks + 1;
            _stock && {_this isEqualTo [_me, _him, ["ACME_IGel"]]}
        };
        [!(call _ask) && {_checks == 0}, "no EFAK loaded"] call _check;
        efak_medical_fnc_countItem = {1};
        [call _ask, "kit item hidden"] call _check;
        [_me, _him, "head", "Thing"] call _can;
        [_checks == 1, "repeated lookup in same frame"] call _check;
        _stock = false;
        [!(call _ask), "empty kit still usable"] call _check;
        _mine = ["ACME_IGel"];
        [call _ask && {_checks == 2}, "loose item fast path lost"] call _check;
    """)


def test_draw_callback_does_not_pass_display_as_a_boolean():
    execute(draw_setup() + """
        private _args = ["not called"];
        ACME_fnc_skAfterSaveOpenBody = {_args = _this};
        ACM_circulation_SyringeDraw_Medication = "Ketamine";
        ACM_circulation_SyringeDraw_Size = 10;
        ACM_circulation_SyringeDraw_DrawnAmount = 1;
        [0] call _drawButton;
        ((_waits select 0) select 1) call ((_waits select 0) select 0);
        [_args isEqualTo [], "draw callback forwarded the dialog"] call _check;
    """)


def test_y_hang_finalizes_original_claim_even_after_selection_changes():
    execute(bag_setup() + """
        ACM_circulation_TransfusionMenu_Selected_Inventory = 0;
        _medicItems pushBack _bag;
        uiNamespace setVariable ["ACME_yRefillActive",
            [_patient,"y:7","saline","leftarm",true,0,4,false,false,_bag,"SalineIV_500"]];
        call _addBag;
        ACM_circulation_TransfusionMenu_Selected_BodyPart = "rightarm";
        ACM_circulation_TransfusionMenu_Selected_AccessSite = 1;
        call _finish;
        [_hung isEqualTo [_bag], "wrong bag count"] call _check;
        private _expected = [_patient,_medic,"finalize","y:7","saline","leftarm",true,0,4,false,false];
        [_events isEqualTo [[_patient,"yRefill",_expected]], "lost or changed refill claim"] call _check;
        [(uiNamespace getVariable "ACME_yRefillActive") isEqualTo [], "active request left behind"] call _check;
    """)


@pytest.mark.parametrize("fluid", ["Saline", "ACME_SalineY"])
def test_y_owner_releases_claim_for_regular_or_already_tagged_saline(fluid):
    execute(refill_setup() + f"""
        ACM_circulation_fnc_updateActiveFluidBags = {{}};
        ACME_fnc_resumeSiteFlow = {{}};
        ACME_fnc_ivBagsCommit = {{(_this select 0) setVariable ["ACM_circulation_IV_Bags",_this select 1]}};
        ["saline"] call _claim;
        [_patient,_medic,"finalize","one","saline","body",false,0,_liveEpoch] call ACME_fnc_yRefillCommit;
        (_waits select 0) params ["_finish","_args","_ready"];
        [!(_args call _ready), "no new bag yet"] call _check;
        private _row = ["{fluid}",500,0,0,false,-1,500,-1,"reserve"];
        _patient setVariable ["ACM_circulation_IV_Bags",createHashMapFromArray [["body",[_row]]]];
        [_args call _ready, "missed reserve"] call _check;
        _args call _finish;
        [count (_patient getVariable "ACME_yRefillClaims") == 0, "reservation leaked"] call _check;
        [((_acks select 1) select 1) select 3, "failed completion"] call _check;
        private _bags = (_patient getVariable "ACM_circulation_IV_Bags") get "body";
        [count _bags == 1 && {{(_bags select 0 select 0) == "ACME_SalineY"}}, "reserve lost or duplicated"] call _check;
    """)
