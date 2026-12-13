"""Exam gloves (acme_gloves, 2026-12-06): every color and stage of blood has its class and picture, the functions the
config names exist, and the model is bound to the hand bones with whole weights; it casts no shadow of its own."""
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons/acme_gloves"
COLORS = ("Blue", "Purple", "Black", "Khaki", "Grey")


def config():
    return (ADDON / "config.cpp").read_text()


def test_every_color_and_stage_has_a_class_and_its_picture():
    cfg = config()
    for color in COLORS:
        for stage in range(4):
            m = re.search(r"class ACME_ExamGloves_%s_%d: ACME_ExamGloves_Base \{(.*?)\n    \};" % (color, stage), cfg, re.S)
            assert m, (color, stage)
            body = m.group(1)
            tex = re.search(r'hiddenSelectionsTextures\[\] = \{"\\acme_gloves\\([^"]*)"', body).group(1)
            assert (ADDON / tex.replace("\\", "/")).is_file(), tex
            assert "ACME_examGlovesStage = %d;" % stage in body
        assert (ADDON / ("data/ui/exam_gloves_%s_ca.paa" % color.lower())).is_file()
    for stage in range(4):
        assert (ADDON / ("data/exam_glove_%d.rvmat" % stage)).is_file()
        assert (ADDON / ("data/exam_glove_%d_smdi.paa" % stage)).is_file()
    assert (ADDON / "data/exam_glove_nohq.paa").is_file()


def test_every_pair_tears_in_three_steps_with_its_own_model():
    cfg = config()
    for color in COLORS:
        for stage in range(4):
            for tear in (1, 2, 3):
                m = re.search(r"class ACME_ExamGloves_%s_%d_T%d: ACME_ExamGloves_Base \{(.*?)\n    \};" % (color, stage, tear), cfg, re.S)
                assert m, (color, stage, tear)
                model = re.search(r'model = "\\acme_gloves\\([^"]*)"', m.group(1)).group(1)
                assert (ADDON / model).is_file(), model
                assert "ACME_examGlovesTear = %d;" % tear in m.group(1)
                assert "scope = 1;" in m.group(1)


def test_class_names_match_the_function_that_builds_them():
    src = (ADDON / "functions/fn_examGlovesClass.sqf").read_text()
    assert '["Blue", "Purple", "Black", "Khaki", "Grey"]' in src
    assert 'format ["ACME_ExamGloves_%1_%2%3"' in src and 'format ["_T%1", _tear]' in src


def test_registered_functions_exist():
    cfg = config()
    block = cfg[cfg.index("class examGloves {"):cfg.index("class CfgGlasses")]
    names = re.findall(r"class (examGloves\w+) \{", block)
    assert len(names) >= 10
    for name in names:
        assert (ADDON / "functions" / ("fn_%s.sqf" % name)).is_file(), name


def test_clean_pairs_are_nitrile_gloves_in_the_arsenal_and_never_given_at_random():
    cfg = config()
    assert "identityTypes[] = {};" in cfg
    for color in COLORS:
        for stage in range(4):
            body = re.search(r"class ACME_ExamGloves_%s_%d: ACME_ExamGloves_Base \{(.*?)\n    \};" % (color, stage), cfg, re.S).group(1)
            if stage == 0:
                assert "scope = 2;" in body and "scopeArsenal = 2;" in body
                shown = {"Grey": "Gray"}.get(color, color)   # players read American spelling; class keeps Grey
                assert 'displayName = "Nitrile Gloves (%s)";' % shown in body
            else:
                assert "scope = 1;" in body and "scopeArsenal" not in body


def levels(path):
    b = path.read_bytes()
    assert b[:4] == b"MLOD"
    o, out = 12, []
    for _ in range(struct.unpack("<I", b[8:12])[0]):
        _, _, n_points, n_normals, n_faces, _ = struct.unpack("<6I", b[o + 4:o + 28])
        o += 28 + n_points * 16 + n_normals * 12
        for _ in range(n_faces):
            o += 72
            o = b.index(b"\0", o) + 1
            o = b.index(b"\0", o) + 1
        o += 4
        tags = {}
        while True:
            o += 1
            e = b.index(b"\0", o)
            name = b[o:e].decode("latin1")
            o = e + 1
            size = struct.unpack("<I", b[o:o + 4])[0]
            tags.setdefault(name, []).append(b[o + 4:o + 4 + size])
            o += 4 + size
            if name == "#EndOfFile#":
                break
        res = struct.unpack("<f", b[o:o + 4])[0]
        o += 4
        out.append(dict(res=res, points=n_points, faces=n_faces, tags=tags))
    return out


def test_model_levels_bones_and_no_shadow():
    lv = levels(ADDON / "exam_gloves.p3d")
    res = [round(x["res"]) for x in lv]
    assert res[:3] == [1, 2, 3] and 1100 in res and 10000 not in res
    finest = lv[0]
    assert 0 < finest["faces"] < 16000
    bones = [t for t in finest["tags"] if t.startswith(("left", "right"))]
    for side in ("left", "right"):
        for bone in ("hand", "forearmroll", "handthumb1", "handthumb3", "handindex3", "handpinky3"):
            assert side + bone in bones
    # each point's weights add up to one in whole 255ths
    n = finest["points"]
    total = [0] * n
    for bone in bones:
        blob = finest["tags"][bone][0]
        for i in range(n):
            v = blob[i]
            total[i] += 0 if v == 0 else 255 if v == 1 else 256 - v
    assert set(total) == {255}
    assert "camo" in finest["tags"]
    # no shadow level: its coarse shape came through the bent glove as dark triangles (2026-12-11)
    props = [p[:64].split(b"\0")[0] + b"=" + p[64:].split(b"\0")[0] for p in finest["tags"].get("#Property#", [])]
    assert b"lodnoshadow=1" in props and b"autocenter=0" in props


def test_model_cfg_binds_the_skeleton():
    cfg = (ADDON / "model.cfg").read_text()
    assert "class exam_gloves: ArmaMan" in cfg and 'skeletonName = "OFP2_ManSkeleton";' in cfg


def test_every_torn_model_has_its_model_cfg_class():
    # a model with no class in model.cfg is not skinned: the torn pair lay at the wearer's feet in game (2026-12-06)
    cfg = (ADDON / "model.cfg").read_text()
    for p3d in ADDON.glob("*.p3d"):
        assert re.search(r"class %s\b" % p3d.stem, cfg), p3d.name


def test_own_facewear_counts_while_gloved():
    eye = (ROOT / "addons/ophthalmology/functions/fnc_getEyeProtection.sqf").read_text()
    cbrn = (ROOT / "addons/cbrn/functions/fnc_initHazardUnit.sqf").read_text()
    assert '_unit getVariable ["ACME_examGloves_facewear", goggles _unit]' in eye
    assert '_patient getVariable ["ACME_examGloves_facewear", goggles _patient]' in cbrn


def test_gloves_never_replace_a_gas_mask():
    on = (ADDON / "functions/fn_examGlovesOn.sqf").read_text()
    assert 'if (_facewear in (_ppe getOrDefault ["gasmask", []])) exitWith {false};' in on
