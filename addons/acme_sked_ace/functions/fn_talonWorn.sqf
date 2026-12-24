/*
 * The Talon II carry bag as each machine draws it (2026-12-13). The bag sits in the launcher slot, but the slot's
 * model is blank (config.cpp): every machine with a screen draws the bag itself, a local object without hit or
 * walk geometry (talon_carry_bag(_pack).p3d), on the wearer's upper spine bone. The engine puts the launcher
 * slot where the animation's launcher bone is, and some animation packs carry that bone low: the 10th SFG
 * Systems mod's still rifle stances put it 7 to 10 cm lower on the back and turned 15 to 20 degrees, so the bag
 * dropped and its shoulder strap went through the shoulder. The spine does not move like that.
 * Bags lying in a weapon holder on the ground are drawn the same way, laid as the engine laid them.
 * Local objects only, made and dropped on this machine: no network traffic, nothing runs on a dedicated server.
 * Arguments: 0: mode, 1: unit or holder.
 * Modes: "init" (once, on a machine with a screen), "tick" (four times a second), "unit" and "holder" (one now).
 */
params [["_mode", "tick"], ["_obj", objNull]];
#define BAGS ["ACME_TalonCarryBag", "ACME_TalonCarryBag_Pack", "ACME_SKEDCarryBag"]
#define MODELS ["\acme_talon\talon_carry_bag.p3d", "\acme_talon\talon_carry_bag_pack.p3d"]
// how far from the camera bags are drawn (m)
#define RANGE 400
// The slot's own place on the spine3 bone in the vanilla upright rifle stances (standing, walking, tactical pace,
// measured 2026-12-13, _review/talon-strap-10th P10.VR): offset and turn in the bone's axes. The models were
// fitted in the slot's axes, so this keeps the vanilla look; lowered and crouched stances move the vanilla slot
// up to 3 cm and 10 degrees from it, inside the strap's clearance.
#define BONE "spine3"
#define OFFSET [-0.2034, -0.1114, 0.0319]
#define DIR [-0.7902, -0.599, -0.13]
#define UP [-0.6122, 0.7609, 0.2152]
// lying in a holder as the engine laid the slot's model (matched 2026-12-13, K10.VR): the model's up axis down and
// its origin 6 cm over the holder's ground point, so it rests on its back panel with the shoulder strap under it;
// the bag without a backpack's model for both bags, as the shapes are the same
#define GROUND_DIR [0, 1, 0]
#define GROUND_UP [0, 0, -1]
#define GROUND_HEIGHT 0.06

