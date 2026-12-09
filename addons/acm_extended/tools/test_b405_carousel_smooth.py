"""B405: smooth, cheap syringe carousel.

Source contracts for the engine-interpolated slide (no per-frame SQF), the single per-frame store normalisation,
bounded hit boxes, no repeated syringes with fewer than five, live store repaint, pointer retention, held-key
release, slow-push plunger ownership and mouse-wheel stepping. Comments are ignored by the token checks.
"""
from pathlib import Path
from source_scan import lex, render

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / 'functions'


def src(name):
    return (F / f'fn_{name}.sqf').read_text(encoding='utf-8')


def toks(text):
    return render(lex(text))


def has(text, fragment):
    return toks(fragment) in toks(text)


def test_store_normalised_once_per_frame_and_returns_a_copy():
    s = src('skStoreEnsureIds')
    assert has(s, '(_cache select 0) == diag_frameNo')
    assert has(s, '(_cache select 1) isEqualTo _owner')
    assert has(s, '(_cache select 2) isEqualTo _raw')
    assert has(s, 'exitWith {+(_cache select 3)}')
    assert has(s, 'uiNamespace setVariable ["ACME_SK_StoreCache", [diag_frameNo, _owner, +(_owner getVariable ["ACME_narcStore", []]), +_store]];')


def test_every_store_write_invalidates_the_cache():
    commit = src('narcStoreCommit')
    reconcile = src('skInventoryReconcile')
    for text in (commit, reconcile):
        assert has(text, 'uiNamespace setVariable ["ACME_SK_StoreCache", []];')
    # Only these two functions write the store variable directly.
    writers = [p.name for p in F.glob('fn_*.sqf') if 'setVariable ["ACME_narcStore"' in p.read_text(encoding='utf-8', errors='ignore').replace(' ', '').replace('setVariable[', 'setVariable [')]
    assert sorted(writers) == ['fn_narcStoreCommit.sqf', 'fn_skInventoryReconcile.sqf'], writers


def test_untagged_rows_do_not_publish_on_every_read():
    s = src('skStoreEnsureIds')
    # The old unconditional rule is gone.
    assert not has(s, 'if ((_store findIf {count _x >= 3 && {(_x param [13,"",[""]]) != "inventoryB279"}}) >= 0) then {_changed = true;};')
    assert has(s, 'private _tries = _owner getVariable ["ACME_SK_BackingTries", createHashMap];')
    assert has(s, 'if ((_t select 0) < 3 && {_now >= (_t select 1)}) then {')


def test_native_import_is_throttled_while_open_and_reset_on_open_and_public_commit():
    s = src('skStoreEnsureIds')
    assert has(s, 'if (!_uiOpen || {_now >= (_owner getVariable ["ACME_SK_NextNativeImport", 0])}) then {')
    assert has(s, '_owner setVariable ["ACME_SK_NextNativeImport", _now + 0.5];')
    assert has(src('narcStoreCommit'), 'if (_public) then {\n    _owner setVariable ["ACME_SK_NextNativeImport", 0];')
    assert has(src('skInject'), '_medic setVariable ["ACME_SK_NextNativeImport", 0];')


def test_slide_is_engine_interpolated_with_analytic_remaining_shift():
    r = src('skCarouselRender')
    assert has(r, 'private _animSecs = uiNamespace getVariable ["ACME_SK_CarouselAnimSecs", 0.12];')
    assert has(r, 'private _remaining = if (_dur0 > 0 && {_until0 > _now}) then {_shift0 * ((_until0 - _now) / _dur0)} else {0};')
    assert has(r, '_slide = ((_remaining + _steps) max -2) min 2;')
    assert has(r, 'uiNamespace setVariable ["ACME_SK_CarouselAnimUntil", _until];')
    # Start pose at commit 0, then home over the remaining duration.
    assert has(r, '[_start, [0, 1] select _enter, 0] call _fnc_placeCard;')
    assert has(r, '[_home, 0, _duration] call _fnc_placeCard;')
    # Tag overlay and tag text move with the card.
    assert has(r, '_tag ctrlSetPosition [_x,_y,_w,_h];')
    assert has(r, '_tc ctrlSetPosition [_x+_w*0.247,_y+_h*(_lineY select _ln),_w*0.245,_h*_lineH];')
    # No per-frame SQF animation.
    for name in ('skCarouselRender', 'skCarouselMove', 'skDynamicLayout'):
        text = src(name)
        assert 'addPerFrameHandler' not in text and 'waitAndExecute' not in text and 'EachFrame' not in text, name


def test_instant_modes_and_zero_duration():
    r = src('skCarouselRender')
    assert has(r, 'private _instant = _editMode || {_hcActive} || {_injectBusy} || {_animSecs <= 0};')
    l = src('skDynamicLayout')
    assert has(l, 'private _layoutInstant = _editMode || {_layoutSecs <= 0}')
    assert has(src('skTagEditDone'), '[0] call ACME_fnc_skCarouselRender;')


