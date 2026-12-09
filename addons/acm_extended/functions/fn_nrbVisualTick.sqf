/* What is seen of a non-rebreather mask that is on a casualty (B409, 2026-11-28: "make an NRB model and ensure it does
 * not clip with the airway models we have so far"), on each machine for itself, twice a second, from his public state
 * (ACME_nrb_on, ACME_nrb_hasO2, ACME_nrb_oxygenSource): nothing is sent.
 *   the mask    on his face, fixed to his head where the Pocket BVM's mask goes (models: tools/build_nrb_mask.py). Its
 *               shell stands 30 mm and more over an NPA's flange and an OPA's; with an i-gel or an ET tube there is
 *               no NRB (ACME_fnc_nrbAirwayCompatible).
 *   the bag     hangs from the green collar in front of his chin and falls as a real one does: it turns down about
 *               the collar until it lies on what is under it (his chest, the ground beside him, a litter) or hangs
 *               straight down from one who sits or stands. Full while oxygen flows, flat without.
 *   the oxygen  with oxygen and the casualty down: the cylinder it is drawn from (M9 or D, ACME_fnc_oxygenTankCarried
 *               of the source) on the ground beside his head, and the tubing from its barb to the mask's nipple
 *               (ACME_fnc_bvmTubeDraw).
 * Not shown in a vehicle, and not while he is given breaths with the Pocket BVM (its mask is on his face then).
 * Settings for tests: ACME_nrbMaskAt = [his right, out of his face, to the top of his head] from his eye point.
 * Arguments: none.
 */
if (!hasInterface) exitWith {};
private _store = missionNamespace getVariable ["ACME_nrbVisuals", createHashMap];
ACME_nrbVisuals = _store;

private _clearTube = {
    params ["_entry"];
    _entry set [4, [_entry select 4] call ACME_fnc_bvmTubeDraw];
    _entry set [6, []];
};
private _clear = {
    params ["_entry"];
    [_entry] call _clearTube;
    {deleteVehicle _x} forEach ([_entry select 1, _entry select 2, _entry select 3] select {!isNull _x});
};

