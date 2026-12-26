"""Geometry of the four manual hooks relative to the seated Talon II."""
import numpy as np
import build_wheeled_carrier as carrier
from build_litter_webbing import Scene, read, ROOT


def test_hooks_land_on_the_binding_only():
    assert np.isclose((carrier.FRONT_SHOE + carrier.REAR_SHOE)/2, carrier.SEAT_Z)
    assert np.isclose((carrier.AXLE_Z + carrier.REAR_Z)/2, carrier.SEAT_Z)
    _, levels = read(carrier.OUT / "wheel_carrier.p3d")
    # Both open and occupied classes use this deck.
    scene = Scene(read(ROOT / "addons/acme_talon/talon_open.p3d")[1][0])
    bands = [scene.cloud(i) for i, part in enumerate(scene.g)
             if part[0][2].endswith(b"talon_seam_co.paa")]
    for level in levels[:2]:
        pts = np.asarray(level["pts"])[:, :3]*1000
        hooks = {name: data for _, name, data in level["tags"] if name.startswith("jaw_")}
        assert set(hooks) == {"jaw_lf", "jaw_lb", "jaw_rf", "jaw_rb"}
        for key, data in hooks.items():
            q = pts[np.frombuffer(data, dtype=np.uint8)[:len(pts)] != 0]
            # The seat turns the litter 180 degrees about vertical.
            along = carrier.SEAT_Z*1000 - q[:, 2]
            assert np.isclose(along.mean(), -436 if key[-1] == "f" else 436, atol=.1)
            side = 1 if key[-2] == "l" else -1
            x = -side*q[:, 0] - 256.5
            y = q[:, 1] - 894
            band = next(p for p in bands if p[:,2].min() < along.min()
                        and p[:,2].max() > along.max() and (side*p[:,0]).max() > 275)
            # The hook must finish at the top, never descend inside the bed.
            assert x.min() < 0 and y[x < 0].min() > 22
            radius = band[:,1].max() - 119
            clearance = np.hypot(x,y).min() - radius
            assert 0 <= clearance < .8
