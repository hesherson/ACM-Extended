"""Geometry and capacity of a wall-to-wall IV span, executed from production SQF.

B445: the 550 cord reaches 11.7 m (was 5.85 m) and keeps at most 13 clips."""
from pathlib import Path
import pytest
from b281_flight_fixture import execute

FUNCTIONS = Path(__file__).resolve().parents[1] / "functions"


@pytest.mark.parametrize("width,rise,slots", [
    (0.79, 0, 0), (0.8, 0, 3), (1.5, 0, 5), (2, 0, 7),
    (4.81, 0, 13), (5.85, 0, 13), (8, 1.5, 13), (11.7, 0, 13), (11.71, 0, 0), (11.6, 2, 0), (3, 1.5, 9)
])
def test_drawn_span(width, rise, slots):
    layout = (FUNCTIONS / "fn_ivRigLayout.sqf").read_text()
    execute("private _layout={" + layout + "};" +
            f"private _end=[{width},0,{rise}];private _expected={slots};" + """
        private _nodes=[[0,0,0],_end] call _layout;
        [count _nodes == ([0,2+_expected] select (_expected>0)),"hook count"] call _check;
        if (_expected>0) then {
            private _mid = _nodes select (floor ((count _nodes)/2));
            [abs ((_mid select 0)-(_end select 0)/2)<0.001,"missing centre"] call _check;
            [(_mid select 2)<(_end select 2)/2,"requires sag"] call _check;
            private _padding = (0.12 * (_end select 0)) max 0.14 min 0.36;
            private _lastBag = count _nodes - 2;
            [abs (((_nodes select 1) select 0) - _padding)<0.001,"first pin clearance"] call _check;
            [abs ((_end select 0) - ((_nodes select _lastBag) select 0) - _padding)<0.001,"last pin clearance"] call _check;
            for "_i" from 2 to _lastBag do {
                [((_nodes select _i) distance2D (_nodes select (_i-1)))>=0.2499,"overlapping bags"] call _check;
            };
            private _deployed=0;
            for "_i" from 1 to (count _nodes - 1) do {
                _deployed=_deployed+1.006*((_nodes select _i) vectorDistance (_nodes select (_i-1)))+0.005;
            };
            [_deployed<=12 && {_deployed>vectorMagnitude _end},"payout or slack"] call _check;
        };
    """)


def test_carried_oxygen_line_has_all_its_slack_from_creation():
    hose = (FUNCTIONS / "fn_bvmTubeDraw.sqf").read_text()
    assert "_length = 6;" in hose and '_length,63,"ACME_OxygenHose"' in hose
    assert "ropeUnwind" not in hose
