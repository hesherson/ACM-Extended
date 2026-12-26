"""B273 production layout geometry across screen ratios and nested action states.

The assertions consume the authored SQF rectangles, not a separately copied layout.
They verify real interaction bounds; Arma renderer acceptance remains an in-game check.
"""
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[3]
LAYOUT = (ROOT / "addons/acm_extended/functions/fn_layoutTransfusionMenu.sqf").read_text()
DIALOG = (ROOT / "addons/circulation/TransfusionMenu_Dialog.hpp").read_text()


# The layout is authored in reference pixels of a 1920 x 1080 canvas on an 8 px grid.
GRID = 8
WINDOW_PX = (216, 88, 1488, 904)


def fraction(px):
    x, y, w, h = px
    return x / 1920, y / 1080, w / 1920, h / 1080


def fixed_layout_px():
    # The first forEach after _place is the closed main-menu rectangle list.
    start = LAYOUT.index("// The entire BodyBackground rect")
    block = LAYOUT[start:LAYOUT.index("private _yButton", start)]
    rows = re.findall(r"\[(\d{5}),(\d+),(\d+),(\d+),(\d+)\]", block)
    assert rows, "authored main-menu rectangles not found"
    return {int(row[0]): tuple(int(value) for value in row[1:]) for row in rows}


def fixed_layout():
    # Canvas fractions, as the placement helper produces them at runtime.
    return {idc: fraction(px) for idc, px in fixed_layout_px().items()}


def test_placement_helper_scales_reference_pixels_and_the_window_matches_the_grid():
    assert "[_uiX + _x * _ux,safeZoneY + _y * _uy,_w * _ux,_h * _uy]" in LAYOUT
    assert "private _ux = _uiW / 1920;" in LAYOUT and "private _uy = safeZoneH / 1080;" in LAYOUT
    x, y, w, h = WINDOW_PX
    assert f"[_uiX + {x} * _ux,safeZoneY + {y} * _uy,{w} * _ux,{h} * _uy]" in LAYOUT


def test_every_authored_rectangle_sits_on_the_eight_pixel_grid():
    rows = re.findall(r"\[(\d{5}),(\d{1,4}),(\d{1,4}),(\d{1,4}),(\d{1,4})\](?: call _place|,|\n)", LAYOUT)
    assert len(rows) > 30
    for idc, *values in rows:
        assert all(int(value) % GRID == 0 for value in values), (idc, values)
    # Runtime-anchored pieces (action menus, their cells, the warmer confirmation) use grid steps too.
    start = LAYOUT.index("private _menuRect = {")
    steps = re.findall(r"(\d+) \* _u[xy]", LAYOUT[start:LAYOUT.index("// Pause/play and the action menus live on the cards now.")])
    assert len(steps) >= 12
    assert all(int(step) % 4 == 0 for step in steps) and {int(step) % GRID for step in steps} <= {0, 4}
    assert all(value % GRID == 0 for value in WINDOW_PX)


def rect(idc, aspect, origin=(-0.3, -0.1)):
    # Bag Actions expands into the service slot only when Prime/Flush is absent.
    # Use its widest authored branch for the main-menu interaction bounds.
    x, y, w, h = fixed_layout()[idc]
    canvas = min(aspect, 1.7777778)
    canvas_x = origin[0] + (aspect - canvas) / 2
    return canvas_x + canvas * x, origin[1] + y, canvas * w, h


def overlap(a, b):
    x, y, w, h = a
    xx, yy, ww, hh = b
    return min(x + w, xx + ww) > max(x, xx) + 1e-8 and min(y + h, yy + hh) > max(y, yy) + 1e-8


