"""B452: an instrument that is out of the laryngoscope tray shows its outline there.

The outline of a taken instrument was black, and the slots of this tray are black: the laryngoscope's slot looked empty
while its blade was in the mouth and another tool was in the hand (handbook pictures of B451, picture 13).
The slot colouring runs here in SQF-VM; a control is a namespace here and its colour a value on it.
"""
import re

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute

SLOT = code(F / "fn_traySlotState.sqf")
TRAY = code(F / "fn_laryngoRefreshSlots.sqf")


def slot(steps):
    body = SLOT
    for old, new in (('["_icon", controlNull, [controlNull]]', '"_icon"'), ("if (isNull _icon) exitWith {};", ""),
                     ("disableSerialization;", "")):
        assert old in body, old
        body = body.replace(old, new)
    body, n = re.subn(r"_icon ctrlSetTextColor \((.*?)\);\n", r'_icon setVariable ["colour", \1];\n', body, flags=re.S)
    assert n == 1
    body, n = re.subn(r"_icon ctrlShow _visible;", '_icon setVariable ["shown", _visible];', body)
    assert n == 1
    execute(f"""
        private _icon = _medic; _icon setVariable ["ACME_TrayTaken", false];
        ACME_fnc_traySlotState = {{{body}}};
        private _colour = {{_icon getVariable "colour"}};
        {steps}
    """)


def test_the_outline_of_a_taken_instrument_has_the_colour_its_tray_gives():
    slot("""
        [_icon, true, 2, true, 1, [0.34, 0.34, 0.34, 1]] call ACME_fnc_traySlotState;
        [(call _colour) isEqualTo [0.34, 0.34, 0.34, 1], str (call _colour)] call _check;
        // the other trays give none: black, as before
        [_icon, true, 2] call ACME_fnc_traySlotState;
        [(call _colour) isEqualTo [0, 0, 0, 1], str (call _colour)] call _check;
    """)


def test_an_instrument_in_the_tray_is_drawn_as_before():
    slot("""
        [_icon, false, 2, true, 1, [0.34, 0.34, 0.34, 1]] call ACME_fnc_traySlotState;
        [(call _colour) isEqualTo [1, 1, 1, 1], str (call _colour)] call _check;
        [_icon, false, 0, true, 1, [0.34, 0.34, 0.34, 1]] call ACME_fnc_traySlotState;
        [(call _colour) isEqualTo [1, 1, 1, 0.25], "an empty slot that nothing was taken from: " + str (call _colour)] call _check;
    """)


def test_the_last_one_taken_keeps_the_grey_outline_until_there_is_stock_again():
    slot("""
        [_icon, true, 0, true, 1, [0.34, 0.34, 0.34, 1]] call ACME_fnc_traySlotState;
        [_icon, false, 0, true, 1, [0.34, 0.34, 0.34, 1]] call ACME_fnc_traySlotState;
        [(call _colour) isEqualTo [0.34, 0.34, 0.34, 1], str (call _colour)] call _check;
        [_icon, false, 1, true, 1, [0.34, 0.34, 0.34, 1]] call ACME_fnc_traySlotState;
        [(call _colour) isEqualTo [1, 1, 1, 1], str (call _colour)] call _check;
    """)


def test_the_four_instruments_are_grey_on_a_dark_slot_and_black_on_the_blue_one():
    assert 'private _outline = {[[0.34, 0.34, 0.34, 1], [0, 0, 0, 1]] select (_held == _this)};' in TRAY
    for idc, tool in ((87861, "scope"), (87865, "tube"), (87871, "syringe"), (87875, "collar")):
        call = TRAY[TRAY.index(f"[_dlg displayCtrl {idc},"):]
        call = call[:call.index("call ACME_fnc_traySlotState;")]
        assert call.rstrip().endswith(f'_trayVisible, 1, "{tool}" call _outline]'), (idc, call[-80:])
    # the slot of the tool in the hand is the blue one, every other slot is black
    for idc, tool in ((87860, "scope"), (87864, "tube"), (87870, "syringe"), (87874, "collar")):
        assert re.search(rf'displayCtrl {idc}\) ctrlSetBackgroundColor \(if \(_held == "{tool}"\)\s+then \{{\[0\.16, 0\.42, 0\.58, 0\.90\]\}} else \{{\[0, 0, 0, 0\.85\]\}}\);', TRAY), idc
    # grey enough to be seen on black, dark enough to read as taken
    assert 0.25 <= 0.34 <= 0.45
