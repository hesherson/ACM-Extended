from collections import Counter
from pathlib import Path

import pytest

from build_talon_strap_arcs import read_lod0


ASSETS = Path(__file__).resolve().parents[1] / "addons/acme_sked_ace/anim"


@pytest.mark.parametrize("name,width,thickness,length", [
    ("drag_web_short", .035, .004, .22),
    ("drag_web_long", .035, .004, 1),
    ("drag_tow_handle", .036, .036, .132),
])
def test_tow_parts_are_closed_solids(name, width, thickness, length):
    points, _, faces, _ = read_lod0(ASSETS / f"{name}.p3d")
    dimensions = [max(axis) - min(axis) for axis in list(zip(*points))[:3]]
    assert dimensions == pytest.approx((width, thickness, length), abs=.0001)
    edges = Counter()
    for corners, *_ in faces:
        ids = [corner[0] for corner in corners]
        edges.update(tuple(sorted(edge)) for edge in zip(ids, ids[1:] + ids[:1]))
    assert set(edges.values()) == {2}
