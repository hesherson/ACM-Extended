"""B425 (2026-12-08), the wheeled carrier and the Talon II, mavis:

"there is no need for a push ahead mode for the litter carrier as the normal pull mode does what i want. also, the
character stands too close to the carrier resulting in them basically being inside of it. the ace interaction option
also needs to be near the litter drag handles, not on the litter carrier itself when there is a litter on top. when a
litter is near a litter carrier, there should be the option to mount it, both for the litter carrier or the litter
itself. i want you to make the litter behave like the litter carrier when carrying it in the way that if i am facing
towards the litter, i want it to move the way i am facing and pivot. i want to be able to manipulate the litter and
physically set it down onto a litter carrier when needed, or funnel it through tight openings without having to drag
it"

The geometry is checked with tools/carrier_pull_sim.py, a model of fn_dragLocal.sqf's steps; the SQF is pinned to the
same steps and numbers here. (The push's removal is pinned in test_b417_wheeled_carrier.py.)
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import carrier_pull_sim as S                         # noqa: E402

SKED = ROOT / "addons/acme_sked_ace"
F = SKED / "functions"
SCENARIOS = ("straight", "turn-in-place-90", "turn-in-place-180", "flick-90", "walk-bend-90", "u-turn", "sidestep")


def read(path):
    return path.read_text(encoding="utf-8")


def code(source):
    """The source without its comments."""
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))


def pair(hpp, key):
    found = re.search(re.escape(key) + r"\[\] = \{([-\d., ]+)\};", hpp)
    assert found, key
    return [float(v) for v in found.group(1).split(",")]


def number(hpp, key):
    found = re.search(re.escape(key) + r" = ([-\d.]+);", hpp)
    assert found, key
    return float(found.group(1))


@pytest.fixture(scope="module")
def carrier_cfg():
    hpp = read(SKED / "WheelCarrier.hpp")
    return {k: pair(hpp, k) for k in ("acmeHoldStandOff", "acmeHoldLean", "acmeHoldLift")}


# ---- 2: standing too close (B426: the hold is the pivot hold, test_b426_pivot_hold.py; B425's fold guard is gone) ---

def test_b424_hold_put_him_inside_the_docked_talon():
    """Why: until B424 he held the carrier's grips with a Talon docked, and the Talon's handles reached 0.35 m past
    them: walking straight its handle ends were 10 cm inside him; turned, the grips swung into his hips.
    2026-12-15 (Talon r8): rail_seat moved 0.275 m toward the wheels, so the docked Talon's handles reached only about
    0.08 m past the grips and walking straight on the grips was clear. r8b (same day): rail_seat 0.175, the handles reach
    about 0.18 m past the grips and walking straight on them puts the handle ends about 5 cm inside him again; turning
    still swings the grips into him."""
    docked = S.carrier_parts() + S.talon_parts()
    old = lambda feet, face: S.Carrier(feet, face, 0.364, 0.164, 0.26)      # noqa: E731
    assert S.min_gap(old, "straight", docked) < -0.03
    assert S.min_gap(old, "turn-in-place-90", S.carrier_parts()) < -0.05


def test_the_hold_numbers_match_the_geometry(carrier_cfg):
    # empty: the grips (as measured in game, acmeGripLean); docked: the Talon's head handles, worked out at that lift
    hpp = read(SKED / "WheelCarrier.hpp")
    assert carrier_cfg["acmeHoldLean"][0] == number(hpp, "acmeGripLean")
    assert abs(S.lean_of(S.GRIP, carrier_cfg["acmeHoldLift"][0]) - carrier_cfg["acmeHoldLean"][0]) < 0.002
    assert abs(S.lean_of(S.DOCKED_HOLD, carrier_cfg["acmeHoldLift"][1]) - carrier_cfg["acmeHoldLean"][1]) < 0.002
    # docked, he holds the Talon's handles, never nearer than the Talon's own head-end drag (acmeDragReach 0.38)
    assert carrier_cfg["acmeHoldStandOff"][1] >= 0.38
    # docked, the handle end is raised just enough for the rear legs to clear the ground (8 cm), not 0.26
    lift = carrier_cfg["acmeHoldLift"][1]
    legs = lift * (S.AXLE[1] - S.W.REAR_Z) / S.LENGTH
    assert 0.06 <= legs <= 0.12, legs
    # and so the Talon's handles ride near hand height, about 1.0 m (they were 1.21 m at 0.26)
    c = S.carrier_pivot(True)(np.array([0.0, 0.0]), 0.0)
    handle_z = c.world([S.DOCKED_HOLD])[0][2]
    assert 0.95 < handle_z < 1.08, handle_z


# ---- 3: the menu with a litter on top ----------------------------------------------------------------------------

def test_docked_talon_menu_is_at_its_head_handles():
    talon = read(SKED / "Talon.hpp")
    for block in re.findall(r"class acme_talon_carrier: acme_talon_head \{.*?\n            \};\n", talon, flags=re.S):
        assert "[_target, 'headGrip'] call acme_sked_fnc_menuPos,'head'] call acme_sked_fnc_menuClear" in block
        assert "class acme_talon_cartPull" in block
        assert "acme_talon_cartPark" not in block
        assert "acme_talon_cartLift" not in block
        assert "_cart modelToWorldVisual [0,-0.717,0.634]" not in block
    assert talon.count("class acme_talon_carrier: acme_talon_head {") == 2
    menu = code(read(F / "fn_menuPos.sqf"))
    # between the two head handles, at their own height (4 cm over their middle), not 0.3 m over them
    assert 'if (_which == "headGrip") exitWith {((_hl vectorAdd _hr) vectorMultiply 0.5) vectorAdd [0, 0, 0.04]};' in menu
    # the empty carrier keeps its point between its own grips
    hpp = read(SKED / "WheelCarrier.hpp")
    node = hpp[hpp.index("class cartHandles {"):]
    assert 'position = "[0,-0.717,0.634]";' in node[:node.index("class cartPull {")]
    # docked, "Wheel Carrier" is offered within reach of where he holds it (the Talon's head handles)
    can = code(read(F / "fn_carrierCan.sqf"))
    # (B435: within the litter reach every SKED, Talon and carrier point has, 3 m)
    assert "_actor distance2D (_target modelToWorld [0,[-.77,-1.07] select !isNull _litter,.64]) <= 3" in can


# ---- 4: mounting a Talon that lies by a carrier -------------------------------------------------------------------

def test_mount_is_offered_on_both_and_docks_the_way_carrydock_does():
    talon = read(SKED / "Talon.hpp")
    hpp = read(SKED / "WheelCarrier.hpp")
    # on the Talon: inside the node at its handles (never a second node on that spot), both ends, both classes
    assert talon.count("class acme_talon_mount {") == 2
    head = talon[talon.index("class acme_talon_head {"):talon.index("class acme_talon_foot: acme_talon_head {")]
    assert 'displayName = "Mount Talon on Carrier";' in head
    assert "condition = \"[_player,'cartMount',_target] call acme_sked_fnc_carrierCan\";" in head
    # docked, it is not offered again
    assert talon.count('class acme_talon_mount: acme_talon_mount {condition = "false";};') == 2
    # on the carrier: in the one node at its grips, with "Wheel Carrier" (never a node of its own)
    node = hpp[hpp.index("class cartHandles {"):hpp.index("class ACME_WheelCase")]
    assert "class cartMount {" in node and 'displayName = "Mount Talon on Carrier";' in node
    # the server docks it with the carrier's own mount and puts the casualty back on it, as carryDock does
    command = code(read(F / "fn_carrierCommand.sqf"))
    mount = command[command.index('if (_action == "cartMount") exitWith {'):]
    mount = mount[:mount.index('if (!isServer || {!([_actor,_action,_target] call acme_sked_fnc_carrierCan)}) exitWith {};', 60)]
    # (B440: lifted in over 0.7 s, fn_glide.sqf, and docked at the end of it)
    for step in ('([_actor,_target] call acme_sked_fnc_carrierPair) params [["_cart",objNull],["_litter",objNull]];',
                 "[_cart,_litter] call acme_sked_fnc_carrierMount;",
                 '[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal'):
        assert step in mount, step
    assert '"cartMount"' in read(F / "fn_request.sqf")
    assert "class carrierPair {};" in read(SKED / "config.cpp") and "class carrierHold {};" in read(SKED / "config.cpp")


def test_mount_conditions():
    pair_src = code(read(F / "fn_carrierPair.sqf"))
    flat = " ".join(pair_src.split())
    # an applicable Talon (open or with a casualty), lying free: not attached, carried, dragged, lifted or claimed
    for rule in ('(typeOf _this in ["ACME_Talon_Open", "ACME_Talon_Occupied"])', "{isNull attachedTo _this}",
                 '{isNull (_this getVariable ["acme_drag_by", objNull])}', '{isNull (_this getVariable ["ace_common_owner", objNull])}',
                 '{!(_this getVariable ["acme_sked_lifted", false])}', '{!(_this getVariable ["acme_talon_busy", false])}',
                 # not while its casualty is being loaded, nor in the 30 s after a placer set it down
                 '{!((_this getVariable ["acme_sked_patient", objNull]) getVariable ["acme_sked_loading", false])}',
                 '{serverTime - ((_this getVariable ["acme_sked_placer", []]) param [1, -100]) >= 30}'):
        assert rule in flat, rule
    # a parked, empty, unattended carrier
    for rule in ('(_this getVariable ["acme_cartReady", true])', '{isNull (_this getVariable ["acme_cartLitter", objNull])}',
                 '{isNull (_this getVariable ["acme_cartOperator", objNull])}'):
        assert rule in flat, rule
    # within about 2.5 m, on the same ground
    assert flat.count("2.5, true]) select {") == 2 and flat.count("distance2D _obj <= 2.5") == 2
    assert "< 0.6}" in flat
    # the rescuer's hands are free, and he is near both
    can = code(read(F / "fn_carrierCan.sqf"))
    mount = can[can.index('if (_action == "cartMount") exitWith {'):]
    mount = " ".join(mount[:mount.index("};")].split())
    assert "_free && {" in mount and "(_pair findIf {_actor distance _x > 3.5}) < 0" in mount


# ---- 5: the Talon held at its handles (B426: the pivot hold, one movement: test_b426_pivot_hold.py) ---------------

def test_set_down_over_a_carrier_mounts_it():
    """Let go (dragEnd) with the Talon over a parked, empty carrier: it goes into the clamps (B422's path for a held
    Talon, fn_request.sqf). Held ahead of him or behind, it is held by the drag, so the same path applies."""
    request = code(read(F / "fn_request.sqf"))
    flat = " ".join(request.split())
    assert ('if (_action in ["frontPlace","dragEnd","setDown"] && {!isNull _target} && {alive _actor} '
            '&& {!(_actor getVariable ["ACE_isUnconscious",false])} && {_target isEqualTo ([_actor] call acme_sked_fnc_carrierHeld)}) then {') in flat
    assert '[_actor,"cartDock",_carts#_near] call acme_sked_fnc_carrierCommand' in flat
    held = code(read(F / "fn_carrierHeld.sqf"))
    assert 'private _litter = _actor getVariable ["acme_drag_target",objNull];' in held


# ---- B425 addition: no two ACE nodes on one spot ------------------------------------------------------------------
# mavis, 2026-12-09: "when the litter is off the carrier, it's barely noticeable but the ace options stack right on top
# of each other instead of making a list like it" (B424: "Push (wheels ahead)" and "Pull" were two top-level nodes on
# the grips' one point). Every top-level node of the carrier, its case and the Talons is placed where ACE draws it;
# two within 10 cm must never be offered together (their conditions shut each other out).

def _config_tree(text):
    """A CfgVehicles-like tree from config source: {name: {"_base": base, "_props": {...}, "_classes": {...}}}."""
    text = text.replace("\r\n", "\n")
    text = re.sub(r"#define(?:[^\n]*\\\n)*[^\n]*\n", "\n", text)
    text = code(text)
    root = {"_base": None, "_props": {}, "_classes": {}}
    stack = [root]
    pos = 0
    token = re.compile(r'class\s+(\w+)\s*(?::\s*(\w+))?\s*\{|class\s+\w+\s*;|\}\s*;|(\w+)(\[\])?\s*=\s*("(?:[^"]|"")*"|\{[^;]*?\}|[^;]*);')
    for m in token.finditer(text, pos):
        if m.group(0).startswith("class") and m.group(1):
            node = {"_base": m.group(2), "_props": {}, "_classes": {}}
            stack[-1]["_classes"][m.group(1)] = node
            stack.append(node)
        elif m.group(0).startswith("}"):
            if len(stack) > 1:
                stack.pop()
        elif m.group(3):
            v = m.group(5).strip()
            stack[-1]["_props"][m.group(3)] = v[1:-1].replace('""', '"') if v.startswith('"') else v
    return root


@pytest.fixture(scope="module")
def vehicles():
    src = read(SKED / "config.cpp")
    src = re.sub(r'#include "(\w+\.hpp)"', lambda m: read(SKED / m.group(1)), src)
    return _config_tree(src)["_classes"]["CfgVehicles"]["_classes"]


def _merge(base, own):
    out = {"_props": dict(base["_props"]), "_classes": dict(base["_classes"])}
    out["_props"].update(own["_props"])
    for k, v in own["_classes"].items():
        out["_classes"][k] = v
    return out


def _actions(vehicles, name):
    """The top-level ACE nodes of a vehicle class, inheritance resolved: {node: props, with "_classes" children}."""
    cls = vehicles[name]
    acts = cls["_classes"].get("ACE_Actions")
    base = cls["_base"]
    inherited = {}
    if base in vehicles and (acts is None or acts["_base"] == "ACE_Actions"):
        inherited = _actions(vehicles, base)
    if acts is None:
        return inherited
    out = dict(inherited)
    for k, v in acts["_classes"].items():
        if v["_base"] == k and k in inherited:                      # class X: X {...}: the base's X, changed
            out[k] = _merge(inherited[k], v)
        elif v["_base"] and v["_base"] in acts["_classes"]:          # class X: Y {...}: a sibling, changed
            sib = out.get(v["_base"], acts["_classes"][v["_base"]])
            out[k] = _merge(sib, v)
        else:
            out[k] = {"_props": v["_props"], "_classes": v["_classes"]}
    return out


def _memory(model):
    """A model's memory points in the game's axes (x right, y along, z up), from the generator's (x, up, along)."""
    import build_wheeled_carrier as W
    src = read(ROOT / "tools/build_wheeled_carrier.py")
    dicts = re.findall(r"mem = (\{.*?\})\n", src, flags=re.S)
    mem = eval(dicts[0 if model == "carrier" else 1], vars(W))     # noqa: S307 (our own generator's literal)
    return {k: np.array([v[0], v[2], v[1]], float) for k, v in mem.items()}


