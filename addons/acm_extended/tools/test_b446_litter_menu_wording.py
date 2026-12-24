"""v1.4.1.2 (2026-12-14, mavis): litter, SKED, Talon and equipment ACE menus read the same way everywhere. "Take <item>"
puts the thing in your inventory ("people know they are actually TAKING the object not picking it up to relocate it");
"Grab" takes hold of a handle or strap to move it; "Drag from head" and "Drag from feet" move a Talon by that end (they
took the place of one "Drag / Carry" at each end). No ACE action says "Pick up" any more.
A SKED in its bag or rolled has its menu named "SKED", as the laid out one does. Packed litters and an HPMK dropped
from gear are taken from the ground holder's ACE menu, not from a scroll-wheel action. And the HPMK's hood shows no blue:
its inner skin is the shell's cloth (tools/hpmk_hood_lining.py)."""
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ADDONS = ROOT / "addons"
MENUS = [
    "acme_sked_ace/config.cpp", "acme_sked_ace/Talon.hpp", "acme_sked_ace/WheelCarrier.hpp",
    "acme_sked_ace/XEH_postInit.sqf", "acme_tempus/functions/fn_tempusInit.sqf",
    "acme_tempusls/functions/fn_tempusLsInit.sqf", "acme_equipment/functions/fn_equipmentInit.sqf",
    "acm_extended/functions/fn_registerHpmkVisualRuntime.sqf",
]


def code(text):
    """Without comments."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def labels(text):
    """Every displayName in config, and every label given to ace_interact_menu_fnc_createAction."""
    out = re.findall(r'displayName\s*=\s*"([^"]*)"', text)
    out += re.findall(r'\[\s*"[^"]+"\s*,\s*"([^"]*)"\s*,\s*"\\[^"]*\.paa"', text)
    return out


def test_no_menu_says_pick_up():
    for rel in MENUS:
        text = code((ADDONS / rel).read_text(encoding="utf-8"))
        bad = [x for x in labels(text) if re.search(r"pick\s*up", x, re.I)]
        assert not bad, (rel, bad)
    cooler = code((ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8"))
    assert 'displayName = "Pick Up Cooler"' not in cooler
    assert cooler.count('displayName = "Take Cooler"') == 3


def test_take_means_inventory():
    sked = code((ADDONS / "acme_sked_ace/config.cpp").read_text(encoding="utf-8"))
    talon = code((ADDONS / "acme_sked_ace/Talon.hpp").read_text(encoding="utf-8"))
    assert 'displayName = "Take SKED";' in sked
    assert 'displayName = "Take folded Talon II";' in talon
    assert sked.count('displayName = "Grab tow handle";') == 4
    # laid out and with a casualty: each end of a Talon says which end it is
    for end, request in (("head", "talonHead"), ("feet", "talonFoot")):
        assert talon.count('displayName = "Drag from %s";' % end) == 2
        assert len(re.findall(r'displayName = "Drag from %s";(?:(?!displayName).)*?\[_player,\'%s\',_target\] '
                              r'call acme_sked_fnc_request' % (end, request), talon, re.S)) == 2
    assert '"Take Talon II out of carry bag"' not in sked
    assert '"Take Tempus Pro"' in code((ADDONS / "acme_tempus/functions/fn_tempusInit.sqf").read_text(encoding="utf-8"))
    assert '"Take Tempus LS"' in code((ADDONS / "acme_tempusls/functions/fn_tempusLsInit.sqf").read_text(encoding="utf-8"))
    assert '"Take ACCUVAC"' in code((ADDONS / "acme_equipment/functions/fn_equipmentInit.sqf").read_text(encoding="utf-8"))
    assert '"Take HPMK"' in code((ADDONS / "acm_extended/functions/fn_registerHpmkVisualRuntime.sqf").read_text(encoding="utf-8"))


def test_a_handle_is_grabbed_never_taken():
    # the release notes: 'Grabbing a handle or tow strap now says "Grab"'
    sked = code((ADDONS / "acme_sked_ace/config.cpp").read_text(encoding="utf-8"))
    handle = re.search(r'class acme_sked_takeHandle \{\s*displayName = "([^"]+)";', sked)[1]
    assert re.match(r"Grab .*handle$", handle), handle
    for rel in MENUS:
        for label in labels(code((ADDONS / rel).read_text(encoding="utf-8"))):
            assert not re.match(r"Take .*(handle|strap)", label, re.I), (rel, label)


def test_packed_sked_menu_is_named_sked():
    sked = code((ADDONS / "acme_sked_ace/config.cpp").read_text(encoding="utf-8"))
    pack = sked[sked.index("class ACME_SKED_Pack:"):sked.index("class ACME_SKED_Rolled:")]
    assert 'displayName = "SKED";' in pack and '"Interactions"' not in pack


def test_ground_items_taken_from_ace_menu():
    post = code((ADDONS / "acme_sked_ace/XEH_postInit.sqf").read_text(encoding="utf-8"))
    assert "_holder addAction" not in post
    assert 'format ["Take %1", _name]' in post
    assert "[_holder, 0, [\"ACE_MainActions\"], _take] call ace_interact_menu_fnc_addActionToObject" in post


def _faces(path):
    """(level resolution, texture) of every face of a model file's drawn levels."""
    d = Path(path).read_bytes()
    count = struct.unpack_from("<I", d, 8)[0]
    c, out = 12, []
    for _ in range(count):
        _, _, npts, nnrm, nfaces, _ = struct.unpack_from("<6I", d, c + 4)
        c += 28
        pts = [struct.unpack_from("<3f", d, c + 16 * i) for i in range(npts)]
        c += npts * 16 + nnrm * 12
        faces = []
        for _ in range(nfaces):
            n = struct.unpack_from("<I", d, c)[0]
            ids = [struct.unpack_from("<I", d, c + 4 + 16 * j)[0] for j in range(n)]
            e = d.index(0, c + 72)
            e2 = d.index(0, e + 1)
            faces.append((ids, d[c + 72:e]))
            c = e2 + 1
        c += 4
        while True:
            e = d.index(0, c + 1)
            name = d[c + 1:e]
            size = struct.unpack_from("<I", d, e + 1)[0]
            c = e + 5 + size
            if name == b"#EndOfFile#":
                break
        c += 4
        out.append((pts, faces))
    return out


