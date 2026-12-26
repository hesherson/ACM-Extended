/* What is seen of a Pocket BVM in use (B398), on each machine for itself, every frame: the mask on the face (or
 * nothing when an i-gel or ET tube is in), the bag on it squeezed in step with the breaths, the reservoir collapsed,
 * or at least half full and breathing with the bag while oxygen flows, and with oxygen a D cylinder on the ground
 * beside the head and its tubing to the bag's inlet, hanging as the IV lines do. The bag comes off the mask
 * through a right-angled elbow and lies level, out to the side of the hand that squeezes it. From the casualty's "ACME_bvmVis"
 * = [medic, place, firstBreathServerTime, oxygen, paused] (ACME_fnc_bvmPose).
 * ("make it so if oxygen is attached and hooked up to the BVM, that it visually shows the D cylinder and O2 tubing
 * the reservoir must be at least half inflated when oxygen is flowing", 2026-11-23.)
 * Models: tools/build_pocket_bvm.py. Squeeze timing: tools/build_bvm_poses.py (squeeze_at).
 */
if (!hasInterface) exitWith {};
private _store = missionNamespace getVariable ["ACME_bvmVisuals", createHashMap];
ACME_bvmVisuals = _store;

private _clearTube = {
    params ["_entry"];
    _entry set [4, [_entry select 4] call ACME_fnc_bvmTubeDraw];
    _entry set [6, []];
};
private _clear = {
    params ["_entry"];
    private _patient = _entry select 0;
    if (!isNull _patient) then {_patient setVariable ["ACME_bvmFaceSeal", nil];};
    if (!isNull _patient && {toLowerANSI gestureState _patient in ["acme_bvmpatientseal","acme_bvmlitterseal"]}) then {
        _patient switchGesture ["GestureEmpty", 0, 0.1, false];
    };
    [_entry] call _clearTube;
    {deleteVehicle _x} forEach ([_entry select 1, _entry select 2, _entry select 3, _entry param [11, objNull]] select {!isNull _x});
};

