"""Run the two observer ticks together, substituting only VM/engine boundaries."""
import re

from test_menu_death_lifecycle import ROOT, execute

ADDONS = ROOT / "addons"
CASUALTY = ADDONS / "acm_extended/functions/fn_casualtyVisualTick.sqf"
ORIENT = ADDONS / "acme_sked_ace/functions/fn_orientLocal.sqf"


def observer_code():
    visual = CASUALTY.read_text(encoding="utf-8")
    orient = ORIENT.read_text(encoding="utf-8")
    # This VM supports hash maps, but lacks the default lookup and map iteration overloads.
    for mapping, args in (
        ("ACME_casualtyVisuals", "_key, []"), ("_want", '_x, ""'), ("_have", "_slot, objNull"),
    ):
        visual = visual.replace(f"{mapping} getOrDefault [{args}]", f"[{mapping}, {args}] call _getDefault")
    for mapping in ("_have", "_want", "ACME_casualtyVisuals"):
        end = "} forEach " + ("+" if mapping != "_want" else "") + mapping + ";"
        pos = visual.index(end)
        start = visual.rindex("\n    {" if mapping != "ACME_casualtyVisuals" else "\n{", 0, pos)
        brace = visual.index("{", start)
        visual = (visual[:brace + 1] + f" private _y = {mapping} get _x;" + visual[brace + 1:])
        visual = visual.replace(end, f"}} forEach (keys {mapping});")
    visual = visual.replace("values (_y select 1)", "(keys (_y select 1)) apply {(_y select 1) get _x}")
    substitutions = {
        '_camera nearObjects ["CAManBase", 40]': "(+_near)",
        "positionCameraToWorld [0, 0, 0]": "[0, 0, 0]",
        "(_x distance _camera)": "_litterDistance",
        'entities [["ACME_SKED_Wrapped"], [], false, true]': "_littersInWorld",
        "hashValue _unit": '"patient"',
        "isNull objectParent _unit": "!_inVehicle",
        "isNull objectParent _patient": "!_inVehicle",
        "toLowerANSI gestureState _unit": "_gestureState",
        '_unit switchGesture ["GestureEmpty",0,0.1,false]': '_gestureState = "gestureempty"',
        '_unit switchGesture ["ACME_DragHeadRest",0,0.1,false]': '_gestureState = "acme_dragheadrest"',
        "vectorMagnitude velocity _rescuer": "_towSpeed",
        "alive _unit": "_patientAlive",
        "alive _patient": "_patientAlive",
        "lifeState _unit": "_lifeState",
        "local _patient": "true",
        "attachedTo _patient": "_litter",
        "_patient setVectorDirAndUp [_dir, _up]": "true",
        'getText (configFile >> "CfgFaces" >> getText (configOf _unit >> "faceType") >> face _unit >> "head")': '"TestHead"',
        'isClass (configFile >> "CfgHeads" >> _head >> "Grimaces" >> _mimic)': '(_supportedHead || {_mimic == "dead"})',
        '_unit setMimic _mimic': '_expression = _mimic',
        '_unit setMimic ""': '_expression = ""',
        # SQF-VM retains a nil-valued object variable instead of removing its key.
        '_unit setVariable ["ACME_mouthOpen", nil]': '_unit setVariable ["ACME_mouthOpen", false]',
        '_unit setVariable ["ACME_managedFace", nil]': '_unit setVariable ["ACME_managedFace", ""]',
        "_unit enableMimics true": "_enabled = true",
        '_unit enableMimics (_mimic != "acme_off")': '_enabled = (_mimic != "acme_off")',
        '(toLowerANSI getText (configOf _top >> "simulation"))': '_topSimulation',
        # (the chain of attachments he hangs on: its length is given, its end is _topSimulation)
        "while {!isNull attachedTo _top} do {_top = attachedTo _top; _links = _links + 1;};": "_links = _chainLinks;",
        'createSimpleObject [[_y, _y select [1]] select ((_y select [0, 1]) == "\\"), getPosWorld _unit, true]':
            '"Thing" createVehicle [0,0,0]',
        "_object attachTo [_unit, _offset, _point, true]": "true",
        "_object setVectorDirAndUp [_dir, _up]": "true",
    }
    for native, stand_in in substitutions.items():
        assert native in visual or native in orient, native
        visual = visual.replace(native, stand_in)
        orient = orient.replace(native, stand_in)
    return "private _visual = {" + visual + "}; private _orient = {" + orient + "};"


