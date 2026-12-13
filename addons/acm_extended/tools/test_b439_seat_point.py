"""B439 (2026-12-12), seat points: a Talon lowered into the wheeled carrier's clamps was drawn the wrong way round for up
to 30 frames, and a SKED held with Lift in Front flicked a quarter turn at the end of the lift, on other players'
screens (measured on a dedicated server, B437b). Both were fixed on what held them and then turned there; the engine
passes the attachment and the turn on separately, and where the turn arrived first the attachment undid it.

mavis's decision (2026-12-12): "Yes, rework next PC slot": the attach and the turn must never reach other machines
separately, and nothing should need turning after the attach. Each carrier, and each Lift in Front lifter, gets an
invisible seat point (ACME_SeatPoint) fixed on it and turned before anything sits on it; the litter is fixed on the seat
at its middle, unturned. Every check of what a litter hangs on looks through the seat (fn_holder.sqf)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKED = ROOT / "addons/acme_sked_ace"
FN = SKED / "functions"


def src(name):
    return (FN / name).read_text(encoding="utf-8")


def code(text):
    """SQF without its comments."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


def test_seat_class_and_functions_are_registered():
    cfg = (SKED / "config.cpp").read_text(encoding="utf-8")
    for fn in ("holder", "ridesOn", "seatMake", "cartSeat"):
        assert "class %s {};" % fn in cfg, fn
        assert (FN / ("fn_%s.sqf" % fn)).exists(), fn
    seat = cfg[cfg.index("class ACME_SeatPoint: Logic {"):]
    seat = seat[:seat.index("};")]
    assert "scope = 1;" in seat and "scopeCurator = 0;" in seat


def test_holder_looks_through_a_seat_only():
    holder = code(src("fn_holder.sqf"))
    assert 'if (typeOf _holder == "ACME_SeatPoint") then {attachedTo _holder} else {_holder}' in holder
    rides = code(src("fn_ridesOn.sqf"))
    assert "_links < 4" in rides and "attachedTo _on" in rides


def test_a_seat_is_fixed_and_turned_before_anything_sits_on_it_and_turned_again_only_while_empty():
    make = code(src("fn_seatMake.sqf"))
    assert 'createUnit ["ACME_SeatPoint"' in make and "createGroup [sideLogic, true]" in make
    # fixed and turned in the same frame, where it is made
    i = make.index("attachTo [_parent, _offset")
    assert make.index("_seat setVectorDirAndUp [_dir, _up];") > i
    # turned 90 deg off and back, twice, a little later: only while nothing sits on it, and only where it is local
    assert "(attachedObjects _seat) isNotEqualTo []" in make and "!local _seat" in make
    assert re.search(r"\[_turn, \[_seat, _dir, _up, true\], 0\.15\] call CBA_fnc_waitAndExecute", make)
    assert re.search(r"\[_turn, \[_seat, _dir, _up, false\], 0\.3\] call CBA_fnc_waitAndExecute", make)
    # nothing per frame
    assert "addPerFrameHandler" not in make
    # the server knows of every seat
    assert '["acme_seat_made", [_seat]] call CBA_fnc_serverEvent;' in make


def test_the_carrier_seat_is_its_clamps_turned_half_round():
    seat = code(src("fn_cartSeat.sqf"))
    assert '[_cart, [0, 0, -0.1226], [0, -1, 0], [0, 0, 1], "rail_seat", "cart"] call acme_sked_fnc_seatMake' in seat
    assert '_cart setVariable ["acme_cart_seat", _seat, true];' in seat
    # made again when the carrier is unfolded from its case, never while a Talon sits on it
    assert '_cart animationSourcePhase "folded"' in seat and "(attachedObjects _seat) isNotEqualTo []" in seat
    cmd = code(src("fn_carrierCommand.sqf"))
    assert "if (_stage==4) then {[_cart] call acme_sked_fnc_cartSeat};" in cmd