def _talon_point(which):
    hx, hy, hz = S.TALON_HANDLE
    return {"pole": [.353,0,.245], "head": [0, hy, hz + 0.3], "foot": [0, -hy, hz + 0.3], "headGrip": [0, hy, hz + 0.04],
            "footGrip": [0, -hy, hz + 0.04], "mid": [0, 0, hz + 0.3]}[which]


def _where(props, mem):
    """Where ACE draws a node (model space), or None where it moves (a script with nothing fixed to read)."""
    position = props.get("position", "")
    found = re.fullmatch(r"\[([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)\]", position)
    if found:
        return np.array([float(v) for v in found.groups()])
    found = re.search(r"\[_target, '(\w+)'\] call acme_sked_fnc_menuPos", position)
    if found:
        return np.array(_talon_point(found.group(1)), float)
    if props.get("selection") in mem:
        return mem[props["selection"]]
    return None


def _case_rule(action):
    """(open?, stage or None) the case's step needs (fn_carrierCan.sqf)."""
    can = code(read(F / "fn_carrierCan.sqf"))
    rule = re.search(r'case "%s": \{(.*?)\};' % action, can).group(1)
    stage = re.search(r"_stage == (\d)", rule)
    return (not rule.startswith("!_open"), int(stage.group(1)) if stage else None)


