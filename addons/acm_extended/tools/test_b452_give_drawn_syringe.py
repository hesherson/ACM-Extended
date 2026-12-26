"""B452: one entry on the casualty opens the body map with the medic's own drawn syringes."""
import re

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute
from test_na8 import classify


def give(rows, picked=0):
    return f"""
        private _opened = []; private _said = 0; private _rows = {rows};
        uiNamespace setVariable ["ACME_SK_OpenCarouselId", ""];
        ACME_fnc_controlledProvider = {{_medic}}; ace_common_fnc_displayTextStructured = {{_said = _said + 1;}};
        ACME_fnc_skStoreEnsureIds = {{_rows}}; ACME_fnc_skSelectedIndex = {{{picked}}}; ACME_fnc_skOpenDraw = {{_opened = _this;}};
        private _done = [_patient, "leftarm"] call {{{code(F / "fn_skOpenGive.sqf").replace("[objNull]", "[objNull, _patient]").replace("isNull _medic || {isNull _patient}", "false")}}};
    """


def test_it_opens_on_this_casualty_with_the_chosen_syringe():
    rows = '[["Ketamine", 5, 2, "", 0, [], "", "", "", "", "", "one"], ["Morphine", 3, 1, "", 0, [], "", "", "", "", "", "two"]]'
    execute(give(rows, 1) + """
        [_done && {_opened isEqualTo [3, _patient, "leftarm"]}, str _opened] call _check;
        [(uiNamespace getVariable "ACME_SK_OpenCarouselId") == "two" && {_said == 0}, "another syringe, or the drawing page"] call _check;
    """)


def test_without_a_syringe_it_says_so():
    execute(give("[]") + '[!_done && {_opened isEqualTo []} && {_said == 1}, "opened"] call _check;')


def test_the_row_stands_beside_the_narc_box_and_only_with_a_syringe():
    assert classify("ACME_GiveDrawnSyringe") == ("medication", "narc_box", False)
    text = code(F.parent / "config.cpp")
    row = re.search(r"class ACME_GiveDrawnSyringe: ACME_SyringeKit_DrawPatient \{(.*?)\n    \};", text, re.S).group(1)
    assert "ACME_narcStore" in row.split("condition", 1)[1].split(";", 1)[0]
    assert text.index("class ACME_SyringeKit_DrawPatient:") < text.index("class ACME_GiveDrawnSyringe:")
    # the same training as the Narc Box, which leads to the same page
    assert '"ACME_SyringeKit_DrawPatient", "ACME_GiveDrawnSyringe"' in code(F / "fn_procedureActionAllowed.sqf")


def test_opening_the_body_map_is_no_treatment_and_does_not_reach_into_a_vehicle():
    # the casualty's record gets a line for what is given, not for the window being opened (as with the Narc Box)
    batdok = code(F.parents[1] / "acme_atak/functions/fn_batdokClassify.sqf")
    quiet = batdok.split('if ([_low, ["check",', 1)[1].split("call _starts", 1)[0]
    assert '"acme_syringekit", "acme_givedrawnsyringe",' in quiet
    # from outside a vehicle the hands do not reach the casualty in his seat: said before anything starts
    treatment = code(F.parents[1] / "core/overrides/fnc_treatment.sqf")
    refused = treatment.split("&& {(toLowerANSI _classname) in [", 1)[1].split("]}", 1)[0]
    assert '"acme_syringekit_drawpatient", "acme_givedrawnsyringe",' in refused


def test_a_window_that_did_not_open_leaves_nothing_for_the_next_one():
    draw = code(F / "fn_skOpenDraw.sqf")
    abort = draw.split("private _abort = {", 1)[1].split("\n};", 1)[0]
    execute(f"""
        ACME_fnc_restorePausedFlow = {{}};
        private _abort = {{{abort}}};
        // only the launch that is still the current one gives up; a newer window keeps its own syringe
        uiNamespace setVariable ["ACME_SK_DrawLaunch", [2, _medic, [], [], []]];
        uiNamespace setVariable ["ACME_SK_OpenCarouselId", "two"];
        [[1, _medic, [], [], []]] call _abort;
        [(uiNamespace getVariable "ACME_SK_OpenCarouselId") == "two", "an older launch took the newer one's syringe"] call _check;
        [[2, _medic, [], [], []]] call _abort;
        [(uiNamespace getVariable "ACME_SK_OpenCarouselId") == "" && {{(uiNamespace getVariable "ACME_SK_DrawLaunch") isEqualTo []}}, "left behind"] call _check;
    """)
    # and where a window does open, the page itself takes it
    assert 'uiNamespace setVariable ["ACME_SK_OpenCarouselId", ""];' in code(F / "fn_skInject.sqf")