@pytest.mark.parametrize("aspect", [4/3, 16/9, 21/9, 32/9])
def test_all_main_interaction_rectangles_fit_window_and_do_not_overlap(aspect):
    canvas = min(aspect, 1.7777778)
    canvas_x = -0.3 + (aspect - canvas) / 2
    wx, wy, ww, wh = fraction(WINDOW_PX)
    bounds = (canvas_x + wx * canvas, -0.1 + wy, ww * canvas, wh)
    # Inventory's prepared overlay shares its stock-list rectangle intentionally, and the
    # nonselectable empty captions occupy their owning list; omit only those overlays.
    # The old header buttons (pause 86006, the two action-menu openers 86170/86172) are parked
    # and hidden: each card carries its own pause/play and menu button instead.
    assert '{[(_display displayCtrl _x),"show",false] call ACME_fnc_transfusionUiSet;} forEach [86006,86170,86172];' in LAYOUT
    ids = [86002, 86004, 86128, 86129,
           86214, 86144, 86005, 86130, 86127, 86121, 86122, 86171, 86126]
    boxes = [rect(idc, aspect) for idc in ids]
    bx, by, bw, bh = bounds
    for idc, (x, y, w, h) in zip(ids, boxes):
        assert w > 0 and h > 0, idc
        assert bx <= x and by <= y, idc
        assert x + w <= bx + bw + 1e-8 and y + h <= by + bh + 1e-8, idc
    for i, a in enumerate(boxes):
        for j, b in enumerate(boxes[:i]):
            assert not overlap(a, b), (ids[i], ids[j])


def test_fluid_list_preserves_room_for_separate_y_bags_and_bracket():
    fluid = fixed_layout()[86004]
    x, _, w, h = fluid
    # B276 cards retain the native list identity and fit both independently selectable Y branches.
    row_expression = re.search(r"rowHeight = QUOTE\((.*?)\);", DIALOG).group(1)
    row_height = eval(row_expression, {"__builtins__": {}}, {"safeZoneH": 1})
    assert h / row_height >= 2
    assert int(h / row_height) >= 2
    # Cards span the whole column. The quiet bracket sits in the window margin beside it and
    # uses its actual card endpoint rather than consuming a permanent native-list inset.
    card_left = x
    rail_left = card_left - .006
    assert rail_left >= fraction(WINDOW_PX)[0] and rail_left < card_left
    bracket = (ROOT / "addons/acm_extended/functions/fn_paintTransfusionYBracket.sqf").read_text()
    assert "private _cardLeft = if (_cardsReady) then {(_cardPoints select 0) select 0}" in bracket
    assert fixed_layout_px()[86004][0] + fixed_layout_px()[86004][2] == 648
    assert w >= 0.19


def authored_place_px(idc, occurrence=0):
    rows = re.findall(rf"\[{idc},(\d+),(\d+),(\d+),(\d+)\] call _place", LAYOUT)
    assert len(rows) > occurrence
    return tuple(int(v) for v in rows[occurrence])


def authored_place(idc, occurrence=0):
    return fraction(authored_place_px(idc, occurrence))


@pytest.mark.parametrize("has_service", [False, True])
def test_line_flow_service_and_details_have_distinct_rows(has_service):
    # Pause/play and the action menus now live on each card, so the fluid list starts at the
    # top of its column. Details stay visible inline below the unchanged body map.
    fluids = fixed_layout()[86004]
    details = fixed_layout()[86171]
    assert not overlap(fluids, details)
    assert fluids[1] == fixed_layout()[86214][1], "fluid cards no longer start on the tab row"
    assert not overlap(details, fixed_layout()[86129])
    if has_service:
        service = authored_place(86143)
        assert not overlap(service, fluids)
        assert not overlap(service, details)
        assert service[1]+service[3] < fixed_layout()[86128][1]
        # Prime/Flush shares its row with the inventory action on the other column.
        assert (service[1], service[3]) == (authored_place(86141)[1], authored_place(86141)[3])



