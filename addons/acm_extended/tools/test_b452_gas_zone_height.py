"""B452: a gas zone is as high as it is wide. Without a height it reached to any height, so an aircraft high above
it was inside as well. The rule runs in SQF-VM; that the game's trigger then leaves the aircraft out is the engine's
own area test and is checked in a game.
"""
import pytest

from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute

SIZE = code(F / "fn_gasZoneSize.sqf")
ZONE = code(F.parents[1] / "cbrn/functions/fnc_initHazardZone.sqf")


@pytest.mark.parametrize("given, want", [
    ("[50,50,0,false,-1]", "[50,50,0,false,50]"),      # the Zeus and editor modules and the chemical device
    ("[20,60,30,true,-1]", "[20,60,30,true,60]"),      # the larger radius counts
    ("[1,1,0,false,-1]", "[1,1,0,false,2.5]"),         # never lower than a grenade's cloud
    ("[5,5,0,false,2.5]", "[5,5,0,false,2.5]"),        # a grenade's own cloud stays as it is
    ("[30,30,0,false,4]", "[30,30,0,false,4]"),        # a height that the mission gave stays
    ("[30,30]", "[30,30,0,false,30]"),                 # a short list is completed
    ("[-30,30,0,false]", "[30,30,0,false,30]"),
    ("[]", "[5,5,0,false,5]"),
])
def test_a_zone_without_a_height_is_as_high_as_it_is_wide(given, want):
    execute(f"""
        ACME_fnc_gasZoneSize = {{{SIZE}}};
        private _r = [{given}] call ACME_fnc_gasZoneSize;
        [_r isEqualTo {want}, str _r] call _check;
    """)


@pytest.mark.parametrize("per_radius, want", [("0", "-1"), ("-1", "-1"), ("2", "100"), ("0.5", "25")])
def test_a_mission_can_set_the_height_or_keep_the_endless_zone(per_radius, want):
    execute(f"""
        ACME_fnc_gasZoneSize = {{{SIZE}}};
        ACME_cbrn_zoneHeightPerRadius = {per_radius};
        private _r = [[50,50,0,false,-1]] call ACME_fnc_gasZoneSize;
        [(_r select 4) == {want}, str _r] call _check;
        ACME_cbrn_zoneHeightPerRadius = nil;
    """)


@pytest.mark.parametrize("given, lift, want", [
    ("[5,5,0,false,-1]", 12, 17),       # made on a roof 12 m up: it reaches the roof and 5 m above it
    ("[50,50,0,false,-1]", 12, 62),
    ("[1,1,0,false,-1]", 4, 6.5),
    ("[5,5,0,false,-1]", 0, 5), ("[5,5,0,false,-1]", -3, 5),
    ("[5,5,0,false,2.5]", 12, 2.5),     # a height that was given stays (a grenade's cloud follows its grenade)
    ("[30,30,0,false,4]", 12, 4),
])
def test_a_zone_made_above_the_ground_reaches_the_place_it_was_made_at(given, lift, want):
    execute(f"""
        ACME_fnc_gasZoneSize = {{{SIZE}}};
        private _r = [{given}, {lift}] call ACME_fnc_gasZoneSize;
        [(_r select 4) == {want}, str _r] call _check;
        ACME_cbrn_zoneHeightPerRadius = 0;
        _r = [{given}, {lift}] call ACME_fnc_gasZoneSize;
        [(_r select 4) == ([{given} select 4, -1] select (({given} select 4) < 0)), str _r] call _check;
        ACME_cbrn_zoneHeightPerRadius = nil;
    """)
    # only a zone that stays where it was made: one fixed to its thing has its middle there
    lift_line = "private _lift = [(((getPosASL _target) select 2) - ((getPosASL _originObject) select 2)) max 0, 0] select _attached;"
    assert ZONE.count(lift_line) == 1 and ZONE.index("private _originObject = createVehicle") < ZONE.index(lift_line)
    assert ZONE.index(lift_line) < ZONE.index("call ACME_fnc_gasZoneSize;")


def test_the_zone_is_sized_before_anything_is_made_from_it():
    call = "_radiusDimensions = [_radiusDimensions, _lift] call ACME_fnc_gasZoneSize;"
    assert ZONE.count(call) == 1
    at = ZONE.index(call)
    # the default of a grenade first, then the rule, then the trigger, the size for joining players, the search and the cloud
    assert ZONE.index("_radiusDimensions = [5,5,0,false,2.5];") < at
    for later in ('"AREA:", _radiusDimensions', "QGVAR(updateHazardZoneSize), [_hazardRadius, _radiusDimensions]",
                  "abs (_radiusDimensions param [4, 2.5])", "QGVAR(spawnChemicalMist), [_originObject, _radiusDimensions, _hazardType]"):
        assert ZONE.count(later) == 1 and ZONE.index(later) > at, later
    assert "class gasZoneSize {};" in (F.parent / "config.cpp").read_text(encoding="utf-8")
