"""Regression checks for interrupted gestures and the vanilla idle overlay."""
import re

from test_sked_tow import ADDON, run_sqf


def test_idle_recovery_scope(tmp_path):
    post = (ADDON / "XEH_postInit.sqf").read_text()
    predicate = post[post.index("private _staleIdle ="):post.index("private _eligible =")]
    run_sqf(tmp_path, predicate + r"""
        private _idle = "aidlpercmstpsraswrfldnon_g04_player";
        private _walk = "amovpercmtacsraswrfldf";
        private _valid = true;
        {
            if (([_x select 0,_x select 1] call _staleIdle) isNotEqualTo (_x select 2)) then {_valid = false};
        } forEach [
            [_idle,_walk,true],
            [_idle,"amovpercmrunsraswrfldf",true],
            [_idle,"amovpknlmstpsraswrfldnon",true],
            [_idle,"amovppnemstpsraswrfldnon",true],
            [_idle,"amovpercmstpsraswrfldnon",false],
            [_idle,"amovpercmstpslowwrfldnon",false],
            [_idle,"acme_litter_side",false],
            [_idle,"",false],
            ["aidlpercmstpsraswrfldnon_g01",_walk,false],
            ["<none>",_walk,false],
            ["gestureempty",_walk,false],
            ["acme_transferhold",_walk,false],
            ["gesturereloadmx",_walk,false]
        ];
        if (_valid) then {diag_log "TOW_PASS"};
    """)


def test_no_literal_zero_gesture_blends():
    for file in ADDON.parent.rglob("*.sqf"):
        source = file.read_text(encoding="utf-8", errors="replace")
        assert not re.search(r"\bswitchGesture\s*\[\s*[^,\]]+,[^,\]]+,\s*0(?:\.0*)?\s*[,\]]",
                             source, re.I), file


def test_pending_transfer_also_checks_for_interruption():
    source = (ADDON / "functions/fn_transferSelect.sqf").read_text()
    gate = source.split("private _canHold =")[1].split(";")[0]
    for condition in ("local _actor", "alive _actor", "ACE_isUnconscious", "INCAPACITATED",
                      "isNull objectParent _actor", "ace_common_fnc_player"):
        assert condition in gate
    assert source.count("if (_canHold &&") == 2
    assert 'if (_canHold && {_selection param [2,false]}' in source


def test_iv_retry_cannot_supersede_new_command():
    functions = ADDON.parent / "acm_extended/functions"
    gesture = (functions / "fn_hangBagGesture.sqf").read_text()
    stop = (functions / "fn_hangBagStop.sqf").read_text()
    stand = (functions / "fn_ivStandRequest.sqf").read_text()
    for action in (gesture, stop):
        assert 'setVariable ["ACME_hang_GestureSerial"' in action
    for callback in (gesture, stand):
        assert '_serial != (' in callback
        assert 'ACME_hang_GestureSerial' in callback.split('_serial != (')[1].split(')')[0]
    assert '[_unit, _state, _serial]' in gesture
    assert '[_medic, "ACME_HangBagArmNone", _remoteOnly]' in stop


def test_iv_retry_respects_interruption(tmp_path):
    source = (ADDON.parent / "acm_extended/functions/fn_hangBagGesture.sqf").read_text()
    callback = source.split("[{", 1)[1].split("}, [_unit, _state, _serial]", 1)[0]
    # Substitute the engine-only inputs and record the actual switch requests.
    callback = (callback.replace("toLowerANSI gestureState _unit", "_layer")
                .replace("toLowerANSI", "toLower")
                .replace("local _unit", "_owned")
                .replace("objectParent _unit", "_vehicle")
                .replace("lifeState _unit", "_life")
                .replace("_unit switchGesture", "_calls pushBack"))
    run_sqf(tmp_path, "private _retry = {" + callback + "};" + r"""
        private _p = "Man" createVehicle [0,0,0];
        _p setVariable ["ACME_hang_GestureSerial",2];
        private _ok = true;
        {
            _x params ["_serial","_layer","_owned","_life","_vehicle","_expected"];
            private _calls = [];
            [_p,"ACME_HangBagArmHold",_serial] call _retry;
            if (_calls isNotEqualTo _expected) then {_ok = false};
        } forEach [
            [1,"<none>",true,"HEALTHY",objNull,[]],
            [2,"<none>",false,"HEALTHY",objNull,[]],
            [2,"acme_transferhold",true,"HEALTHY",objNull,[]],
            [2,"gesturereloadmx",true,"HEALTHY",objNull,[]],
            [2,"<none>",true,"HEALTHY",_p,[]],
            [2,"acme_hangbagarmup",true,"INCAPACITATED",objNull,[["GestureEmpty",0,1,false]]],
            [2,"<none>",true,"HEALTHY",objNull,[["ACME_HangBagArmHold",0,1,false]]]
        ];
        if (_ok) then {diag_log "TOW_PASS"};
    """)
