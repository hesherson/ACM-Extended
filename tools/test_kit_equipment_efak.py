"""Carried equipment packed in an EFAK kit is found: these places ask itemCount/itemTake, not the loose inventory."""
from pathlib import Path
import re

ADDONS = Path(__file__).resolve().parents[1] / "addons"
FILES = [
    "acm_extended/functions/fn_ventPanelOpen.sqf",
    "acm_extended/functions/fn_ventPanelContext.sqf",
    "acm_extended/functions/fn_ventBatteryExchange.sqf",
    "acm_extended/functions/fn_ventInventoryLocal.sqf",
    "acme_tempus/functions/fn_tempusInit.sqf",
    "acme_tempusls/functions/fn_tempusLsInit.sqf",
    "acme_tempusls/functions/fn_tempusLsShock.sqf",
    "acme_sked_ace/functions/fn_canLayOutItem.sqf",
    "acme_sked_ace/functions/fn_deployInventoryLitter.sqf",
    "acme_sked_ace/functions/fn_dragEquipment.sqf",
    "acme_sked_ace/functions/fn_stageHpmk.sqf",
    "acme_sked_ace/functions/fn_talonBag.sqf",
    "ophthalmology/functions/fnc_treatmentAdvanced_eyewashWater.sqf",
]
LOOSE_ONLY = re.compile(r"ace_common_fnc_(?:getCountOfItem|hasItem)|\bitems _\w+|\bremoveItem\b")


def test_equipment_checks_include_kits():
    for name in FILES:
        text = (ADDONS / name).read_text(encoding="utf-8")
        assert not LOOSE_ONLY.search(text), name
        assert "ACME_fnc_itemCount" in text or "ACME_fnc_itemTake" in text, name
    vent = (ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8")
    assert "([_player, 'ACME_Ventilator', false] call ACME_fnc_itemCount) > 0" in vent
    # (the shoulder bag still counts loose items when it stows the SKED again)
    bag = (ADDONS / "acme_sked_ace/functions/fn_skedBag.sqf").read_text(encoding="utf-8")
    assert "([_unit,ITEM,false] call ACME_fnc_itemCount) > 0" in bag and "[_unit,ITEM] call ACME_fnc_itemTake" in bag
    sked = (ADDONS / "acme_sked_ace/config.cpp").read_text(encoding="utf-8")
    assert "([_player, 'ACME_HPMK', false] call ACME_fnc_itemCount) > 0" in sked


if __name__ == "__main__":
    test_equipment_checks_include_kits()
    print("PASS equipment in an EFAK kit is counted and taken")