def _apart(cls, a, b, pa, pb):
    """Why two nodes on one spot are never offered together, or None."""
    ca, cb = pa.get("condition", ""), pb.get("condition", "")
    if "false" in (ca, cb):
        return "one never shows"
    if cls == "ACME_WheelCase":
        (oa, sa), (ob, sb) = _case_rule(a), _case_rule(b)
        if oa != ob or (sa is not None and sb is not None and sa != sb):
            return "different case steps"
    pairs = {frozenset(("cartDock", "ACE_MainActions")): ("!isNull _held", "isNull ([_player] call acme_sked_fnc_carrierHeld)"),
             frozenset(("acme_talon_head", "acme_talon_carrier")): ("acme_sked_fnc_dragCan", "(_cart getVariable ['acme_cartLitter',objNull]) isEqualTo _target")}
    rule = pairs.get(frozenset((a, b)))
    if rule:
        can = code(read(F / "fn_carrierCan.sqf"))
        if rule[0] in can + ca + cb and rule[1] in ca + cb:
            return "holding a litter / docked"
    return None


@pytest.mark.parametrize("cls,model", [("ACME_WheeledLitterCarrier", "carrier"), ("ACME_WheelCase", "case"),
                                       ("ACME_Talon_Open", "talon"), ("ACME_Talon_Occupied", "talon")])
