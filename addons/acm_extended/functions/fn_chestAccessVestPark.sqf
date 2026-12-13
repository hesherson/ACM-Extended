// Park the removed chest-access carrier where the casualty is.
//
// B441 ("ensure that Remove Plate Carrier truly removes the plate carrier until we want to put it back on ... if we
// want to move, transfer or put someone on things like litter or sked, that it does not glitch out and disappear",
// mavis 2026-12-12). A removed carrier stays with its casualty:
//   - lying on the ground: once to the left of the head, a fixed world spot (later rolls never drag it). Set down
//     somewhere else (or moved more than a metre), it is laid beside the head at the new place;
//   - on anything that moves him (litter, SKED, Talon, wheeled carrier, Lift in Front, ACE drag or carry): laid flat
//     on his shins, attached to him, so it goes wherever he goes;
//   - in a vehicle seat: stowed with him (hidden, attached to the vehicle) and laid out again when he comes out.
// Each placement is applied once, when it changes: one attach or one hide per change, nothing per frame. The old
// version restarted its ease (a setPosATL every frame) every 0.2 s even when the prop was already in place.
params [["_patient", objNull, [objNull]]];
if (isNull _patient || {!local _patient}) exitWith {};

private _prop = _patient getVariable ["ACME_chestAccess_vestProp", objNull];
if (isNull _prop) exitWith {};

private _cargo = [_patient] call ACME_fnc_carrierInventoryGet;
if (!isNull _cargo && {(_cargo getVariable ["ACME_carrierSavedVar", ""]) != "ACME_chestAccess_vestLoadout"}) then {_cargo = objNull;};
private _both = [_prop, _cargo] select {!isNull _x};
private _prev = _prop getVariable ["ACME_carrierPlace", []];
// (out of a vehicle: shown again. Sent even before this machine has heard of the hide, which may still be on its way)
private _show = {
    private _wasStowed = (_prev param [0, ""]) isEqualTo "vehicle";
    {if (_wasStowed || {isObjectHidden _x}) then {["ACME_carrierPropHide", [_x, false]] call CBA_fnc_serverEvent;};} forEach _both;
};
private _vehicle = objectParent _patient;

// While Semi-Fowler is borrowing this manually removed carrier, the fixed chest-access watchdog must not yank the
// prop back to the ground park. Re-seat the same object behind the upper back instead.
if ((_patient getVariable ["ACME_headElev_manualCarrierBorrowed", false])
    && {isNull _vehicle}
    && {_patient getVariable ["ACME_headElevated", false]}
    && {!(_patient getVariable ["ACME_headElev_Suspended", false])}) exitWith {
    _prop setVariable ["ACME_chestFixedPark", nil, false];
    _prop setVariable ["ACME_carrierPlace", ["semifowler"], false];
    call _show;
    [_patient] call ACME_fnc_headElevPropApply;
};

// In a vehicle seat: stowed with him.
if (!isNull _vehicle) exitWith {
    private _key = ["vehicle", _vehicle];
    if (_prev isEqualTo _key) exitWith {};
    _prop setVariable ["ACME_carrierPlace", _key, false];
    _prop setVariable ["ACME_chestFixedPark", nil, false];
    {
        _x attachTo [_vehicle, [0, 0, 0]];
        ["ACME_carrierPropHide", [_x, true]] call CBA_fnc_serverEvent;
    } forEach _both;
};

// On anything that moves him: on his shins.
private _moving = !isNull attachedTo _patient
    || {!isNull (_patient getVariable ["acme_sked_litter", objNull])}
    || {_patient call ace_common_fnc_isBeingDragged}
    || {_patient call ace_common_fnc_isBeingCarried};
