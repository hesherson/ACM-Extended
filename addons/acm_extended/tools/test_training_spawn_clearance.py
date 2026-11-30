"""Exercise the shipping placement search. Only terrain, geometry and unit positions are fixtures."""
from pathlib import Path
import pytest
from test_menu_death_lifecycle import execute

ROOT = Path(__file__).resolve().parents[3]


def search():
    code = (ROOT / "addons/mission/functions/fnc_trainingSpawnSpot.sqf").read_text().split("\n", 1)[1]
    for a, b in {
        "getPosASL _location": "[100,100,4]", "getDir _location": "17",
        'nearestObjects [ASLToATL _origin, ["CAManBase"], 14]': "_others",
        "getTerrainHeightASL _pos": "4",
        'lineIntersectsSurfaces [_pos vectorAdd [0,0,0.55], _pos vectorAdd [0,0,-0.65], objNull, objNull, true, 1, "GEOM", "NONE"]': "[]",
        "!isNull _x": "true", "getPosASL _x": "_x",
        "surfaceIsWater _pos": "false",
        "lineIntersects [_mid vectorDiff _length, _mid vectorAdd _length, _location]": "_blocked",
        "lineIntersects [_mid, _mid vectorAdd [0,0,1.55], _location]": "false",
    }.items():
        assert a in code
        code = code.replace(a, b)
    return 'private _others=[]; private _blocked=false; private _spotFor={' + code + '};'


def test_eight_people_use_nearest_free_ring_without_reusing_same_frame_spots():
    execute(search() + '''
        private _batch=[];
        for "_i" from 0 to 7 do {
            private _pos=[objNull,_batch] call _spotFor;
            [count _pos == 3,"failed to place casualty"] call _check;
            if (_i == 0) then {[_pos isEqualTo [100,100,4],"clear marker missed"] call _check};
            if (_i in [1,2,3,4,5,6]) then {[abs ((_pos distance2D [100,100])-2.35) < 0.01,"spread beyond nearest ring"] call _check};
            [{_x distance2D _pos < 2.3} count _batch == 0,"overlapping casualty"] call _check;
            _batch pushBack _pos;
        };
    ''')


@pytest.mark.parametrize("setup,test", [
    ("_others=[[100,100,4]];", "abs ((_pos distance2D [100,100])-2.35)<0.01"),
    ("_others=[[100,100,8]];", "_pos isEqualTo [100,100,4]"),
    ("_blocked=true;", "_pos isEqualTo []"),
])
def test_bystanders_other_floors_and_obstructed_zone(setup, test):
    execute(search() + setup + 'private _pos=[objNull] call _spotFor; [' + test + ',"unsafe spawn"] call _check;')
