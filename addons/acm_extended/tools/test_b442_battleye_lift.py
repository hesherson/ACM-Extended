"""B442 (2026-12-13): BattlEye kicked players on a dedicated server when they lifted a Talon II (player report on v1.4.1
B433, "never happened previous to this update"). Since B437 the server asked the lifting player's machine to run the lift
glide, and that machine made a new helper logic (ACME_GlideCarrier, and for Lift in Front a seat point, ACME_SeatPoint)
and set a public variable on the litter. A BattlEye filter (createvehicle.txt, setvariable.txt) that only allows known
classes and names kicks a player for that. Every lift and set down glide now runs on the server, which owns the litters,
so a lift sends nothing new from a player's machine."""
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


def test_glide_server_is_registered_and_server_only():
    cfg = (SKED / "config.cpp").read_text(encoding="utf-8")
    assert "class glideServer {};" in cfg
    run = code(src("fn_glideServer.sqf"))
    assert "if (!isServer || {isNull _object}) exitWith {false};" in run
    assert "call acme_sked_fnc_glide;" in run


def test_no_glide_is_sent_to_a_players_machine():
    for name in FN.glob("*.sqf"):
        body = code(name.read_text(encoding="utf-8"))
        assert '"glide", [' not in body, name.name
    apply = code(src("fn_applyLocal.sqf"))
    assert 'case "glide"' not in apply
    assert "acme_sked_fnc_glide" not in apply


def test_lift_set_down_and_lift_in_front_glide_on_the_server():
    assert "call acme_sked_fnc_glideServer;" in code(src("fn_srvLift.sqf"))
    assert "call acme_sked_fnc_glideServer;" in code(src("fn_srvSetDown.sqf"))
    assert "call acme_sked_fnc_glideServer;" in code(src("fn_frontCarry.sqf"))
    assert "call acme_sked_fnc_glideServer;" in code(src("fn_frontRelease.sqf"))


def test_talon_lifted_off_the_carrier_glides_on_the_server_then_ace_carry_on_his_machine():
    cmd = code(src("fn_carrierCommand.sqf"))
    lift = cmd[cmd.index('case "cartLift"'):cmd.index('case "cartPull"')]
    assert "call acme_sked_fnc_glideServer;" in lift
    assert '[_unit,"aceCarry",[_unit,_object]] call acme_sked_fnc_sendLocal;' in lift
    assert ",true]] call acme_sked_fnc_sendLocal" not in lift


def test_helper_logics_are_only_made_by_the_glide_or_the_carrier_seat():
    # (the glide's logic and the seat points are made where fn_glide.sqf runs: the server now, or a drag's own carrier)
    seat_callers = [n.name for n in FN.glob("*.sqf") if "call acme_sked_fnc_seatMake" in code(n.read_text(encoding="utf-8"))]
    assert sorted(seat_callers) == ["fn_cartSeat.sqf", "fn_glide.sqf"]
    glide_callers = sorted(n.name for n in FN.glob("*.sqf") if "call acme_sked_fnc_glide;" in code(n.read_text(encoding="utf-8")))
    assert glide_callers == ["fn_carrierCommand.sqf", "fn_glideServer.sqf"]
    # (fn_dragStop.sqf lowers a dragged litter on the drag's own carrier: no new logic there)
    stop = code(src("fn_dragStop.sqf"))
    assert ", _carrier] call acme_sked_fnc_glide}" in stop