@pytest.mark.parametrize("mode", ["loose", "prepared", "blood"])
def test_spike_and_y_setup_keep_inventory_list_and_prepared_list_selectable(mode):
    candidates = re.findall(r"\[86141,(\d+),(\d+),(\d+),(\d+)\] call _place", LAYOUT)
    spike = fraction(next(tuple(map(int, row)) for row in candidates
                          if (int(row[2]) == {"prepared":128,"blood":368,"loose":408}[mode])))
    assert not overlap(spike, fixed_layout()[86005])
    assert not overlap(spike, fixed_layout()[86130])
    assert not overlap(spike, fixed_layout()[86127])
    if mode == "blood":
        # Occurrence 0 is Dismantle Set, the same control's row in Prepared IV sets (B443).
        y_setup = authored_place(86142, 1)
        dropdown = authored_place(86212)
        # The dropdown substitutes Spike Bag for Y setup in the same action slot.
        assert spike == y_setup
        assert '[_yButton,"show",!(_display getVariable ["ACME_txSpikeDropdown",false])]' in LAYOUT
        assert not overlap(dropdown, y_setup)
        assert not overlap(dropdown, spike)
        assert dropdown[1] == y_setup[1]
    elif mode == "prepared":
        # v1.4.1.2: Hang Set, Prep Infusion and Dismantle Set share one row, Dismantle Set on the right, with the set
        # list at full height above them. Without a Dismantle Set the two buttons split the row as before.
        prep = authored_place(86121, 0)
        dismantle = authored_place(86142, 0)
        sets = fixed_layout()[86145]
        row_px = [authored_place_px(86141, [int(r[2]) for r in candidates].index(128)),
                  authored_place_px(86121, 0), authored_place_px(86142, 0)]
        assert [r[1] for r in row_px] == [528] * 3 and [r[3] for r in row_px] == [32] * 3
        assert row_px[0][0] == 1272 and row_px[2][0] + row_px[2][2] == 1680
        assert row_px[0][0] + row_px[0][2] + 8 == row_px[1][0] and row_px[1][0] + row_px[1][2] + 8 == row_px[2][0]
        assert all(v % 8 == 0 for r in row_px for v in r)
        for a, b in ((spike, prep), (spike, dismantle), (prep, dismantle)):
            assert not overlap(a, b)
        for button in (spike, prep, dismantle):
            assert not overlap(button, sets)
        assert "[86145,1272,240,408,240] call _place;" not in LAYOUT
        plain = fraction(next(tuple(map(int, row)) for row in candidates if int(row[2]) == 200))
        assert not overlap(plain, authored_place(86121, 1)) and plain[1] == authored_place(86121, 1)[1]


def menu_slots_source():
    functions = ROOT / "addons/acm_extended/functions"
    return "".join(f"ACME_fnc_{name}={{" + (functions / f"fn_{name}.sqf").read_text() + "};"
                   for name in ("transfusionCardWindow", "transfusionMenuSlots"))


