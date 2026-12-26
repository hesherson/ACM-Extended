"""Exercise site and bag selection with the same native rows used by holds and stands."""
import re

from test_menu_death_lifecycle import ROOT, adapt, execute, read


def test_running_bag_keeps_identity_and_site_after_reordering_or_removal():
    source = adapt(read("ivRunningBag"))
    execute("ACME_fnc_ivRunningBag={" + source + "};" + '''
        private _other = ["Saline",250,1,0,true,-1,250,-1,"other"];
        private _target = ["Blood",50,1,2,true,0,1000,-1,"target"];
        private _io = ["Plasma",500,1,2,false,-1,500,-1,"io"];
        private _reserve = ["ACME_SalineY",250,1,2,true,-1,250,-1,"reserve"];
        private _map = createHashMapFromArray [["RightArm",[_reserve,_other,_io,_target]], ["leftleg",[_target]]];
        _patient setVariable ["ACM_circulation_IV_Bags",_map];
        private _line = [2,true,"target"];
        private _get = {[_patient,"rightarm",_line] call ACME_fnc_ivRunningBag};
        [(call _get) isEqualTo ["rightarm",_target],"selected bag and original capacity"] call _check;
        _map set ["RightArm",[_target,_other,_io,_reserve]];
        [(call _get) isEqualTo ["rightarm",_target],"row reorder"] call _check;
        [([_patient,"rightarm",[2,false,""]] call ACME_fnc_ivRunningBag) isEqualTo ["rightarm",_io],
            "legacy site and access kind"] call _check;
        _patient setVariable ["ACME_IV_DisconnectedBagUIDs",["target"]];
        [(call _get) isEqualTo [],"disconnected UID"] call _check;
        _patient setVariable ["ACME_IV_DisconnectedBagUIDs",[]];
        _map set ["RightArm",[_reserve,_other,_io]];
        [(call _get) isEqualTo [],"drained bag switched to another site or limb"] call _check;
        _map set ["RightArm",[_reserve]];
        [([_patient,"rightarm"] call ACME_fnc_ivRunningBag) isEqualTo [],"clamped reserve"] call _check;
    ''')


def test_patient_endpoint_uses_side_site_and_iv_or_io():
    execute("ACME_fnc_ivPatientEndpoint={" + read("ivPatientEndpoint") + "};" + '''
        {
            _x params ["_part","_site","_iv","_bone"];
            private _endpoint = [_part,_site,_iv] call ACME_fnc_ivPatientEndpoint;
            [(_endpoint select 0) == _bone && {count (_endpoint select 1) == 3},str _x] call _check;
        } forEach [
            ["rightarm",0,true,"RightArmRoll"],["rightarm",1,true,"RightForeArm"],["rightarm",2,true,"RightHand"],
            ["leftleg",0,true,"LeftUpLeg"],["leftleg",1,true,"LeftLeg"],["leftleg",2,true,"LeftFoot"],
            ["leftarm",2,false,"LeftArm"],["rightleg",2,false,"RightLeg"],["body",-1,false,"Spine3"]
        ];
        private _left = ["head",0,true] call ACME_fnc_ivPatientEndpoint;
        private _right = ["head",1,true] call ACME_fnc_ivPatientEndpoint;
        [(_left select 0) == "Neck" && {((_left select 1) select 0) < 0}
            && {((_right select 1) select 0) > 0},"EJ side"] call _check;
    ''')


def test_ace_bag_classes_keep_measured_ports_and_both_callers_use_them():
    config = (ROOT / "addons/acm_extended/config.cpp").read_text()
    for size, x, y, z in [(250,0.016127,0,0.097935),(500,0.024243,0,0.147501),(1000,0.032359,0,0.197066)]:
        match = re.search(rf'IVBag_{size}ml\.p3d";\s*ACME_lineOutlet\[\]\s*=\s*\{{([^}}]+)\}};', config)
        assert match and [float(n) for n in match[1].split(",")] == [x,y,z]
    for name in ("hangBagActivate", "ivStandVisual"):
        source = read(name)
        assert 'call ACME_fnc_ivDripChamber' in source
        assert '[_bag, _bagOut] call ACME_fnc_ivLineAnchor' in source
        assert 'call ACME_fnc_ivPatientEndpoint' in source
    anchor = read("ivLineAnchor")
    assert '_anchor attachTo [_parent, _offset, _bone, true]' in anchor
    assert '_anchor attachTo [_parent, _offset]' in anchor



def test_hold_lowers_when_the_selected_bag_finishes_on_a_busy_limb():
    activation = read("hangBagActivate").split("private _match =", 1)[1].split("// an explicit bagclass", 1)[0]
    tick = read("hangBagTick").split("private _doneTransfusing =", 1)[1].split("// keep the cancel prompt", 1)[0]
    execute("ACME_fnc_ivRunningBag={" + adapt(read("ivRunningBag")) + "};"
            + "ACME_fnc_ivBagAppearance={" + read("ivBagAppearance") + "};"
            + "ACME_fnc_hangBagFluidType={" + read("hangBagFluidType") + "};" + '''
        private _other = ["Saline",250,1,1,true,-1,250,-1,"second"];
        private _selected = ["Plasma",47,1,2,false,-1,1000,-1,"first"];
        private _bags = createHashMapFromArray [["leftarm",[_other,_selected]]];
        _patient setVariable ["ACM_circulation_IV_Bags",_bags];
        _medic setVariable ["ACME_hang_Line",[2,false,"first"]];
        private _bodyPart = "leftarm";
        private _fluidType = "";
        private _stops = 0;
        ACME_fnc_hangBagStop = {_stops = _stops + 1;};
        private _activate = {private _match = ''' + activation + '''
            [_vol == 1000 && {_fluidType == "plasma"},"wrong model or fluid for a partly drained bag"] call _check;
        };
        private _watch = {private _doneTransfusing = ''' + tick + '''};
        call _activate; call _watch;
        [_stops == 0,"live selected bag lowered"] call _check;
        _bags set ["leftarm",[_other]];
        call _watch;
        [_stops == 1,"other site kept finished bag raised"] call _check;
    ''')


