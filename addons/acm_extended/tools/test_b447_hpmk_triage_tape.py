"""v1.4.1.2 (2026-12-14, mavis): "color the tape on the HPMK based on the triage we give the patient in the medical
menu. Routine is green, Priority is Yellow and Immediate is [red], Expectant is Black, None is white."

The two strips of tape on the closed shell's TCCC card are a selection of their own ("tape", a section of hpmk_worn in
model.cfg, tools/hpmk_tape_selection.py). ACME_HPMK_Worn and ACME_HPMK_Worn_Sked have it white; their _T1 to _T4
classes have it in ACE's triage colors. ACME_fnc_hpmkDress picks the class from ACE's public triage level (the
casualty's own machine, every 5 s from ACME_fnc_hpmkTick: one vest change when the triage changes, nothing per frame),
and acme_sked_fnc_hpmkSwap keeps the color in and out of a SKED. Every check for "wearing the shell" takes the colored
classes too."""
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ADDONS = ROOT / "addons"
HPMK = ADDONS / "acme_hpmk"
COLORS = {1: (0.1, 0.5, 0.16), 2: (0.95, 0.78, 0.08), 3: (0.75, 0.05, 0.05), 4: (0.04, 0.04, 0.04)}


def text(rel):
    return (ADDONS / rel).read_text(encoding="utf-8").replace("\r\n", "\n")


def code(t):
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    return "\n".join(line.split("//")[0] for line in t.splitlines())


def test_shell_classes_color_the_tape_by_triage():
    cfg = code(text("acme_hpmk/config.cpp"))
    worn = cfg.split("class ACME_HPMK_Worn: Vest_Camo_Base {", 1)[1].split("class ACME_HPMK_Worn_Sked:", 1)[0]
    assert worn.count('hiddenSelections[] = {"tape"};') == 2   # the class and its ItemInfo (the worn model)
    assert 'hiddenSelectionsTextures[] = {"#(argb,8,8,3)color(0.9,0.9,0.86,1,co)"};' in worn   # none: white
    for level, (r, g, b) in COLORS.items():
        tex = '"#(argb,8,8,3)color(%g,%g,%g,1,co)"' % (r, g, b)
        for parent in ("ACME_HPMK_Worn", "ACME_HPMK_Worn_Sked"):
            line = "class %s_T%d: %s {hiddenSelectionsTextures[] = {%s};};" % (parent, level, parent, tex)
            assert line in cfg, line
    # green, yellow, red, black: as ACE's triage card
    assert COLORS[1][1] > max(COLORS[1][0], COLORS[1][2]) and min(COLORS[2][:2]) > 0.7 > COLORS[2][2]
    assert COLORS[3][0] > 0.5 > max(COLORS[3][1:]) and max(COLORS[4]) < 0.1
    # the opened shell has no card, so no colors
    assert "ACME_HPMK_Worn_Open_T" not in cfg


def test_model_has_the_tape_section_and_selection():
    mcfg = code(text("acme_hpmk/model.cfg"))
    block = mcfg.split("class hpmk_worn: ArmaMan {", 1)[1].split("\n    };", 1)[0]
    assert 'sectionsInherit = "ArmaMan";' in block and 'sections[] = {"tape"};' in block
    for name in ("hpmk_worn.p3d", "hpmk_worn_sked.p3d"):
        d = (HPMK / name).read_bytes()
        count = struct.unpack_from("<I", d, 8)[0]
        c, with_tape = 12, 0
        for _ in range(count):
            _, _, npts, nnrm, nfaces, _ = struct.unpack_from("<6I", d, c + 4)
            c += 28 + npts * 16 + nnrm * 12
            tape = []
            for k in range(nfaces):
                n = struct.unpack_from("<I", d, c)[0]
                uv = [struct.unpack_from("<ff", d, c + 4 + 16 * j + 8) for j in range(n)]
                e = d.index(0, c + 72)
                e2 = d.index(0, e + 1)
                if b"hpmk_co.paa" in d[c + 72:e].lower() and sum(u for u, _ in uv) / n <= 0.125 \
                        and sum(w for _, w in uv) / n >= 0.875:
                    tape.append(k)
                c = e2 + 1
            c += 4
            tags = {}
            while True:
                e = d.index(0, c + 1)
                tag = d[c + 1:e].decode("latin1")
                size = struct.unpack_from("<I", d, e + 1)[0]
                tags[tag] = d[e + 5:e + 5 + size]
                c = e + 5 + size
                if tag == "#EndOfFile#":
                    break
            c += 4
            if tape:
                with_tape += 1
                sel = tags["tape"][npts:]
                assert [k for k in range(nfaces) if sel[k]] == tape, name
            else:
                assert "tape" not in tags
        assert with_tape == 2, name   # the card is drawn in the two nearest levels


