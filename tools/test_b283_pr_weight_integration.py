"""Cross-config inventory invariants for the contributed item weights.

These checks detect preparation changing an item's native encumbrance or losing
its medical classification. Engine load limits remain covered by in-game tests.
"""
from decimal import Decimal
from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXT = (ROOT / "addons/acm_extended/config.cpp").read_text()
WEAPONS = EXT[EXT.index("class CfgWeapons {"):]
MAGAZINES = EXT[EXT.index("class CfgMagazines {"):EXT.index("class CfgWeapons {")]
VEHICLES = EXT[EXT.index("class CfgVehicles {"):]
CIRCULATION = (ROOT / "addons/circulation/CfgWeapons.hpp").read_text()
NATIVE_MAGS = (ROOT / "addons/circulation/CfgMagazines.hpp").read_text()
BLOOD = (ROOT / "addons/circulation/CfgWeapons_Blood.hpp").read_text()


def body(source, name):
    match = re.search(rf"\bclass\s+{re.escape(name)}\s*(?::[^{{;]+)?\{{", source)
    assert match, f"missing config class {name}"
    depth = 1
    for index in range(match.end(), len(source)):
        depth += (source[index] == "{") - (source[index] == "}")
        if depth == 0:
            return source[match.end():index]
    raise AssertionError(f"unclosed config class {name}")


def number(source, name, prop):
    match = re.search(rf"\b{prop}\s*=\s*(\d+(?:\.\d+)?)\s*;", body(source, name))
    assert match, f"missing {prop} in {name}"
    return Decimal(match[1])


def mass(source, name):
    return number(source, name, "mass")


def test_autoinjector_weight_does_not_replace_medical_classification():
    source = (ROOT / "addons/cbrn/CfgWeapons.hpp").read_text()
    assert number(source, "ACME_Autoinjector_ATNA", "ACE_isMedicalItem") == 1
    assert mass(source, "ACME_Autoinjector_ATNA") == Decimal("1")  # 1.4.0: ACM value
    assert "class ACME_Autoinjector_Midazolam: ACME_Autoinjector_ATNA" in source


def test_filled_oxygen_tank_cannot_weigh_less_than_empty_tank():
    full = (ROOT / "addons/breathing/CfgMagazines.hpp").read_text()
    empty = (ROOT / "addons/breathing/CfgWeapons.hpp").read_text()
    assert mass(full, "ACME_OxygenTank_425") > mass(empty, "ACME_OxygenTank_425_Empty")
    assert number(full, "ACME_OxygenTank_425", "count") == 283
    assert number(full, "ACME_OxygenTank_425", "ACE_isMedicalItem") == 1
    # B408: the M9 (C) cylinder, 255 L, is lighter than the D both empty and full.
    assert mass(full, "ACME_OxygenTank_255") > mass(empty, "ACME_OxygenTank_255_Empty")
    assert mass(full, "ACME_OxygenTank_255") < mass(full, "ACME_OxygenTank_425")
    assert mass(empty, "ACME_OxygenTank_255_Empty") < mass(empty, "ACME_OxygenTank_425_Empty")
    assert number(full, "ACME_OxygenTank_255", "count") == 170
    assert number(full, "ACME_OxygenTank_255", "ACE_isMedicalItem") == 1


@pytest.mark.parametrize("size", [1, 3, 5, 10])
def test_prepared_syringe_carrier_matches_empty_syringe(size):
    assert mass(MAGAZINES, f"ACME_PreparedSyringe_{size}") == mass(CIRCULATION, f"ACME_Syringe_{size}")


def test_native_prepared_syringe_magazines_match_each_empty_size():
    assert mass(NATIVE_MAGS, "ACME_Syringe_10_Epinephrine") == mass(CIRCULATION, "ACME_Syringe_10")
    entries = re.findall(r"PREPARE_SYRINGE\(\d+,([\d.]+),(\d+),", NATIVE_MAGS)
    assert len(entries) >= 40
    for value, size in entries:
        assert Decimal(value) == mass(CIRCULATION, f"ACME_Syringe_{size}")


