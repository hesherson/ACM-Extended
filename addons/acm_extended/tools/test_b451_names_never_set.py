"""A name that is read by itself but set nowhere is nil in the game: the script stops there with an error.

It happens when an option is removed and one script still reads it, perhaps written with other capitals (SQF does not care).
"""
from collections import defaultdict
from pathlib import Path
import re

ADDONS = Path(__file__).resolve().parents[2]
COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
NAME = r"(?:ACME?|acme)_\w+"


def sources():
    out = {}
    for path in ADDONS.rglob("*"):
        parts = path.relative_to(ADDONS).parts
        if path.suffix in (".sqf", ".hpp", ".cpp", ".inc") and "tools" not in parts and not any(part.endswith(".VR") for part in parts):
            out["/".join(parts)] = path.read_text(encoding="utf-8-sig", errors="replace")
    return out


def component(name, files):
    """The addon whose GVAR this script uses: the one it includes, else its own."""
    seen = re.search(r'#include\s+"\\x\\ACM\\addons\\(\w+)\\script_component\.hpp"', files[name], re.I)
    folder = seen[1] if seen else name.split("/")[0]
    own = re.search(r"#define\s+COMPONENT\s+(\w+)", files.get(folder + "/script_component.hpp", ""))
    return own[1] if own else folder


def never_set(files):
    reads, known = defaultdict(set), set()
    for name, text in files.items():
        known.update(word.lower() for word in re.findall(r"#define\s+(\w+)", text))
        own = component(name, files)
        text = COMMENT.sub("", text)
        text = re.sub(r"\b(?:QQ|Q)GVAR\((\w+)\)", rf'"ACM_{own}_\1"', text)
        text = re.sub(r"\b(?:QQ|Q)EGVAR\((\w+),\s*(\w+)\)", r'"ACM_\1_\2"', text)
        text = re.sub(r"(?<![A-Z])GVAR\((\w+)\)", rf"ACM_{own}_\1", text)
        text = re.sub(r"(?<![A-Z])EGVAR\((\w+),\s*(\w+)\)", r"ACM_\1_\2", text)
        # a name in quotes: an option, a setVariable or publicVariable, an isNil
        known.update(word.lower() for word in re.findall(rf"[\"']({NAME})[\"']", text))
        # code in quotes (conditions in the config, options' scripts) counts, other text does not
        text = re.sub(r'"[^"\n]*"', lambda m: m[0] if re.search(rf"{NAME}\s*(=|call|select)|\bcall\b", m[0]) else '""', text)
        text = re.sub(r"'[^'\n]*'", "''", text) if name.endswith(".sqf") else text
        for found in re.finditer(rf"\b({NAME})\b(\s*=(?!=))?", text):
            word = found[1].lower()
            if "_fnc_" in word:
                continue
            if found[2]:
                known.add(word)
            elif name.endswith(".sqf"):
                reads[word].add(name)
    return {word: sorted(where) for word, where in reads.items() if word not in known}


def test_every_name_that_is_read_is_set_somewhere():
    assert never_set(sources()) == {}


def test_an_option_that_is_removed_while_a_script_reads_it_is_found():
    files = sources()
    options = files["evacuation/XEH_preInit.sqf"]
    files["evacuation/XEH_preInit.sqf"] = options.replace("QGVAR(requireAntibiotics)", 'QGVAR(somethingElse)')
    assert options != files["evacuation/XEH_preInit.sqf"]
    assert never_set(files) == {"acm_evacuation_requireantibiotics": ["evacuation/functions/fnc_canConvert.sqf"]}
