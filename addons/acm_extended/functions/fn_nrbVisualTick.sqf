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
    {deleteVehicle _x} forEach (_entry select 4);
    _entry set [4, []];
    _entry set [6, []];
};
private _clear = {
    params ["_entry"];
    [_entry] call _clearTube;
    {deleteVehicle _x} forEach ([_entry select 1, _entry select 2, _entry select 3] select {!isNull _x});
};

private _seen = [];
if (missionNamespace getVariable ["ACME_sys_casualtyVisuals", true]) then {
    {
        private _unit = _x;
        if !(_unit getVariable ["ACME_nrb_on", false]) then {continue;};
        if (!isNull objectParent _unit) then {continue;};
        if ((_unit getVariable ["ACME_bvmVis", []]) isNotEqualTo []) then {continue;};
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
            _entry = [_unit, _mask, objNull, objNull, [], _oxygen, [], diag_tickTime + 0.25, []];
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
            // the collar's end, in the mask's axes, which lie as his head's
            _bag attachTo [_unit, (missionNamespace getVariable ["ACME_nrbMaskAt", [0.010, 0.032, -0.072]]) vectorAdd (_mask selectionPosition ["bag", "Memory"]), "pilot", true];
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

        // ---- how the bag lies: it falls about the collar until something is under it
        private _out = vectorDirVisual _mask;
        private _top = vectorUpVisual _mask;
        private _right = _out vectorCrossProduct _top;
        private _pivot = _mask modelToWorldVisualWorld (_mask selectionPosition ["bag", "Memory"]);
        private _by = [_pivot apply {round (_x * 100)}, _out apply {round (_x * 50)}, _top apply {round (_x * 50)}, _oxygen, vest _unit];
        if (_by isNotEqualTo (_entry select 8)) then {
            _entry set [8, _by];
            // under the bag: half its thickness, what he wears over the shape the game knows of him (1 cm; a vest 4 cm more)
            private _gap = ([0.005, 0.021] select _oxygen) + 0.012 + ([0, 0.04] select ((vest _unit) != ""));
            private _upper = {
                params ["_d"];
                private _n = [0, 0, 1] vectorDiff (_d vectorMultiply (_d select 2));
                if ((vectorMagnitude _n) < 0.05) then {_n = _out vectorDiff (_d vectorMultiply (_d vectorDotProduct _out));};
                vectorNormalized _n
            };
            private _blocked = {
                params ["_d"];
                private _n = [_d] call _upper;
                private _w = _d vectorCrossProduct _n;
                private _hit = false;
                {
                    _x params ["_from", "_to", "_aside"];
                    private _a = _pivot vectorAdd (_d vectorMultiply _from) vectorAdd (_w vectorMultiply _aside) vectorDiff (_n vectorMultiply _gap);
                    private _b = _pivot vectorAdd (_d vectorMultiply _to) vectorAdd (_w vectorMultiply _aside) vectorDiff (_n vectorMultiply _gap);
                    {
                        private _what = _x select 2;
                        if (isNull _what || {_what isEqualTo _unit} || {!(_what isKindOf "CAManBase")}) exitWith {_hit = true;};
                    } forEach (lineIntersectsSurfaces [_a, _b, objNull, objNull, true, 4, "FIRE", "GEOM"]);
                    if (_hit) exitWith {};
                } forEach [[0.02, 0.09, 0], [0.09, 0.275, 0], [0.09, 0.275, -0.06], [0.09, 0.275, 0.06]];
                _hit
            };
            // from out of his face and toward his feet, down by steps of 5 degrees, then finer
            private _d = vectorNormalized (_out vectorDiff _top);
            private _step = 5;
            private _tries = 0;
            while {_step >= 1 && {_tries < 60}} do {
                _tries = _tries + 1;
                private _t = [0, 0, -1] vectorDiff (_d vectorMultiply (-(_d select 2)));
                if ((vectorMagnitude _t) < 0.02) exitWith {};
                private _try = vectorNormalized ((_d vectorMultiply (cos _step)) vectorAdd ((vectorNormalized _t) vectorMultiply (sin _step)));
                if ([_try] call _blocked) then {_step = _step / 2;} else {_d = _try;};
            };
            private _n = [_d] call _upper;
            _bag setVectorDirAndUp [
                [_d vectorDotProduct _right, _d vectorDotProduct _out, _d vectorDotProduct _top],
                [_n vectorDotProduct _right, _n vectorDotProduct _out, _n vectorDotProduct _top]
            ];
        };

        // ---- oxygen: the cylinder beside his head and the tubing, for one who is down
        private _down = !alive _unit || {_unit getVariable ["ACE_isUnconscious", false]} || {(lifeState _unit) == "INCAPACITATED"};
        private _want = _oxygen && {_down};
        private _cyl = _entry select 3;
        private _source = _unit getVariable ["ACME_nrb_oxygenSource", objNull];
        private _class = ["ACME_O2_DCyl_Visual", "ACME_O2_M9_Visual"] select (([_source] call ACME_fnc_oxygenTankCarried) == "M9");
        if (!isNull _cyl && {!_want || {(typeOf _cyl) != _class}}) then {
            [_entry] call _clearTube;
            deleteVehicle _cyl;
            _cyl = objNull;
            _entry set [3, objNull];
        };
        if (_want && {isNull _cyl}) then {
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
            _cyl = _class createVehicleLocal [0, 0, 0];
            _cyl setPosASL _at;
            _cyl setVectorDirAndUp [_h, surfaceNormal _at];
            _cyl enableSimulation false;
            _entry set [3, _cyl];
        };
        if (!isNull _cyl) then {
            private _from = _cyl modelToWorldVisualWorld (_cyl selectionPosition ["o2_barb", "Memory"]);
            private _to = _mask modelToWorldVisualWorld (_mask selectionPosition ["o2_inlet", "Memory"]);
            private _ends = _entry select 6;
            if (_ends isEqualTo [] || {((_ends select 0) distance _from) > 0.01} || {((_ends select 1) distance _to) > 0.01}) then {
                _entry set [6, [_from, _to]];
                _entry set [4, [_entry select 4, _from, _to, [_unit, _cyl]] call ACME_fnc_bvmTubeDraw];
            };
        };
    } forEach ((positionCameraToWorld [0, 0, 0]) nearObjects ["CAManBase", 40]);
};
{
    if !(_x in _seen) then {
        [_y] call _clear;
        _store deleteAt _x;
    };
} forEach (+_store);