def test_hpmk_hood_has_no_blue_lining():
    source = _faces(ADDONS / "acme_hpmk/hpmk_open.p3d")
    for name in ("hpmk_open", "hpmk_staged_sked", "hpmk_staged_talon", "hpmk_under_ground", "hpmk_under_talon"):
        model = _faces(ADDONS / ("acme_hpmk/%s.p3d" % name))
        for (pts, faces), (_, mine) in zip(source[:4], model[:4]):
            hood = [k for k, (ids, _) in enumerate(faces) if all(pts[i][2] >= 0.805 for i in ids)]
            assert hood, name
            blue = [k for k in hood if mine[k][1].lower().endswith(b"hpmk_in_co.paa")]
            assert not blue, (name, len(blue))


def test_self_category_is_acme_functions():
    strings = (ADDONS / "core/stringtable.xml").read_text(encoding="utf-8")
    key = strings[strings.index('<Key ID="STR_ACM_Core_MedicalEquipment">'):]
    assert key.split("</Key>")[0].count("<English>ACME Functions</English>") == 1


def test_sked_straps_either_or_with_hoist_slings():
    """Slings put away: the tow web comes off the waist at once, so the tow handle, handles and side lift are back."""
    rig = code((ADDONS / "acme_sked_ace/functions/fn_hoistRig.sqf").read_text(encoding="utf-8"))
    off = rig[rig.index("} else {"):]
    assert "[_litter,false] call acme_sked_fnc_skedWaist;" in off
    # and while the slings are out none of the SKED's own strap actions is offered
    for fn in ("fn_dragCan.sqf", "fn_canTakeHandle.sqf", "fn_canSideLift.sqf"):
        assert "acme_hoistRigged" in (ADDONS / "acme_sked_ace/functions" / fn).read_text(encoding="utf-8"), fn
