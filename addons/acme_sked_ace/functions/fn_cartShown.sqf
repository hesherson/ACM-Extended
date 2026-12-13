/*
 * B437, on every machine with a screen: while a wheeled carrier is wheeled (it hangs on the drag's carrier, a logic unit,
 * fn_dragLocal.sqf), this machine draws a copy of it of its own (ACME_WheeledLitterCarrier_Shown, made here only) fixed
 * on that logic as the carrier is, and hides the carrier itself here. The Talon docked on it and the casualty stay on
 * the carrier itself, so the frame, the Talon and the casualty are drawn as one thing.
 * (Measured on a dedicated server, B436: about once in one to three minutes of wheeling the carrier was drawn 5 to 9 cm
 * ahead for one or two frames, on every machine at the same moment, empty or loaded, while the Talon fixed on it went
 * on smoothly: the engine sets a static thing's place from the server now and then. A thing made on one machine only
 * is never set from elsewhere.)
 * The copy's wheels, brake, legs and lock follow the carrier's own animations every frame. It goes, and the carrier is
 * shown again, once the carrier no longer hangs on a drag's carrier (it was let go and has been set down).
 * Arguments: 0: the carrier.
 */
params ["_cart"];
if (!hasInterface || {isNull _cart} || {!isNil {_cart getVariable "acme_cart_shownPfh"}}) exitWith {};
if !(missionNamespace getVariable ["acme_cart_standIn", true]) exitWith {};
private _pfh = [{
    params ["_args", "_handle"];
    _args params ["_cart", "_copy", "_until"];
    private _holder = if (isNull _cart) then {objNull} else {attachedTo _cart};
    private _riding = !isNull _holder && {_holder getVariable ["acme_drag_carrier", false]};
    if (isNull _copy) exitWith {
        // waiting (at most 10 s) for the carrier to hang on the drag's carrier here
        if (isNull _cart || {diag_tickTime > _until && {!_riding}}) exitWith {
            [_handle] call CBA_fnc_removePerFrameHandler;
            if (!isNull _cart) then {_cart setVariable ["acme_cart_shownPfh", nil];};
        };
        if (_riding) then {
            _copy = "ACME_WheeledLitterCarrier_Shown" createVehicleLocal [0, 0, 0];
            {_copy animateSource [_x, _cart animationSourcePhase _x, true];} forEach ["folded", "locked", "released", "travel", "hide_l", "hide_r"];
            _copy attachTo [_holder, [0, 0, 0]];
            _copy setVectorDirAndUp [[0, 1, 0], [0, 0, 1]];
            // (the one who wheels it walks inside its frame: as with the carrier itself, fn_applyLocal.sqf carrierGrip)
            private _me = call ace_common_fnc_player;
            if (_me isEqualTo (_cart getVariable ["acme_cartOperator", objNull]) || {_me isEqualTo (_holder getVariable ["acme_drag_unit", objNull])}) then {
                _copy disableCollisionWith _me;
                _me disableCollisionWith _copy;
            };
            _cart hideObject true;
            _cart setVariable ["acme_cart_shown", _copy];
            _args set [1, _copy];
            _args set [3, _holder];
        };
    };
    if (!_riding || {_holder isNotEqualTo (_args select 3)}) exitWith {
        [_handle] call CBA_fnc_removePerFrameHandler;
        if (!isNull _cart) then {
            _cart hideObject false;
            _cart setVariable ["acme_cart_shown", nil];
            _cart setVariable ["acme_cart_shownPfh", nil];
        };
        deleteVehicle _copy;
        // (fixed on a new drag's carrier at once: drawn again by the copy from there)
        if (_riding && {!isNull _cart}) then {[_cart] call acme_sked_fnc_cartShown;};
    };
    // the wheels turn, the brake and the lock move as on the carrier (each set here only, at once)
    {
        private _phase = _cart animationSourcePhase _x;
        if (_phase != (_copy animationSourcePhase _x)) then {_copy animateSource [_x, _phase, true];};
    } forEach ["travel", "released", "locked", "folded", "hide_l", "hide_r"];
}, 0, [_cart, objNull, diag_tickTime + 10, objNull]] call CBA_fnc_addPerFrameHandler;
_cart setVariable ["acme_cart_shownPfh", _pfh];
