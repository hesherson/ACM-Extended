"""B438: IV lines and oxygen hoses are cheap on the machine that draws them and absent from the network.

Players reported about 1,000 collision queries a second per hose, frame drops, desync and server crashes
("Option to turn off physics on tubing", 2026-12-12). The source is read as text: the budgets, sleeps and
settings below are what keeps the cost bounded however many lines are on screen.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
FN = ROOT / "addons/acm_extended/functions"


def read(name):
    return (FN / name).read_text()


def test_lines_are_drawn_only_where_there_is_a_screen_and_make_no_network_objects():
    for caller in ("fn_bvmVisualTick.sqf", "fn_nrbVisualTick.sqf", "fn_hangBagVisualSync.sqf"):
        assert "if (!hasInterface" in read(caller)
    assert "hasInterface &&" in read("fn_ivStandVisual.sqf")
    create = read("fn_ivLineCreate.sqf")
    assert "ropeCreate [" not in create and "createVehicle " not in create
    assert ", true];" in create.split("createSimpleObject", 1)[1].split("\n", 1)[0]
    cord = read("fn_pinnedCord.sqf")
    for global_effect in ("remoteExec", "publicVariable", "globalEvent", "createVehicle ", "ropeCreate ["):
        assert global_effect not in cord
    # links are local: objects of a link class made with createVehicleLocal, or (any other model) local simple objects
    assert cord.count("createSimpleObject [") == 1 and "createSimpleObject [_mesh,_at,true];" in cord
    assert cord.count("createVehicleLocal") == 2 and '_link = _class createVehicleLocal [0,0,0];' in cord
    assert '"ACME_TubeLink_Parent" createVehicleLocal [0,0,0];' in cord


def test_object_collision_is_budgeted_per_line_and_per_frame():
    cord = read("fn_pinnedCord.sqf")
    handler = cord.split('[{\n    params ["_state","_id"];', 1)[1]
    assert handler.count("lineIntersectsSurfaces") == 1
    collide = handler[handler.index("private _budget = 0;"):handler.index("private _render = _points;")]
    assert 'if (_mode >= 2) then {' in collide
    assert '_budget = (([2,6] select (_far <= 15)) min ((missionNamespace getVariable ["ACME_tubeQueryCap",24]) - ACME_tubeQueryUsed)) max 0;' in collide
    assert 'if (_queries < _budget && {_clear vectorDistance _p > 0.001}) then {' in collide
    assert "private _start = [_before#_i,_clear] select (_clear vectorDistance _p < 0.1);" in collide
    assert ('lineIntersectsSurfaces [_start vectorAdd [0,0,0.006],_p vectorDiff [0,0,0.006],_from,_to,true,3,"GEOM","NONE"])\n'
            '                    select {isNull (_x#2) || {!isObjectHidden (_x#2) && {!((_x#2) isKindOf "ACME_TubeLink_Base")}}};') in collide
    assert "_verified set [_i,+_p];" in collide and "_contacts set [_i,[_surface,_normal,_now + 0.3]];" in collide
    assert "ACME_tubeQueryUsed = ACME_tubeQueryUsed + _queries;" in collide


def test_lines_sleep_cull_and_share_a_frame_budget():
    cord = read("fn_pinnedCord.sqf")
    handler = cord.split('[{\n    params ["_state","_id"];', 1)[1]
    order = [
        'if (_far > (missionNamespace getVariable ["ACME_tubeFarDistance",60])) exitWith {',
        'if (!_inPlace) exitWith {',
        'if (!_moving && {_quiet > 15 || {_placed >= 3 && {_settle >= 60} && {_now - _movedAt > 1.5}}}) exitWith {};',
        '&& {(worldToScreen ASLToAGL _mid) isEqualTo []}) exitWith {};',
        'if (_placed >= 3 && {_mode < 2 || {_far > 15}} && {_now - _solvedAt < 0.033}) exitWith {};',
        'if (_placed >= 3 && {ACME_tubeMsUsed >= (missionNamespace getVariable ["ACME_perf_tubeBudgetMs",1])} && {_now - _solvedAt < 0.1}) exitWith {};',
        "switch (true) do {",
    ]
    at = [handler.index(line) for line in order]
    assert at == sorted(at)
    assert "ACME_tubeMsUsed = ACME_tubeMsUsed + _spent;" in handler
    # Static: the settled shape follows its ends, nothing is solved or queried
    static = handler[handler.index("case (_mode == 0 && {_now - _laidAt > 1.5}"):handler.index("case _native: {")]
    assert "lineIntersectsSurfaces" not in static and "_gravity" not in static


def test_the_reservoir_search_is_throttled():
    moving = read("fn_nrbMovingTube.sqf")
    assert "_entry set [13,diag_tickTime + ([0,1,0.25] select (_mode max 0))];" in moving
    assert "while {_step >= 1 && {_tries < 30}} do {" in moving and "if (_mode <= 0) then {_step = 0;};" in moving
    assert "private _by = [_pivot apply {round (_x * 50)}" in moving


def test_settings_are_client_preferences_under_performance():
    pre = (ROOT / "addons/acm_extended/XEH_preInit.sqf").read_text()
    physics = pre[pre.index('"ACME_perf_tubePhysics", "LIST",'):]
    physics = physics[:physics.index("2, {}") + 5]
    assert '["ACME: Systems", "Performance"]' in physics
    assert '[[2, 1, 0, -1], ["Full", "Simple", "Static", "Off"], 0],\n        2, {}' in physics
    budget = pre[pre.index('"ACME_perf_tubeBudgetMs", "SLIDER",'):]
    budget = budget[:budget.index("2, {}") + 5]
    assert '[0.25, 5, 1, 2],\n        2, {}' in budget
    # the old setting keeps its name (CBA keys saved values by name)
    assert '"ACME_hang_useRope", "CHECKBOX",' in pre
    assert not re.search("[\u2013\u2014]", physics + budget)


def test_off_draws_no_tubing_and_does_no_work():
    cord = read("fn_pinnedCord.sqf")
    handler = cord.split('[{\n    params ["_state","_id"];', 1)[1]
    off = 'if ((_pinnedTube || {_state param [37,false]}) && {(missionNamespace getVariable ["ACME_perf_tubePhysics",2]) < 0}) exitWith {'
    start = "private _a = _from modelToWorldVisualWorld _aOffset;"
    assert handler.index("[_id] call CBA_fnc_removePerFrameHandler;") < handler.index(off) < handler.index(start)
    block = handler[handler.index(off):handler.index(start)]
    assert "{_x hideObject true;} forEach _links;" in block and "_state set [21,0];" in block
    assert "_state set [22,false];" in block and "lineIntersectsSurfaces" not in block


def test_links_are_moved_as_attached_link_class_objects():
    """B438: setPosWorld on a local simple object costs time in proportion to how many local simple objects exist
    (measured: 120 links 19.5 ms with 1,800 about). Links with a link class are attached to a hidden local parent per
    line and moved by attachTo (0.17 ms); every link model used has a class, without simulation or event handlers."""
    cord = read("fn_pinnedCord.sqf")
    links = (FN.parent / "CfgVehicles_tubeLinks.hpp").read_text()
    config = (FN.parent / "config.cpp").read_text()
    assert '    class ThingX;\n    #include "CfgVehicles_tubeLinks.hpp"' in config.replace("\r\n", "\n")
    assert "class ACME_TubeLink_Base: ThingX {" in links and "SLX_XEH_DISABLED = 1;" in links
    assert "class ACME_TubeLink_Parent: ACME_TubeLink_Base {};" in links
    import re
    pairs = re.findall(r'\["(acm_extended\\models\\[a-z0-9_]+\.p3d)","(ACME_TubeLink_[A-Za-z0-9_]+)"\]', cord)
    # The same handler also drives the dedicated B441 cable link.
    assert len(pairs) == 13
    assert (r"acm_extended\models\acme_cable_link.p3d", "ACME_TubeLink_Cable") in pairs
    for model, cls in pairs:
        assert f'class {cls}: ACME_TubeLink_Base {{model = "\\{model}";}};' in links
        assert (FN.parent / "models" / model.split("\\")[-1]).is_file()
    for mesh in ("acme_o2_tube_link", "acme_iv_link", "acme_iv_link_blood", "acme_cord_link", "iv_luer_lock", "qtts_link_plasma"):
        assert f"acm_extended\\models\\{mesh}.p3d" in cord
    make = cord[cord.index("ACME_tubeLinkMake = {"):cord.index("private _parent = ")]
    assert "_link enableSimulation false;" in make and "_link attachTo [_parent,_at vectorDiff (getPosWorld _parent)];" in make
    assert "_parent enableSimulation false;" in cord and "_parent setVectorDirAndUp [[0,1,0],[0,0,1]];" in cord
    assert 'deleteVehicle (_state param [36,objNull]);' in cord
    assert 'deleteVehicle (_rope getVariable ["ACME_ivLinkParent",objNull]);' in read("fn_ivLineDestroy.sqf")
