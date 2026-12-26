"""B452: a warning, and only a warning, when a drug is drawn into a syringe with one it must not be mixed with."""
import re

import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, adapt, execute

WARNING = code(F / "fn_syringeMixWarning.sqf")
DRAW = code(F / "fn_skCompoundDraw.sqf")


def warning(in_syringe, drug, before=""):
    return f"""
        {before}
        private _text = [{in_syringe}, "{drug}"] call {{{adapt(WARNING)}}};
    """


@pytest.mark.parametrize("in_syringe, drug", [
    ('["Ceftriaxone"]', "CalciumChloride"), ('["CalciumGluconate"]', "Ceftriaxone"),  # either way round
    ('["Sugammadex"]', "Ondansetron"), ('["Midazolam"]', "Hyaluronidase"),
    ('["Ketamine"]', "Ertapenem"), ('["Ertapenem"]', "Ceftriaxone"), ('["Lidocaine"]', "Dimercaprol"),
    ('["Propofol"]', "Fentanyl"), ('["Rocuronium"]', "Propofol"),
    ('["Rocuronium"]', "Sugammadex"),
    ('["Norepinephrine"]', "Phentolamine"), ('["Phentolamine"]', "EpinephrineCardiac"),
    ('["Ketamine", "Midazolam", "Ceftriaxone"]', "CalciumChloride"),  # any drug already in the syringe counts
])
def test_these_are_warned_about(in_syringe, drug):
    execute(warning(in_syringe, drug) + '[_text != "" && {"must not be mixed in one syringe" in _text}, _text] call _check;')


@pytest.mark.parametrize("in_syringe, drug", [
    ("[]", "Ceftriaxone"),  # the first drug
    ('["Ketamine"]', "Propofol"), ('["Propofol"]', "Ketamine"), ('["Propofol"]', "Lidocaine"),  # ketofol, and lidocaine with propofol
    ('["Ketamine"]', "Midazolam"), ('["Fentanyl"]', "Midazolam"), ('["Morphine"]', "Ondansetron"),
    ('["Epinephrine"]', "Epinephrine"), ('["Ertapenem"]', "Ertapenem"),  # more of the same drug
    ('["CalciumChloride"]', "Epinephrine"), ('["Rocuronium"]', "Ketamine"),
    ('["Morphine"]', "Naloxone"), ('["Naloxone"]', "Fentanyl"),  # naloxone is a spray and never meets them in a syringe: no rule
])
def test_these_are_not(in_syringe, drug):
    execute(warning(in_syringe, drug) + '[_text == "", _text] call _check;')


def test_the_warning_names_both_drugs_and_the_reason():
    execute(warning('["Ceftriaxone"]', "CalciumChloride")
            + '[_text == "Warning: CalciumChloride and Ceftriaxone must not be mixed in one syringe: they form a solid in the syringe.", _text] call _check;')


def test_a_mission_can_replace_the_list():
    rules = 'ACME_mix_rules = [[["Ketamine"], ["Midazolam"], [], "house rule"]];'
    execute(warning('["Ketamine"]', "Midazolam", rules) + '["house rule" in _text, _text] call _check;')
    execute(warning('["Ceftriaxone"]', "CalciumChloride", rules) + '[_text == "", _text] call _check;')
    execute(warning('["Ceftriaxone"]', "CalciumChloride", "ACME_mix_rules = [];") + '[_text == "", _text] call _check;')


def test_it_is_a_warning_only():
    lock = DRAW.index('uiNamespace setVariable ["ACME_SK_CompoundComponents", _components];')
    warn = DRAW.index("call ACME_fnc_syringeMixWarning;")
    # the drug is in the syringe before the warning is worked out, and nothing after it takes the draw back
    assert lock < warn
    part = DRAW[warn:warn + 200]
    assert 'if (_mixWarning != "") then {[_mixWarning, 3.5, ACE_player, 16] call ace_common_fnc_displayTextStructured;};' in part
    assert "exitWith" not in part
    # asked with the drugs that were in the syringe before this one
    assert "[(_components select [0, (count _components) - 1]) apply {_x select 0}, _med] call ACME_fnc_syringeMixWarning;" in DRAW
    # shown on the screen of the one who draws: no sound, nothing sent
    for word in ("playSound", "say3D", "remoteExec", "CBA_fnc_globalEvent", "CBA_fnc_targetEvent", "CBA_fnc_serverEvent"):
        assert word not in WARNING


