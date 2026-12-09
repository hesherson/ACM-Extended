/*
 * On every machine with a screen, twice a second: what is seen on and under the casualties near the camera that
 * is no part of what they wear. Made here, for this screen only, from what every machine knows of a casualty
 * (his public state): nothing is sent, and who joins late sees it as everybody does.
 *   on his face  an airway adjunct that is in place ("NPA, OPA and ET tube. all should physically show them on
 *                the face when applying any of those and having them successfully established", 2026-11-20):
 *                the NPA's trumpet at his right nostril, the OPA's flange on his lips, the i-gel's stem out of
 *                his mouth (the user's reference pictures, 2026-11-20), the ET tube out of the left corner of his mouth (tools/build_airway_adjuncts.py). Fixed to his head, turning with it.
 *   under him    the HPMK laid out under one who is prepped for it ("prep HPMK should put the blanket under the
 *                patient and show it actually underneath the patient", 2026-11-20): on the ground under him,
 *                along him, or on the litter he lies on if there is a model of it for that litter (config value
 *                acmeHpmkUnder). The half he lies on is pressed flat (tools/build_hpmk_staged.py).
 * His mouth is held open while an OPA, an i-gel or an ET tube is in it.
 * Looked at: men within 40 m of the camera, alive or dead. Nothing is shown of one who sits in a vehicle.
 * Settings for tests: ACME_faceVisual_<npa|opa|igel|ett> = [point of his head, offset, direction, up].
 * Arguments: none.
 */