def test_extended_prepared_syringes_match_each_empty_size():
    names = re.findall(r"class\s+(ACME_Syringe_(1|3|5|10)_\w+)\s*:", MAGAZINES)
    assert len(names) >= 40
    for name, size in names:
        assert mass(MAGAZINES, name) == mass(CIRCULATION, f"ACME_Syringe_{size}")


def carrier_masses():
    names = re.findall(r"class\s+(ACME_PreparedIVSet_M\w+)\s*:", MAGAZINES)
    assert len(names) == len(set(names)), "duplicate prepared carrier class"
    return {mass(MAGAZINES, name) for name in names}


# ACE owns saline/plasma. Also exercise optional double, fluid-only and
# packaged fluid weights without requiring another mod or patching ACE.
ACE_FLUID_MASSES = [Decimal("2.5"), Decimal("5"), Decimal("10")]
OTHER_FLUID_MASSES = [Decimal(v) for v in ("5.5", "11", "22", "20", "6.3", "12", "23.4")]
SINGLE_BAGS = [
    "ACME_SalineBag_50", "ACME_SalineBag_100", "ACME_MagnesiumBag",
    "ACME_MannitolBag", "ACME_HTSBag", "ACME_EsmololBag",
    "ACME_PlasmaLyteBag", "ACME_PlasmaLyteBag_500",
    "ACME_PlasmaLyteBag_250", "ACME_PlasmaLyteBag_100", "ACME_Vial_Propofol",
]
BLOOD_BAGS = ["ACME_BloodBag_O_250", "ACME_BloodBag_O_500", "ACME_BloodBag_O_1000"]


@pytest.mark.parametrize("name", SINGLE_BAGS)
def test_each_active_single_bag_has_exact_physical_carrier_mass(name):
    assert mass(WEAPONS, name) + mass(WEAPONS, "ACME_IVLine") in carrier_masses()


@pytest.mark.parametrize("name", BLOOD_BAGS)
def test_blood_preparation_and_y_pairing_preserve_native_mass(name):
    bag = mass(BLOOD, name)
    available = carrier_masses()
    assert bag + mass(WEAPONS, "ACME_IVLine") in available
    saline = ACE_FLUID_MASSES + OTHER_FLUID_MASSES + [
        mass(WEAPONS, "ACME_SalineBag_50"), mass(WEAPONS, "ACME_SalineBag_100")]
    # A recovered Y set may have no reserve left.
    assert bag + mass(WEAPONS, "ACME_YTubing") in available
    for reserve in saline:
        assert bag + reserve + mass(WEAPONS, "ACME_YTubing") in available


def test_alternate_fluid_weights_have_exact_gear_classes():
    # fn_inventoryLedgerClass looks these up by tenths, not just by mass.
    for fluid in ACE_FLUID_MASSES + OTHER_FLUID_MASSES:
        assert mass(MAGAZINES, f"ACME_UnspikedBag_M{int(fluid * 10)}") == fluid
        for tube in ("ACME_YTubing", "ACME_IVLine"):
            total = fluid + mass(WEAPONS, tube)
            assert mass(MAGAZINES, f"ACME_PreparedIVSet_M{int(total * 10)}") == total


@pytest.mark.parametrize("size", [250, 500, 1000])
def test_spoilage_preserves_weight(size):
    bag = mass(BLOOD, f"ACME_BloodBag_O_{size}")
    assert bag > Decimal(size) * Decimal("0.022046")
    if size == 500:
        assert "class ACME_SpoiledBlood_500: ACME_SpoiledBlood" in WEAPONS
        assert mass(WEAPONS, "ACME_SpoiledBlood") == bag
    else:
        assert mass(WEAPONS, f"ACME_SpoiledBlood_{size}") == bag


def addon_config(name):
    return (ROOT / "addons" / name / "config.cpp").read_text()