def test_no_two_ace_nodes_stack_on_one_spot(vehicles, cls, model):
    acts = _actions(vehicles, cls)
    mem = _memory(model) if model != "talon" else {}
    placed = []
    for name, node in acts.items():
        if node["_props"].get("condition") == "false":
            continue
        where = _where(node["_props"], mem)
        if where is None:
            # (the SKED's hoist slings: only on a SKED rigged with lift slings, which a Talon never is)
            assert name == "acme_hoistSlings" and model == "talon", (cls, name, node["_props"].get("position"))
            assert "typeOf _target == 'ACME_SKED_Wrapped'" in vehicles["ACME_SKED_Wrapped"]["_classes"]["ACE_Actions"]["_classes"]["ACE_MainActions"]["_classes"]["acme_rigHorizontal"]["_props"]["condition"]
            continue
        placed.append((name, where, node["_props"]))
    stacked = []
    for i, (a, wa, pa) in enumerate(placed):
        for b, wb, pb in placed[i + 1:]:
            gap = float(np.linalg.norm(wa - wb))
            if gap < 0.10 and not _apart(cls, a, b, pa, pb):
                stacked.append((a, b, round(gap, 3)))
    assert not stacked, (cls, stacked)


def test_the_carrier_has_one_node_at_its_grips_with_its_options_inside(vehicles):
    acts = _actions(vehicles, "ACME_WheeledLitterCarrier")
    assert list(acts) == ["cartDock", "ACE_MainActions", "cartHandles"]
    node = acts["cartHandles"]
    props = node["_props"]
    # at the grips' middle, named as the docked Talon's node is, a list (no statement of its own)
    assert props["position"] == "[0,-0.717,0.634]" and props["displayName"] == "Wheeled Carrier" and props["statement"] == ""
    assert props["condition"] == "isNull (_target getVariable ['acme_cartLitter',objNull])"
    assert props["distance"] == "ACME_LITTER_REACH"  # (B435: 3 m, config.cpp)
    assert list(node["_classes"]) == ["cartPull", "cartMount"]
    names = {k: v["_props"]["displayName"] for k, v in node["_classes"].items()}
    assert names == {"cartPull": "Wheel Carrier", "cartMount": "Mount Talon on Carrier"}
    for child in node["_classes"].values():
        # Each keeps its own condition and statement.
        assert "acme_sked_fnc_carrierCan" in child["_props"]["condition"]
        assert "acme_sked_fnc_request" in child["_props"]["statement"]
        assert child["_props"]["exceptions"] == '{"isNotDragging","isNotCarrying","acme_sked_notBearing"}'
        assert "position" not in child["_props"]
    # nothing of the carrier's is left in ACE's own menu, and that menu steps aside while he holds a litter
    assert acts["ACE_MainActions"]["_classes"] == {}
    # The docked handle node only offers wheeling.
    for cls in ("ACME_Talon_Open", "ACME_Talon_Occupied"):
        talon = _actions(vehicles, cls)
        assert "acme_talon_mount" in talon["acme_talon_head"]["_classes"]
        assert "acme_talon_mount" in talon["acme_talon_foot"]["_classes"]
        assert "acme_talon_mount" not in talon
        assert [k for k in talon["acme_talon_carrier"]["_classes"] if k != "acme_talon_mount"] == ["acme_talon_cartPull"]
        # (B443: lift off from the middle, by the same rule and request)
        lift = talon["ACE_MainActions"]["_classes"]["acme_talon_cartLift"]["_props"]
        assert lift["displayName"] == "Release Clamps and Lift Talon"
        assert lift["condition"] == "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan"
        assert lift["statement"] == "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request"