def test_action_menu_opens_inside_its_own_card_and_pushes_the_rest_down():
    from test_menu_death_lifecycle import execute
    # Production slot math for the five-slot fluid list (the menu takes two card pitches) and the
    # two-slot infusion list (one pitch), for every list length, selection and scroll position: the
    # menu's card is always in view, the menu fits under it inside the list, and the list shows
    # exactly that many cards fewer.
    execute(menu_slots_source() + r"""
        {
            _x params ["_capacity","_span"];
            for "_count" from 1 to 8 do {
                for "_s" from 0 to (_count-1) do {
                    for "_start" from 0 to _count do {
                        ([_count,_capacity,_start,_s,_span] call ACME_fnc_transfusionMenuSlots) params ["_offset","_rows","_slot","_n"];
                        [_n==_span && {count _rows==_capacity},"menu changed its size or the card pool"] call _check;
                        [(_rows select _slot)==_s,"menu lost its own card"] call _check;
                        [_slot+_n<=_capacity-1,"menu left its list"] call _check;
                        {
                            private _expected=if (_forEachIndex<_capacity-_n && {_offset+_forEachIndex<_count}) then {_offset+_forEachIndex} else {-1};
                            [_x==_expected,"cards beside the open menu are not one unbroken run"] call _check;
                        } forEach _rows;
                        // The renderer stores the offset; the layout reads it back and must agree.
                        [([_count,_capacity,_offset,_s,_span] call ACME_fnc_transfusionMenuSlots) isEqualTo [_offset,_rows,_slot,_n],"menu moved on an unchanged refresh"] call _check;
                    };
                };
            };
            // Without a selection the menu still has a stable place under the first card.
            ([3,_capacity,0,-1,_span] call ACME_fnc_transfusionMenuSlots) params ["","","_slot","_n"];
            [_slot==0 && {_n==_span},"lost selection moved the menu out of the list"] call _check;
        } forEach [[5,2],[2,1]];
    """)
    cards = (ROOT / "addons/acm_extended/functions/fn_updateTransfusionCards.sqf").read_text()
    assert "([lbSize _list,_capacity,_offset,lbCurSel _list,[2,1] select (_idc == 86129)] call ACME_fnc_transfusionMenuSlots)" in cards
    assert "{[86004,2] call _menuRect}" in LAYOUT and "{[86129,1] call _menuRect}" in LAYOUT
    assert '_display getVariable [format ["ACME_txCardOffset_%1",_idc],0],lbCurSel _list,_span] call ACME_fnc_transfusionMenuSlots)' in LAYOUT
    # Cards after the menu sit below it, the menu starts flush under its card, and the next card
    # keeps the normal 8 px gap. The menu is a drawer of the card's own width in the dropdown material.
    assert "private _slotY = _py + (_slot + ([0,_menuSpan] select (_menuOpen && {_slot > _menuSlot}))) * (_rowH + _gap);" in cards
    assert "private _cardRect = [_px,_slotY,_w,_rowH];" in cards
    assert "[_rect select 0,(_rect select 1) + _slot * _pitch + _rowH,_rect select 2,_pitches * _pitch]" in LAYOUT
    assert '[_menuFrame,[_px,_slotY + _rowH,_w,_menuSpan * (_rowH + _gap)],"dropdown",0.007,_visible && {!_reactPane}] call ACME_fnc_transfusionRoundedFrame;' in cards
    # Dropdown rows are flat: their frame shows only as a plain highlight under the pointer or focus.
    assert 'private _flatRow = (ctrlIDC _button) in [86007,86146,86147,86134,86148,86120,86194,86195,86131,86132,86133,86149];' in LAYOUT
    assert "ctrlShown _button && {_selectedFrame || {!_flatRow}},_tint] call ACME_fnc_transfusionRoundedFrame;" in LAYOUT
    assert '_frameRect = [(_frameRect select 0) - 8 * _ux,_frameRect select 1,(_frameRect select 2) + 16 * _ux,_frameRect select 3];' in LAYOUT
    # Every row is left-aligned (ST_LEFT), so its label starts on the card's 72 px text edge.
    config = (ROOT / "addons/acm_extended/config.cpp").read_text(encoding="utf-8")
    dialog = (ROOT / "addons/circulation/TransfusionMenu_Dialog.hpp").read_text(encoding="utf-8")
    styles = (ROOT / "addons/acm_extended/TransfusionMenu_Styles.hpp").read_text(encoding="utf-8")

    def style_of(source, name):
        block = source[source.index(f"class {name}"):]
        # A class ends at a closing brace on its own line; array values close theirs mid-line.
        return int(re.search(r"\bstyle = (\d);", block[:re.search(r"\n\s*\};", block).start()]).group(1))

    for name in ("ACME_PullBagButton", "ACME_InjectMedicationBagButton", "ACME_HangBagButton",
                 "ACME_PressureInfuserButton", "ACME_MoveInfusionButton", "ACME_AdjustInfusionButton"):
        assert style_of(config, name + ":") == 0, name
    assert style_of(dialog, "MoveBagButton:") == 0 and style_of(styles, "ACME_TransfusionMenuRow:") == 0
    # The centered buttons that share those base classes say so themselves.
    for name in ("ACME_PrepMedicationBagButton", "ACME_DropSetButton"):
        assert style_of(config, name + ":") == 2, name
    for idc in (86194, 86195):
        assert f'[{idc},"ACME_TransfusionMenuRow",' in LAYOUT
    assert "private _textX = _pad + _iconColumnW + 8 * _ux;" in cards and "private _pad = 8 * _ux;" in cards and "private _iconColumnW = 56 * _ux;" in cards
    assert LAYOUT.count('"popup"') == 0