private _releaseDragHead = {
    params ["_unit"];
    if (!isNull _unit && {_unit getVariable ["ACME_dragHeadOwned",false]}) then {
        if (toLowerANSI gestureState _unit == "acme_dragheadrest") then {_unit switchGesture ["GestureEmpty",0,0.1,false];};
        _unit setVariable ["ACME_dragHeadOwned",false];
    };
};
private _releaseFace = {
    params ["_unit"];
    if (!isNull _unit && {(_unit getVariable ["ACME_managedFace", ""]) != ""}) then {
        _unit enableMimics true;
        _unit setMimic "";
        _unit setVariable ["ACME_managedFace", nil];
        _unit setVariable ["ACME_mouthOpen", nil];
    };
};
private _nearby = if (missionNamespace getVariable ["ACME_sys_casualtyVisuals", true]) then {
    (positionCameraToWorld [0, 0, 0]) nearObjects ["CAManBase", 40]
} else {[]};
private _seen = [];
{
    private _unit = _x;
    private _want = createHashMap;           // slot -> model
    if (isNull objectParent _unit) then {
        if ((_unit getVariable ["ACM_airway_AirwayItem_Nasal", ""]) == "NPA") then {_want set ["npa", "\acm_extended\models\acme_face_npa.p3d"];};
        if ((_unit getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "OPA") then {_want set ["opa", "\acm_extended\models\acme_face_opa.p3d"];};
        if ((_unit getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA") then {_want set ["igel", "\acm_extended\models\acme_face_igel.p3d"];};
        if (_unit getVariable ["ACME_ETT_Inserted", false]) then {_want set ["ett", "\acm_extended\models\acme_face_ett.p3d"];};
        if ((_unit getVariable ["ACME_hpmk_state", ""]) == "prepped") then {
            private _litter = _unit getVariable ["acme_sked_litter", objNull];
            private _model = if (isNull _litter) then {
                ["", "\acme_hpmk\hpmk_under_ground.p3d"] select (isNull attachedTo _unit)
            } else {getText (configOf _litter >> "acmeHpmkUnder")};
            if (_model != "") then {_want set ["prep", _model];};
        };
    };
    private _oral = (["opa", "igel", "ett"] findIf {_x in _want}) >= 0;
    private _secured = !isNull (_unit getVariable ["acme_sked_litter", objNull]) && {isNull objectParent _unit};
    private _seal = _unit getVariable ["ACME_bvmFaceSeal", false];
    private _drag = !_secured && {!_seal} && {!isNull (_unit getVariable ["acme_drag_by",objNull])}
        && {alive _unit} && {lifeState _unit != "INCAPACITATED"} && {!(_unit getVariable ["ACE_isUnconscious",false])}
        && {isNull objectParent _unit} && {!((_unit getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"])};
    private _still = _secured || {_seal} || {_drag};
    // The moving body poses already contain the neck and head. An additional resting
    // gesture can reapply the skull in the previous pose's frame during a turn.
    private _towTarget = if (_secured) then {_unit getVariable "acme_sked_litter"} else {_unit};
    private _rescuer = _towTarget getVariable ["acme_drag_by",objNull];
    if (!isNull _rescuer && {vectorMagnitude velocity _rescuer > 0.12}) then {
        _unit setVariable ["ACME_dragHeadLastMove",diag_tickTime];
    };
    private _moving = !isNull _rescuer && {diag_tickTime - (_unit getVariable ["ACME_dragHeadLastMove",-10]) < 0.8};
    if (_drag && {!_moving}) then {
        if (toLowerANSI gestureState _unit != "acme_dragheadrest") then {
            _unit switchGesture ["ACME_DragHeadRest",0,0.1,false];
            _unit setVariable ["ACME_dragHeadOwned",true];
        };
    } else {
        [_unit] call _releaseDragHead;
    };
    if (_oral || {_still}) then {
        private _awake = alive _unit && {lifeState _unit != "INCAPACITATED"} && {!(_unit getVariable ["ACE_isUnconscious", false])};
        // The game's own faces ("neutral", "unconscious", "dead", the AI's moods) drive his neck and head bones as
        // well as the face (CfgHeads Default_A3 MaskFace_A3), on top of the body pose. On a moving litter that is
        // the head "freaking out" on an awake casualty (2026-12-07, SKED, Talon, Talon on the wheeled carrier):
        // a casualty who lies still for transport only ever gets ACME's faces, whose masks leave neck and head
        // to the pose, whether or not the litter is seen to move (a carrier's push or a carry has no drag owner).
        private _mimic = if (_oral) then {
            if (_awake) then {["acme_oralairway", "acme_oralresting"] select (_secured && {!_seal} && {!_moving})} else {["dead", "acme_oralasleep"] select _secured}
        } else {
            ["acme_litterasleep", "acme_litterawake"] select _awake
        };
        private _head = getText (configFile >> "CfgFaces" >> getText (configOf _unit >> "faceType") >> face _unit >> "head");
        // A head without ACME's faces (a modded head, a woman's head): no face animation at all while he is held
        // still, so nothing turns his head against the pose; the mouth round an airway still needs "dead".
        if !(isClass (configFile >> "CfgHeads" >> _head >> "Grimaces" >> _mimic)) then {
            _mimic = ["acme_off", "dead"] select _oral;
        };
        if ((_unit getVariable ["ACME_managedFace", ""]) != _mimic) then {
            _unit enableMimics (_mimic != "acme_off");
            if (_mimic != "acme_off") then {_unit setMimic _mimic;};
            _unit setVariable ["ACME_managedFace", _mimic];
        };
        _unit setVariable ["ACME_mouthOpen", _oral];
    } else {
        [_unit] call _releaseFace;
    };
    private _key = hashValue _unit;
    private _entry = ACME_casualtyVisuals getOrDefault [_key, []];
    if (!_still && {count _want == 0} && {_entry isEqualTo []}) then {continue;};
    if (_entry isEqualTo []) then {
        _entry = [_unit, createHashMap];
        ACME_casualtyVisuals set [_key, _entry];
    };
    _seen pushBack _key;
    private _have = _entry select 1;         // slot -> object
    {
        if ((_want getOrDefault [_x, ""]) != (_y getVariable ["ACME_visualModel", ""])) then {
            deleteVehicle _y;
            _have deleteAt _x;
        };
    } forEach +_have;
    {
        private _slot = _x;
        private _object = _have getOrDefault [_slot, objNull];
        if (isNull _object) then {
            // (the command takes a path without the leading backslash that a config value has)
            _object = createSimpleObject [[_y, _y select [1]] select ((_y select [0, 1]) == "\"), getPosWorld _unit, true];
            _object setVariable ["ACME_visualModel", _y];
            _have set [_slot, _object];
            if (_slot != "prep") then {
                // (from his eye point, in the axes of his head: to his right, out of his face, to the top of his head.
                // Places tried in game, 2026-11-20: nearer his face the NPA and the OPA lay half inside it.
                // The middle of his face is 10 mm to the right of his eye point: what goes in his mouth is put
                // there, and the NPA 9 mm further, in his right nostril ("the NPA needs to be in one or the other
                // nostril, not in the middle of the nostril. the igel needs to be in the middle of the lips").)
                (missionNamespace getVariable ["ACME_faceVisual_" + _slot, switch (_slot) do {
                    // (2026-11-21, measured on four of the game's faces with the mouth open: the gap between the
                    // lips is 88 mm below the eye point, 10 mm to its right, its front 36 to 45 mm out. What goes
                    // in the mouth is put in that gap: "they must be IN the mouth". The NPA 7 mm right of the
                    // middle: the narrow noses have the nostril no further out.)
                    case "npa": {["pilot", [0.017, 0.0507, -0.0627], [0, 1, 0], [0, 0, 1]]};
                    case "opa": {["pilot", [0.010, 0.049, -0.088], [0, 1, 0], [0, 0, 1]]};      // (at 0.045 the fullest upper lip stood through the flange)
                    case "igel": {["pilot", [0.010, 0.040, -0.088], [0, 1, 0], [0, 0, 1]]};
                    default {["pilot", [0.010, 0.040, -0.088], [0, 1, 0], [0, 0, 1]]};
                }]) params ["_point", "_offset", "_dir", "_up"];
                _object attachTo [_unit, _offset, _point, true];
                _object setVectorDirAndUp [_dir, _up];
            };
        };
        if (_slot == "prep") then {
            private _litter = _unit getVariable ["acme_sked_litter", objNull];
            if (!isNull _litter) then {
                if ((attachedTo _object) isNotEqualTo _litter) then {_object attachTo [_litter, [0, 0, 0]];};
            } else {
                if (!isNull attachedTo _object) then {detach _object;};
                // on the ground under him: its middle under his pelvis, along him toward his head, lying as the
                // ground (or the floor) lies there. Laid anew only when he has been moved or turned.
                // (his pelvis and his neck: the middles of their hit boxes. He has no bone point named pelvis:
                // asked for one, the game gives the place he stands on, and the sheet lay askew beside him.)
                private _pelvis = _unit modelToWorldVisualWorld (_unit selectionPosition ["pelvis", "FireGeometry", "AveragePoint"]);
                private _head = _unit modelToWorldVisualWorld (_unit selectionPosition ["neck", "FireGeometry", "AveragePoint"]);
                private _along = _head vectorDiff _pelvis;
                _along set [2, 0];
                if (vectorMagnitude _along < 0.15) then {_along = vectorDir _unit;};
                _along = vectorNormalized _along;
                private _was = _object getVariable ["ACME_visualAt", []];
                if (_was isEqualTo [] || {((_was select 0) distance2D _pelvis) > 0.2} || {((_was select 1) vectorDotProduct _along) < 0.97}) then {
                    _object setVariable ["ACME_visualAt", [_pelvis, _along]];
                    private _under = lineIntersectsSurfaces [_pelvis vectorAdd [0, 0, 0.4], _pelvis vectorAdd [0, 0, -1.5], _unit, objNull, true, 1, "GEOM", "NONE"];
                    private _place = +_pelvis;
                    private _normal = [0, 0, 1];
                    if (_under isEqualTo []) then {
                        _place set [2, getTerrainHeightASL _pelvis];
                        _normal = surfaceNormal _pelvis;
                    } else {
                        _place = (_under select 0) select 0;
                        _normal = (_under select 0) select 1;
                    };
                    _object setPosASL _place;
                    _object setVectorDirAndUp [_along vectorDiff (_normal vectorMultiply (_along vectorDotProduct _normal)), _normal];
                };
            };
        };
    } forEach _want;
    if (!_still && {count _have == 0}) then {
        ACME_casualtyVisuals deleteAt _key;
        _seen deleteAt (count _seen - 1);
    };
} forEach _nearby;
// what belongs to one who is gone, or out of sight
{
    if !(_x in _seen) then {
        [_y select 0] call _releaseDragHead;
        [_y select 0] call _releaseFace;
        {deleteVehicle _x} forEach (values (_y select 1));
        ACME_casualtyVisuals deleteAt _x;
    };
} forEach +ACME_casualtyVisuals;
