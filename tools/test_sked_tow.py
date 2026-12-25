"""Exercise the actual tow trajectory with measured grip/socket dimensions."""
import math
import os
import re
from pathlib import Path
import shutil
import subprocess

import pytest

from build_talon_strap_arcs import read_lod0


ADDON = Path(__file__).resolve().parents[1] / "addons/acme_sked_ace"


def test_sleeve_and_tail_have_textured_surfaces():
    for model, texture in [("drag_tow_handle", "drag_grip_rubber_co.paa"),
                           ("webbing/drag_tail", "drag_nylon_co.paa")]:
        _, _, faces, _ = read_lod0(ADDON / "anim" / (model + ".p3d"))
        panels = [corners for corners, _, tex, _ in faces if tex.endswith(texture.encode())]
        assert panels and (ADDON / "anim" / texture).is_file()
        assert all(len({(u, v) for _, _, u, v in corners}) >= 3 for corners in panels)


@pytest.mark.parametrize("state", ["Open", "Wrapped"])
def test_fixed_tow_coordinates_match_model(state):
    from build_ventway_o2 import read

    sked = ADDON.parent / "acme_sked"
    cfg = (sked / "config.cpp").read_text().split(f"class ACME_SKED_{state}: ACME_SKED_Base", 1)[1]
    def coordinates(key):
        return tuple(map(float, re.search(key + r"\[\] = \{([^}]+)", cfg)[1].split(",")))

    lods = read(sked / f"sked_{state.lower()}.p3d")
    mem = next(lod for lod in lods if b"tow" in dict(lod["tags"]))
    selected = dict(mem["tags"])[b"tow"]
    (x, z, y, _), = [p for p, flag in zip(mem["pts"], selected) if flag]
    assert coordinates("acmeTowRest") == pytest.approx((x, y, z), abs=.00001)
    root_x, root_y, root_z = coordinates("acmeTowRoot")
    tow = dict(lods[0]["tags"])[b"tow_strap"]
    vertices = [(x, y, z) for (x, z, y, _), flag in zip(lods[0]["pts"], tow) if flag]
    for side in [-.08, .08]:
        assert min(math.dist((root_x + side, root_y, root_z), v) for v in vertices) < .009


