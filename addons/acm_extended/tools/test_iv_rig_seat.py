"""Exercise the production seat watcher with a child left behind by setPosASL."""
from pathlib import Path

from b281_flight_fixture import execute


FUNCTIONS = Path(__file__).resolve().parents[1] / "functions"


def test_resting_props_follow_successive_moves_without_changing_their_offsets():
    init = (FUNCTIONS / "fn_ivRigInit.sqf").read_text().split("if (isServer)", 1)[0]
    # The simulated hook moves, but its child's recorded world position only
    # changes on attachTo. That reproduces the client capture's failure mode.
    init = init.replace("_prop attachTo [_slot,_offset]", """
        _prop setVariable ["parent",_slot];
        _prop setVariable ["world",(_slot getVariable "world") vectorAdd _offset];
        _attachments = _attachments + 1""")
    init = init.replace("_prop setVectorDirAndUp [[0,1,0],_up]", '_prop setVariable ["up",_up]')
    init = init.replace("attachedTo _prop", '(_prop getVariable "parent")')
    init = init.replace("_slot modelToWorldVisualWorld _offset", '(_slot getVariable "world") vectorAdd _offset')
    init = init.replace("getPosWorldVisual _prop", '_prop getVariable "world"')
    execute(init + """
        private _hook = "Thing" createVehicle [0,0,0];
        private _prop = "Thing" createVehicle [0,0,0];
        private _attachments = 0;
        private _handlers = [];
        private _retired = [];
        CBA_fnc_addPerFrameHandler = {_handlers pushBack _this};
        CBA_fnc_removePerFrameHandler = {_retired pushBack (_this select 0)};
        {
            _x params ["_offset","_expectedUp"];
            _hook setVariable ["world",[0,0,1.5]];
            [_hook,_prop,_offset,_expectedUp,true] call ACME_ivRigSeat;
            private _registration = _handlers select (count _handlers - 1);
            _registration params ["_code","_interval","_args"];
            private _before = _attachments;
            private _registered = count _handlers;
            private _tick = {[_args,32] call _code};
            call _tick;
            [_attachments == _before,"stationary child was reattached"] call _check;
            {
                _hook setVariable ["world",[0,0,_x]];
                call _tick;
                [((_prop getVariable "world") vectorDistance ([0,0,_x] vectorAdd _offset)) < 0.00001,
                    "drift survived load or unloading"] call _check;
                [(_prop getVariable "up") isEqualTo _expectedUp,"orientation lost"] call _check;
            } forEach [1.4808,1.4699,1.5];
            [_attachments == _before + 3 && {count _handlers == _registered},"recursive watcher"] call _check;
            _prop setVariable ["parent",objNull];
            call _tick;
            [(_retired select (count _retired - 1)) == 32 && {_attachments == _before + 3},
                "watcher reclaimed detached child"] call _check;
        } forEach [[ACME_ivRigClipOffset,[0,0,1]],[[0,-0.007,-0.188751],[0,0,-1]]];
    """)


def test_bag_tracks_after_settling_and_on_a_dedicated_server():
    bag = (FUNCTIONS / "fn_ivRigBag.sqf").read_text()
    assert "[_clip,_bag,_rest,[0,0,-1],!hasInterface] call ACME_ivRigSeat" in bag
    assert "[_clip,_bag,_displace,_up] call ACME_ivRigSeat" in bag
    assert "[_clip,_bag,_rest,[0,0,-1],true] call ACME_ivRigSeat" in bag