def test_a_litter_goes_into_the_clamps_on_the_seat_unturned():
    mount = code(src("fn_carrierMount.sqf"))
    assert "private _seat = [_cart] call acme_sked_fnc_cartSeat;" in mount
    assert "_litter attachTo [_seat,[0,0,0]];" in mount
    # (a seat made just now, for a carrier that had none: the Talon waits until it is a second old)
    assert 'private _wait = 1 - (diag_tickTime - (_seat getVariable ["acme_seat_made", -10]));' in mount
    assert '[_litter,"attachSeat",[_litter,_litter,_seat]] call acme_sked_fnc_sendLocal;' in mount
    # no turn after the attachment, and no turn sent to the other machines
    for gone in ("setVectorDirAndUp", "acme_glide_turn", "attachHeading", "attachTurned", "rail_seat"):
        assert gone not in mount, gone
    apply = code(src("fn_applyLocal.sqf"))
    case = apply[apply.index('case "attachSeat": {'):]
    case = case[:case.index('case "carrierHeading"')]
    assert "_object attachTo [_seat, [0, 0, 0]];" in case and "setVectorDirAndUp" not in case


def test_lift_in_front_ends_on_a_seat_on_him_unturned():
    front = code(src("fn_frontCarry.sqf"))
    # (B442: run on the server, not on his machine: fn_glideServer.sqf)
    assert "[[0,1,0],[1,0,0]] select _litter, [0,0,1]], _time, objNull, true] call acme_sked_fnc_glideServer;" in front
    run = code(src("fn_glideServer.sqf"))
    assert '["_seat", false], ["_done", {}]];' in run
    assert "[_object, _end, _time, _wait, objNull, _done, false, _seat] call acme_sked_fnc_glide;" in run
    glide = code(src("fn_glide.sqf"))
    assert '["_atOnce", false], ["_seat", false]];' in glide
    # a seat only where the end has a turn
    assert "(_dir vectorDistance [0, 1, 0]) > 0.001 || {(_up vectorDistance [0, 0, 1]) > 0.001}" in glide
    assert "_seatPoint = [_parent, _offset, _dir, _up] call acme_sked_fnc_seatMake;" in glide
    # where it ends is worked out from him, not from the seat (the seat is turned off and back meanwhile)
    assert "[_parent modelToWorldVisualWorld _offset, _parent vectorModelToWorldVisual _dir, _parent vectorModelToWorldVisual _up]" in glide
    # it goes onto the seat only once the seat is a second old, and unturned
    assert 'acme_seat_settle", 1' in glide
    end = glide[glide.index("if (!isNull _seatPoint) then {"):]
    end = end[:end.index("} else {")]
    assert "_object attachTo [_seatPoint, [0, 0, 0]];" in end
    assert "setVectorDirAndUp" not in end and "acme_glide_turn" not in end


def test_lift_in_front_seats_go_when_it_is_off_them():
    glide = code(src("fn_glide.sqf"))
    # off it at the set down (onto the glide's logic): the Lift in Front seat goes, a carrier's stays
    assert 'typeOf _from == "ACME_SeatPoint" && {(_from getVariable ["acme_seat_kind", ""]) == "front"} && {local _from}' in glide
    # a glide that stops before the end takes its own seat with it
    assert "if (!isNull _seatPoint && {(attachedObjects _seatPoint) isEqualTo []}) then {deleteVehicle _seatPoint;};" in glide
    release = code(src("fn_frontRelease.sqf"))
    assert 'if (typeOf _seat == "ACME_SeatPoint" && {(_seat getVariable ["acme_seat_kind", ""]) == "front"}) then {deleteVehicle _seat;};' in release
    # the server's sweep: a seat whose thing is gone, or a Lift in Front seat empty for 3 s; a carrier's goes with it
    xeh = code((SKED / "XEH_postInit.sqf").read_text(encoding="utf-8"))
    sweep = xeh[xeh.index('["acme_seat_made", {'):]
    sweep = sweep[:sweep.index("}, 2] call CBA_fnc_addPerFrameHandler;")]
    assert '(_seat getVariable ["acme_seat_kind", ""]) == "front" && {serverTime - _made > 3} && {(attachedObjects _seat) isEqualTo []}' in sweep
    assert "isNull _parent" in sweep and "deleteVehicle _seat;" in sweep
    assert '["ACME_WheeledLitterCarrier", "Deleted", {' in sweep
    assert 'deleteVehicle (_cart getVariable ["acme_cart_seat", objNull]);' in sweep
    assert '["ACME_WheeledLitterCarrier", "InitPost", {' in sweep and "acme_sked_fnc_cartSeat" in sweep
    # the sweep is on the server only
    head = xeh[:xeh.index('["acme_seat_made", {')]
    assert re.search(r"if \(isServer\) then \{\s*acme_seat_points = \[\];\s*$", head)


