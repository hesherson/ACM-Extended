// ACME torso zones (dev only): HitPart handler (CBA XEH, every machine). The engine raises it only on the machine
// where the shooter is local, with the exact point of impact. A torso impact is sent to the casualty's owner.
{
    _x params ["_target", "", "", ["_pos", [0, 0, 0]], "", ["_sel", []], "", "", "", "", ["_direct", true]];
    if (!isNull _target && {_direct} && {alive _target} && {_target isKindOf "CAManBase"}
        && {(missionNamespace getVariable ["ACME_tz_enabled", true])}
        && {(_target getVariable ["ACME_tz_hpFrame", -1]) != diag_frameNo}) then {
        // Limbs, head and neck are not torso places. Fire-geometry component names are lower case on the
        // vanilla man; compare case-blind.
        private _limb = (_sel findIf {
            private _s = toLowerANSI _x;
            (["arm", "hand", "leg", "foot", "head", "neck", "face"] findIf {(_s find _x) >= 0}) >= 0
        }) >= 0;
        if (!_limb) then {
            private _loc = [_target, _pos] call ACME_fnc_tzLocate;
            if (count _loc == 3 && {(_loc select 1) > -4} && {(_loc select 1) < 56}) then {
                _target setVariable ["ACME_tz_hpFrame", diag_frameNo];
                if (local _target) then {
                    ([_target] + _loc) call ACME_fnc_tzHitPartRecv;
                } else {
                    ["ACME_tz_hitPart", [_target] + _loc, _target] call CBA_fnc_targetEvent;
                };
            };
        };
    };
} forEach _this;
