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
        '(positionCameraToWorld [0, 0, 0]) nearObjects ["CAManBase", 40]': "_near",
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
        private _getDefault = {params ["_map","_key","_default"]; if (_key in _map) then {_map get _key} else {_default}};
        ACME_casualtyVisuals = createHashMap;
        private _expect = {
            params ["_mimic","_mimicsOn","_rest","_label"];
            [[_expression,_enabled,_gestureState == "acme_litterheadrest"] isEqualTo [_mimic,_mimicsOn,_rest], _label] call _check;
            [(_unit getVariable ["ACME_mouthOpen",false]) == (_mimic in ["dead","acme_oralairway","acme_oralresting","acme_oralasleep"]), _label + " ownership"] call _check;
        };

        _unit setVariable ["ACME_bvmFaceSeal",true];
        call _visual;
        ["acme_litterawake",true,false,"conscious BVM without litter"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",false];
        call _visual;
        ["",true,false,"normal expression after BVM"] call _expect;
        _unit setVariable ["acme_drag_by",_stretcher];
        call _visual;
        [_expression == "acme_litterawake" && {_gestureState == "acme_dragheadrest"},"awake drag"] call _check;
        _towSpeed = 1;
        call _visual;
        [_gestureState == "gestureempty" && {_expression == "acme_litterawake"},"moving drag leaves head on body pose"] call _check;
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
        [_gestureState == "gestureempty" && {_expression == ""},"released conscious drag"] call _check;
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
        ["acme_litterawake",true,false,"awake with NPA only: no game face on the neck"] call _expect;
        _supportedHead = false;
        call _visual;
        ["acme_litterawake",false,false,"awake on a head without ACME faces: mimics off"] call _expect;
        _supportedHead = true;
        call _visual;
        ["acme_litterawake",true,false,"mimics back on a supported head"] call _expect;
        _unit setVariable ["ACE_isUnconscious",true];
        call _visual;
        ["acme_litterasleep",true,false,"asleep with NPA only"] call _expect;
        _unit setVariable ["ACE_isUnconscious",false];
        _unit setVariable ["ACM_airway_AirwayItem_Oral","SGA"];
        call _visual;
        call _orient;
        ["acme_oralresting",true,false,"i-gel after strapping"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",true];
        call _visual;
        ["acme_oralairway",true,false,"strapped airway sealed"] call _expect;
        _unit setVariable ["ACME_bvmFaceSeal",false];
        call _visual;
        ["acme_oralresting",true,false,"head released after seal"] call _expect;

        _unit setVariable ["ACE_isUnconscious",true];
        call _visual;
        ["acme_oralasleep",true,false,"unconscious face"] call _expect;
        _unit setVariable ["ACE_isUnconscious",false];
        _unit setVariable ["ACM_airway_AirwayItem_Oral",""];
        _unit setVariable ["ACME_ETT_Inserted",true];
        call _visual;
        ["acme_oralresting",true,false,"awake ETT"] call _expect;
        _supportedHead = false;
        call _visual;
        ["dead",true,false,"head without custom grimace"] call _expect;
        _supportedHead = true;

        private _objects = (ACME_casualtyVisuals get "patient") select 1;
        private _tube = _objects get "ett";
        private _npa = _objects get "npa";
        [!isNull _tube && {!isNull _npa}, "ETT and NPA both visible"] call _check;
        _near = [];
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
