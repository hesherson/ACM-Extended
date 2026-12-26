"""B448 (2026-12-15, mavis: "i also can't grab the tow handle on the sked anymore"): a SKED with all five straps closed
had its tow web stowed at the waist, and dragCan hid "Grab tow handle" until "Release tow handle from waist" was used.
The SKED's own tow strap and straps are always usable except while the hoist slings are staged (either-or):
- strapping no longer stows the tow web at the waist unless the hoist slings are rigged (fn_hoistRig.sqf stows it),
- dragCan has no waist block of its own (staged hoist slings still block the drag),
- a SKED stowed before the fix has its tow web taken off the waist when the drag begins (server)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FN = ROOT / "addons/acme_sked_ace/functions"


def code(name):
    """SQF without its comments."""
    text = (FN / name).read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def test_strapping_stows_the_waist_only_under_the_hoist_rig():
    arcs = code("fn_strapArcs.sqf")
    calls = re.findall(r"\[_litter,(.*?)\] call acme_sked_fnc_skedWaist;", arcs)
    assert len(calls) == 1, calls
    stowed = calls[0]
    assert stowed.startswith('(_litter getVariable ["acme_hoistRigged",false]) && '), stowed
    assert "[_litter,_wrapped != 2 && {_count >= 5}," not in arcs


def test_hoist_rig_still_stows_and_unstows():
    rig = code("fn_hoistRig.sqf")
    assert "[_litter,true,_covered] call acme_sked_fnc_skedWaist;" in rig
    assert "[_litter,false] call acme_sked_fnc_skedWaist;" in rig[rig.index("} else {"):]


def test_drag_can_has_no_waist_block():
    can = code("fn_dragCan.sqf")
    assert "acme_waistStowed" not in can
    assert '{!(_target getVariable ["acme_hoistRigged",false])}' in can


def test_drag_begin_takes_a_stale_waist_off():
    begin = code("fn_dragSrvBegin.sqf")
    check = begin.index("call acme_sked_fnc_dragCan")
    unstow = begin.index("[_target,false] call acme_sked_fnc_skedWaist;")
    assert check < unstow < begin.index("acme_sked_fnc_moveStart")
    guard = begin[check:unstow]
    assert 'acme_waistStowed' in guard and '!(_target getVariable ["acme_hoistRigged",false])' in guard


def test_release_from_waist_is_kept():
    request = code("fn_request.sqf")
    assert 'if (_action == "releaseWaist") exitWith {' in request