private _seen = [];
private _carriers = [];
if (missionNamespace getVariable ["ACME_sys_casualtyVisuals", true]) then {
    {
        private _unit = _x;
        if !(_unit getVariable ["ACME_nrb_on", false]) then {continue;};
        if (!isNull objectParent _unit) then {continue;};
        private _provider = _unit getVariable ["ACM_breathing_BVM_provider",objNull];
        if (!isNull _provider && {_provider != _unit} && {[_provider,_unit] call ACM_breathing_fnc_bvmSessionValid}) then {continue;};
        private _key = hashValue _unit;
        _seen pushBack _key;
        private _oxygen = _unit getVariable ["ACME_nrb_hasO2", false];
        // [unit, mask, bag, cylinder, tube pieces, oxygen shown, tube ends, shown from (tick time), what the bag lies by]
        private _entry = _store getOrDefault [_key, []];
        if (_entry isEqualTo []) then {
            // (from his eye point, in his head's axes: his right, out of his face, to the top of his head; where the
            // Pocket BVM's mask lies, ACME_fnc_bvmVisualTick)
            private _mask = "ACME_NRB_Mask_Visual" createVehicleLocal [0, 0, 0];
            _mask hideObject true;
            _mask attachTo [_unit, missionNamespace getVariable ["ACME_nrbMaskAt", [0.010, 0.032, -0.072]], "pilot", true];
            _mask setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
            _mask enableSimulation false;
            _entry = [_unit, _mask, objNull, objNull, [], _oxygen, [], diag_tickTime + 0.25, [], objNull, [], []];
            _store set [_key, _entry];
        };
        private _mask = _entry select 1;
        // the bag: full with oxygen, flat without (the other model)
        if ((_entry select 5) isNotEqualTo _oxygen && {!isNull (_entry select 2)}) then {
            deleteVehicle (_entry select 2);
            _entry set [2, objNull];
        };
        _entry set [5, _oxygen];
        if (isNull (_entry select 2)) then {
            private _bag = (["ACME_NRB_BagLimp_Visual", "ACME_NRB_Bag_Visual"] select _oxygen) createVehicleLocal [0, 0, 0];
            _bag hideObject true;
            private _lip = _mask selectionPosition ["bag", "Memory"];
            _bag attachTo [_mask, _lip];
            _bag setVectorDirAndUp [[0, 0.574, -0.819], [0, 0.819, 0.574]];
            _bag enableSimulation false;
            _entry set [2, _bag];
            _entry set [7, diag_tickTime + 0.25];
            _entry set [8, []];
        };
        private _bag = _entry select 2;
        // (a turn given to a thing just attached shows only some frames after: both are made hidden and shown later,
        // as the Pocket BVM's are)
        if ((_entry select 7) > 0 && {diag_tickTime >= (_entry select 7)}) then {
            {_x hideObject false} forEach [_mask, _bag];
            _entry set [7, 0];
        };

        // The oxygen donor carries the bottle while the patient is up.
        private _down = !alive _unit || {_unit getVariable ["ACE_isUnconscious", false]} || {(lifeState _unit) == "INCAPACITATED"};
        private _want = _oxygen;
        private _cyl = _entry select 3;
        private _source = _unit getVariable ["ACME_nrb_oxygenSource", objNull];
        private _class = ["ACME_O2_DCyl_Visual", "ACME_O2_M9_Visual"] select (([_source] call ACME_fnc_oxygenTankCarried) == "M9");
        private _upright = !_down && {stance _unit in ["STAND","CROUCH"]}
            && {(isNull attachedTo _unit && {isNull (_unit getVariable ["acme_sked_litter",objNull])})} && {!(_unit getVariable ["ACM_core_Lying_State",false])};
        private _carrier = objNull;
        if (_upright && {!isNull _source} && {alive _source} && {isNull objectParent _source}
            && {stance _source in ["STAND","CROUCH"]} && {!(_source getVariable ["ACE_isUnconscious",false])}) then {
            _carrier = _source;
        };
        private _litter = _unit getVariable ["acme_sked_litter",objNull];
        private _changed = _carrier isNotEqualTo (_entry select 9) || {_litter isNotEqualTo (_entry param [12,objNull])};
        private _anchor = _entry select 11;
        if (!_changed && {isNull _litter} && {isNull _carrier} && {_anchor isNotEqualTo []}) then {
            _changed = (_anchor distance getPosASLVisual _unit) > 0.25;
        };
        if (!isNull _cyl && {!_want || {(typeOf _cyl) != _class} || {_changed}}) then {
            [_entry] call _clearTube;
            deleteVehicle _cyl;
            _cyl = objNull;
            _entry set [3, objNull];
        };
        if (_want && {isNull _cyl}) then {
            _cyl = _class createVehicleLocal [0, 0, 0];
            _cyl enableSimulation false;
            _entry set [3, _cyl];
            _entry set [9, _carrier];
            _entry set [12, _litter];
            _entry set [11, getPosASLVisual _unit];
            if (!isNull _litter) then {
                _cyl attachTo [_litter,[_litter,"oxygen",_cyl] call ACME_fnc_litterEquipmentSlot];
                _cyl setVectorDirAndUp [[0,0,1],[0,-1,0]];
            } else {if (!isNull _carrier) then {
                _cyl attachTo [_carrier, [-0.205, 0.035, -0.165], "Spine3", true];
                _cyl setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
            } else {
                private _head = _unit modelToWorldVisualWorld (_unit selectionPosition "head");
                private _pelvis = _unit modelToWorldVisualWorld (_unit selectionPosition ["pelvis", "FireGeometry", "AveragePoint"]);
                private _h = _head vectorDiff _pelvis;
                _h set [2, 0];
                if ((vectorMagnitude _h) < 0.1) then {_h = vectorDir _unit;};
                _h = vectorNormalized _h;
                // to his right of his head, a little toward his shoulder, on what is under it
                private _at = (_head vectorAdd (([0, 0, 1] vectorCrossProduct _h) vectorMultiply 0.42)) vectorDiff (_h vectorMultiply 0.12);
                private _hits = lineIntersectsSurfaces [_at vectorAdd [0, 0, 1.2], _at vectorAdd [0, 0, -3], _unit, objNull, true, 1, "GEOM", "NONE"];
                if (_hits isNotEqualTo []) then {_at = (_hits select 0) select 0;} else {_at set [2, getTerrainHeightASL _at];};
                _cyl setPosASL _at;
                _cyl setVectorDirAndUp [_h, surfaceNormal _at];
            };};
        };
        if (!isNull _cyl && {!isNull _carrier}) then {_carriers pushBackUnique _carrier;};
        if (!isNull _cyl) then {
            _entry set [4, [_entry select 4,_cyl,_mask] call ACME_fnc_bvmTubeDraw];
        };
    } forEach ((positionCameraToWorld [0, 0, 0]) nearObjects ["CAManBase", 40]);
};
{
    if !(_x in _seen) then {
        [_y] call _clear;
        _store deleteAt _x;
    };
} forEach (+_store);

// Apply the visual gesture on the same observer as the cylinder, including late joiners.
{
    if (!isNull _x && {!(_x in _carriers)} && {toLowerANSI gestureState _x in ["acme_o2carry","acme_o2carryrifle"]}) then {
        _x switchGesture ["ACME_DragGripRelease",0,0.15,false];
    };
} forEach (missionNamespace getVariable ["ACME_nrbCarriers",[]]);
{
    private _current = toLowerANSI gestureState _x;
    if (_current in ["","<none>","gestureempty","acme_draggriprelease","acme_o2carry","acme_o2carryrifle"]) then {
        // (The rifle hold places the rifle itself, mask ACME_DragRifleHand: only while his body is in a state of the
        // rifle and of no other weapon, or it keeps the rifle in his hand through a change to the pistol. As in a
        // drag: acme_sked_ace fn_dragGripPose.sqf, B417.)
        private _state = toLowerANSI animationState _x;
        private _rifle = currentWeapon _x != "" && {currentWeapon _x == primaryWeapon _x} && {(_state find "wrfl") >= 0}
            && {(["wpst","wnon","wlnr","wbin"] findIf {(_state find _x) >= 0}) < 0};
        private _pose = ["ACME_O2Carry","ACME_O2CarryRifle"] select _rifle;
        if (_current != toLowerANSI _pose) then {_x switchGesture [_pose,0,0.15,false];};
    };
} forEach _carriers;
ACME_nrbCarriers = _carriers;