@pytest.mark.parametrize("units,tare", [(1, 20), (2, 42), (4, 75)])
def test_full_cooler_keeps_its_load_when_issued_and_fits_all_bag_sizes(units, tare):
    suffix = f"CSWB{units}U"
    public = f"ACME_BloodCooler_{suffix}"
    loaded = tare + units * mass(BLOOD, "ACME_BloodBag_O_500")
    assert mass(WEAPONS, public) == loaded
    assert mass(MAGAZINES, f"ACME_CoolerCarrier_{suffix}") == loaded
    assert mass(addon_config("acme_bloodcooler"), f"ACME_BloodCooler{units}U_Item") == loaded
    assert number(WEAPONS, public, "ACME_coolerCapacityMl") == units * 500
    capacity = number(VEHICLES, f"ACME_BloodCoolerBox_{suffix}", "maximumLoad")
    for size in (250, 500, 1000):
        count = units * 500 // size
        bag = mass(BLOOD, f"ACME_BloodBag_O_{size}")
        assert count * bag <= capacity < (count + 1) * bag


def test_device_and_transport_weights_in_ace_kg():
    breathing = (ROOT / "addons/breathing/CfgWeapons.hpp").read_text()
    airway = (ROOT / "addons/airway/CfgWeapons.hpp").read_text()
    transport = addon_config("acme_sked_ace")
    for cfg, item, kg in (
        (CIRCULATION, "ACME_AED", 8.4),
        (addon_config("acme_tempus"), "ACME_TempusPro_Item", 2.9),
        (addon_config("acme_tempusls"), "ACME_TempusLS_Item", 1.95),
        (airway, "ACME_ACCUVAC", 5.1),
        (WEAPONS, "ACME_Ventilator", 1.3),
        (WEAPONS, "ACME_HPMK", 2.21),
        (WEAPONS, "ACME_BloodWarmer", 0.624),
        (breathing, "ACME_PocketBVM", 0.45),
        (transport, "ACME_TestZone_Talon", 7.43),
        (transport, "ACME_TalonCarryBag", 8.09),
        (transport, "ACME_SKEDCarryBag", 6.35),
    ):
        assert float(mass(cfg, item)) / 22.046 == pytest.approx(kg, abs=0.025), item
    assert mass(airway, "ACME_ACCUVAC") == mass(addon_config("acme_accuvac"), "ACME_AccuvacRescue_Item")
    assert mass(WEAPONS, "ACME_Ventilator") == mass(addon_config("acme_ventway"), "ACME_VentwaySparrow_Item")
    assert mass(breathing, "ACME_PocketBVM") == mass(breathing, "ACME_PocketBVM_Stored")
    assert mass(transport, "ACME_SKEDCarryBag") == mass(addon_config("acme_sked"), "ACME_SKED_Item")
    for kit in ("ACME_HPMK_Item", "ACME_HPMK_Worn"):
        assert mass(WEAPONS, "ACME_HPMK") == mass(addon_config("acme_hpmk"), kit)


@pytest.mark.parametrize("size", [250, 500])
def test_fresh_blood_and_typed_blood_use_the_same_mass(size):
    assert mass(BLOOD, f"ACME_FreshBloodBag_{size}") == mass(BLOOD, f"ACME_BloodBag_O_{size}")


@pytest.mark.parametrize("name", ["ACME_Vial_Norepinephrine", "ACME_SalineFlush_10", "ACME_Thermometer", "ACME_HPMK", "ACME_EMMA", "ACME_CombatGauze"])
def test_inactive_reference_does_not_hide_a_requested_live_weight(name):
    reference = (ROOT / "addons/acm_extended/CfgWeapons.hpp").read_text()
    assert mass(WEAPONS, name) == mass(reference, name)


def test_fentanyl_weight_matches_across_native_and_active_extended_configs():
    assert mass(CIRCULATION, "ACME_Vial_Fentanyl") == mass(WEAPONS, "ACME_Vial_Fentanyl")
