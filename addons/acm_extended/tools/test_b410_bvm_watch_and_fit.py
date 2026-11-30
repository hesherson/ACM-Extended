"""B410 (2026-11-28): "i want the watch to automatically pull up when we are giving breaths. also, the character is not
aligned as well is it used to be when giving breaths ... sometimes the animation will be misaligned a little with where
the bag is". The source is read as text; how it plays is judged in game."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_the_watch_comes_up_with_the_bagging_and_goes_with_it():
    use = read("addons/breathing/functions/fnc_useBVM.sqf")
    start = use.index('[_medic, _patient, "start", serverTime + 1e6, _useOxygen] call ACME_fnc_bvmPose')
    cancel = use.index("}, { // On cancel")
    assert start < use.index("[true] call ACME_fnc_bvmWatch;") < cancel
    assert cancel < use.index("[false] call ACME_fnc_bvmWatch;") < use.index("}, { // PerFrame")
    assert "class bvmWatch {};" in read("addons/acm_extended/config.cpp")
    watch = read("addons/acm_extended/functions/fn_bvmWatch.sqf")
    # the game's own watch, as Feel Pulse shows it: a control on a title layer, no dialog
    assert '"ACME_bvmWatch" cutRsc ["RscTitleDisplayEmpty", "PLAIN", 0, false];' in watch
    assert '_display ctrlCreate ["RscWatch", 71597];' in watch and "createDialog" not in watch
    assert '_disp ctrlCreate ["RscWatch", 80003];' in read("addons/circulation/functions/fnc_feelPulse.sqf")
    # taken away: the control, the layer, the look-out
    off = watch[watch.index("if (!_show) exitWith {"):watch.index('if !(missionNamespace getVariable ["ACME_bvmWatch", true]) exitWith {};')]
    assert "ctrlDelete _watch;" in off and '"ACME_bvmWatch" cutText ["", "PLAIN"];' in off and "CBA_fnc_removePerFrameHandler" in off
    # whatever ended the bagging, it does not stay: looked after once a second
    assert 'isNull (missionNamespace getVariable ["ACM_breathing_BVMTarget", objNull])' in watch
    assert '!(missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false])' in watch
    assert "}, 1, []] call CBA_fnc_addPerFrameHandler;" in watch
    assert "GVAR(BVMTarget) = objNull;" in use
    # each player for himself, on by default
    settings = read("addons/acm_extended/XEH_settings.hpp")
    block = settings[settings.index('"ACME_bvmWatch",'):settings.index("// accessibility: the BVM ventilation visual cue.")]
    assert '"CHECKBOX"' in block and "    true,\n    2,\n" in block


def test_the_provider_at_the_head_keeps_to_the_mask_after_he_arrived():
    pose = read("addons/acm_extended/functions/fn_bvmPose.sqf")
    fit = pose[pose.index("// Keep both grips registered"):pose.index("            switch (_phase) do {")]
    # Both head and side grips track the settled face.
    assert 'if (_phase in ["in", "hold", "loop"]) then {' in fit
    # against the mask as it is drawn, at the distance his way there used
    assert "(getPosASLVisual _mask) vectorAdd (_axis vectorMultiply (_awOff + ([HEAD_D, PRONE_D] select (\"PRONE\" in _base))))" in fit
    assert "(getPosASLVisual _mask) vectorAdd (_axis vectorMultiply (_awOff + _dist))" in pose
    # only once the mask lies still, only past a dead band, never a jump across the casualty
    assert "((_last select 0) distance _rel) > 0.003" in fit and "(_now - (_last select 1)) >= 0.3" in fit
    assert "if ((_off > 0.012 || {(abs _turn) > 2}) && {_off < 0.3} && {(abs _turn) < 40}) then {" in fit
    # attached for the move (he may be held free for the look), eased, 10 cm a second, then left to be let go again
    assert fit.index("[_medic] call ACME_fnc_poseReattach;") < fit.index("_args set [11, [_from, _to, _now,")
    assert "((_off / 0.10) max ((abs _turn) / 40)) max 0.35" in fit
    assert "private _k = _s * _s * (3 - 2 * _s);" in fit and "_medic setDir (_d0 + _k * (_d1 - _d0));" in fit
    assert "_w set [2, _ground + _lift];" in fit
    assert "_medic vectorModelToWorld [_across, -0.7175, 0]" in fit
    assert "CBA_fnc_globalEvent" not in fit and "switchMove" not in fit   # no animation is touched


def test_the_view_turns_to_the_mask_once_when_the_hands_reach_the_bag():
    cam = read("addons/acm_extended/functions/fn_poseLookCam.sqf")
    aim = cam[cam.index("// Frame the equipment"):cam.index("// (a head turns")]
    assert '_bagView && {!_third}' in aim
    assert '((_bp select 3) select 3) in ["hold", "loop"]' in aim
    assert '(_bp select 1) isNotEqualTo (missionNamespace getVariable ["ACME_lookAimBase", ""])' in aim
    assert 'ACME_lookAimBase = _bp select 1;' in aim
    assert 'getPosASLVisual _mask' in aim and 'getPosASLVisual _bag' in aim
    assert 'ACME_lookAimBase = "";' in cam
    assert 'LOOK_BVM_HAND_CLEARANCE' in cam and '(_pivot select 2) max (_eye select 2)' in cam