def test_dress_picks_the_color_from_ace_triage():
    dress = code(text("acm_extended/functions/fn_hpmkDress.sqf"))
    assert '_patient getVariable ["ace_medical_triageLevel", 0]' in dress
    assert 'format ["_T%1", floor _tri]' in dress and "{_tri >= 1} && {_tri <= 4}" in dress
    assert '{_shells append [_x + "_T1", _x + "_T2", _x + "_T3", _x + "_T4"];} forEach ["ACME_HPMK_Worn", "ACME_HPMK_Worn_Sked"];' in dress
    # the SKED shell is chosen before the color, and a SKED shell of the same color counts as the same
    assert dress.index('_want = _want + "_Sked"') < dress.index("_want = [_base] call _tint;")
    assert '_has == _want || {_has == ([_base + "_Sked"] call _tint)}' in dress
    # it is the 5 s HPMK tick that redresses him, no frame handler of its own
    assert "[_u] call ACME_fnc_hpmkDress;" in text("acm_extended/functions/fn_hpmkTick.sqf")
    assert "[{call ACME_fnc_hpmkTick}, 5, []] call CBA_fnc_addPerFrameHandler;" in text("acm_extended/functions/fn_initHpmkCoreRuntime.sqf")
    assert "PerFrameHandler" not in dress and "addEventHandler" not in dress


def test_swap_keeps_the_color_and_every_check_takes_colored_shells():
    swap = code(text("acme_sked_ace/functions/fn_hpmkSwap.sqf"))
    assert '(_was select [count _was - 3, 2]) == "_T"' in swap
    assert 'if (_tri != "" && {isClass (configFile >> "CfgWeapons" >> (_to + _tri))}) then {_to = _to + _tri;};' in swap
    assert "_was isEqualTo _from" in swap
    four = '"ACME_HPMK_Worn", "ACME_HPMK_Worn_Sked", "ACME_HPMK_Worn_Open", "ACME_HPMK_Worn_Open_Sked"]'
    for rel in ("acme_sked_ace/functions/fn_gearHide.sqf", "acme_sked_ace/functions/fn_patientPose.sqf",
                "acme_sked_ace/functions/fn_releaseLocal.sqf"):
        c = code(text(rel))
        assert four not in c.replace('","', '", "'), rel
        assert 'find "ACME_HPMK_Worn") == 0' in c, rel
    # the straps ask one function which set fits what he wears, while they are closed and once a second after
    for rel, call in (("fn_strapFit.sqf", "private _set = [_patient,_cfg] call acme_sked_fnc_strapProfile;"),
                      ("fn_strapStage.sqf", "private _set = [_patient,configOf _litter] call acme_sked_fnc_strapProfile;")):
        c = code(text("acme_sked_ace/functions/" + rel))
        assert call in c and "ACME_HPMK" not in c, rel
    show = code(text("acme_sked_ace/functions/fn_gearShow.sqf"))
    assert '{_hpmk append [_x + "_T1", _x + "_T2", _x + "_T3", _x + "_T4"];} forEach ["ACME_HPMK_Worn", "ACME_HPMK_Worn_Sked"];' in show


def test_the_straps_fit_every_colored_shell_as_an_hpmk():
    from test_menu_death_lifecycle import adapt, execute
    config = text("acme_hpmk/config.cpp")
    shells = re.findall(r"class (ACME_HPMK_Worn\w*)\s*:", config)
    assert len(shells) == 12 and sum(bool(re.search(r"_T[1-4]$", s)) for s in shells) == 8
    profile = text("acme_sked_ace/functions/fn_strapProfile.sqf").replace("vest _patient", "_worn")
    profile = profile.replace("uniform _patient", '"U_B_CombatUniform_mcam"')
    profile = re.sub(r'isArray \(_cfg >> "\w+"\)', "true", profile)
    expected = ",".join('["%s",%d]' % (s, 2 if "_Open" in s else 1) for s in shells)
    execute("private _profile = {" + adapt(profile) + "};private _worn = \"\";" + """
        {
            _x params ["_shell", "_set"];
            _worn = _shell;
            [([_patient, configNull] call _profile) isEqualTo _set, _shell + " got the straps of other clothes"] call _check;
        } forEach [%s];
        _worn = "";
        [([_patient, configNull] call _profile) isEqualTo 3, "a uniform got the straps of an HPMK"] call _check;
    """ % expected)


def test_patch_note():
    line = "The tape on the HPMK's TCCC card now shows the triage color set in the medical menu"
    assert "* " + line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    # Check the published notes even after next-update-discord.txt rolls over.
    notes = ROOT / "docs/patch-notes"
    assert "• " + line in (notes / "1.5.0-b455-full.txt").read_text(encoding="utf-8").splitlines()
    summary = "* Added a TCCC card to the HPMK with tape matching the casualty’s triage colour"
    assert summary in (notes / "1.5.0-discord-1.txt").read_text(encoding="utf-8").splitlines()