def test_oral_mimic_excludes_head_and_eyes():
    config = (ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8")
    face = config.split("class ACME_OralAirway {", 1)[1].split("};", 1)[0]
    assert 'type = "compound"' in face and "class DeadFace" in face
    bones = re.findall(r'"(\w+)",1', face)
    assert {"face_jawbone", "face_liplowermiddle", "face_lipuppermiddle"} <= set(bones)
    assert all(b.startswith("face_") and "eye" not in b and "brow" not in b for b in bones)
    assert '"A3_Characters_F_Heads"' in config


def test_airway_lifecycle_and_litter_head_hold():
    execute(observer_code() + r'''
        private _unit = "Man" createVehicle [0,0,0];
        private _stretcher = "Thing" createVehicle [0,0,0];
        _stretcher setVariable ["acme_sked_patient", _unit];
        _stretcher setVariable ["acme_sked_attach", [[0,0,0],[0,1,0],[0,0,1]]];
        private _near = [_unit];
        private _littersInWorld = [];
        private _inVehicle = false;
        private _supportedHead = true;
        private _lifeState = "HEALTHY";
        private _towSpeed = 0;
        private _gestureState = "gestureempty";
        private _expression = "";
        private _enabled = true;
        // (not strapped: what he hangs on does not matter, a mask seal or a drag holds his face still)
        private _topSimulation = "soldier";
        private _chainLinks = 1;
        // (how far the litters are from the camera: one strapped in is looked at out to 150 m)
        private _litterDistance = 5;
        private _getDefault = {params ["_map","_key","_default"]; if (_key in _map) then {_map get _key} else {_default}};
        ACME_casualtyVisuals = createHashMap;
        private _expect = {
            params ["_mimic","_mimicsOn","_rest","_label"];
            [[_expression,_enabled,_gestureState == "acme_litterheadrest"] isEqualTo [_mimic,_mimicsOn,_rest], _label] call _check;
            [(_unit getVariable ["ACME_mouthOpen",false]) == (_mimic in ["dead","acme_oralairway","acme_oralasleep"]), _label + " ownership"] call _check;
        };

        _unit setVariable ["ACME_bvmFaceSeal",true];
        call _visual;
        ["",false,false,"conscious BVM without litter: face held still under the mask"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",false];
        call _visual;
        ["",true,false,"normal expression after BVM"] call _expect;
        _unit setVariable ["acme_drag_by",_stretcher];
        call _visual;
        [_expression == "" && {!_enabled} && {_gestureState == "acme_dragheadrest"},"awake drag"] call _check;
        _towSpeed = 1;
        call _visual;
        [_gestureState == "gestureempty" && {_expression == ""} && {!_enabled},"moving drag leaves head on body pose"] call _check;
        _towSpeed = 0;
        _unit setVariable ["ACME_dragHeadLastMove",-10];
        call _visual;
        [_gestureState == "acme_dragheadrest","resting drag resumes after movement"] call _check;
        _unit setVariable ["ACE_isUnconscious",true];
        call _visual;
        [_gestureState == "gestureempty","lost consciousness during drag"] call _check;
        _unit setVariable ["ACE_isUnconscious",false];
        call _visual;
        _unit setVariable ["acme_drag_by",objNull];
        call _visual;
        [_gestureState == "gestureempty" && {_expression == ""} && {_enabled},"released conscious drag"] call _check;
        _unit setVariable ["ACM_airway_AirwayItem_Nasal","NPA"];
        call _visual;
        ["",true,false,"NPA alone"] call _expect;
        _unit setVariable ["ACM_airway_AirwayItem_Oral","OPA"];
        call _visual;
        ["acme_oralairway",true,false,"awake OPA on ground"] call _expect;
        _littersInWorld = [_stretcher];
        _unit setVariable ["acme_sked_litter",_stretcher];
        call _orient;
        ["acme_oralairway",true,false,"oral airway before strapping"] call _expect;
        _unit setVariable ["ACM_airway_AirwayItem_Oral",""];
        call _visual;
        ["acme_littercalm1",true,false,"awake on a litter on the ground: the calm face at its own speed"] call _expect;
        _topSimulation = "house";
        _chainLinks = 2;
        call _visual;
        ["",false,false,"awake on a litter whose chain ends in a house object: no face animation"] call _expect;
        _topSimulation = "invisible";
        _chainLinks = 1;
        call _visual;
        ["acme_littercalm1",true,false,"awake on his own anchor: the calm face at its own speed"] call _expect;
        [(_unit getVariable ["ACME_managedFace",""]) == "acme_littercalm1","the face is tracked"] call _check;
        // every further link doubles the speed of his animations: the clips are that many times as long
        {
            _x params ["_n", "_face"];
            _topSimulation = "soldier";
            _chainLinks = _n;
            call _visual;
            [_face,true,false,format ["%1 links: %2", _n, _face]] call _expect;
        } forEach [[0,"acme_littercalm1"],[1,"acme_littercalm1"],[2,"acme_littercalm2"],[3,"acme_littercalm4"],[4,"acme_littercalm8"],[5,"acme_littercalm16"],[9,"acme_littercalm16"]];
        // a head without ACME's faces: the game's own where it runs at its own speed, none on a faster chain
        _supportedHead = false;
        _chainLinks = 1;
        call _visual;
        ["",true,false,"unsupported head, one link: the game's own face"] call _expect;
        [(_unit getVariable ["ACME_managedFace",""]) == "acme_free","the game's own face is tracked"] call _check;
        _chainLinks = 3;
        call _visual;
        ["",false,false,"unsupported head on a fast chain: no face animation"] call _expect;
        _chainLinks = 2;
        call _visual;
        ["",false,false,"unsupported head, two links: no face animation"] call _expect;
        _chainLinks = 1;
        _unit setVariable ["ACE_isUnconscious",true];
        call _visual;
        ["",false,false,"unsupported head, asleep: no face animation"] call _expect;
        _unit setVariable ["ACE_isUnconscious",false];
        _supportedHead = true;
        _chainLinks = 1;
        _unit setVariable ["ACME_bvmFaceSeal",true];
        call _visual;
        ["",false,false,"mask seal: face held still"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",false];
        call _visual;
        ["acme_littercalm1",true,false,"seal released: the calm face again"] call _expect;
        _topSimulation = "house";
        call _visual;
        ["",false,false,"back on a parked carrier: no face animation"] call _expect;
        {
            _topSimulation = _x;
            call _visual;
            ["acme_littercalm1",true,false,"the calm face on a chain ending in " + _x] call _expect;
        } forEach ["thingx","soldier","helicopterrtd"];
        _topSimulation = "house";
        call _visual;
        _unit setVariable ["ACE_isUnconscious",true];
        call _visual;
        ["acme_litterasleep",true,false,"asleep with NPA only"] call _expect;
        _unit setVariable ["ACE_isUnconscious",false];
        _unit setVariable ["ACM_airway_AirwayItem_Oral","SGA"];
        call _visual;
        call _orient;
        ["acme_oralairway",true,false,"i-gel after strapping"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",true];
        call _visual;
        ["acme_oralairway",true,false,"strapped airway sealed"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",false];
        call _visual;
        ["acme_oralairway",true,false,"after seal"] call _expect;

        _unit setVariable ["ACE_isUnconscious",true];
        call _visual;
        ["acme_oralasleep",true,false,"unconscious face"] call _expect;
        _unit setVariable ["ACE_isUnconscious",false];
        _unit setVariable ["ACM_airway_AirwayItem_Oral",""];
        _unit setVariable ["ACME_ETT_Inserted",true];
        call _visual;
        ["acme_oralairway",true,false,"awake ETT"] call _expect;
        _supportedHead = false;
        call _visual;
        ["dead",true,false,"head without custom grimace"] call _expect;
        _supportedHead = true;

        private _objects = (ACME_casualtyVisuals get "patient") select 1;
        private _tube = _objects get "ett";
        private _npa = _objects get "npa";
        [!isNull _tube && {!isNull _npa}, "ETT and NPA both visible"] call _check;
        // beyond 40 m but strapped to a litter within 150 m: still looked at, his face stays managed
        _near = [];
        _litterDistance = 120;
        call _visual;
        [!isNull _tube && {(_unit getVariable ["ACME_managedFace",""]) == "acme_oralairway"}, "strapped casualty beyond 40 m was let go of"] call _check;
        [(_unit getVariable ["ACME_faceLinks",-1]) == _chainLinks, "the chain length the face was chosen for is not kept"] call _check;
        _litterDistance = 200;
        call _visual;
        [isNull _tube && {isNull _npa}, "out-of-range objects left in world"] call _check;
        ["",true,false,"out of range"] call _expect;
        [count ACME_casualtyVisuals == 0, "stale visuals after range exit"] call _check;
        _near = [_unit];
        call _visual;
        ACME_sys_casualtyVisuals = false;
        call _visual;
        ["",true,false,"visuals disabled while strapped"] call _expect;
        [count ACME_casualtyVisuals == 0, "stale visuals after disable"] call _check;
        acme_sked_orientKeep = false;
        call _orient;
        ["",true,false,"head hold disabled"] call _expect;
        ACME_sys_casualtyVisuals = true;
        acme_sked_orientKeep = true;
        call _orient;
        call _visual;
        _littersInWorld = [];
        _unit setVariable ["acme_sked_litter",objNull];
        call _orient;
        call _visual;
        ["acme_oralairway",true,false,"unstrapping with ETT"] call _expect;
        _patientAlive = false;
        call _visual;
        ["dead",true,false,"dead patient retains oral pose"] call _expect;
        _patientAlive = true;
        _inVehicle = true;
        call _visual;
        ["",true,false,"vehicle entry"] call _expect;
        _inVehicle = false;
        call _visual;
        ["acme_oralairway",true,false,"vehicle exit"] call _expect;
        deleteVehicle _unit;
        _near = [];
        call _visual;
        [count ACME_casualtyVisuals == 0, "deleted patient retained"] call _check;
    ''')


def test_no_awake_face_without_the_head():
    """A face mask with eyes but without neck and head lets the eyeballs come off the face (2026-12-08)."""
    config = (ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8")
    grimaces = config.split("class Grimaces {", 1)[1].split("class Cfg3DEN", 1)[0]
    assert "NeutralFace" not in grimaces and '"eyeleft"' not in grimaces and '"eyeright"' not in grimaces
    assert "ACME_LitterAwake" not in grimaces.replace("// ", "") and "ACME_OralResting" not in grimaces


def test_calm_litter_faces_use_the_whole_mask_and_scale_with_the_chain():
    """The awake litter face: whole game mask, a player's calm clips for AI too, N times as long for an N-fold chain."""
    config = (ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8")
    assert re.search(r"^class MaskFace_A3;\nclass LipMask_A3;\nclass CfgHeads \{", config, re.M)
    grimaces = config.split("class Grimaces {", 1)[1].split("class Cfg3DEN", 1)[0]
    assert "class RTM_Face;" in grimaces
    clips = {}
    for n in (1, 2, 4, 8, 16):
        still = grimaces.split(f"class ACME_LitterStill{n}: RTM_Face {{", 1)[1].split("};\n            };", 1)[0]
        player, ai = still.split("animsAI[]", 1)
        pairs = re.findall(r'"(A3.Characters_F.Heads.Anim.male.still[^"]+)",([0-9.]+)', player)
        assert len(pairs) == 19 and pairs == re.findall(r'"(A3.Characters_F.Heads.Anim.male.still[^"]+)",([0-9.]+)', ai)
        clips[n] = [(name, float(length)) for name, length in pairs]
        face = grimaces.split(f"class ACME_LitterCalm{n} {{", 1)[1].split("};\n            };", 1)[0]
        assert 'type = "compound"' in face and "mask[]" not in face
        assert f"class ACME_LitterStill{n}: MaskFace_A3 {{}};" in face and "class Lipsync: LipMask_A3 {};" in face
    for n in (2, 4, 8, 16):
        assert [name for name, _ in clips[n]] == [name for name, _ in clips[1]]
        assert all(abs(long - n * base) < 0.011 * n for (_, long), (_, base) in zip(clips[n], clips[1]))
    tick = CASUALTY.read_text(encoding="utf-8")
    assert 'format ["acme_littercalm%1", [1, 1, 2, 4, 8, 16] select (_links min 5)]' in tick


def test_face_is_chosen_anew_in_the_frame_the_chain_length_changes():
    """A litter taken up runs his face 4 or 8 times as fast at once: the tick must not wait half a second."""
    source = (ADDONS / "acm_extended/functions/fn_registerCasualtyVisualRuntime.sqf").read_text(encoding="utf-8")
    watch = source.split("ACME_faceLinksPFH = [{", 1)[1].split("}, 0, []] call CBA_fnc_addPerFrameHandler;", 1)[0]
    for native, stand_in in (
        ("while {!isNull attachedTo _top} do {_top = attachedTo _top; _links = _links + 1;};", "_links = _chainLinks;"),
        ("private _unit = _y select 0;", "private _y = ACME_casualtyVisuals get _x; private _unit = _y select 0;"),
        ("} forEach ACME_casualtyVisuals;", "} forEach (keys ACME_casualtyVisuals);"),
    ):
        assert native in watch, native
        watch = watch.replace(native, stand_in)
    execute("private _watch = {" + watch + "};" + r'''
        private _unit = "Man" createVehicle [0,0,0];
        private _other = "Man" createVehicle [0,0,0];
        ACME_casualtyVisuals = createHashMap;
        ACME_casualtyVisuals set ["a", [_other, createHashMap]];
        ACME_casualtyVisuals set ["b", [_unit, createHashMap]];
        private _ticks = 0;
        private _chainLinks = 1;
        ACME_fnc_casualtyVisualTick = {_ticks = _ticks + 1; _unit setVariable ["ACME_faceLinks", _chainLinks];};
        call _watch;
        [_ticks == 0, "a casualty whose face is not managed started a tick"] call _check;
        _unit setVariable ["ACME_faceLinks", 1];
        call _watch;
        [_ticks == 0, "an unchanged chain started a tick"] call _check;
        _chainLinks = 4;
        call _watch;
        [_ticks == 1, "a carrier taken in hand did not choose the face anew in that frame"] call _check;
        call _watch;
        [_ticks == 1, "the tick was run again for a chain it had already seen"] call _check;
        _chainLinks = 1;
        call _watch;
        [_ticks == 2, "a litter set down did not choose the face anew"] call _check;
    ''')
