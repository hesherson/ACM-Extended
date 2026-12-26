"""Options, texts and help pages (B451).

* Every option of the mod is read by something. An option that nothing reads looks as if it worked and does nothing.
* The names of options, menu entries and items inside texts exist.
* The real scripts, in SQF-VM: a set that was just spiked or built is the marked one, a held bag's line is the
  watching player's own option, and the hints of the intubation window name the step the medic is at.

The scan also prints what is set at start or broadcast and read by nothing (pytest -s). That is a list to look
through, not a failure.
"""
from collections import defaultdict
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pytest
from test_b451_names_never_set import COMMENT, component, sources

ROOT = Path(__file__).resolve().parents[3]
ADDONS = ROOT / "addons"
F = ADDONS / "acm_extended/functions"
TYPES = "CHECKBOX|LIST|SLIDER|COLOR|EDITBOX|TIME"

# An option that no script of ours reads, and why that is right. Keep this short.
KNOWN = {
    "acme_sked_vehicleLitterClasses": "its own script gets the value, at start and at each change (acme_sked_fnc_vehicleLitterKinds)",
}


def expand(name, files):
    """The text of a file without comments, with the names behind GVAR and its relatives written out."""
    own = component(name, files)
    text = COMMENT.sub("", files[name])
    text = re.sub(r"\b(?:QQ|Q)GVAR\((\w+)\)", rf'"ACM_{own}_\1"', text)
    text = re.sub(r"\b(?:QQ|Q)EGVAR\((\w+),\s*(\w+)\)", r'"ACM_\1_\2"', text)
    text = re.sub(r"\bQACEGVAR\((\w+),\s*(\w+)\)", r'"ace_\1_\2"', text)
    text = re.sub(r"\bACEGVAR\((\w+),\s*(\w+)\)", r"ace_\1_\2", text)
    text = re.sub(r"(?<![A-Z])GVAR\((\w+)\)", rf"ACM_{own}_\1", text)
    return re.sub(r"(?<![A-Z])EGVAR\((\w+),\s*(\w+)\)", r"ACM_\1_\2", text)


def options(texts):
    """{name: file} of every registered option. A name made by format keeps its %1 (acme_sked_offset%1)."""
    found = {}
    for name, text in texts.items():
        if "CBA_fnc_addSetting" not in text:
            continue
        kinds = 0
        for hit in re.finditer(rf'"({TYPES})"', text):
            before = text[:hit.start()]
            kinds += 1
            plain = re.search(r'"(\w+)"\s*,\s*$', before)
            made = re.search(r'format\s*\[\s*"([^"]+)"\s*,\s*(?:"(\w+)"\s*,\s*)?\w+\s*\]\s*,\s*$', before)
            looped = re.search(r"\[\s*_name\s*,\s*$", before)
            if plain:
                found[plain[1]] = name
            elif made:
                found[made[1].replace("%1", made[2]).replace("%2", "%1") if made[2] else made[1]] = name
            elif looped:
                rows = re.search(r"forEach\s*\[(.*?)\]\s*;", text[hit.end():], re.S)
                for row in re.findall(r'\[\s*"(ACME_\w+)"', rows[1]):
                    found[row] = name
            else:
                raise AssertionError(f"{name}: an option whose name this test cannot find: {before[-120:]!r}")
        assert kinds, name
    return found


def readers(texts, wanted):
    """{name in small letters: files that read it}. Setting, publishing and registering are not reading."""
    out = defaultdict(set)
    small = {name.lower(): name for name in wanted if "%" not in name}
    made = {name.lower().split("%")[0]: name.lower() for name in wanted if "%" in name}
    for name, text in texts.items():
        text = re.sub(rf'"\w+"(\s*,\s*"(?:{TYPES})")', r'""\1', text)
        text = re.sub(r'format\s*\[\s*"[^"]+"([^\]]*\]\s*,\s*"(?:%s)")' % TYPES, r'format [""\1', text)
        text = re.sub(r'\b(setVariable\s*\[|publicVariable|isNil|isNil\s*\{)\s*"\w+"', r"\1", text)
        if "CBA_fnc_addSetting" in text:  # the rows of a loop that registers options
            text = re.sub(r'\[\s*"ACME_\w+"\s*,\s*"[^"]*"\s*,\s*[\d.]+\s*,', "[", text)
        for hit in re.finditer(r"\b(?:ACME?|acme|ace)_\w+(\s*=(?!=))?", text, re.I):
            word = hit[0].split("=")[0].strip().lower()
            if hit[1]:
                continue
            if word in small:
                out[word].add(name)
            for prefix, whole in made.items():
                if word.startswith(prefix):
                    out[whole].add(name)
    return out


