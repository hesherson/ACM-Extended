"""Regression cases for transport height and the overlapping tag-editor controls."""
from test_menu_death_lifecycle import ROOT, read, execute


def test_talon_end_heights_and_ground_release():
    src = (ROOT / "addons/acme_sked_ace/functions/fn_dragLocal.sqf").read_text()
    step = src[src.index("    private _rearLevel"):src.index("    // how far along")]
    step = step.replace("isNull _mate", "false").replace("eyePos _unit", "[0,0,1.8]")
    step = step.replace("eyePos _mate", "[0,0,1.6]").replace("diag_deltaTime", "0.05")
    step = step.replace('_body setVariable ["acme_drag_clear",_clear,true]', '_body setVariable ["acme_drag_clear",_clear]')
    execute("""
        private _state=[]; _state resize 22; _state set [3,false]; _state set [20,0]; _state set [21,0];
        private _target=missionNamespace; private _body=_target; private _unit=objNull; private _lift=.5;
        private _dropped=false; acme_sked_fnc_dragStop={_dropped=true};
        private _leadLevel=1; _target setVariable ["acme_carry_liftLevel",0];
        private _tick={private _zFront=0; private _zRear=0; private _side=0;
    """ + step + """};
        call _tick;
        [abs ((_state select 20)-.06)<.0001 && {(_state select 21)==0},"head end jumped or feet followed"] call _check;
        for "_i" from 1 to 45 do {call _tick;};
        [abs ((_state select 20)-1.8)<.0001 && {!_dropped},"head level or single-end drop"] call _check;
        _target setVariable ["acme_carry_liftLevel",1]; _leadLevel=0;
        for "_i" from 1 to 45 do {call _tick;};
        [(_state select 20)==0 && {abs ((_state select 21)-1.6)<.0001} && {!_dropped},"rear independence"] call _check;
        _target setVariable ["acme_carry_liftLevel",0]; call _tick;
        [!_dropped,"released before ground contact"] call _check;
        for "_i" from 1 to 45 do {call _tick;};
        [_dropped && {(_state select 21)==0},"did not set down"] call _check;
    """)


def test_medical_recovery_holds_attached_casualty_without_changing_consciousness():
    hold = (ROOT / "addons/acme_sked_ace/functions/fn_holdWake.sqf").read_text()
    hold = hold.replace("local _patient", "true").replace("alive _patient", "true")
    hold = hold.replace("isNull objectParent _patient", "true").replace("isNull _litter", '(_litter isEqualTo objNull)')
    hold = hold.replace("toLowerANSI animationState _patient", '"standing"').replace("toLowerANSI _pose", "_pose")
    execute("""
        private _patient=missionNamespace; private _poseCalls=0; private _lying=false;
        ACM_core_fnc_setLyingState={_lying=_this select 1;};
        acme_sked_fnc_patientPose={"wrapped"};
        ace_common_fnc_doAnimation={_poseCalls=_poseCalls+1;};
        ACME_fnc_patientAnimHeld={false};
        private _hold={""" + hold + """};
        _patient setVariable ["acme_sked_litter", "talon"];
        private _result=[_patient] call _hold;
        [_result && {_lying} && {_poseCalls==1},"attached wake did not maintain lying pose"] call _check;
        _patient setVariable ["acme_sked_loading",true]; [_patient] call _hold;
        [_poseCalls==1,"release sequence interrupted"] call _check;
        _patient setVariable ["acme_sked_litter",objNull];
        [!([_patient] call _hold),"unattached wake claimed by litter"] call _check;
    """)
    assert "setUnconscious" not in hold


def test_tag_editor_owns_both_page_buttons_and_backings():
    carousel = read("skCarouselRender")
    nav = carousel.split("private _showNavigation = {", 1)[1].split("private _expanded =", 1)[0]
    assert "_button ctrlShow _visible" in nav and "_button ctrlEnable (_visible && {!_injectBusy})" in nav
    assert "forEach [84150,84152]" in nav and "forEach [84153,84157," in nav
    assert "[!_editMode] call _showNavigation" in carousel
    for route in ('if (_flush != "") exitWith {', "if (_n < 1) exitWith {"):
        assert "[true] call _showNavigation" in carousel.split(route, 1)[1].split(";", 1)[0]
    assert "_done ctrlShow _editMode" in carousel


def test_row_refresh_and_hover_avoid_idle_paints():
    tick = read("skUiTick")
    guard = next(s for s in tick.splitlines() if "if (" in s and "ACME_SK_NextRefresh" in s)
    assert "!_body" in guard and "!_durationEditOwnsFocus" in guard
    assert "call ACME_fnc_skMedicationSync" not in tick
    assert "call ACME_fnc_skMedicationStockRefresh" not in tick
    assert "ACME_SK_FlashAt" not in tick
    assert "_paintKey isEqualTo" in read("skListRefresh")
    layout = read("layoutTransfusionMenu")
    hooks = [line for line in layout.splitlines() if "ACME_txRound" in line and "ctrlAddEventHandler" in line]
    assert len(hooks) == 4 and all("call ACME_fnc_layoutTransfusionMenu" not in line for line in hooks)
    assert "ctrlSetFade" not in read("transfusionVisualTick")
