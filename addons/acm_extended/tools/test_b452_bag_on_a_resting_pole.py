"""B452: a bag hung on an IV pole that was set down hangs the right way up at once.

A pole at rest has its simulation off, and the engine places what hangs on a thing only while that thing is simulated:
the bag, its chamber, the warmer and the battery stayed upside down until the pole was moved (seen in the handbook
pictures of B451, measured there: the bag's up was 0,0,1 on a pole at rest and 0,0,-1 after the pole was moved).
The first fix switched the pole's physics on for two frames. Measured in the game (tools/qa/missions/sp/b452.VR): one
frame of physics throws a pole whose foot stands in a table or a wall 0.9 m, and the bag does not come back with a
pole that is set back. Setting the bag's scale to 1 makes the engine place the bag, and what hangs on it, at once; the
pole is not touched. That the engine does so is the engine's own and is checked in the game. Here: the code asks for it
at the right place, and nothing wakes a pole any more.
"""
from test_b451_hands_free import code
from test_menu_death_lifecycle import F

POLE = code(F / "fn_ivPoleBag.sqf")
HARDWARE = code(F / "fn_ivSetHardware.sqf")


def test_the_bag_is_placed_at_once_after_it_is_turned():
    fixed = POLE.index("_bag attachTo [_stand,_hook];")
    turned = POLE.index("_bag setVectorDirAndUp [")
    placed = POLE.index("_bag setObjectScale 1;")
    assert fixed < turned < placed < POLE.index('if !(_bag getVariable ["ACME_litterLine",false]) exitWith {};')
    assert POLE.count("setObjectScale") == 1


def test_no_pole_is_woken():
    # (its physics on for one frame throws a pole that stands in a table or a wall)
    assert not (F / "fn_ivStandWake.sqf").exists()
    assert "ivStandWake" not in (F.parent / "config.cpp").read_text(encoding="utf-8")
    for text in (POLE, HARDWARE):
        assert "ivStandWake" not in text and "enableSimulation" not in text


def test_later_parts_hang_on_the_bag_as_before():
    # (a part fixed to a bag that is placed right is right at once: measured with a part made after the bag's scale was set)
    mount = HARDWARE[HARDWARE.index("private _mount = {"):HARDWARE.index("private _tick = {")]
    assert mount.index("_object attachTo [_parent,_offset];") < mount.index("    _object\n")
    assert "setObjectScale" not in mount and "ivStandWake" not in mount