def unread(files):
    texts = {name: expand(name, files) for name in files}
    known = options(texts)
    seen = readers(texts, known)
    # ace_...: options of ACE itself which this mod registers again with another default. ACE reads them.
    return known, {name: where for name, where in known.items()
                   if not name.startswith("ace_") and not seen.get(name.lower())}


@pytest.fixture(scope="module")
def files():
    return sources()


# ---------------------------------------------------------------- options

def test_every_option_is_read_by_something(files):
    known, silent = unread(files)
    assert len(known) > 300
    assert {name: where for name, where in silent.items() if name not in KNOWN} == {}, "options that do nothing"
    assert set(KNOWN) <= set(silent), "an exception that is no longer one"


def test_an_exception_is_handed_on_by_its_own_script(files):
    text = expand("acme_sked_ace/XEH_preInit.sqf", files)
    entry = text[text.index('"acme_sked_vehicleLitterClasses"'):]
    entry = entry[:entry.index("CBA_fnc_addSetting")]
    assert "[_value] call acme_sked_fnc_vehicleLitterKinds" in entry


@pytest.mark.parametrize("name", ["ACME_hang_useRope", "ACM_airway_enable", "acme_sked_offset%1"])
def test_an_option_whose_last_reader_goes_is_found(files, name):
    changed = {}
    for path, text in files.items():
        if path.endswith(("XEH_preInit.sqf", "XEH_settings.hpp")):
            changed[path] = text
        else:
            stem = name.split("%")[0]
            text = re.sub(re.escape(stem), "gone_", text, flags=re.I)
            if name.startswith("ACM_airway"):
                text = re.sub(r"GVAR\(enable\)|EGVAR\(airway,\s*enable\)", "GVAR(gone)", text)
            changed[path] = text
    assert name in unread(files)[0]
    assert name not in unread(files)[1]
    assert name in unread(changed)[1]


def test_setting_or_publishing_an_option_is_not_reading_it(files):
    extra = dict(files)
    extra["acm_extended/XEH_settings.hpp"] += '''
["ACME_test_nobody","CHECKBOX",["A","B"],["C","D"],true,1,{}] call CBA_fnc_addSetting;'''
    extra["acm_extended/functions/fn_test_nobody.sqf"] = '''
ACME_test_nobody = true; publicVariable "ACME_test_nobody"; // ACME_test_nobody
missionNamespace setVariable ["ACME_test_nobody", false, true];
if (isNil "ACME_test_nobody") then {ACME_test_nobody = true;};'''
    assert "ACME_test_nobody" in unread(extra)[1]
    extra["acm_extended/functions/fn_test_nobody.sqf"] += "if (ACME_test_nobody) then {};"
    assert "ACME_test_nobody" not in unread(extra)[1]


def test_list_of_start_values_and_broadcasts_nobody_reads(files):
    """Printed, not judged: such a value may be meant for a mission or for a person who looks at it."""
    texts = {name: expand(name, files) for name in files}
    start, sent = {}, {}
    for name, text in texts.items():
        if re.search(r"fn_init\w*\.sqf$", name):
            for word in re.findall(r"^\s*(ACME_\w+)\s*=(?!=)", text, re.M):
                start[word] = name
        for word in re.findall(r'setVariable\s*\[\s*"((?:ACME?|acme)_\w+)"\s*,[^;]*?,\s*true\s*\]', text):
            sent[word] = name
        for word in re.findall(r'publicVariable\s*"(\w+)"', text):
            sent[word] = name
    # (fn_clinicalFields.sqf only lists the names that are saved with a casualty: that is not a use of the value)
    seen = readers({name: text for name, text in texts.items() if not name.endswith("fn_clinicalFields.sqf")}, list(start) + list(sent))
    for title, names in (("set at start", start), ("broadcast", sent)):
        quiet = sorted(name for name in names if not seen.get(name.lower()))
        print(f"\n{len(quiet)} values {title} and read by nothing:")
        for name in quiet:
            print("  ", name, names[name])
    assert start and sent


# ---------------------------------------------------------------- the texts of the options

def english():
    out = {}
    for path in ADDONS.glob("*/stringtable.xml"):
        for key in ET.parse(path).getroot().iter("Key"):
            word = key.find("English") if key.find("English") is not None else key.find("Original")
            out[key.get("ID")] = (word.text or "") if word is not None else ""
    return out