def test_every_check_of_what_holds_a_litter_looks_through_the_seat():
    """The attachedTo checks that must accept a seat (listed in _review/seat-point/DESIGN.md)."""
    want = {
        "fn_carrierParked.sqf": ["private _cart = [_litter] call acme_sked_fnc_holder;"],
        "fn_patientRoot.sqf": ["private _root = [_litter] call acme_sked_fnc_holder;"],
        "fn_menuPos.sqf": ['typeOf ([_litter] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"'],
        "fn_freeHold.sqf": ['!(([_litter] call acme_sked_fnc_holder) isKindOf "ACME_WheeledLitterCarrier")',
                            "(([_litter] call acme_sked_fnc_holder) vectorWorldToModelVisual"],
        "fn_srvLoad.sqf": ["then {[_open] call acme_sked_fnc_holder} else {objNull};",
                           "[[_from] call acme_sked_fnc_holder,_vacated] call acme_sked_fnc_carrierMount;"],
        "fn_srvRelease.sqf": ['typeOf ([_litter] call acme_sked_fnc_holder)=="ACME_WheeledLitterCarrier"'],
        "fn_srvUnstrap.sqf": ["private _cart = [_litter] call acme_sked_fnc_holder;"],
        "fn_dragSupport.sqf": ["!([_object, _litter] call acme_sked_fnc_ridesOn)", "_object isNotEqualTo ([_litter] call acme_sked_fnc_holder)"],
        "fn_dragGround.sqf": ["!([_object, _ignore1] call acme_sked_fnc_ridesOn)"],
        "fn_request.sqf": ["([_x] call acme_sked_fnc_holder) in [_target, _extra]"],
        "fn_frontCarry.sqf": ["([_object] call acme_sked_fnc_holder) isEqualTo _actor"],
        "fn_frontRelease.sqf": ["private _holder = [_object] call acme_sked_fnc_holder;"],
    }
    for name, lines in want.items():
        text = code(src(name))
        for line in lines:
            assert line in text, (name, line)
    # none of them still reads attachedTo of the litter for its carrier or its rescuer
    assert "attachedTo _litter" not in code(src("fn_carrierParked.sqf"))
    assert "attachedTo _litter" not in code(src("fn_menuPos.sqf"))
    assert "attachedTo _litter" not in code(src("fn_srvRelease.sqf"))
    assert "attachedTo _litter" not in code(src("fn_srvUnstrap.sqf"))
    assert "attachedTo _object isEqualTo _actor" not in code(src("fn_frontCarry.sqf"))
    # the docked Talon's menu finds its carrier through the seat (both Talon classes)
    talon = (SKED / "Talon.hpp").read_text(encoding="utf-8")
    assert "attachedTo _target" not in talon
    assert talon.count("private _cart = [_target] call acme_sked_fnc_holder;") == 2
    assert talon.count("[_player,'cartPull',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan") == 2


def test_nothing_turns_a_seat_or_what_sits_on_it_per_frame():
    """No per-frame network traffic: nothing new runs every frame; the server's sweep is every 2 s and only reads."""
    for name in ("fn_holder.sqf", "fn_ridesOn.sqf", "fn_seatMake.sqf", "fn_cartSeat.sqf", "fn_carrierMount.sqf"):
        text = code(src(name))
        assert "addPerFrameHandler" not in text and "EachFrame" not in text, name
    xeh = code((SKED / "XEH_postInit.sqf").read_text(encoding="utf-8"))
    sweep = xeh[xeh.index("acme_seat_points = acme_seat_points select {"):]
    sweep = sweep[:sweep.index("}, 2] call CBA_fnc_addPerFrameHandler;")]
    assert "setVectorDirAndUp" not in sweep and "publicVariable" not in sweep