@pytest.mark.parametrize("menu", ["bag", "infusion"])
def test_native_action_buttons_fit_popover_without_overlap(menu):
    from test_menu_death_lifecycle import execute
    start = LAYOUT.index("private _menuCell = {")
    cell = LAYOUT[start:LAYOUT.index("};", start) + 2]
    # Two fluid pitches (56 px cards) or one infusion pitch (96 px card), 8 px gaps.
    lx, ly, lw, lh = fixed_layout_px()[86004 if menu == "bag" else 86129]
    capacity, span, cells = (5, 2, 8) if menu == "bag" else (2, 1, 5)
    card_h = (lh - GRID * (capacity - 1)) // capacity
    menu_h = span * (card_h + GRID)
    assert menu_h == 32 + 24 * ((cells + 1) // 2), "menu pitches do not hold every action row"
    actions = "[86007,86146,86147,86134,86148,86120,86194]" if menu == "bag" else "[86131,86132,86133,86149]"
    assert "} forEach " + actions + ";" in LAYOUT and actions.count(",") + 2 == cells
    assert f'private _warmerCell = [7,4] select (_menu == "infusion");' in LAYOUT
    execute(r"""
        private _ux=1.7777778/1920;private _uy=1/1080;private _cells=[];
        ACME_fnc_transfusionUiSet={_cells pushBack (_this select 2);true};
    """ + cell + f"""
        private _rect=[{lx}*_ux,{ly}*_uy,{lw}*_ux,{menu_h}*_uy];
        for "_i" from 0 to {cells - 1} do {{[_i,_rect,_i] call _menuCell;}};
    """ + r"""
        private _e=0.00001;
        {
            _x params ["_cx","_cy","_cw","_ch"];
            [_cx>=(_rect select 0)+72*_ux-_e && {_cx+_cw<=(_rect select 0)+(_rect select 2)-16*_ux+_e},"action left the menu sideways"] call _check;
            [abs (_cx-(_rect select 0)-([72,240] select (_forEachIndex mod 2))*_ux)<_e,"action label is off the card's text edge or its column"] call _check;
            [_cy>=(_rect select 1)+16*_uy-_e && {_cy+_ch<=(_rect select 1)+(_rect select 3)-16*_uy+_e},"action left the menu vertically"] call _check;
            [abs (_cw-152*_ux)<_e && {abs (_ch-24*_uy)<_e},"action cell is off the grid"] call _check;
            private _index=_forEachIndex;
            {
                _x params ["_ox","_oy","_ow","_oh"];
                if (_forEachIndex<_index) then {
                    [!((_cx+_cw) min (_ox+_ow)>(_cx max _ox)+_e && {(_cy+_ch) min (_oy+_oh)>(_cy max _oy)+_e}),"two actions overlap"] call _check;
                };
            } forEach _cells;
        } forEach _cells;
    """)
    # Popovers stay in the patient pane and leave the body-map destinations clickable.
    assert (lx + lw) / 1920 < 0.35


def test_body_canvas_uses_one_unchanged_native_rect_for_every_overlay():
    block = DIALOG.split("class BodyBackground: RscPictureKeepAspect {", 1)[1].split("};", 1)[0]
    expressions = dict(re.findall(r"\b([xywh]) = QUOTE\((.*?)\);", block))
    env = {"ACM_UI_CANVAS_X": 0, "ACM_UI_CANVAS_W": 1, "safeZoneY": 0, "safeZoneH": 1}
    actual = tuple(eval(expressions[key], {"__builtins__": {}}, env) for key in "xywh")
    assert actual == pytest.approx((0.5 - 1/6.8, 0.5 - 1/3.5, 1/3.4, 1/1.75))
    # IV, IO, and tourniquet artwork retain that same inherited box, with no child-specific offset.
    for name in ["BodyBackground_IO_Torso", "BodyBackground_Tourniquet_RightArm"]:
        block = DIALOG.split(f"class {name}: BodyBackground {{", 1)[1].split("};", 1)[0]
        assert not re.search(r"\b[xywh]\s*=", block)
    assert not re.search(r"\[(?:8601[0-4]|8602\d|8603[0-5]),", LAYOUT)