@pytest.fixture(scope="module")
def titles(files):
    """{option: (title, explanation)} in English, for the options of this mod with a plain name."""
    words, out = {key.lower(): word for key, word in english().items()}, {}
    for name, text in files.items():
        if "CBA_fnc_addSetting" not in text:
            continue
        own = component(name, files)
        text = expand(name, files)
        text = re.sub(r"\bL?LSTRING\((\w+)\)", lambda m: '"%s"' % words[f"str_acm_{own}_{m[1]}".lower()].replace('"', "'"), text)
        for hit in re.finditer(rf'"(\w+)"\s*,\s*"(?:{TYPES})"\s*,\s*\[\s*"((?:[^"]|"")*)"\s*,\s*"((?:[^"]|"")*)"', text):
            out[hit[1]] = (hit[2], hit[3])
    assert len(out) > 250, len(out)
    return out


def test_no_two_options_have_the_same_title(titles):
    where = defaultdict(list)
    for name, (title, _) in titles.items():
        where[title].append(name)
    assert {title: names for title, names in where.items() if len(names) > 1} == {}


@pytest.mark.parametrize("name, mention, other", [
    ("ACME_allowThoracostomy", "Thoracostomy: Required Training", "ACM_breathing_allowThoracostomy"),
    ("ACME_allowNCD", "Needle Decompression: Required Training", "ACM_breathing_allowNCD"),
])
def test_a_text_names_the_other_option_by_its_title(titles, name, mention, other):
    assert mention in titles[name][1]
    assert mention in [title for title, _ in titles.values()], titles.get(other)


def test_hardcore_options_named_in_texts_exist(titles):
    real = {title for title, _ in titles.values() if title.startswith("[HARDCORE]")}
    assert len(real) > 10
    for name, (_, text) in titles.items():
        for rest in re.findall(r"(?<!^)\[HARDCORE\] (.*)", text):  # at the start it is only a mark
            assert any(rest.startswith(title.split("] ")[1]) for title in real), (name, rest[:60])


def test_no_misspelled_separated():
    for path in ADDONS.glob("*/stringtable.xml"):
        assert "seperated" not in path.read_text(encoding="utf-8-sig").lower(), path


# ---------------------------------------------------------------- SQF-VM

