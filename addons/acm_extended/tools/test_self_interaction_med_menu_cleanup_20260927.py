from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8-sig", errors="strict")


def test_obsolete_acm_syringes_self_menu_is_removed():
    core = read("addons/core/CfgVehicles.hpp")
    assert "class ACM_Action_Syringe" not in core
    assert "ECSTRING(circulation,Syringes)" not in core
    assert "Syringe_ChildActions" not in core


def test_obsolete_push_dose_self_menu_is_removed():
    cfg = read("addons/acm_extended/config.cpp")
    assert "class ACME_FlushMenu" not in cfg
    assert 'displayName = "Saline Flush / Push-Dose Epi"' not in cfg
    assert "class ACME_Flush_Prep" not in cfg
    assert "class ACME_Flush_DrawDirtyPrep" not in cfg


def test_supported_medication_self_menus_remain():
    cfg = read("addons/acm_extended/config.cpp")
    assert "class ACME_SyringeKit" in cfg
    assert 'displayName = "Open Narc Box"' in cfg
    assert "class ACME_DrawnSyringes" in cfg
    assert 'displayName = "Drawn Syringes"' in cfg


def entry(cfg: str, name: str) -> str:
    """The entry's own lines, without the entries inside it."""
    body = cfg.split(f"class {name} {{", 1)[1]
    return body.split("class ", 1)[0]


def test_narc_box_and_blood_cooler_open_with_one_click():
    cfg = read("addons/acm_extended/config.cpp").replace("\r\n", "\n")
    menu = cfg.split("class ACME_Cat_Medications {", 1)[1]
    box = entry(menu, "ACME_SyringeKit")
    assert 'displayName = "Open Narc Box";' in box and "ACME_fnc_skOpenDraw" in box
    cooler = entry(menu, "ACME_BloodCooler")
    assert 'displayName = "Open Blood Cooler";' in cooler and 'statement = "call ACME_fnc_coolerOpenCarried";' in cooler
    assert "class ACME_SyringeKit_PushEpi {" in menu and "class ACME_BloodCooler_SetDown {" in menu
    assert "class ACME_BloodCooler_Open {" not in menu
