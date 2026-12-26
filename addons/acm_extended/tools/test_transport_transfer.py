"""Exercise destination validation and the gameplay display's actual click callback in SQF-VM."""
import pytest
from test_menu_death_lifecycle import ROOT, execute

FUN = ROOT / "addons/acme_sked_ace/functions"


def kind_setup():
    src = (FUN / "fn_transferKind.sqf").read_text()
    for original, fixture in {
        "isNull _source": "(_source isEqualTo objNull)", "isNull _dest": "(_dest isEqualTo objNull)",
        "_source == _dest": "_source isEqualTo _dest", "_actor == _patient": "_actor isEqualTo _patient",
        " != _source": " isNotEqualTo _source", "_actor distance _source": "_walk",
        "_source distance _dest": "_span", "_actor distance _dest": "_medicReach", "_patient distance _dest": "1",
        "alive _actor": "true", "alive _dest": "true", "alive _patient": "_living",
        "objectParent _actor": "objNull", "objectParent _patient": "objNull",
        "attachedTo _source": "objNull", "isObjectHidden _dest": "_hidden", "abs speed _dest": "_speed",
        '_dest isKindOf "ACME_SKED_Open"': "_litter", '_dest isKindOf "AllVehicles"': "_vehicle",
        '_dest isKindOf "CAManBase"': "false", "serverTime": "120",
    }.items():
        src = src.replace(original, fixture)
    return '''
        private _source=missionNamespace; private _dest=uiNamespace;
        private _walk=5; private _medicReach=2; private _span=6; private _speed=0;
        private _hidden=false; private _living=true; private _litter=true; private _vehicle=false;
        private _free=true; private _ready=true; private _rack=[]; private _seats=[];
        _source setVariable ["acme_sked_patient",_patient];
        _patient setVariable ["acme_sked_litter",_source];
        acme_sked_fnc_isFieldCot={false};
        acme_sked_fnc_vehicleReach={([_medicReach,_span] select ((_this select 0) isEqualTo _source)) <= 10};
        acme_sked_fnc_canUnstrapLitter={_ready}; acme_sked_fnc_canHandleEmpty={_free};
        acme_sked_fnc_vehicleLitterNear={_rack}; ace_common_fnc_nearestVehiclesFreeSeat={_seats};
    ''' + 'private _kind={' + src + '};'


@pytest.mark.parametrize("scenario,expected", [
    ("", "litter"), ("_walk=8; _span=8; _medicReach=3.5;", "litter"),
    ("_walk=8.01;", ""), ("_span=8.01;", ""), ("_medicReach=3.51;", ""),
    ("_ready=false;", ""), ("_free=false;", ""), ("_hidden=true;", ""),
    ('_dest setVariable ["acme_sked_placer",[_medic,119]];', ""),
    ('_patient setVariable ["acme_sked_litter",objNull];', ""),
    ("_litter=false; _vehicle=true; _seats=[_dest];", "seat"),
    ("_litter=false; _vehicle=true; _rack=[_dest]; _seats=[_dest];", "rack"),
    ("_litter=false; _vehicle=true; _seats=[_dest]; _speed=6;", ""),
    ("_litter=false; _vehicle=true; _living=false; _seats=[_dest];", ""),
    ("_litter=false; _vehicle=true;", ""), ("_dest=_source;", ""),
    # a vehicle: both must stand near enough (fn_vehicleReach.sqf, below)
    ("_litter=false; _vehicle=true; _seats=[_dest]; _span=10; _medicReach=10;", "seat"),
    ("_litter=false; _vehicle=true; _seats=[_dest]; _span=10.01;", ""),
    ("_litter=false; _vehicle=true; _seats=[_dest]; _medicReach=10.01;", ""),
])
def test_transfer_destination(scenario, expected):
    execute(kind_setup() + scenario +
            f'[[ _medic,_source,_dest] call _kind isEqualTo "{expected}","incorrect destination"] call _check;')


@pytest.mark.parametrize("middle,at,reached", [
    (9.9, [9, 0, 0], True), (10.1, [7.5, 0, -6], True), (11.1, [8.8, 0, -6], True),   # beside the hull
    (17.5, [1, -17.5, -6], True), (19.5, [1, -19.5, -6], False),   # behind the ramp
    (17, [2, 17, -6], True), (15.5, [14, 0, -6], False),   # at the nose; under the wing
])
def test_a_large_aircraft_is_reached_at_its_ramp(middle, at, reached):
    """The middle of a V-44 is more than 10 m from its own ramp: "Destination must be within 10 m of the patient"."""
    src = (FUN / "fn_vehicleReach.sqf").read_text().replace("isNull _unit || {isNull _vehicle}", "false")
    src = src.replace("_unit distance _vehicle", str(middle)).replace("_vehicle worldToModel (ASLToAGL (getPosASL _unit))", str(at))
    gap = (FUN / "fn_vehicleGap.sqf").read_text().replace("isNull _unit || {isNull _vehicle}", "false")
    gap = gap.replace("_vehicle worldToModel (ASLToAGL (getPosASL _unit))", str(at)).replace("(0 boundingBoxReal _vehicle)", "[[-18,-16,-7],[18,16,7]]")
    execute(f"acme_sked_fnc_vehicleGap = {{ {gap} }}; private _near = [_medic, _patient] call {{ {src} }}; [_near isEqualTo {str(reached).lower()}, str _near] call _check;")


