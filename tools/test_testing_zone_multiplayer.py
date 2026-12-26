"""Check both the advertised capacity and the actual Eden roles in each Testing Zone."""
import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess

import pytest


MISSION = Path(__file__).resolve().parents[1] / "addons" / "mission"
ZONES = ("ACM_TestZone.VR", "ACM_TestZone_Carriers.VR")


def read_config(path, tmp_path):
    hemtt = shutil.which("hemtt")
    if not hemtt:
        pytest.skip("HEMTT is needed to parse Arma mission files")
    with path.open("rb") as stream:
        operation = "derapify" if stream.read(4) == b"\0raP" else "convert"
    out = tmp_path / (path.name + ".json")
    subprocess.run([hemtt, "utils", "config", operation, "-f", "json", path, out], check=True)
    return json.loads(out.read_text(encoding="utf-8"))


def entities(group):
    items = group["Entities"]
    for index in range(items["items"]):
        item = items[f"Item{index}"]
        yield item
        if "Entities" in item:
            yield from entities(item)


@pytest.mark.parametrize("zone", ZONES)
def test_testing_zone_multiplayer(zone, tmp_path):
    mission = read_config(MISSION / zone / "mission.sqm", tmp_path)
    description = read_config(MISSION / zone / "description.ext", tmp_path)
    scenario = mission["ScenarioData"]
    for header in (scenario["Header"], description["Header"]):
        assert (header["gameType"], header["minPlayers"], header["maxPlayers"]) == ("Coop", 1, 8)
    assert scenario["disabledAI"] == 1

    objects = list(entities(mission["Mission"]))
    ids = [obj["id"] for obj in objects]
    assert len(ids) == len(set(ids))
    assert max(ids) < mission["EditorData"]["ItemIDProvider"]["nextID"]
    slots = [obj for obj in objects if obj.get("Attributes", {}).get("isPlayable")]
    assert len(slots) == 8
    assert all(unit["side"] == "West" and unit["type"] == "B_Patrol_Medic_F" for unit in slots)
    assert len({unit["Attributes"]["description"] for unit in slots}) == 8
    assert [unit["Attributes"]["name"] for unit in slots if unit["Attributes"].get("isPlayer")] == ["z1"]
    positions = [unit["PositionInfo"]["position"] for unit in slots]
    for a, b in itertools.combinations(positions, 2):
        assert math.dist(a, b) >= 2