def run(code):
    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required")
    # from a file: a whole settings file is too long for a command line
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "run.sqf"
        path.write_text(code + '\ndiag_log "RAN_TO_THE_END";', encoding="utf-8")
        done = subprocess.run([vm, "--automated", "--suppress-welcome", "--no-execute-print", "--no-work-print", "--input-sqf",
                               str(path)], capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
    out = done.stdout + done.stderr
    assert "[ERR]" not in out and "[FAT]" not in out and "RAN_TO_THE_END" in out, out[-4000:]
    return out


def script(name):
    return (F / f"fn_{name}.sqf").read_text(encoding="utf-8-sig")


def cut(text, start, end):
    """The part of a real script from start to the end of the text end."""
    assert text.count(start) == 1, (text.count(start), start)
    rest = text[text.index(start):]
    return rest[:rest.index(end) + len(end)]


@pytest.fixture(scope="module")
def registered():
    """What XEH_settings.hpp hands to CBA: {name: [type, title, explanation, category, value, scope]}."""
    text = (ADDONS / "acm_extended/XEH_settings.hpp").read_text(encoding="utf-8-sig")
    out = run("CBA_fnc_addSetting = {params ['_n','_t','_x','_c','_v','_s']; _x = [_x] call {params ['_y']; if (_y isEqualType []) then {_y} else {[_y,'']}};"
              "diag_log (['OPTION',_n,_t,_x select 0,_x select 1,str _c,str _v,str _s] joinString '~');};\n" + text)
    found = {}
    for line in re.findall(r"OPTION~(.*)", out):
        name, *rest = line.rstrip('"').split("~")
        found[name] = rest
    assert len(found) > 60, len(found)
    return found


def test_the_step_hints_have_an_option_which_starts_on_and_is_personal(registered):
    # (B452: on for a new player; it started off in B451)
    kind, title, text, category, value, scope = registered["ACME_ui_helpText"]
    assert (kind, value, scope) == ("CHECKBOX", "true", "2")
    assert "Turn it off" in text
    assert title == "Show step hints in procedure windows"
    assert "ACME: Interface" in category and text


def test_removed_options_stay_removed(registered):
    for name in ("ACME_darkness_adaptRelief", "ACME_darkness_constrictTau", "ACME_darkness_dilateTau", "ACME_laryngo_attemptLimit"):
        assert name not in registered


def test_each_blood_slider_says_what_it_does(registered):
    sliders = [name for name in registered if re.match(r"ACME_(persistentCooler\dHours|blood\w+(Hours|Days))$", name)]
    assert len(sliders) == 7
    texts = [registered[name][2] for name in sliders]
    assert len(set(texts)) == 7
    assert all(text.endswith(" Server setting. Restart the mission after editing.") for text in texts)


def test_the_numbers_in_the_hardcore_texts_are_the_ones_the_script_sets(titles):
    base = "\n".join(script(name) for name in (
        "initPressureAndAuscultationConfig", "initNrbRuntime", "initTbiProgressionConfig", "initFlightPhysiologyConfig",
        "initBlastLungConfig", "initJunctionalConfig", "initChestSealProcedureRuntime"))
    names = ("ACME_DP_treatTimeMult", "ACME_nrb_flowLPM", "ACME_tbi_compBudgetSeconds", "ACME_flightG_maxResistDrop",
             "ACME_blastLung_ardsEnterSev", "ACME_blastLung_ardsEnterSecs", "ACME_junctionalBleedNorm")
    real = script("applyHardcore")
    start = "".join(f"{name} = {re.search(rf'^ *{name} *= *([0-9.]+)', base, re.M)[1]};" for name in names if name != "ACME_junctionalBleedNorm")
    others = set(re.findall(r"^ +ACME_hcBase_\w+ += (ACME_\w+);", real, re.M)) - set(names)
    start += "".join(f"{name} = 1;" for name in sorted(others)) + "ACME_junctionalBleedNorm = 0.1; ACME_hcReady = true;"
    options_ = sorted(set(re.findall(r'"(ACME_hc_\w+)"', real)))
    show = "diag_log ([%s] joinString '~');" % ",".join(["'%s'"] + [f"str {name}" for name in names])
    out = run(f"ACME_fnc_x = {{{real}}};{start}[] call ACME_fnc_x;" + show % "OFF"
              + "".join(f"{name} = true;" for name in options_) + "[] call ACME_fnc_x;[] call ACME_fnc_x;" + show % "ON"
              + "".join(f"{name} = false;" for name in options_) + "[] call ACME_fnc_x;" + show % "AGAIN")
    def values(tag):
        return dict(zip(names, map(float, re.search(rf"\b{tag}~([-\d.e~]+)", out)[1].split("~"))))
    off, on = values("OFF"), values("ON")
    assert values("AGAIN") == off
    text = {name: titles[name][1] for name in options_ if name in titles}
    def has(name, *parts):
        for part in parts:
            assert part in text[name], (name, part)
    n = "{:g}".format
    has("ACME_hc_dp", f"{n(on[names[0]])} times", f"{n(off[names[0]])} times")
    has("ACME_hc_nrb", f"{n(on[names[1]])} L/min instead of {n(off[names[1]])}")
    has("ACME_hc_tbi", f"{n(on[names[2]] / 60)} minutes instead of {n(off[names[2]] / 60)}")
    has("ACME_hc_flight", "about 40% more")
    assert 1.35 < on[names[3]] / off[names[3]] < 1.45
    has("ACME_hc_blastLung", f"{n(round(on[names[4]] * 100))}% instead of {n(round(off[names[4]] * 100))}%",
        f"{n(on[names[5]])} seconds instead of {n(off[names[5]])}")
    has("ACME_hc_junc", "half again as fast")
    assert 1.45 < on[names[6]] / off[names[6]] < 1.55


# ---------------------------------------------------------------- the new set is the marked one (menus-1)

LIST = {
    r"lbClear _ctrlSetsList;": "_rows = []; _cur = -1;",
    r"_ctrlSetsList lbAdd ([^;]+);": r"_rows pushBack [\1,''];",
    r"_ctrlSetsList lbSetData \[_i, ([^\]]+)\];": r"(_rows select _i) set [1,\1];",
    r"_ctrlSetsList lbSet(?:Tooltip|PictureRight|Picture|Color) \[(?:[^\[\]]|\[[^\]]*\])*\];": "",
    r"_ctrlSetsList lbSetCurSel _restore;": "_cur = _restore;",
    r"lbCurSel _ctrlSetsList": "_cur",
    r"_ctrlSetsList lbData _oldSel": "((_rows select _oldSel) select 1)",
    r"lbSize _ctrlSetsList": "count _rows",
}


def sets(steps):
    """Runs the real rebuild of the prepared sets list. _show is what the list has to show, _marked what is marked."""
    part = cut(script("updateTransfusionControls"), "    private _wantSig = str _shown;",
               'uiNamespace setVariable ["ACME_preparedRowSig", _wantSig];\n    };')
    for old, new in LIST.items():
        assert re.search(old, part), old
        part = re.sub(old, new, part)
    assert "_ctrlSetsList" not in part
    run("""
        private _rows = []; private _cur = -1; private _display = profileNamespace; private _selectingPiggyback = false;
        uiNamespace setVariable ["ACME_preparedRowSig", ""];
        ACME_fnc_transfusionCardWindow = {""" + script("transfusionCardWindow") + """};
        private _offset = {_display getVariable ["ACME_txCardOffset_86145", 0]};
        private _marked = {if (_cur < 0) then {""} else {(_rows select _cur) select 1}};
        private _set = {["set:" + str _this, "Set " + str _this, false, "", ""]};
        private _show = {private _shown = _this;""" + part + """};
        private _check = {if !(_this select 0) then {diag_log ("[ERR] " + (_this select 1) + " " + str [call _marked, call _offset, _rows]);};};
    """ + steps)


def test_the_only_set_is_marked():
    sets("""
        _display setVariable ["ACME_txSelectSetId", "set:1"];
        [1 call _set] call _show;
        [call _marked == "set:1", "not marked"] call _check;
        [(_display getVariable "ACME_txSelectSetId") == "", "the wish is still open"] call _check;
    """)


def test_a_new_set_is_marked_and_in_view_although_an_older_one_was_marked():
    sets("""
        ([1,2,3,4,5,6] apply {_x call _set}) call _show; _cur = 1;
        _display setVariable ["ACME_txSelectSetId", "set:7"];
        ([1,2,3,4,5,6,7] apply {_x call _set}) call _show;
        [call _marked == "set:7", "the older set is still marked"] call _check;
        private _first = call _offset;
        [_first == 2, "the new card is not in view"] call _check;
        // the medic picks another one: the next rebuild leaves that alone
        _cur = 3;
        ([1,2,3,4,5,6,7,8] apply {_x call _set}) call _show;
        [call _marked == "set:4", "the pick was moved"] call _check;
    """)


def test_a_new_set_that_is_not_in_the_list_yet_is_marked_when_it_comes():
    sets("""
        ([1,2] apply {_x call _set}) call _show; _cur = 0;
        _display setVariable ["ACME_txSelectSetId", "set:3"];
        ([1] apply {_x call _set}) call _show;
        [call _marked == "set:1", "marked something else"] call _check;
        ([1,2,3] apply {_x call _set}) call _show;
        [call _marked == "set:3", "the late set is not marked"] call _check;
    """)


def test_without_a_new_set_the_list_keeps_what_was_marked():
    sets("""
        _display setVariable ["ACME_txSelectSetId", ""];
        ([1,2,3] apply {_x call _set}) call _show;
        [call _marked == "set:1", "the first is not marked"] call _check;
        _cur = 2;
        ([1,2,3,4] apply {_x call _set}) call _show;
        [call _marked == "set:3", "the mark moved"] call _check;
    """)


def test_a_click_on_a_set_beats_the_new_one():
    part = cut(script("transfusionCardSelect"), "if (_idc == 86145) then {", "};")
    for idc, left in ((86145, ""), (86127, "set:9")):
        run(f"""private _display = profileNamespace; private _identity = ["set","set:2"]; private _idc = {idc};
            _display setVariable ["ACME_txSelectSetId", "set:9"];
            {part}
            if ((_display getVariable "ACME_txSelectSetId") != "{left}") then {{diag_log "[ERR] wrong";}};""")


@pytest.mark.parametrize("closed", ["false", "true"])
def test_spiking_names_the_new_set_before_its_list_opens(closed):
    part = cut(script("transfusionSpikeOrAdd"), 'uiNamespace setVariable ["ACME_preparedRowSig", "__force__"];',
               "[true] call ACME_fnc_togglePreparedSets;")
    part = part.replace("isNull (findDisplay 86000)", "_closed").replace("(findDisplay 86000)", "_display")
    run(f"""private _display = profileNamespace; private _closed = {closed}; private _id = "set:new"; private _seen = "";
        _display setVariable ["ACME_txSelectSetId", ""];
        ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory = {{}};
        ACME_fnc_togglePreparedSets = {{_seen = _display getVariable "ACME_txSelectSetId";}};
        {part}
        if (_seen != (["set:new",""] select _closed)) then {{diag_log ("[ERR] " + _seen);}};""")


@pytest.mark.parametrize("success, wanted", [("true", "set:new"), ("false", "")])
def test_a_built_y_set_is_named_and_a_refused_one_is_not(success, wanted):
    text = script("transfusionYTubing")
    part = cut(text, '    if (_success) then {\n        uiNamespace setVariable ["ACME_usedRowSig"',
               "    } else {\n        call ACME_fnc_updateTransfusionControls;\n    };")
    assert text.index("_success = true;") < text.index("_builtId = _id;")
    part = part.replace("(findDisplay 86000)", "_display").replace("call ace_common_fnc_displayTextStructured", "call {}")
    run(f"""private _display = profileNamespace; private _medic = 0; private _success = {success}; private _builtId = "set:new";
        _display setVariable ["ACME_txSelectSetId", ""];
        ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory = {{}}; ACME_fnc_togglePreparedSets = {{}};
        ACME_fnc_updateTransfusionControls = {{}};
        {part}
        if ((_display getVariable "ACME_txSelectSetId") != "{wanted}") then {{diag_log "[ERR] wrong set named";}};""")


# ---------------------------------------------------------------- the line of a held bag (teaching-3)

@pytest.mark.parametrize("packet, own, drawn", [("true", "false", 0), ("false", "true", 1), ("true", "true", 1)])
def test_the_line_of_a_bag_another_medic_holds_is_the_watchers_own_option(packet, own, drawn):
    from test_hang_bag_observers import execute
    execute(f"""
        ACME_hang_useRope = {own};
        _data set [12, {packet}];
        call _show;
        [({{_x isEqualTo "rope"}} count _created) == {drawn}, "the line does not follow the watcher's option"] call _check;
        [count _created == {3 + drawn}, "the bag itself is missing"] call _check;
    """)


@pytest.mark.parametrize("name", ["hangBagActivate", "hangBagSecond"])
def test_the_holder_does_not_decide_for_the_others(name):
    part = cut(script(name), "private _visualData = [", "];\n" if name == "hangBagSecond" else "true,_part,_line];")
    known = set(re.findall(r"\b_\w+", part)) - {"_visualData"}
    out = run("ACME_hang_useRope = false;" + "".join(f"private {word} = 0;" for word in sorted(known)) + part
              + "diag_log ('SLOT ' + str (_visualData select 12));")
    assert "SLOT true" in out


# ---------------------------------------------------------------- the hints of the intubation window (teaching-5)

def hint(state, cuff="false", feeding="false", ready="false"):
    part = cut(script("laryngoTick"), "private _instr = switch (_state) do {", 'default { "" };\n};')
    tail = script("laryngoTick").split(part)[1]
    line = re.search(r"^if \(_state != .cuff.[^\n]*", tail, re.M)[0].replace("(_dlg displayCtrl 87810) ctrlSetText _instr", "_line = _instr")
    part = part.replace("!isNull _cuffPatient", "true")
    out = run(f"""uiNamespace setVariable ["ACME_laryngo_patient", profileNamespace]; private _state = "{state}"; private _line = "KEPT";
        profileNamespace setVariable ["ACME_ETT_CuffInflated", {cuff}];
        uiNamespace setVariable ["ACME_laryngo_cuffGrab", {feeding}]; uiNamespace setVariable ["ACME_laryngo_fulcOK", {ready}];
        {part}
        {line}
        diag_log ("LINE " + _line);""")
    return re.search(r"LINE (.*)", out)[1]


def test_the_cuff_step_has_its_hint():
    assert "hold left mouse on the pilot balloon" in hint("cuff")
    assert "hold right mouse to let the cuff down" in hint("cuff", cuff="true")
    assert hint("cuff", feeding="true").startswith("KEPT")  # the percent of fn_laryngoCuff stays


def test_every_step_of_an_intubation_has_a_different_hint():
    steps = [hint(state) for state in ("idle", "scopeHeld", "inserted", "lifting", "held", "seated", "cuff", "collar", "complete", "migrated")]
    steps.append(hint("held", ready="true"))
    assert len(set(steps)) == 11 and not any(line.startswith("KEPT") for line in steps)


# ---------------------------------------------------------------- item texts and the field manual (teaching-6, 8)

def menu_words(files):
    """Everything a player can read as a name: display names, button texts and the English of the stringtables."""
    words = {word for key, word in english().items() if not key.startswith("STR_ACME_Manual_")}
    for text in files.values():
        words.update(re.findall(r'"((?:[^"\n]|"")+)"', COMMENT.sub("", text)))
    return words


def block(text, start):
    """The body of the class whose name is at start, to its closing bracket. Brackets inside quotes do not count."""
    level = 0
    for hit in re.finditer(r'"(?:[^"\n]|"")*"|[{}]', text[start:]):
        level += {"{": 1, "}": -1}.get(hit[0], 0)
        if hit[0] == "}" and level == 0:
            return text[start:start + hit.end()]
    raise AssertionError("no end: " + text[start:start + 60])


def names_in(text, own):
    """The display names in a piece of config, those of the stringtables in English."""
    words = {key.lower(): word for key, word in english().items()}
    out = set(re.findall(r'displayName\s*=\s*"([^"]*)"', text))
    for part in re.findall(r"displayName\s*=\s*CSTRING\((\w+)\)", text):
        out.add(words.get(f"str_acm_{own}_{part}".lower(), ""))
    for addon, part in re.findall(r"displayName\s*=\s*ECSTRING\((\w+),\s*(\w+)\)", text):
        out.add(words.get(f"str_acm_{addon}_{part}".lower(), ""))
    return out - {""}


@pytest.fixture(scope="module")
def self_menu(files):
    """{title of a group of ACME Functions: the entries in it}, from the configs and from the scripts that add some."""
    found, title = defaultdict(set), {}
    for name, text in files.items():
        text = COMMENT.sub("", text)
        for hit in re.finditer(r"class (ACME_Cat_\w+)\s*\{", text):
            body = block(text, hit.start())
            own = re.match(r'[^{]*\{\s*displayName\s*=\s*"([^"]*)"', body)
            if own:
                title[hit[1]] = own[1]
            found[hit[1]] |= names_in(body, component(name, files))
        for group in set(re.findall(r'"ACE_SelfActions"\s*,\s*"ACM_Equipment"\s*,\s*"(ACME_Cat_\w+)"', text)):
            found[group] |= set(re.findall(r'=\s*\["\w+",\s*"([^"]+)",', text))
    assert set(found) == set(title)
    return {title[group]: names - {title[group]} for group, names in found.items()}


@pytest.fixture(scope="module")
def medical_menu(files):
    """The entries of the medical menu."""
    out = set()
    for name, text in files.items():
        if re.search(r"TreatmentActions\.hpp$|Treatment_Actions\.hpp$", name):
            out |= names_in(COMMENT.sub("", text), component(name, files))
    text = COMMENT.sub("", files["acm_extended/config.cpp"])
    return out | names_in(block(text, text.index("class ace_medical_treatment_actions")), "acm_extended")


def paths(said):
    """[(group, entry)] of a text like "ACME Functions > Group: Entry, Entry or Entry. More text." """
    out = []
    for group, entries in re.findall(r"ACME Functions > ([^>:.]+?)(?:: | > )([^.]+)\.", said):
        out += [(group, entry) for entry in re.split(r",? or |, ", entries)]
    return out


def test_an_item_text_names_a_path_that_exists(files, self_menu):
    said = {}
    for name, text in files.items():
        if name.endswith((".cpp", ".hpp")):
            for hit in re.finditer(r'descriptionShort = "([^"]*ACME Functions[^"]*)"', COMMENT.sub("", text)):
                said[hit[1]] = name
    # SKED, SKED bag, folded Talon, Talon bag, ventilator, Tempus Pro, Tempus LS
    assert len(said) >= 7, said
    for text, name in said.items():
        assert paths(text), (name, text)
        for group, entry in paths(text):
            assert entry in self_menu.get(group, ()), (name, group, entry)


def test_a_wrong_path_in_an_item_text_is_noticed(self_menu):
    for text, good in (("Self-interact > ACME Functions > Litters and Transport: Lay Out SKED. Then drag it.", True),
                       ("Self-interact > ACME Functions > Monitors and Devices: Lay Out SKED.", False),
                       ("Self-interact > ACME Functions > Litters and Transport: Lay Out SKED or Unroll It.", False)):
        assert all(entry in self_menu.get(group, ()) for group, entry in paths(text)) == good, text


def test_no_text_sends_a_player_to_the_old_equipment_menu(files):
    for name, text in files.items():
        assert "Equipment in the self-interaction menu" not in text, name


KEYS = {"Page Up", "Page Down", "Right click", "right click", "Mouse wheel", "mouse wheel", "Middle click", "middle click", "F",
        "Shift + Ctrl + F", "Esc", "Ctrl", "W", "S", "Up arrow", "Down arrow"}
OTHER = {"Medical menu"}  # ACE's own


@pytest.fixture(scope="module")
def manual():
    text = (ADDONS / "acm_extended/CfgHints.hpp").read_text(encoding="utf-8")
    words = english()
    pages = {}
    for name, body in re.findall(r"^        class (\w+) \{(.*?)^        \};", text, re.M | re.S):
        fields = dict(re.findall(r'(\w+) = "([^"]*)";', body))
        pages[name] = {key: words[value[1:]] if value.startswith("$") else value for key, value in fields.items()}
    return pages


def test_the_field_manual_pages_are_complete(manual):
    config = (ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8-sig")
    assert config.count('#include "CfgHints.hpp"') == 1
    assert 8 <= len(manual) <= 10
    for name, page in manual.items():
        assert page["displayName"] and page["description"], name
        assert len(page["description"]) < 1000, name
        for word in (page["description"], page["tip"], page["displayName"]):
            # the game fills %1 to %4 and nothing else; any other percent sign with a number would vanish
            assert set(re.findall(r"%(\d+)", word)) <= {"1", "2", "3", "4"}, name
            assert re.sub(r"%\d", "", word).count("%") == 0, name
            assert word.count("%3") == word.count("%4"), name
            tags = re.sub(r"<br/>", "", word)
            assert "<" not in tags and ">" not in tags, name  # structured text: a loose < or > eats what follows
            ET.fromstring("<t>" + word.replace("%", "") + "</t>")


def test_pictures_of_the_field_manual_exist(manual):
    for name, page in manual.items():
        if page.get("image"):
            assert (ADDONS / page["image"].lstrip("\\").replace("\\", "/").replace("//", "/")).is_file(), page["image"]


def test_every_name_in_the_field_manual_is_a_key_or_a_real_entry(files, manual):
    words = menu_words(files)
    missing = []
    for name, page in manual.items():
        for said in re.findall(r"%3(.*?)%4", page["description"] + page["tip"]):
            said = said.replace("&gt;", ">")
            if said not in KEYS | OTHER and said not in words:
                missing.append((name, said))
    assert missing == []


def test_the_menu_groups_of_the_field_manual_exist(self_menu, manual):
    assert set(self_menu) == {"Medications", "Blood and IV", "Monitors and Devices", "Litters and Transport", "CBRN", "General"}
    for group in self_menu:
        assert group in manual["WhereThings"]["description"], group


# where the player is sent on each page, in the self-interaction menu and in the medical menu
SELF = {
    "Ventilator": ("Monitors and Devices", ["Open Ventilator"]),
    "Monitors": ("Monitors and Devices", ["Tempus Pro", "Tempus LS", "AED", "View Monitor"]),
    "Blood": ("Blood and IV", ["Open Blood Cooler", "Set Down Blood Cooler"]),
    "Litters": ("Litters and Transport", ["Lay Out SKED", "Place Folded Talon II", "Litter Team", "Lift Litter"]),
}
MEDICAL = {
    "IVAccess": ["Establish IV", "Establish EJ IV"],
    "HangBag": ["Transfuse Fluids"],
    "Intubation": ["Intubate (Endotracheal)", "Open Airway View"],
    "Ventilator": ["Connect Airway > Ventilator", "Connect CPAP Mask", "Replace Ventilator Battery"],
    "Chest": ["Apply Chest Seal", "Perform NCD (NAR SPEAR)", "Perform Thoracostomy"],
    "Blood": ["Transfuse Fluids"],
}


def plain(page):
    return re.sub(r"%[34]", "", page["description"] + " " + page["tip"]).replace("&gt;", ">")


@pytest.mark.parametrize("page", SELF)
def test_a_manual_page_sends_the_player_to_the_right_group(self_menu, manual, page):
    group, entries = SELF[page]
    said = plain(manual[page])
    assert "ACME Functions, " + group in said
    for entry in entries:
        assert entry in said and entry in self_menu[group], entry


@pytest.mark.parametrize("page", MEDICAL)
def test_a_manual_page_names_the_entries_of_the_medical_menu(medical_menu, manual, page):
    for entry in MEDICAL[page]:
        assert entry in plain(manual[page]) and entry in medical_menu, entry


def test_the_litter_page_tells_a_sked_team_from_a_talon_team(files, manual):
    """A Talon has no free handles to take and nothing to lift by the menu; at the sides a SKED goes up by itself."""
    talon = files["acme_sked_ace/Talon.hpp"]
    assert 'class acme_sked_takeHandle: acme_sked_takeHandle {condition = "false";};' in talon
    assert "acme_sked_fnc_srvLift" in files["acme_sked_ace/functions/fn_srvTakeSide.sqf"]
    said = plain(manual["Litters"])
    sked, both = said[said.index("Carry a SKED"):said.index("Carry a Talon")], said[said.index("Carry a Talon"):]
    assert "goes up by itself" in sked and "Grab Nearest Free Handle" in sked and "Lift Litter" in sked
    assert "Drag from Head" in both and "Join Carry at Free End" in both and "Lift Litter" not in both


# ---------------------------------------------------------------- README

def test_the_readme_names_options_that_exist(titles):
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    known = {title for title, _ in titles.values()}
    for title in ("Show step hints in procedure windows", "Real-time blood storage", "Use Custom List"):
        assert title in text and title in known, title
    code = re.search(r"```cpp\r?\n(.*?)```", text, re.S)[1]
    init = re.search(r'init = "((?:[^"]|"")*)"', code)[1].replace('""', '"')
    out = run("ACM_mission_fnc_createCustomBloodTypeList = {diag_log ('LIST ' + str _this);};" + init)
    assert re.search(r'LIST \[\["+7656119\d{10}"+,1\],\["+7656119\d{10}"+,2\]\]', out), out