@pytest.mark.parametrize("button,kind,closed,requests", [(0,"litter",True,1),(0,"",False,0),(1,"litter",True,0)])
def test_selection_click(button, kind, closed, requests):
    src = (FUN / "fn_transferSelect.sqf").read_text()
    body = src.split('displayAddEventHandler ["MouseButtonDown",{',1)[1].split('\n}];',1)[0]
    body = body.replace("cursorObject","objNull").replace("cursorTarget","_patient")
    body = body.replace("dialog","false").replace("visibleMap","false")
    execute('''
        private _requests=[]; private _display=missionNamespace;
        _display setVariable ["acme_transferSelection",[_medic,_patient,false,_patient, false, [_patient,"litter",false]]];
        CBA_fnc_waitUntilAndExecute={};
        acme_sked_fnc_request={_requests pushBack _this};
        ace_common_fnc_displayTextStructured={}; acme_sked_fnc_transferHint={"reason"};
    ''' + f'acme_sked_fnc_transferKind={{"{kind}"}}; private _click={{'+body+'};'+f'''
        [[_display,{button}] call _click,"click was not consumed"] call _check;
        [count _requests=={requests},"wrong request count"] call _check;
        [((_display getVariable "acme_transferSelection") select 2) isEqualTo {str(closed).lower()},"incorrect selector lifetime"] call _check;
    ''')


def test_talon_tows_on_runners_until_wheel_lift():
    src = (FUN / "fn_dragLocal.sqf").read_text()
    level = src[src.index("    private _leadLevel"):src.index("    private _adjusting")]
    update = src[src.index("    private _rearLevel"):src.index("    if (_lift > 0 && {_state select 3}")]
    wheel = (FUN / "fn_adjustCarryHeight.sqf").read_text()
    for old, new in {
        "isNull _target": "(_target isEqualTo objNull)", "alive _unit": "true",
        'getNumber (configOf _target >> "acmeDragLift")': "0.65",
        'isNull (_target getVariable ["acme_carry_rear",objNull])': "(!_joined)",
        "setVariable [_key,_next,_rear]": "setVariable [_key,_next]",
    }.items():
        wheel = wheel.replace(old, new)
    update = (level + update).replace("isNull _mate","(!_joined)").replace("diag_deltaTime","0.05")
    update = update.replace("eyePos _unit","[0,0,1.8]").replace("eyePos _mate","[0,0,1.7]")
    # SQF-VM namespaces take no public flag on setVariable.
    update = update.replace('setVariable ["acme_drag_clear",_clear,true]', 'setVariable ["acme_drag_clear",_clear]')
    execute('''
        private _target=missionNamespace; private _unit=_medic; private _joined=false;
        // B411: the lift update publishes acme_drag_clear on the dragged body (drag sound
        // stops scraping once both ends are off the ground), so the fixture needs _body.
        private _body=_target;
        private _lift=.65; private _adjusting=true; private _state=[];
        _state resize 22; _state set [20,0]; _state set [21,0];
        _unit setVariable ["acme_drag_target",_target]; _target setVariable ["acme_drag_by",_unit];
        ace_common_fnc_player={_medic}; private _tick={private _zFront=0;private _zRear=0;private _side=0;
    ''' + update + '}; private _wheel={'+wheel+'};'+'''
        for "_i" from 1 to 40 do {call _tick};
        [abs ((_state select 20)-.65)<.001 && {(_state select 21)==0},"pickup raised trailing end"] call _check;
        [!(_body getVariable ["acme_drag_clear",false]),"runners towing reported clear of the ground"] call _check;
        _joined=true; call _tick;
        [(_state select 21)==0,"second handle automatically raised the litter"] call _check;
        _joined=false; [-.1] call _wheel; call _tick;
        [(_state select 21)==0,"scrolling down levelled the litter"] call _check;
        [.1] call _wheel; [.1] call _wheel;
        for "_i" from 1 to 25 do {call _tick};
        [(_state select 21)>.65 && {abs ((_state select 20)-(_state select 21))<.001},"wheel failed to level litter"] call _check;
        [_body getVariable ["acme_drag_clear",false],"leveled litter not reported clear of the ground"] call _check;
        private _h=_state select 21; for "_i" from 1 to 20 do {call _tick};
        [(_state select 21)<_h && {(_state select 21)>_h-.15},"solo sink rate"] call _check;
    ''')


@pytest.mark.parametrize("rack,seat,selection,expected", [
    (True, True, "seat", "seat"), (True, True, "rack", "rack"),
    (True, False, "seat", ""), (False, True, "rack", ""),
    (False, False, "rack", ""), (False, False, "seat", ""),
])
def test_vehicle_choice_stays_bound(rack, seat, selection, expected):
    setup = '_litter=false; _vehicle=true;'
    if rack:
        setup += '_rack=[_dest];'
    if seat:
        setup += '_seats=[_dest];'
    execute(kind_setup() + setup +
            f'[[ _medic,_source,_dest,"{selection}"] call _kind isEqualTo "{expected}","outcome changed"] call _check;')