def test_stand_visual_attaches_two_helpers_and_passes_them_to_the_line_record():
    visual = read("ivStandVisual").split("private _endpoint =", 1)[1].split("ACME_ivStand_local set", 1)[0]
    visual = adapt(visual)
    visual = visual.replace('_helper setVariable ["ACME_ivDeployedLength", _length]', 'true')
    visual = visual.replace("ropeLength _rope", "_length")
    visual = re.sub(r'_helper disableCollisionWith _\w+;', '0;', visual)
    execute("ACME_fnc_ivPatientEndpoint={" + read("ivPatientEndpoint") + "};" + '''
        private _part = "rightleg";
        private _site = 2;
        private _iv = true;
        private _bag = parsingNamespace;
        private _model = "ACME_IVBagObject_250";
        ACME_fnc_ivDripChamber = { [0.016232,0,0.159130] };
        private _length = 3;
        private _ropeClass = "ACME_IVLine_Rope_Plasma";
        private _uid = "test-bag"; private _onCord = false;
        private _pins = [];
        ACME_fnc_pinnedCord = {_pins pushBack (+_this)};
        private _anchors = [];
        private _ropes = [];
        ACME_fnc_ivLineAnchor = {_anchors pushBack (+_this); count _anchors};
        private _record = "Thing" createVehicle [0,0,0];
        _record setVariable ["ACME_lineLength",3.25];
        ACME_fnc_ivLineCreate = {_ropes pushBack (+_this); _record};
        ACME_fnc_ivSetLine = {''' + read("ivSetLine") + '''};
        private _draw = {private _endpoint = ''' + visual + '''};
        call _draw;
        [(_anchors select 0) isEqualTo [_patient,[0,0.06,0.025],"RightFoot"],"stand used wrong site"] call _check;
        [(_anchors select 1) isEqualTo [_bag,[0.016232,0,0.159130]],"stand used hook for outlet"] call _check;
        [(_ropes select 0 select [0,4]) isEqualTo [1,[0,0,0],2,[0,0,0]],"stand lost rope helpers"] call _check;
        [!(_ropes select 0 select 7) && {count _pins == 1},"ordinary pole tube must be pinned"] call _check;
        _onCord = true; call _draw;
        [!(_ropes select 1 select 7) && {count _pins == 2},"cord has competing endpoint controllers"] call _check;
        [(_pins select 1 select [0,4]) isEqualTo [_record,3,_bag,3.25],"pinned rope lost patient or bag"] call _check;
        [(_pins select 0 select 6) isEqualTo [0.016232,0,0.159130] && {((_pins select 0 select 8) find "plasma") >= 0},"wrong bag outlet or tubing tint"] call _check;
        missionNamespace setVariable ["ACME_hang_useRope",false];
        call _draw;
        [count _ropes == 2,"disabled stand rope created"] call _check;
    ''')


def test_tension_uses_deployed_length_and_continuous_time_per_outlet():
    span = read("ivLineSpan").replace("_anchor modelToWorldVisualWorld [0,0,0]", "[0,0,0]").replace(
        "_outlet modelToWorldVisualWorld [0,0,0]", "[0,_gap,0]").replace("ropeLength _rope", "_engineLength")
    pulled = read("ivLinePulled").replace('["ACME_ivTautSince", nil]', '["ACME_ivTautSince", -1]')
    execute("private _measure = {" + span + "}; private _pull = {" + pulled + "};" + """
        private _out = "Thing" createVehicle [0,0,0];
        private _other = "Thing" createVehicle [0,0,0];
        private _engineLength = 4.25;
        private _gap = 3.9;
        private _checkPull = {
            params ["_time","_expected"];
            ([_out,_out,_out] call _measure) params ["_span","_reach"];
            [([_out,_span,_reach,_time] call _pull) == _expected, str [_time,_span,_reach]] call _check;
        };
        [0,false] call _checkPull;
        _gap = 4.25;
        [1,false] call _checkPull;
        [2.49,false] call _checkPull;
        _gap = 4;
        [2.495,false] call _checkPull;
        _gap = 5;
        [2.5,false] call _checkPull;
        [3.99,false] call _checkPull;
        [4,true] call _checkPull;
        [!([_other,5,4.25,4] call _pull),"new outlet inherited the pull"] call _check;
        missionNamespace setVariable ["ACME_hang_lineLength",-1];
        _gap = 2;
        private _first = [_out,_other,objNull] call _measure;
        _gap = 4;
        private _second = [_out,_other,objNull] call _measure;
        [abs ((_first select 1)-2.12)<0.001 && {(_second select 1)==(_first select 1)},"auto-length changed under tension"] call _check;
    """)