def test_letting_go_parks_the_carrier(vehicles):
    menu = vehicles["CAManBase"]["_classes"]["ACE_SelfActions"]
    actions = menu["_classes"]["ACM_Equipment"]["_classes"]["ACME_Cat_Transport"]["_classes"]
    assert "acme_cart_park" not in actions
    release = actions["acme_drag_letGo"]["_props"]
    assert release["condition"] == "!isNil {_player getVariable 'acme_drag_state'}"
    assert release["statement"] == "[_player, true] call acme_sked_fnc_dragStop"
    assert "isNotDragging" in release["exceptions"]
    assert "if (_lead) exitWith {[_unit,true] call acme_sked_fnc_dragStop" in code(read(SKED / "XEH_postInit.sqf"))
    end = code(read(F / "fn_dragSrvEnd.sqf"))
    assert '_target animateSource ["released",0]' in end
    assert '_target setVariable ["acme_cartOperator",nil,true]' in end
    assert '_unit setVariable ["acme_cartInHand",nil,true]' in end


def test_the_b424_stack_is_what_this_catches():
    """B424's two nodes on the grips' point, as deployed, are reported (the check is not blind)."""
    b424 = {"cartPush": {"position": "[0,-0.717,0.634]", "condition": "[_player,'cartPush',_target] call acme_sked_fnc_carrierCan"},
            "cartPull": {"position": "[0,-0.717,0.634]", "condition": "[_player,'cartPull',_target] call acme_sked_fnc_carrierCan"}}
    a, b = (_where(v, {}) for v in b424.values())
    assert np.linalg.norm(a - b) < 0.10
    assert _apart("ACME_WheeledLitterCarrier", "cartPush", "cartPull", b424["cartPush"], b424["cartPull"]) is None