// ---- every half second: who has a bag on, what to make or take away
if (diag_tickTime >= (missionNamespace getVariable ["ACME_bvmVisScanAt", 0])) then {
    ACME_bvmVisScanAt = diag_tickTime + 0.5;
    private _seen = [];
    if (missionNamespace getVariable ["ACME_sys_casualtyVisuals", true]) then {
        {
            private _unit = _x;
            private _vis = _unit getVariable ["ACME_bvmVis", []];
            private _medic = _vis param [0, objNull];
            // resting: left on the face by a provider who swapped to compressions, for as long as he does them
            private _resting = (_vis param [5, false]) && {!isNull _medic}
                && {serverTime < (_vis param [6, 0]) || {(_unit getVariable ["ACM_circulation_CPR_Medic", objNull]) isEqualTo _medic}};
            if ((_vis param [5, false]) && {!_resting} && {!isNull _medic} && {local _medic}
                && {!((_medic getVariable ["ACM_breathing_BVM_patient", objNull]) isEqualTo _unit)}) then {
                _unit setVariable ["ACME_bvmVis", nil, true];
                _vis = [];
            };
            if (_vis isNotEqualTo [] && {isNull objectParent _unit} && {!isNull _medic} && {alive _medic}
                && {_resting || {(_medic getVariable ["ACM_breathing_BVM_patient", objNull]) isEqualTo _unit}}) then {
                private _key = hashValue _unit;
                _seen pushBack _key;
                // [unit, mask, bag, cylinder, tubes, oxygen shown, tube ends, airway]
                private _entry = _store getOrDefault [_key, []];
                private _airway = ((_unit getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA") || {_unit getVariable ["ACME_ETT_Inserted", false]};
                if (_entry isNotEqualTo [] && {(_entry select 7) isNotEqualTo _airway}) then {[_entry] call _clear; _entry = [];};
                if (_entry isEqualTo []) then {
                    private _mask = objNull;
                    private _frame = objNull;
                    // attach points in the head's axes from the eye point: [his right, out of the face, to the top of the head]
                    private _maskAt = missionNamespace getVariable ["ACME_pbvmMaskAt", [0.010, 0.032, -0.072]];
                    private _port = if (_airway) then {
                        // (B405) with an airway there is no mask to read the head's axes from for the swivel: a mask
                        // that is never shown stands in for it ([11]), so the bag on an i-gel or a tube turns to the
                        // provider and tips down when let go as it does on the mask
                        _frame = "ACME_PBVM_Mask_Visual" createVehicleLocal [0, 0, 0];
                        _frame hideObject true;
                        _frame attachTo [_unit, _maskAt, "pilot", true];
                        _frame setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
                        _frame enableSimulation false;
                        // the i-gel's and the ET tube's 15 mm connector top: one place for both (B401,
                        // tools/build_airway_adjuncts.py CONN_TOP), pointing the way the bag's elbow takes it
                        missionNamespace getVariable ["ACME_pbvmAirwayPort", [0.010, 0.0888, -0.1029]]
                    } else {
                        _mask = "ACME_PBVM_Mask_Visual" createVehicleLocal [0, 0, 0];
                        _mask hideObject true;
                        _mask attachTo [_unit, _maskAt, "pilot", true];
                        _mask setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
                        // (B404: the mask's dome is 13 mm higher; tools/build_pocket_bvm.py MASK_PORT)
                        // the mask's connector top, in its axes (x, top of head, out of the face): (0, -0.0015, 0.0652)
                        _maskAt vectorAdd [0, 0.0780, -0.0054]
                    };
                    // Both are made hidden and shown a quarter of a second later: a turn given to a thing just
                    // attached shows only some frames after (measured in game, B403: the bag stood upright on the
                    // connector for 6 frames and then flipped level).
                    private _bag = "ACME_PBVM_Bag_Visual" createVehicleLocal [0, 0, 0];
                    _bag hideObject true;
                    _bag attachTo [_unit, _port, "pilot", true];
                    // The connector stands straight up (17 degrees from out of the face toward the chin, as he lies face
                    // up); the bag's elbow turns level from it ("BVM's have a right angled connector", 2026-11-24). The
                    // bag lies out toward the hand that squeezes it (tools/build_bvm_poses.py, the same ways): at the
                    // head and prone to his right and a little toward his head; from beside him toward the top of his
                    // head and the provider's side. In his head's axes: up [0, 0.956, -0.292], toward the top of his
                    // head, level [0, 0.292, 0.956], his right [1, 0, 0].
                    private _bagDir = [0.940, 0.100, 0.327];
                    if ((_vis param [1, "head"]) == "side") then {
                        private _hd = _unit modelToWorldVisualWorld (_unit selectionPosition "head");
                        private _pv = _unit modelToWorldVisualWorld (_unit selectionPosition "pelvis");
                        private _hz = _hd vectorDiff _pv;
                        _hz set [2, 0];
                        private _rt = [0, 0, 1] vectorCrossProduct (vectorNormalized _hz);
                        private _s = [-1, 1] select ((((getPosASL _medic) vectorDiff _pv) vectorDotProduct _rt) > 0);
                        _bagDir = [0.625 * _s, 0.228, 0.747];
                    };
                    _bag setVectorDirAndUp [_bagDir, [0, 0.956, -0.292]];
                    {_x enableSimulation false} forEach ([_mask, _bag] select {!isNull _x});
                    _entry = [_unit, _mask, _bag, objNull, [], false, [], _airway, [], diag_tickTime + 0.25, 1, _frame];
                    _store set [_key, _entry];
                };
                // oxygen: the cylinder beside the head and the tubing
                private _oxygen = _vis param [3, false];
                private _donor = if (_unit getVariable ["ACME_nrb_on",false] && {_unit getVariable ["ACME_nrb_hasO2",false]}) then {
                    _unit getVariable ["ACME_nrb_oxygenSource",_medic]
                } else {_medic};
                if (_oxygen && {isNull (_entry select 3)}) then {
                    private _head = _unit modelToWorldVisualWorld (_unit selectionPosition "head");
                    private _pelvis = _unit modelToWorldVisualWorld (_unit selectionPosition "pelvis");
                    private _h = _head vectorDiff _pelvis;
                    _h set [2, 0];
                    _h = vectorNormalized _h;
                    private _right = [0, 0, 1] vectorCrossProduct _h;
                    private _place = _vis param [1, "head"];
                    private _sideSign = 1;
                    if (_place == "side") then {
                        _sideSign = [1, -1] select ((((getPosASL _medic) vectorDiff _pelvis) vectorDotProduct _right) > 0);
                    };
                    private _at = (_head vectorAdd (_right vectorMultiply (0.42 * _sideSign))) vectorDiff (_h vectorMultiply 0.12);
                    private _hits = lineIntersectsSurfaces [_at vectorAdd [0, 0, 1.2], _at vectorAdd [0, 0, -3], _unit, _medic, true, 1, "GEOM", "NONE"];
                    if (_hits isNotEqualTo []) then {_at = (_hits select 0) select 0;} else {_at set [2, getTerrainHeightASL _at];};
                    // the cylinder he is drawing from: the M9 or the D (ACME_fnc_oxygenTankCarried; a D when the
                    // oxygen is not from a tank he carries)
                    private _cyl = (["ACME_O2_DCyl_Visual", "ACME_O2_M9_Visual"] select (([_donor] call ACME_fnc_oxygenTankCarried) == "M9")) createVehicleLocal [0, 0, 0];
                    _cyl setVariable ["ACME_o2CheckAt", diag_tickTime + 2];
                    _cyl setPosASL _at;
                    _cyl setVectorDirAndUp [_h, surfaceNormal _at];
                    _cyl enableSimulation false;
                    _entry set [3, _cyl];
                };
                // he has gone on to his other tank (the M9 ran empty, a D is next, or the other way): the other
                    // cylinder lies there instead. Looked at every two seconds.
                if (_oxygen && {!isNull (_entry select 3)} && {diag_tickTime >= ((_entry select 3) getVariable ["ACME_o2CheckAt", 0])}) then {
                    private _cylNow = _entry select 3;
                    _cylNow setVariable ["ACME_o2CheckAt", diag_tickTime + 2];
                    private _tank = [_donor] call ACME_fnc_oxygenTankCarried;
                    if (_tank != "" && {(typeOf _cylNow) != (["ACME_O2_DCyl_Visual", "ACME_O2_M9_Visual"] select (_tank == "M9"))}) then {
                        [_entry] call _clearTube;
                        deleteVehicle _cylNow;
                        _entry set [3, objNull];
                    };
                };
                if (!_oxygen && {!isNull (_entry select 3)}) then {
                    [_entry] call _clearTube;
                    deleteVehicle (_entry select 3);
                    _entry set [3, objNull];
                };
                _entry set [5, _oxygen];
                if (_oxygen && {!isNull (_entry select 2)} && {!isNull (_entry select 3)}) then {
                    private _cyl = _entry select 3;
                    private _litter = _unit getVariable ["acme_sked_litter",objNull];
                    if (!isNull _litter && {attachedTo _cyl isNotEqualTo _litter}) then {
                        _cyl attachTo [_litter,[_litter,"oxygen",_cyl] call ACME_fnc_litterEquipmentSlot];
                        _cyl setVectorDirAndUp [[0,0,1],[0,-1,0]];
                    };
                    if (isNull _litter && {!isNull attachedTo _cyl}) then {
                        [_entry] call _clearTube;
                        deleteVehicle _cyl;
                        _entry set [3,objNull];
                    } else {
                        _entry set [4, [_entry select 4,_cyl,_entry select 2] call ACME_fnc_bvmTubeDraw];
                    };
                };
            };
        // (B405: and the dead who are still being bagged. nearEntities leaves the dead out, so when a casualty died
        // under the bag his mask and bag vanished while the provider, who is not told, went on squeezing nothing.)
        } forEach ((positionCameraToWorld [0, 0, 0]) nearObjects ["CAManBase", 40]);
    };
    {
        if !(_x in _seen) then {
            [_y] call _clear;
            _store deleteAt _x;
        };
    } forEach (+_store);
};

// ---- every frame: the squeeze and the reservoir
private _now = serverTime;
{
    _y params ["_unit", "", "_bag"];
    if ((_y param [9, 0]) > 0 && {diag_tickTime >= (_y select 9)}) then {
        {_x hideObject false} forEach ([_y select 1, _bag] select {!isNull _x});
        _y set [9, 0];
    };
    if (!isNull _bag) then {
        private _vis = _unit getVariable ["ACME_bvmVis", []];
        private _t0 = _vis param [2, 1e9];
        private _paused = _vis param [4, false];
        private _q = 0;
        if (!_paused && {_now >= _t0}) then {
            // The 6 s hand clip plays at 0.263889 cycles/s. Its first 1.9 authored seconds
            // match the compression and refill in the original recording.
            private _t = _now - _t0;
            private _phase = _t * (6 * 0.263889);
            _q = if (_phase < 1) then {0.5 - 0.5 * cos (180 * _phase)} else {
                if (_phase < 1.9) then {0.5 + 0.5 * cos (180 * (_phase - 1) / 0.9)} else {0}
            };
        };
        // The swivel: the mask stays on the face; the bag turns about the mask's upright connector to lie the way the
        // provider's own pose holds it, in his axes, wherever he is ("since there is a swivel connector, the bag will
        // adapt to the position the provider is in", 2026-11-24). The ways are tools/build_bvm_poses.py's, in the
        // game's model axes: at the head and prone to his right and a little back, from beside the casualty to his
        // left and back (to his right for the mirrored _L set). Between poses the last way is kept.
        private _mask = _y select 1;
        if (isNull _mask) then {_mask = _y param [11, objNull];};      // (the airway's stand-in for the head's axes)
        private _medic = _vis param [0, objNull];
        private _parts = if (isNull _medic) then {[]} else {(toLowerANSI animationState _medic) splitString "_"};
        // A seal RTM contains a lying head pose. Apply it only against its matching torso
        // once both the patient's pose and the provider's grip have finished blending.
        private _hold = "";
        if (!_paused && {!(_vis param [5, false])} && {alive _unit} && {alive _medic}
            && {!(_unit getVariable ["ACE_isUnconscious", false])} && {lifeState _unit != "INCAPACITATED"}
            && {(_medic getVariable ["ACM_breathing_BVM_patient", objNull]) isEqualTo _unit}
            && {(_parts select [0, 2]) isEqualTo ["acme", "bvm"]} && {!("in" in _parts)} && {!("out" in _parts)}
            && {CBA_missionTime >= (_unit getVariable ["ACME_CS_rollUntil", -1])}) then {
            _hold = switch (toLowerANSI animationState _unit) do {
                case "acm_lyingstate": {"acme_bvmpatientseal"};
                case "acme_litter_side_sked";
                case "acme_litter_side": {"acme_bvmlitterseal"};
                default {""};
            };
        };
        if (_hold != (_y param [12, ""])) then {
            _y set [12, _hold];
            _y set [13, diag_tickTime + 0.25];
        };
        private _seal = _hold != "" && {diag_tickTime >= (_y select 13)};
        if (_seal != (_unit getVariable ["ACME_bvmFaceSeal", false])) then {
            _unit setVariable ["ACME_bvmFaceSeal", _seal];
        };
        private _gesture = toLowerANSI gestureState _unit;
        if (_seal && {_gesture != _hold}) then {_unit switchGesture [_hold, 0, 0.1, false];};
        if (!_seal && {_gesture in ["acme_bvmpatientseal", "acme_bvmlitterseal"]}) then {
            _unit switchGesture ["GestureEmpty", 0, 0.1, false];
        };
        if (!isNull _mask && {!isNull _medic}) then {
            if ((_parts select [0, 2]) isEqualTo ["acme", "bvm"]) then {
                _y set [8, if ("side" in _parts) then {[[-0.781, -0.625, 0], [0.781, -0.625, 0]] select ("l" in _parts)} else {
                    // (B451: walking beside a litter, tools/build_bvm_walk_poses.py BAGWAY)
                    if ("walk" in _parts) then {[[0.722, 0.692, 0], [-0.722, 0.692, 0]] select ("l" in _parts)} else {[0.940, -0.342, 0]}
                }];
                // walking he goes on stepping while his hand presses the bag: the fingers alone, once a breath
                if (!_paused && {"walk" in _parts} && {_now >= _t0} && {_now < _t0 + 1} && {_t0 != (_y param [14, -1])}) then {
                    _y set [14, _t0];
                    _medic switchGesture [format ["ACME_BvmWalkSqueeze_%1%2%3", toUpper ((_parts param [3, "a"]) select [0, 1]),
                        ["", "_AW"] select ("aw" in _parts), ["", "_L"] select ("l" in _parts)], 0, 0.1, false];
                };
            };
            private _way = _y param [8, []];
            if (_way isNotEqualTo []) then {
                // the head's axes, from the mask (fixed to them: dir out of the face, up to the top of the head)
                private _out = vectorDirVisual _mask;
                private _top = vectorUpVisual _mask;
                private _right = _out vectorCrossProduct _top;
                private _conn = (_out vectorMultiply 0.956) vectorAdd (_top vectorMultiply -0.292);
                private _d = _medic vectorModelToWorldVisual _way;
                _d = _d vectorDiff (_conn vectorMultiply (_d vectorDotProduct _conn));
                if ((vectorMagnitude _d) > 0.01) then {
                    _d = vectorNormalized _d;
                    // Let go, the bag does not hang level in the air off the mask: it tips down about the connector
                    // until its tail lies on the ground beside the head, and comes up level as a hand reaches for it
                    // (B404). Held or not is read from where the provider's hands are: within 28 cm of where the
                    // level bag's middle is. [10]: how far it is tipped, 0 level .. 1 down (40 degrees).
                    private _grip = (getPosASLVisual _bag) vectorAdd (_conn vectorMultiply 0.034) vectorAdd (_d vectorMultiply 0.1635);
                    private _near = selectMin (["lefthand", "righthand"] apply {(_medic modelToWorldVisualWorld (_medic selectionPosition _x)) distance _grip});
                    private _k = _y param [10, 1];
                    private _step = (diag_deltaTime / 0.4) min 0.25;
                    // (B451: walking beside a moving litter his hands are on it in every pose, and on the others' screens he
                    // trails the litter by up to a metre at a jog: held, whatever the distance)
                    _k = if ("walk" in _parts || {_near < 0.28}) then {(_k - _step) max 0} else {(_k + _step) min 1};
                    _y set [10, _k];
                    if (_k > 0.001) then {
                        private _e = 40 * (_k * _k * (3 - 2 * _k));
                        _d = vectorNormalized ((_d vectorMultiply (cos _e)) vectorAdd [0, 0, -(sin _e)]);
                    };
                    _bag setVectorDirAndUp [[_d vectorDotProduct _right, _d vectorDotProduct _out, _d vectorDotProduct _top], [0, 0.956, -0.292]];
                };
            };
        };
        _bag animateSource ["squeeze", _q, true];
        private _fill = if (_vis param [3, false]) then {
            0.95 - ([_vis param [7, []], _now] call ACME_fnc_bvmReservoirDeficit)
        } else {0};
        _bag animateSource ["reservoir", _fill, true];
    };
} forEach _store;