def run_sqf(tmp_path, code):
    vm = os.environ.get("SQFVM") or shutil.which("sqfvm")
    if not vm:
        pytest.skip("SQF-VM required")
    case = tmp_path / "tow.sqf"
    case.write_text(code)
    result = subprocess.run([vm, "--automated", "--suppress-welcome", "--no-work-print",
                             "--no-execute-print", "--input-sqf", str(case)],
                            capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    assert result.returncode == 0 and "TOW_PASS" in output and "[ERR]" not in output, output


def test_release_motion_and_contact(tmp_path):
    trajectory = (ADDON / "functions/fn_towTrajectory.sqf").read_text()
    run_sqf(tmp_path, "private _fall = {" + trajectory + "};" + r"""
        private _roots = [[-.08,0,5.02],[.08,0,5.02]];
        private _start = [0,.8,5.85];
        private _axis = [1,0,0];
        private _flat = {[5,[0,0,1]]};
        private _ramp = {[5 + .3*((_this select 0) select 0),vectorNormalized [-.3,0,1]]};
        private _walk = [_roots,_start,_axis,[1.2,0,0],1.5,_flat] call _fall;
        private _idle = [_roots,_start,_axis,[0,0,0],1.5,_flat] call _fall;
        private _taut = [_roots,_start,_axis,[0,10,0],1.5,_flat] call _fall;
        private _slope = [_roots,_start,_axis,[1.2,0,0],1.5,_ramp] call _fall;
        private _ends = [_idle,_walk,_taut,_slope] apply {_x select (count _x-1)};
        diag_log format ["LANDINGS %1",_ends];
        private _ok = true;
        {
            if ((_x select 0) distance _start > .0001) then {_ok=false};
            {
                if (((_x vectorDiff [.086,0,0]) distance (_roots select 0)) > 1.5001 ||
                    {((_x vectorAdd [.086,0,0]) distance (_roots select 1)) > 1.5001}) then {_ok=false};
            } forEach _x;
        } forEach [_walk,_idle,_taut,_slope];
        if (((_ends select 0) distance2D _start) > .0001 ||
            {abs (((_ends select 1) select 0)-.52) > .05} ||
            {((_ends select 2) select 1) < 1.48}) then {_ok=false};
        {
            if (abs ((_x select 2)-5.011) > .0001) then {_ok=false};
        } forEach (_ends select [0,3]);
        private _p = _ends select 3;
        if (abs ((_p select 2)-(5+.3*(_p select 0)+.011*sqrt 1.09)) > .0001) then {_ok=false};
        if (_ok) then {diag_log "TOW_PASS"};
    """)


def test_idle_pickup_release_retake_and_late_join(tmp_path):
    # Run the production per-frame handler with a fixed litter transform,
    # a synthetic network attachment and a draw sink that records the grip.
    source = (ADDON / "functions/fn_towWebbingLocal.sqf").read_text()
    assert '(_carrier getVariable ["acme_drag_unit", objNull]) != _medic' in source
    boundaries = {
        'hasInterface': 'true',
        'isNull _body': '_deleted',
        'isObjectHidden _body': 'false',
        'positionCameraToWorld [0,0,0] distance _body': '0',
        'attachedTo _body': '_holder',
        'getArray (configOf _body >> "acmeTowRoot")': '[0,0,0]',
        'getArray (configOf _body >> "acmeTowRest")': '[0,1.45,0]',
        'linearConversion [0,0.18,(_at select 2)-_floor-_radius,1,0,true]': '(1-(((_at select 2)-_floor-_radius)/0.18 max 0 min 1))',
        'getNumber (configOf _body >> "acmeDragStrap")': '1.5',
        'getPosWorldVisual _body': '_place',
        'vectorDirVisual _body': '[0,1,0]',
        'vectorUpVisual _body': '_lean',
        '_body modelToWorldVisualWorld ': '',
        '_body worldToModelVisual ': '',
        '_body vectorModelToWorldVisual ': '',
        'ASLToAGL ': '',
        'velocity _medic': '[0,0,0]',
        'deleteVehicle _x': '_erased = _erased + 1',
        'serverTime': '_clock',
        'diag_frameNo': '_frameNo',
    }
    for engine, fixture in boundaries.items():
        assert engine in source
        source = source.replace(engine, fixture)
    source = re.sub(r'\btime\b', '_clock', source)
    trajectory = (ADDON / 'functions/fn_towTrajectory.sqf').read_text()
    code = r"""
        private _body = "Thing" createVehicle [0,0,0];
        private _carrier = "Thing" createVehicle [0,0,0];
        private _medic = "Thing" createVehicle [0,0,0];
        private _holder = objNull;
        private _clock = 1;
        private _frameNo = 0;
        private _deleted = false;
        private _removed = false;
        private _erased = 0;
        private _args = [];
        private _tick = {};
        private _seen = [];
        private _parts = 0;
        private _fist = [0,.7,.85];
        CBA_fnc_addPerFrameHandler = {_tick=_this select 0; _args=_this select 2};
        CBA_fnc_removePerFrameHandler = {_removed=true};
        acme_sked_fnc_dragStrapClass = {"hip"};
        acme_sked_fnc_dragHand = {[_fist,[1,0,0]]};
        private _floor = 0; private _draws = 0; private _probes = 0; private _place = [0,0,0]; private _lean = [0,0,1];
        acme_sked_fnc_dragSupport = {_probes = _probes + 1; [_floor,[0,0,1]]};
        acme_sked_fnc_dragDrawWebbing = {
            _draws = _draws + 1;
            private _pool = (_this select 6) select 2;
            if (_pool isEqualTo []) then {_parts=_parts+1; _pool pushBack _parts};
            _seen = +(_this select 1);
            0
        };
    """
    code += "acme_sked_fnc_towTrajectory = {" + trajectory + "};"
    code += "private _init = {" + source + "};"
    run_sqf(tmp_path, code + r"""
        private _frame = {_clock = _this; _frameNo = _frameNo + 1; [_args,1] call _tick};
        private _ok = true;
        [_body] call _init;
        1 call _frame;
        if ((abs ((_seen select 2)-.011))>.001 || {_parts!=1}) then {_ok=false};
        // Lying still: drawn once, and again only when the ground moved or after five seconds.
        for "_i" from 1 to 20 do {(1+_i*.1) call _frame;};
        if (_draws!=1) then {_ok=false; diag_log format ["TOW drawn %1 times at rest",_draws]};
        _floor = -.4;
        3.3 call _frame;
        if (_draws!=2 || {abs ((_seen select 2)+.389)>.001}) then {_ok=false; diag_log "TOW the ground went away"};
        _floor = 0;
        3.6 call _frame;
        if (_draws!=3) then {_ok=false; diag_log "TOW the ground came back"};
        9.7 call _frame;
        if (_draws!=4) then {_ok=false; diag_log "TOW not drawn again after four to six seconds"};
        // moved or tilted while it lies still: at once, not at the next probe
        _place = [.1,0,0]; 9.72 call _frame;
        if (_draws!=5) then {_ok=false; diag_log "TOW stayed behind when the SKED was moved"};
        _lean = vectorNormalized [0,.05,1]; 9.74 call _frame;
        if (_draws!=6) then {_ok=false; diag_log "TOW stayed behind when the SKED was tilted"};
        // lying still it is five probes a second, not one a frame
        _probes = 0;
        for "_i" from 1 to 100 do {(9.74+_i*.01) call _frame;};
        if (_probes<4 || {_probes>6}) then {_ok=false; diag_log format ["TOW %1 probes in a second",_probes]};
        _place = [0,0,0]; _lean = [0,0,1];
        _clock = 1;
        _body setVariable ["acme_sked_towActive",false];
        _parts = 0;
        [_body] call _init;
        1 call _frame;
        private _idle = +_seen;
        _holder = _carrier;
        _carrier setVariable ["acme_drag_unit",_medic];
        _carrier setVariable ["acme_drag_carrier",true];
        _body setVariable ["acme_drag_by",_medic];
        2 call _frame;
        if (_seen distance _idle>.001) then {_ok=false};
        2.3 call _frame;
        if (_seen distance _fist>.001) then {_ok=false};
        _holder = objNull;
        3 call _frame;
        if (_seen distance _fist>.001) then {_ok=false};
        3.2 call _frame;
        if ((_seen select 2)>.68 || {(_seen select 2)<.60}) then {_ok=false};
        3.6 call _frame;
        private _landing=+_seen;
        if (_landing distance [0,.7,.011]>.001 || {_parts!=1}) then {_ok=false};
        7 call _frame;
        if (_seen distance _landing>.001) then {_ok=false};
        _holder=_carrier;
        7.1 call _frame;
        if (_seen distance _landing>.001) then {_ok=false};
        7.4 call _frame;
        if (_seen distance _fist>.001) then {_ok=false};
        private _path=[_fist,[.1,.7,.75],[.2,.7,.011]];
        _body setVariable ["acme_sked_towDrop",[[.2,.7,.011],[1,0,0],8,_path]];
        8 call _frame;
        _holder=objNull;
        8.1 call _frame;
        if (_seen distance [.2,.7,.011]>.001 || {_parts!=1}) then {_ok=false};
        _body setVariable ["acme_sked_towActive",false];
        [_body] call _init;
        9 call _frame;
        if (_seen distance [.2,.7,.011]>.001 || {_parts!=2}) then {_ok=false};
        _deleted=true;
        10 call _frame;
        if (!_removed || {_erased!=1}) then {_ok=false};
        if (_ok) then {diag_log "TOW_PASS"};
    """)


def test_loose_sling_keeps_its_anchors_and_clears_a_planted_boot(tmp_path):
    solver = (ADDON / "functions/fn_hoistSlack.sqf").read_text()
    run_sqf(tmp_path, "private _solve = {" + solver + "};" + r"""
        private _rest = [];
        for "_j" from 0 to 16 do {_rest pushBack [.96,-.4+_j*.05,.01]};
        private _end = [.96,.4,.085];
        private _boot = [[1,0,.01],[0,1,0]];
        private _state = [];
        private _curve = [];
        for "_frame" from 1 to 12 do {
            _curve = [_rest,_end,0,[],_state,.03,[_boot]] call _solve;
        };
        private _ok = (_curve#0) distance (_rest#0) < .0001 && {(_curve#16) distance _end < .0001};
        {
            private _along = ((_x#1) max -.075) min .205;
            if (_x distance2D [1,_along,0] < .108) then {_ok = false};
        } forEach _curve;
        if (_ok) then {diag_log "TOW_PASS"};
    """)


def test_hoist_never_sends_zero_blend(tmp_path):
    """Exercise the actual reach and release curves, including their endpoints."""
    source = (ADDON / "functions/fn_hoistReach.sqf").read_text()
    entry = source[source.index("private _entry ="):source.index("if (!local _actor) exitWith")]
    fade = source[source.index("private _u = linearConversion [0,.55"):source.index("// Face the staged")]
    fade = fade[:fade.rindex("};")]

    # Record every call in a frame, so a zero-weight reach immediately before
    # a valid release is caught too. SQF-VM has no engine gesture layer.
    def capture(code):
        return code.replace("_actor switchGesture", "_calls pushBack")

    run_sqf(tmp_path, r"""
        private _gesture = "ACME_HoistReachStand";
        private _litter = player;
        private _key = 1;
        private _last = 10;
        private _baseKey = 0;
        private _lastKey = 10;
        private _lastPhase = 3;
        private _releaseAt = 0;
        private _id = 1;
        private _removed = 0;
        CBA_fnc_removePerFrameHandler = {_removed = _removed + 1};
        private _calls = [];
        private _enter = {""" + capture(entry) + r"""};
        private _fade = {""" + capture(fade) + r"""};
        private _ok = true;
        {
            private _reachTime = _x;
            _calls = [];
            call _enter;
            if (count _calls != 1 || {(_calls#0#2) <= 0}) then {_ok = false};
        } forEach [0,.01,.15,.29];
        {
            private _now = _x;
            _calls = [];
            call _fade;
            if (count _calls != 1 || {(_calls#0#2) <= 0}) then {_ok = false};
        } forEach [0,.27,.54999,.55];
        if (_ok && {_removed == 1} && {_calls isEqualTo [["ACME_DragGripRelease",0,0.12,false]]}) then {
            diag_log "TOW_PASS";
        };
    """)