private _drop = {
    params ["_copy"];
    if (!isNull _copy) then {deleteVehicle _copy};
};
switch (_mode) do {
    case "init": {
        if (!hasInterface || {!isNil "acme_sked_talonWorn"}) exitWith {};
        acme_sked_talonWorn = [];       // [thing, copy] for every unit or holder drawn on this machine
        acme_sked_talonWornN = 0;
        [{["tick"] call acme_sked_fnc_talonWorn}, 0.25] call CBA_fnc_addPerFrameHandler;
    };
    case "unit": {
        private _unit = _obj;
        if (isNull _unit) exitWith {};
        private _copy = _unit getVariable ["acme_sked_talonWornCopy", objNull];
        // (a respawned player keeps the variables of the body he left: that body's copy stays with the body)
        if (!isNull _copy && {(_copy getVariable ["acme_sked_talonWornBy", _unit]) isNotEqualTo _unit}) then {_copy = objNull;};
        private _k = BAGS find secondaryWeapon _unit;
        private _cam = AGLToASL positionCameraToWorld [0, 0, 0];
        if (_k < 0 || {(getPosASL _unit) distance _cam > RANGE + 50}) exitWith {
            if (!isNull _copy) then {[_copy] call _drop; _unit setVariable ["acme_sked_talonWornCopy", nil]};
        };
        private _model = if (_k == 2) then {
            // The pack sets the side offset. Only the vest adds chest depth.
            private _pack = ["coversLeft",_unit] call acme_sked_fnc_talonBag;
            if (vest _unit == "") then {
                ["\acme_sked\sked_slung.p3d", "\acme_sked\sked_slung_light_pack.p3d"] select _pack
            } else {
                ["\acme_sked\sked_slung_vest.p3d", "\acme_sked\sked_slung_pack.p3d"] select _pack
            }
        } else {MODELS select _k};
        // anew when the model changes (a backpack came or went) or the mission froze or freed him
        if (!isNull _copy && {(_copy getVariable ["acme_sked_talonWornModel", ""]) != _model
            || {(_copy getVariable ["acme_sked_talonWornBone", true]) isNotEqualTo simulationEnabled _unit}}) then {
            [_copy] call _drop;
            _copy = objNull;
        };
        if (isNull _copy) then {
            _copy = createSimpleObject [_model, getPosASL _unit, true];
            _copy setVariable ["acme_sked_talonWornModel", _model];
            _copy setVariable ["acme_sked_talonWornBone", simulationEnabled _unit];
            _copy setVariable ["acme_sked_talonWornBy", _unit];
            if (simulationEnabled _unit) then {
                _copy attachTo [_unit, OFFSET, BONE, true];
                _copy setVectorDirAndUp [DIR, UP];
                if (_k == 2) then {
                    // The shell follows spine3. Measure the clavicle in that
                    // moving frame so leaning does not move the pad twice.
                    [{
                        params ["_args", "_id"];
                        _args params ["_man", "_bag", "_last", "_limit"];
                        if (isNull _bag || {isNull _man}) exitWith {[_id] call CBA_fnc_removePerFrameHandler};
                        if (isObjectHidden _bag || {_man distance (positionCameraToWorld [0,0,0]) > 24}) exitWith {};
                        // A prone torso slopes into the ground. Let the
                        // roll rest along the back instead of following it down.
                        private _slope = -((_bag vectorModelToWorldVisual [1,0,0]) select 2);
                        private _lift = (linearConversion [0.92,0.54,_slope,0,1,true]) * _limit;
                        private _phase = _bag animationPhase "roll_lift";
                        if (abs (_phase - _lift) > 0.002) then {
                            _bag animate ["roll_lift", _phase + (_lift - _phase) * (1 - exp (-18 * diag_deltaTime)), true];
                        };
                        private _pos = _man selectionPosition ["leftshoulder", "FireGeometry", "AveragePoint"];
                        private _delta = [0,0,0];
                        if (_pos isNotEqualTo [0,0,0]) then {
                            private _local = _bag worldToModelVisual (_man modelToWorldVisual _pos);
                            private _shift = _local vectorDiff [-0.0627,-0.1122,0.0672];
                            // Reject missing or unrelated selections on custom bodies.
                            if (vectorMagnitude _shift < 0.13) then {
                                // The outer edge rides on the upper arm when reaching forward.
                                private _arm = _man selectionPosition ["leftarm", "FireGeometry", "AveragePoint"];
                                private _upper = (_bag worldToModelVisual (_man modelToWorldVisual _arm)) vectorDiff [-0.0156,-0.0615,0.0669];
                                _delta = _shift vectorMultiply 0.56;
                                if (vectorMagnitude _upper < 0.21) then {
                                    _delta = _delta vectorAdd (_upper vectorMultiply 0.21);
                                };
                            };
                        };
                        private _next = _last vectorAdd ((_delta vectorDiff _last) vectorMultiply (1 - exp (-32 * diag_deltaTime)));
                        if (_last vectorDistance _next < 0.00008) exitWith {};
                        _args set [2, _next];
                        {
                            _bag animate [_x, 10 * (_next select _forEachIndex), true];
                        } forEach ["pad_shift_x", "pad_shift_y", "pad_shift_z"];
                    }, 0, [_unit, _copy, [0,0,0], [1,0.73] select (_model find "_pack.p3d" >= 0)]] call CBA_fnc_addPerFrameHandler;
                };
            } else {
                // a man frozen by the mission has no bone pose to follow (an attachment made now stays where his
                // bone was last drawn): the bag goes where the slot is, fixed to him
                _copy attachTo [_unit, _unit selectionPosition ["proxy:\a3\characters_f\proxies\launcher.001", 1]];
                _copy setVectorDirAndUp (_unit selectionVectorDirAndUp ["proxy:\a3\characters_f\proxies\launcher.001", 1]);
            };
            _unit setVariable ["acme_sked_talonWornCopy", _copy];
            acme_sked_talonWorn pushBack [_unit, _copy];
        };
        // hidden as the slot would be: in a vehicle, on a hidden man, and from his own eyes (first person)
        private _hide = !isNull objectParent _unit || {isObjectHidden _unit}
            || {_unit isEqualTo cameraOn && {cameraView in ["INTERNAL", "GUNNER"]} && {_cam distance eyePos _unit < 0.6}};
        if (isObjectHidden _copy isNotEqualTo _hide) then {_copy hideObject _hide};
    };
    case "holder": {
        private _h = _obj;
        if (isNull _h) exitWith {};
        private _copy = _h getVariable ["acme_sked_talonWornCopy", objNull];
        private _has = (weaponCargo _h) findIf {_x in BAGS} >= 0;
        if (!_has || {(getPosASL _h) distance (AGLToASL positionCameraToWorld [0, 0, 0]) > RANGE + 50}) exitWith {
            if (!isNull _copy) then {[_copy] call _drop; _h setVariable ["acme_sked_talonWornCopy", nil]};
        };
        private _sked = (weaponCargo _h select {_x in BAGS}) select 0 == "ACME_SKEDCarryBag";
        private _model = [MODELS select 0, "\acme_sked\sked_pack.p3d"] select _sked;
        if (!isNull _copy && {(_copy getVariable ["acme_sked_talonWornModel",""]) != _model}) then {
            [_copy] call _drop;
            _copy = objNull;
        };
        if (isNull _copy) then {
            _copy = createSimpleObject [_model, getPosASL _h, true];
            _copy setVariable ["acme_sked_talonWornModel", _model];
            _copy attachTo [_h, [0, 0, ((getPosASL _h) select 2) - ((getPosWorld _h) select 2) + ([GROUND_HEIGHT,0] select _sked)]];
            _copy setVectorDirAndUp [GROUND_DIR, [GROUND_UP,[0,0,1]] select _sked];
            _h setVariable ["acme_sked_talonWornCopy", _copy];
            acme_sked_talonWorn pushBack [_h, _copy];
        };
        if (isObjectHidden _copy isNotEqualTo isObjectHidden _h) then {_copy hideObject isObjectHidden _h};
    };
    case "tick": {
        // the ones drawn: brought up to date, dropped with their unit or holder or once the bag is gone ("unit" and
        // "holder" list a copy they make anew themselves)
        private _list = acme_sked_talonWorn;
        acme_sked_talonWorn = [];
        {
            _x params ["_thing", "_copy"];
            if (isNull _thing || {isNull _copy}) then {
                [_copy] call _drop;
            } else {
                [["unit", "holder"] select !(_thing isKindOf "CAManBase"), _thing] call acme_sked_fnc_talonWorn;
                if ((_thing getVariable ["acme_sked_talonWornCopy", objNull]) isEqualTo _copy) then {acme_sked_talonWorn pushBack _x} else {[_copy] call _drop};
            };
        } forEach _list;
        // once a second: new wearers and holders near the camera
        acme_sked_talonWornN = acme_sked_talonWornN + 1;
        if (acme_sked_talonWornN % 4 != 0) exitWith {};
        private _cam = AGLToASL positionCameraToWorld [0, 0, 0];
        {
            if (secondaryWeapon _x in BAGS && {isNull (_x getVariable ["acme_sked_talonWornCopy", objNull])}
                && {(getPosASL _x) distance _cam < RANGE}) then {["unit", _x] call acme_sked_fnc_talonWorn};
        } forEach (allUnits + allDeadMen);
        {
            if (isNull (_x getVariable ["acme_sked_talonWornCopy", objNull]) && {(weaponCargo _x) findIf {_x in BAGS} >= 0}) then {
                ["holder", _x] call acme_sked_fnc_talonWorn;
            };
        } forEach (((ASLToAGL _cam) nearObjects ["WeaponHolder", RANGE / 4]) + ((ASLToAGL _cam) nearObjects ["WeaponHolderSimulated", RANGE / 4]));
    };
};
