"""B418 (2026-12-04): "this is the logo for the SKED that should go right under the head. you should also clean up the
SKED texture so there are minimal scratches and it looks cleaner" (with four photographs of the user's own sheet).

The SKED sheet's pictures are painted by tools/build_sked_sheet_textures.py. Checked here on the maps it makes; how the
print reads on the sheet (not mirrored, its top toward the head end) is judged in game."""
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_sked_sheet_textures as B                # noqa: E402

SHEET_HALF_LENGTH = 1.214                            # measured off sked_open.p3d: the head end is at +1.214 m


@pytest.fixture(scope="module")
def maps():
    return B.maps()


def ink_mask(maps):
    colour = np.asarray(maps["co"], float)
    return np.linalg.norm(colour - B.OLIVE, axis=-1) > 30


def test_print_is_on_the_top_face_under_the_head(maps):
    ink = ink_mask(maps)
    rows, cols = np.nonzero(ink)
    assert len(rows) > 3000
    assert cols.max() < B.W // 2                     # the top face is the picture's left half; none on the bottom face
    # centred across the sheet
    assert abs((cols.min() + cols.max()) / 2 - B.COL(0.0)) < 3
    # between 0.79 and 1.10 m from the sheet's middle toward the head: where the casualty's head lies, clear of the end
    y = (rows / B.H - 0.5028) / 0.4024
    assert 0.79 < y.min() and y.max() < 1.10 < SHEET_HALF_LENGTH
    # The approved wide badge is 15 cm across. Account for the unequal texel densities on the sheet.
    badge_rows = rows[y < 1.0]
    badge_cols = cols[y < 1.0]
    width = (badge_cols.max() - badge_cols.min()) / B.PX_X
    height = (badge_rows.max() - badge_rows.min()) / B.PX_Y
    assert 0.140 < width < 0.155
    assert height / width == pytest.approx(167 / 238, abs=.025)


@pytest.mark.parametrize("model", B.LABEL_MODELS)
def test_badge_centred_on_model(maps, model):
    from build_sked_folds import lod

    points, _, faces, _, _ = lod((B.OUT.parent / model).read_bytes(), 12)
    # Read the actual UVs at the centre seam on the top of this shell.
    centre_u = [u for vertices, _, texture, _ in faces if texture.endswith(b"sked_hdpe_co.paa")
                and all(abs(points[corner[0]][1] - .0025) < 1e-5 for corner in vertices)
                for i, _, u, _ in vertices if abs(points[i][0]) < 1e-6
                and .65 < points[i][2] < .91]
    assert centre_u and np.ptp(centre_u) < 1e-6
    rows, cols = np.nonzero(ink_mask(maps))
    badge_cols = cols[rows < B.ROW(1.0)]
    ink_centre = (badge_cols.min() + badge_cols.max() + 1) / 2
    assert abs(ink_centre - np.median(centre_u) * B.W) <= 1


def test_print_stands_with_its_top_toward_the_head_end(maps):
    """The line of small print is over the badge, toward the head end (higher rows: the head end is the picture's
    foot), and the maker's name is at that side of the badge."""
    ink = ink_mask(maps)
    rows, _ = np.nonzero(ink)
    line = rows[rows > B.ROW(1.05)]
    badge = rows[rows < B.ROW(1.0)]
    assert len(line) > 150 and len(badge) > 3000 and line.min() > badge.max()
    assert abs(B.ROW(B.LINE_AT) - (line.min() + line.max()) / 2) < 4
    # Recover the print in head-up orientation and compare the lettering,
    # spear and frame with the approved artwork at the atlas resolution.
    with Image.open(B.BADGE_ART) as source:
        art = source.convert("RGB")
        reference = art.crop((52, 3, 288, 171)).convert("L")
    width = round(B.BADGE_WIDTH * B.PX_X)
    height = round(B.BADGE_WIDTH * reference.height / reference.width * B.PX_Y)
    x = round(B.COL(0) - width / 2)
    y = round(B.ROW(B.BADGE_AT) - height / 2)
    actual = maps["co"][y:y + height, x:x + width, 0][::-1]
    expected = np.asarray(reference.resize((width, height), Image.Resampling.LANCZOS))
    assert np.corrcoef(actual.ravel(), expected.ravel())[0, 1] > .96


def test_sheet_is_clean(maps):
    colour = np.asarray(maps["co"], float)
    rows, cols = np.nonzero(ink_mask(maps))
    clear = np.ones(colour.shape[:2], bool)
    clear[rows.min() - 6:rows.max() + 7, cols.min() - 6:cols.max() + 7] = False      # (the print and its soft edge)
    top = colour[:, :B.W // 2][clear[:, :B.W // 2]]
    assert np.abs(top - B.OLIVE).max() < 2.0                         # the top face: one even olive, no scratch at all
    bottom = colour[:, B.W // 2:]
    marked = np.linalg.norm(bottom - B.OLIVE, axis=-1) > 3.0
    assert 0 < marked.mean() < 0.012                                 # the bottom face: a few hairlines, under 1.2 % of it
    assert np.abs(bottom - B.OLIVE).max() < 12                       # and faint
    normal = np.asarray(maps["nohq"], float)
    assert np.abs(normal[:, :B.W // 2, :2] - 127.5).max() < 1.0      # the top face is flat
    smdi = np.asarray(maps["smdi"], float)
    assert abs(np.median(smdi[..., 1]) - B.SPEC) < 1 and abs(np.median(smdi[..., 2]) - B.GLOSS) < 1


def test_pictures_are_in_the_addon():
    for kind in ("co", "nohq", "smdi"):
        assert (ROOT / ("addons/acme_sked/data/sked_hdpe_%s.paa" % kind)).stat().st_size > 20000


def test_badge_lies_where_the_old_label_lay_and_the_label_is_gone():
    """The sheet carried a made-up black data label (0.85 to 0.915 m toward the head, 13 cm wide) in the gap between
    the head straps. The badge is printed there instead, and the label's plate has no area left in either model."""
    assert 0.85 < B.BADGE_AT < 0.915
    for name in B.LABEL_MODELS:
        model = (ROOT / "addons/acme_sked" / name).read_bytes()
        found = B.old_label(model)
        assert [level for level, _, _ in found] == [0.0, 0.75, 1.0], name
        for _, offsets, places in found:
            assert len(offsets) == 9 and len(set(places)) == 1, name
    # (running the tool again leaves the models as they are)
    assert all(moved == 0 for _, _, moved in B.drop_old_label(write=False))
