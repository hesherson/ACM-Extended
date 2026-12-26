/*
 * B426: the wheeled carrier's rolling sound, on every machine with a screen, every frame ("also fix the sound for the
 * wheels. it should behave just like a vehicle with the sfx", mavis 2026-12-09).
 *
 * As a vehicle's tyre sound: one continuous sound at the carrier's wheels, heard by everyone near it with the game's
 * distance falloff, its volume and pitch rising smoothly with how fast the WHEELS roll (the axle's own speed over the
 * ground, so a pull, a push, a docked Talon and a pivot all sound as they roll, and turning on the spot, where the
 * wheels barely move, is near silent), for what they roll on (a hard floor or road, or loose ground), fading out as
 * they stop, and silent while it is parked, held off the ground in a vehicle or gone.
 * A carrier is not a vehicle (no engine sound controllers), so the sound is grains: short slices of the game's own tyre
 * loop with equal-power fades (tools/build_cart_roll_sounds.py, sounds\cart_*.ogg), started back to back so that each
 * overlaps the last by its fade, each with the volume and pitch of the wheel speed at its start. No gap, no restart,
 * no click, no steps between paces. (Until B425: six fixed clips, one per pace and ground, switched with a hard cut,
 * restarted at each clip's end, measured at the carrier's middle eight times a second, and cut dead on a stop.)
 * Each machine plays it for itself, from where it draws the carrier: nothing is sent, nobody hears it twice.
 * Setting: acme_drag_sound. Arguments: none.
 */
if !(missionNamespace getVariable ["acme_drag_sound", true]) exitWith {};
// the carriers near the camera, four times a second (six at most)
if (diag_tickTime > (missionNamespace getVariable ["acme_cartSound_next", 0])) then {
    acme_cartSound_next = diag_tickTime + 0.25;
    acme_cartSound_near = (nearestObjects [positionCameraToWorld [0, 0, 0], ["ACME_WheeledLitterCarrier"], 40]) select [0, 6];
};
private _now = diag_tickTime;
private _dt = (diag_deltaTime max 0.001) min 0.2;
{
    private _cart = _x;
    // [axle point in the model, last axle place, its smoothed speed, next grain at, last grain, hard ground, looked at]
    private _s = _cart getVariable "acme_cartSound";
    if (isNil "_s") then {
        private _pair = (getArray (configOf _cart >> "acmeDragRearPair")) apply {_cart selectionPosition [_x, "Memory"]};
        private _axle = if (count _pair == 2) then {((_pair select 0) vectorAdd (_pair select 1)) vectorMultiply 0.5} else {[0, 0, 0]};
        _s = [_axle, _cart modelToWorldVisualWorld _axle, 0, 0, 0, true, -1];
        _cart setVariable ["acme_cartSound", _s];
    };
    _s params ["_axle", "_was", "_speed", "_nextAt", "_grain", "_hard", "_lookedAt"];
    // (B443c: where it is drawn: while it is wheeled that is its stand-in here, fn_cartShown.sqf, and the carrier
    // itself is hidden; until B443c that hid its sound too)
    private _shown = _cart getVariable ["acme_cart_shown", objNull];
    private _at = ([_shown, _cart] select (isNull _shown)) modelToWorldVisualWorld _axle;
    // rolling only while someone wheels it: parked (nothing holds it), in a vehicle or hidden, it is silent
    private _rolling = !isNull attachedTo _cart && {isNull objectParent _cart} && {!isObjectHidden _cart || {!isNull _shown}};
    private _raw = if (_rolling) then {((_at distance2D _was) / _dt) min 8} else {0};
    // smoothed as the wheels' own spin is, over about a tenth of a second
    _speed = _speed + (_raw - _speed) * (1 - exp (-_dt / 0.1));
    if (!_rolling) then {_speed = 0;};
    if (_now > _lookedAt) then {
        _lookedAt = _now + 0.5;
        // (past its stand-in too, while it is drawn: else the ground under it was always its own frame, a hard floor)
        private _under = lineIntersectsSurfaces [_at vectorAdd [0, 0, 0.5], _at vectorAdd [0, 0, -0.4], _cart, [_shown, attachedTo _cart] select (isNull _shown), true, 1, "GEOM", "NONE"];
        _hard = _under isNotEqualTo [] && {!isNull ((_under select 0) select 2)};
        if (!_hard) then {
            private _surface = (surfaceType _at) select [1];
            private _known = missionNamespace getVariable ("acme_cartHard_" + _surface);
            if (isNil "_known") then {
                private _env = toLowerANSI getText (configFile >> "CfgSurfaces" >> _surface >> "soundEnviron");
                _known = (["concrete","road","tarmac","asphalt","pavement","metal","steel","wood","tile","lino","int_"] findIf {(_env find _x) >= 0}) >= 0;
                missionNamespace setVariable ["acme_cartHard_" + _surface, _known];
            };
            _hard = _known;
        };
    };
    ([_speed, _hard] call acme_sked_fnc_cartSoundLevel) params ["_volume", "_pitch"];
    if (_volume > 0 && {_now >= _nextAt}) then {
        _grain = (_grain + 1 + floor random 3) mod 10;
        private _file = format ["\acme_sked_ace\sounds\cart_%1_%2%3.ogg", ["soft", "hard"] select _hard, ["", "0"] select (_grain < 9), _grain + 1];
        playSound3D [_file, objNull, false, _at vectorAdd [0, 0, 0.12], _volume, _pitch, 20, 0, true];
        // the next grain starts as this one begins its fade out: 0.30 s of its 0.40 s, at its pitch
        _nextAt = (_nextAt max (_now - 0.05)) + 0.30 / _pitch;
        if (missionNamespace getVariable ["acme_cart_debug", false]) then {
            if (isNil "acme_cartSound_log") then {acme_cartSound_log = []};
            acme_cartSound_log pushBack [_now, _speed, _volume, _pitch, _hard, _raw];
            acme_cartSound_grains = (missionNamespace getVariable ["acme_cartSound_grains", 0]) + 1;
        };
    };
    // (silent: the next grain starts at once when it rolls again, fading in over its own fade)
    if (_volume <= 0) then {_nextAt = 0;};
    _cart setVariable ["acme_cartSound", [_axle, _at, _speed, _nextAt, _grain, _hard, _lookedAt]];
    if (missionNamespace getVariable ["acme_cart_debug", false]) then {
        _cart setVariable ["acme_cartSound_dbg", [_now, _raw, _speed, _volume, _pitch, _hard, _rolling]];
    };
} forEach ((missionNamespace getVariable ["acme_cartSound_near", []]) select {!isNull _x});