def test_hit_boxes_never_animate_and_centre_box_is_bounded():
    r = src('skCarouselRender')
    assert has(r, '_hit ctrlShow _hitUsable; _hit ctrlEnable _hitUsable; _hit ctrlCommit 0;')
    assert has(r, '_activeHit ctrlShow _activeUsable; _activeHit ctrlEnable _activeUsable; _activeHit ctrlCommit 0;')
    assert has(r, 'if (_n > 1 && {!_editMode}) then {_hitW = _hitW min _dx;};')
    assert has(r, 'private _hitL = if (_off <= _lo) then {_hcx - _reach} else {_hcx - (_reach min (_dx/2))};')
    assert has(src('skDynamicLayout'), '_zone ctrlCommit 0;')


def test_fewer_than_five_never_repeat_a_syringe_and_picks_are_bounded():
    r = src('skCarouselRender')
    assert has(r, 'if (_n < 5) then {_lo = -(floor ((_n - 1) / 2)); _hi = ceil ((_n - 1) / 2);};')
    assert has(r, 'if ((_editMode && {_slot != 2}) || {_off < _lo} || {_off > _hi}) then {')
    for n in range(1, 13):
        lo, hi = (-2, 2) if n >= 5 else (-((n - 1) // 2), -(-(n - 1) // 2))
        offs = list(range(lo, hi + 1))
        assert len(offs) == min(n, 5)
        assert len({o % n for o in offs}) == len(offs), n
    assert has(src('skCarouselPick'), 'if (_offset != 0 && {_offset < (_range param [0, -2]) || {_offset > (_range param [1, 2])}}) exitWith {};')
    assert has(src('skCarouselMove'), 'if (_new != _idx) then {_moved = _dir * _steps;};')


def test_step_relayouts_only_on_expansion_change_and_caches_presentation():
    m = src('skCarouselMove')
    assert has(m, 'if (!_wasExpanded) then {[0] call ACME_fnc_skDynamicLayout;};')
    assert has(m, 'if (!_wasExpanded) then {call ACME_fnc_skBuildHotspots;} else {_d setVariable ["ACME_SK_NextHotspots", 0];};')
    r = src('skCarouselRender')
    assert has(r, 'if ((_c getVariable ["ACME_SK_Tex", -1]) isNotEqualTo _t) then {_c setVariable ["ACME_SK_Tex", _t]; _c ctrlSetText _t;};')
    assert has(r, 'if ((_tc getVariable ["ACME_SK_FontKey", []]) isNotEqualTo [_tagFont, _h*_lineFontH]) then {')
    assert has(src('skBuildHotspots'), 'if ((_input getVariable ["ACME_SK_Tip", -1]) isNotEqualTo _tip) then {_input setVariable ["ACME_SK_Tip", _tip]; _input ctrlSetTooltip _tip;};')


def test_tick_hotspots_ids_retention_hold_and_wheel():
    t = src('skUiTick')
    # B411: no hotspot pass while the tag editor covers the body.
    assert has(t, 'if (_body && {!(uiNamespace getVariable ["ACME_SK_TagEditMode",false])} && {_now >= (_d getVariable ["ACME_SK_NextHotspots", 0])}) then {')
    assert not has(t, 'if (_body && {_now >= (_d getVariable ["ACME_SK_NextBody", 0])}) then {')
    assert has(t, 'if !(_idsNow isEqualTo (_d getVariable ["ACME_SK_CarouselIds", _idsNow])) then {')
    assert has(t, 'private _mouse = getMousePosition;')
    assert has(t, 'if (_pointerIn || {_editingTag} || {_colorOpen} || {_heldDir != 0}')
    assert has(t, '{!isGameFocused || {(_now - (uiNamespace getVariable ["ACME_SK_CarouselHeldSeen", _now])) > 1.2}}')
    assert has(t, 'uiNamespace setVariable ["ACME_SK_CarouselWheelAt", _now + 0.08];')
    inj = src('skInject')
    assert has(inj, 'uiNamespace setVariable ["ACME_SK_CarouselHeldSeen", diag_tickTime];')
    assert has(inj, '_display displayAddEventHandler ["MouseZChanged", {')
    assert has(inj, 'uiNamespace setVariable ["ACME_SK_CarouselWheelQueue", ((_queue + _step) max -6) min 6];')
    assert has(inj, 'uiNamespace setVariable ["ACME_SK_CarouselAnim", [0, 0, 0]];')


def test_slow_push_plunger_only_on_its_own_syringe():
    h = src('hardcorePushTick')
    assert has(h, 'if (_idxUi >= 0 && {(uiNamespace getVariable ["ACME_SK_SelectedSyringeId", ""]) == _stableUi}')


def test_render_publishes_test_observable_state():
    r = src('skCarouselRender')
    assert has(r, '_d setVariable ["ACME_SK_CarouselSlots", _slotRecords];')
    assert has(r, '_slotRecords pushBack [_slot, _off, _e param [11,"",[""]], _home];')
    assert has(r, '_d setVariable ["ACME_SK_CarouselIds", _store apply {_x param [11,"",[""]]}];')