if (_moving) exitWith {
    // (his pose decides where his shins are: placed again only when it changes)
    private _key = ["ride", animationState _patient];
    if (_prev isEqualTo _key) exitWith {};
    // (a pose that keeps changing is followed at most once a second: one attach each time)
    if ((_prev param [0, ""]) isEqualTo "ride" && {CBA_missionTime < (_prop getVariable ["ACME_carrierPlaceAt", -1]) + 1}) exitWith {};
    _prop setVariable ["ACME_carrierPlace", _key, false];
    _prop setVariable ["ACME_carrierPlaceAt", CBA_missionTime, false];
    _prop setVariable ["ACME_chestFixedPark", nil, false];
    call _show;

    // Everything in his own model frame: attached objects keep that frame wherever he is carried.
    // (the animated middle of each hit box; a plain selectionPosition "pelvis" is the model origin under his feet,
    // which left the carrier floating 2 m off a SKED, B441 test. Same rule as acme_sked_fnc_selPos.)
    private _selPos = {
        private _q = _patient selectionPosition [_this, "FireGeometry", "AveragePoint"];
        if (_q isEqualTo [0, 0, 0]) then {_q = _patient selectionPosition [_this, "Memory"];};
        _q
    };
    private _pelvis = "pelvis" call _selPos;
    private _head = "head" call _selPos;
    private _axis = [(_head select 0) - (_pelvis select 0), (_head select 1) - (_pelvis select 1), 0];
    if (vectorMagnitude _axis < 0.05) then {_axis = [0, 1, 0];};
    _axis = vectorNormalized _axis;
    private _legs = ["leftleg", "rightleg", "leftfoot", "rightfoot"] apply {_x call _selPos};
    private _shin = [0, 0, 0];
    {_shin = _shin vectorAdd _x;} forEach _legs;
    _shin = _shin vectorMultiply 0.25;
    // (a model without usable leg selections: the shins are about 0.7 m from the pelvis toward the feet)
    if ((_legs findIf {_x isEqualTo [0, 0, 0]}) >= 0 || {_shin distance _pelvis < 0.3}) then {
        _shin = _pelvis vectorAdd (_axis vectorMultiply -0.7);
    };
    // Laid flat on its back across his shins, its collar toward his head. In the prop's own axes (the carrier's ground
    // model, standing as worn) the front is +Y and the collar +Z. attachTo places the model's centre, so the centre goes
    // half the carrier's thickness above his shins. (B441 test: correcting for the p3d origin as well left it floating
    // a metre over the SKED; keeping it upright left it standing on his legs.)
    (0 boundingBoxReal _prop) params ["_min", "_max"];
    private _half = ((((_max select 1) - (_min select 1)) / 2) max 0.05) min 0.2;
    private _target = _shin vectorAdd [0, 0, 0.1 + _half];
    _prop attachTo [_patient, _target];
    _prop setVectorDirAndUp [[0, 0, 1], _axis];
    if (!isNull _cargo) then {_cargo attachTo [_patient, _target];};
};

// On the ground.
private _place = _prev;
if !(_place isEqualTo ["rest"]) then {
    _prop setVariable ["ACME_carrierPlace", ["rest"], false];
    call _show;
    {if (!isNull attachedTo _x) then {detach _x;};} forEach _both;
    // (back from a move, a vehicle or Semi-Fowler: a new spot beside him where he is now)
    if (_place isNotEqualTo []) then {_prop setVariable ["ACME_chestFixedPark", nil, false];};
    _prop disableCollisionWith _patient;
    _patient disableCollisionWith _prop;
};

private _park = _prop getVariable ["ACME_chestFixedPark", []];
private _from = _prop getVariable ["ACME_chestFixedParkFrom", []];
if (count _park == 3 && {count _from == 3} && {_patient distance2D _from > 1}) then {_park = [];};
if !(_park isEqualType [] && {count _park == 3}) then {
    _park = [_patient] call ACME_fnc_carrierParkTarget;
    _prop setVariable ["ACME_chestFixedPark", +_park, false];
    _prop setVariable ["ACME_chestFixedParkFrom", getPosATL _patient, false];
};

_park params ["_pos", "_axis", "_up"];
if ((getPosATL _prop) distance _pos > 0.03) then {
    [_prop, _pos, _axis, _up, missionNamespace getVariable ["ACME_headElev_propEaseTime", 0.24]] call ACME_fnc_propEaseTo;
};
if (!isNull _cargo && {_cargo distance _pos > 0.03}) then {_cargo setPosATL _pos;};
