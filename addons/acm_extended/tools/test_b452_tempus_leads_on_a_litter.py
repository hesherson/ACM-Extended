"""B452: the leads of a monitor that rides on the casualty's own litter stay on the litter.

They had the slack of a monitor that stands on the ground some steps away (45 cm and 16 %), so every lead fell over
the litter's edge and lay beside it in a wide angular loop (handbook pictures of B451, picture 11).
The lead worker runs here in SQF-VM, with the stand-ins of test_b312_mounts_cables.py: what hangs on what is a value
on the thing. How the lead then lies is the line solver's own and was looked at in the game (26 December, with the
casualty shown and hidden): flat on the litter's bed under the casualty, nothing beside the litter.
"""
from test_b312_mounts_cables import execute, visual_setup

# the two ends of the fixture's lead are 1.0198 m apart
SPAN = (1 + 0.2 ** 2) ** 0.5
LOOSE = SPAN + 0.45 + SPAN * 0.16
RIDING = SPAN * 1.05 + 0.04


def test_on_the_same_litter_a_lead_has_little_slack():
    execute(visual_setup() + f'''
      // the monitor on the litter's mount, the casualty on that litter
      private _litter = uiNamespace; _litter setVariable ["fixtureAttached", objNull];
      _device setVariable ["fixtureAttached", _litter]; _patient setVariable ["fixtureAttached", _litter];
      _visualSpecs = [["ecg", _patient, true]];
      call _connectCable;
      private _length = (_ropeInputs select 0) select 4;
      [abs (_length - {RIDING}) < 0.001, str _length] call _check;
      // standing still it is not made longer or shorter again
      private _before = _unwinds;
      call ACME_fnc_equipmentCableVisualTick; call ACME_fnc_equipmentCableVisualTick;
      [_unwinds == _before, "the lead's length was set again and again"] call _check;
    ''')


def test_a_monitor_on_the_ground_or_on_another_litter_keeps_its_slack():
    execute(visual_setup() + f'''
      _visualSpecs = [["ecg", _patient, true]];
      call _connectCable;
      [abs (((_ropeInputs select 0) select 4) - {LOOSE}) < 0.001, "a monitor on the ground: " + str ((_ropeInputs select 0) select 4)] call _check;
      // on a litter, the casualty on the ground beside it
      missionNamespace setVariable ["ACME_eqCableCache", createHashMap]; _ropeInputs = [];
      private _litter = uiNamespace; _litter setVariable ["fixtureAttached", objNull];
      _device setVariable ["fixtureAttached", _litter]; _patient setVariable ["fixtureAttached", objNull];
      call _connectCable;
      [abs (((_ropeInputs select 0) select 4) - {LOOSE}) < 0.001, "the casualty beside the litter: " + str ((_ropeInputs select 0) select 4)] call _check;
    ''')


def test_a_lead_made_on_the_ground_is_made_anew_when_the_monitor_rides():
    assert RIDING < 0.75 * LOOSE
    execute(visual_setup() + f'''
      private _litter = uiNamespace; _litter setVariable ["fixtureAttached", objNull];
      _visualSpecs = [["ecg", _patient, true]];
      call _connectCable;
      [_ropeSpawns == 1 && {{abs (((_ropeInputs select 0) select 4) - {LOOSE}) < 0.001}}, "the loose lead"] call _check;
      // the casualty is put on the litter and the monitor goes on its mount: the same lead, much shorter now
      _device setVariable ["fixtureAttached", _litter]; _patient setVariable ["fixtureAttached", _litter];
      private _before = _unwinds;
      call ACME_fnc_equipmentCableVisualTick;
      [_ropeDeletes == 1 && {{_unwinds == _before}}, "its links were only drawn smaller"] call _check;
      call _connectCable;
      [_ropeSpawns == 2 && {{abs (((_ropeInputs select 1) select 4) - {RIDING}) < 0.001}}, str _ropeInputs] call _check;
      // and it stays: nothing is made again and again
      call ACME_fnc_equipmentCableVisualTick; call ACME_fnc_equipmentCableVisualTick;
      [_ropeSpawns == 2 && {{_ropeDeletes == 1}}, "made anew again"] call _check;
    ''')


def test_a_lead_that_only_came_closer_is_not_made_anew():
    """A casualty carried towards a monitor on the ground: the lead gets shorter step by step. Made anew at every
    quarter, each of the five leads was missing for two ticks, four times on a walk of 4.5 m."""
    execute(visual_setup() + '''
      _visualSpecs = [["ecg", _patient, true]];
      call _connectCable;
      private _cache = missionNamespace getVariable "ACME_eqCableCache";
      [count (keys _cache) == 1 && {_ropeSpawns == 1}, "no lead was made"] call _check;
      // made when the two were far apart: its links are for 3 m, and it is 1.63 m now
      {(_cache get _x) set [6, 3];} forEach (keys _cache);
      call ACME_fnc_equipmentCableVisualTick; call ACME_fnc_equipmentCableVisualTick;
      [_ropeDeletes == 0 && {_ropeSpawns == 1}, "made anew: " + str [_ropeDeletes, _ropeSpawns]] call _check;
      // the same lead on a litter that both ride on is made anew
      private _litter = uiNamespace; _litter setVariable ["fixtureAttached", objNull];
      _device setVariable ["fixtureAttached", _litter]; _patient setVariable ["fixtureAttached", _litter];
      call ACME_fnc_equipmentCableVisualTick;
      [_ropeDeletes == 1, "a riding lead with links for 3 m was kept"] call _check;
    ''')


def test_taken_off_the_litter_the_lead_gets_its_slack_back():
    execute(visual_setup() + f'''
      private _litter = uiNamespace; _litter setVariable ["fixtureAttached", objNull];
      _device setVariable ["fixtureAttached", _litter]; _patient setVariable ["fixtureAttached", _litter];
      _visualSpecs = [["ecg", _patient, true]];
      call _connectCable;
      _device setVariable ["fixtureAttached", objNull];
      private _before = _unwinds;
      call ACME_fnc_equipmentCableVisualTick;
      [_unwinds == _before + 1, "the lead kept the short length"] call _check;
      private _record = (missionNamespace getVariable "ACME_eqCableCache") get ((keys (missionNamespace getVariable "ACME_eqCableCache")) select 0);
      [abs ((_record select 3) - {LOOSE}) < 0.001, str (_record select 3)] call _check;
    ''')


def test_the_usb_link_between_two_monitors_is_as_before():
    execute(visual_setup() + f'''
      private _litter = uiNamespace; _litter setVariable ["fixtureAttached", objNull];
      _device setVariable ["fixtureAttached", _litter]; _patient setVariable ["fixtureAttached", _litter];
      _visualSpecs = [["usb", _patient, false]];
      call _connectCable;
      [abs (((_ropeInputs select 0) select 4) - {LOOSE}) < 0.001, str ((_ropeInputs select 0) select 4)] call _check;
    ''')
