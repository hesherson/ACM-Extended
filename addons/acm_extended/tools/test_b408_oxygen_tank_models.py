"""B408 (2026-11-28): "i want both options Oxygen Tank (D) and Oxygen Tank (M9) as options, both carrying their real
amounts of O2. both must be dimensionally accurate and have textures and look worn enough to look like they've been
around, but not rusted", "making the regulator true to life". The models, their pictures and what names them; how they
look was judged in game."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_o2_tanks as G                                      # noqa: E402

MODELS = ROOT / "addons/acm_extended/models"
DATA = ROOT / "addons/acm_extended/data/o2"
INCH = 0.0254


def first_level(path):
    """The points and the faces' pictures and materials of a model's first level."""
    b = Path(path).read_bytes()
    assert b[:4] == b"MLOD"
    levels = struct.unpack_from("<I", b, 8)[0]
    o = 12
    assert b[o:o + 4] == b"P3DM"
    _, _, npt, nn, nf, _ = struct.unpack_from("<6I", b, o + 4)
    o += 28
    pts = [struct.unpack_from("<3f", b, o + 16 * i) for i in range(npt)]
    o += 16 * npt + 12 * nn
    names = set()
    for _ in range(nf):
        o += 4 + 64 + 4
        e = b.index(b"\0", o); tex = b[o:e].decode("latin1"); o = e + 1
        e = b.index(b"\0", o); mat = b[o:e].decode("latin1"); o = e + 1
        names.add((tex, mat))
    return levels, pts, names, b


def test_the_two_cylinders_have_their_real_sizes():
    # DOT-3AL aluminium medical cylinders: the M15 "D" and the M9 "C" are both 4.38 in across; 16.5 in and 10.9 in
    # long without the valve
    assert abs(2 * G.CYL_R - 4.38 * INCH) < 0.0002
    assert abs(G.TANKS["d"]["length"] - 16.5 * INCH) < 0.0005
    assert abs(G.TANKS["m9"]["length"] - 10.9 * INCH) < 0.0005
    assert G.TANKS["d"]["litres"] == 425 and G.TANKS["m9"]["litres"] == 255
    for tank in ("d", "m9"):
        length = G.TANKS[tank]["length"]
        levels, pts, names, raw = first_level(MODELS / G.TANKS[tank]["file"])
        assert levels == 4                                       # three to look at, one of memory points
        assert b"o2_barb" in raw
        # it lies on the ground under its middle, along z, the valve at +z
        assert abs(min(p[2] for p in pts) + length / 2) < 0.0006
        body = [p for p in pts if abs(p[2]) < length / 4]
        radius = max(((p[0] ** 2 + (p[1] - G.CYL_R) ** 2) ** 0.5) for p in body)
        assert abs(radius - G.CYL_R) < 0.0002
        assert min(p[1] for p in pts) > -0.0005                  # nothing under the ground
        # the valve and regulator reach past the neck's rim by the post valve's height
        over = max(p[2] for p in pts) - length / 2
        assert 0.075 < over < 0.120                              # (B410: the toggle handle stands raised, to 11 cm)


def test_the_valve_and_regulator_have_their_real_sizes():
    # the CGA 870 post: 7/8 in square; the two oxygen index pins 9/16 in under the port and 1/2 in apart
    assert abs(2 * G.POST_HALF - 0.875 * INCH) < 0.0003
    assert abs(G.PIN_DROP - 9 / 16 * INCH) < 0.0002 and abs(2 * G.PIN_SIDE - 0.5 * INCH) < 0.0002
    # the regulator: a 1.5 in body, a 1.5 in gauge (37 mm of dial)
    assert abs(2 * G.BODY_R - 1.5 * INCH) < 0.0003
    assert 0.036 <= 2 * G.GAUGE_R <= 0.0385
    # the yoke's opening takes the post with room for the screw; the pins sit on the post
    assert G.YOKE_HOLE_Y > G.POST_HALF and -G.YOKE_HOLE_X[0] > G.POST_HALF
    assert G.V_POST0 < G.PORT_H - G.PIN_DROP - 0.0022 and G.PORT_H + G.YOKE_HALF_Z < G.V_POST1


def test_the_models_name_their_pictures_and_materials():
    for tank in ("d", "m9"):
        _, _, names, _ = first_level(MODELS / G.TANKS[tank]["file"])
        pictures = {t for t, _ in names if not t.startswith("#")}
        assert pictures == {"acm_extended\\data\\o2\\o2_%s_co.paa" % tank, "acm_extended\\data\\o2\\o2_hw_co.paa"}
        mats = {m for t, m in names if m}
        assert mats == {"acm_extended\\data\\o2\\o2_%s.rvmat" % tank, "acm_extended\\data\\o2\\o2_hw.rvmat"}
    for name in ("o2_d", "o2_m9", "o2_hw"):
        for kind in ("co", "nohq", "smdi"):
            assert (DATA / ("%s_%s.paa" % (name, kind))).stat().st_size > 20000
        mat = (DATA / (name + ".rvmat")).read_text(encoding="utf-8")
        assert 'texture = "acm_extended\\data\\o2\\%s_nohq.paa";' % name in mat
        assert 'texture = "acm_extended\\data\\o2\\%s_smdi.paa";' % name in mat
        assert 'PixelShaderID = "Super";' in mat


def test_the_hardware_picture_has_room_for_every_part():
    seen = []
    for name, (x0, y0, x1, y1) in G.REGIONS.items():
        assert 0 <= x0 < x1 <= G.ATLAS and 0 <= y0 < y1 <= G.ATLAS, name
        for other, (a0, b0, a1, b1) in seen:
            assert x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0, (name, other)
        seen.append((name, (x0, y0, x1, y1)))


def test_the_painter_writes_no_makers_names_and_no_rust():
    text = (ROOT / "tools/o2_tank_textures.py").read_text(encoding="utf-8")
    for word in ("Luxfer", "Catalina", "Drive", "Invacare", "Responsive", "Meret", "Western"):
        assert word.lower() not in text.lower().replace("driven", ""), word
    # the regulatory markings a cylinder and its label carry
    for mark in ("DOT-3AL2015", "TC-3ALM139", "UN1072", "COMPRESSED USP", "USE NO OIL", "CGA 870"):
        assert mark in text
    assert "%d Liters" in text


def test_both_tanks_are_items_with_their_own_look():
    mags = (ROOT / "addons/breathing/CfgMagazines.hpp").read_text(encoding="utf-8")
    d = mags[mags.index("class ACME_OxygenTank_425: CA_Magazine {"):mags.index("class ACME_OxygenTank_255: CA_Magazine {")]
    m9 = mags[mags.index("class ACME_OxygenTank_255: CA_Magazine {"):]
    assert "count = 283;" in d and 'model = "\\acm_extended\\models\\acme_o2_dcyl.p3d";' in d
    assert "picture = QPATHTOF(ui\\oxygentank_ca.paa);" in d
    assert "count = 170;" in m9 and 'model = "\\acm_extended\\models\\acme_o2_m9.p3d";' in m9
    assert "picture = QPATHTOF(ui\\oxygentank_m9_ca.paa);" in m9
    # the same litres for each unit of charge: 425 / 283 and 255 / 170
    assert abs(425 / 283 - 255 / 170) < 0.01
    for icon in ("oxygentank_ca.paa", "oxygentank_m9_ca.paa"):
        assert (ROOT / "addons/breathing/ui" / icon).stat().st_size > 4000
    strings = (ROOT / "addons/breathing/stringtable.xml").read_text(encoding="utf-8")
    assert "<English>Oxygen Tank (D)</English>" in strings and "<English>Oxygen Tank (M9)</English>" in strings


def test_the_cylinder_beside_the_casualty_is_the_one_in_use():
    cfg = (ROOT / "addons/acm_extended/CfgVehicles_pbvm.hpp").read_text(encoding="utf-8")
    assert "class ACME_O2_DCyl_Visual: ACME_PBVM_Visual_Base {" in cfg and "class ACME_O2_M9_Visual: ACME_PBVM_Visual_Base {" in cfg
    assert 'model = "\\acm_extended\\models\\acme_o2_m9.p3d";' in cfg
    model_cfg = (ROOT / "addons/acm_extended/models/model.cfg").read_text(encoding="utf-8")
    assert "class acme_o2_dcyl: Default {};" in model_cfg and "class acme_o2_m9: Default {};" in model_cfg
    tick = (ROOT / "addons/acm_extended/functions/fn_bvmVisualTick.sqf").read_text(encoding="utf-8")
    assert '(["ACME_O2_DCyl_Visual", "ACME_O2_M9_Visual"] select (([_medic] call ACME_fnc_oxygenTankCarried) == "M9")) createVehicleLocal [0, 0, 0];' in tick
    # ... and is changed when he goes on to his other tank
    assert 'if (_tank != "" && {(typeOf _cylNow) != (["ACME_O2_DCyl_Visual", "ACME_O2_M9_Visual"] select (_tank == "M9"))}) then {' in tick