def test_every_drug_of_a_rule_can_be_drawn_from_a_vial():
    items = (F.parents[1] / "circulation/CfgWeapons.hpp").read_text(encoding="utf-8", errors="replace")
    items += (F.parent / "config.cpp").read_text(encoding="utf-8", errors="replace")
    rules = WARNING.split('["ACME_mix_rules", [', 1)[1].split("]];", 1)[0]
    drugs = set(re.findall(r'"([A-Z][A-Za-z]+)"', rules))
    assert {"Ceftriaxone", "Propofol", "Phentolamine", "Sugammadex"} <= drugs and "Naloxone" not in drugs
    for drug in sorted(drugs):
        assert re.search(rf"class ACME_(Vial|Ampule)_{drug}\b", items), drug   # (dimercaprol comes in an ampule)
    assert not re.search(r"class ACME_(Vial|Ampule)_Naloxone\b", items) and "class ACME_Spray_Naloxone" in items


def test_a_drug_drawn_into_a_flush_is_warned_about_as_well():
    flush = code(F / "fn_skWasteDraw.sqf")
    lock = flush.index('uiNamespace setVariable ["ACME_SK_CompoundComponents",_components];')
    warn = flush.index("call ACME_fnc_syringeMixWarning;")
    assert lock < warn
    # asked with the drugs that were in the flush before this one (the saline itself is no drug of the list)
    assert 'private _mixWarning = [_locked apply {_x param [0,""]}, _med] call ACME_fnc_syringeMixWarning;' in flush
    assert "private _locked = uiNamespace getVariable [\"ACME_SK_CompoundComponents\", []];" in flush
    part = flush[warn:warn + 200]
    assert 'if (_mixWarning != "") then {[_mixWarning, 3.5, ACE_player, 16] call ace_common_fnc_displayTextStructured;};' in part
    assert "exitWith" not in part


def test_two_drugs_that_must_not_meet_in_a_flush_warn_and_the_draw_stays():
    from test_historical_medication_preparation import commit_setup
    execute(commit_setup() + '''
        private _warned = [];
        ace_common_fnc_displayTextStructured = {_warned pushBack (_this select 0);};
        uiNamespace setVariable ["ACME_SK_WasteFloorMl", 5]; uiNamespace setVariable ["ACME_SK_WasteFill", 7];
        ACM_circulation_SyringeDraw_DrawnAmount = 7; ACM_circulation_SyringeDraw_Medication = "Ceftriaxone";
        call ACME_fnc_skWasteDraw;
        [_warned isEqualTo [], str _warned] call _check;
        uiNamespace setVariable ["ACME_SK_WasteFill", 8]; ACM_circulation_SyringeDraw_Medication = "CalciumChloride";
        call ACME_fnc_skWasteDraw;
        [count _warned == 1 && {"must not be mixed in one syringe" in (_warned select 0)}, str _warned] call _check;
        [count (uiNamespace getVariable "ACME_SK_CompoundComponents") == 2, "the draw was taken back"] call _check;
        uiNamespace setVariable ["ACME_SK_WasteFill", 9]; ACM_circulation_SyringeDraw_Medication = "Ketamine";
        call ACME_fnc_skWasteDraw;
        [count _warned == 1, "a drug that may be mixed was warned about"] call _check;
    ''')


def test_it_is_a_function_of_the_mod():
    assert "class syringeMixWarning {};" in (F.parent / "config.cpp").read_text(encoding="utf-8", errors="replace")
