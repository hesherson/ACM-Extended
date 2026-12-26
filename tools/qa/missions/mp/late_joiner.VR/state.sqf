// Where a machine draws each casualty (pelvis and head, in the world) and in which pose. The actor asks everyone at once
// (MPX_say = [n, tag]); every machine, the server too, logs an ST line and answers in MPX_rep_<its name>.
MPL_sayN = 0;
addMissionEventHandler ["EachFrame", {
    private _s = missionNamespace getVariable ["MPX_say", [0, ""]];
    if ((_s select 0) <= MPL_sayN || {isNil "MPX_ps"}) exitWith {};
    MPL_sayN = _s select 0;
    private _seen = MPX_ps apply {
        private _u = _x;
        ["pelvis", "head"] apply {_u modelToWorldVisualWorld (_u selectionPosition [_x, "HitPoints"])} params ["_pel", "_head"];
        [_pel, _head, toLowerANSI animationState _u, lifeState _u, typeOf attachedTo _u, typeOf objectParent _u]
    };
    private _me = if (hasInterface) then {profileName} else {"server"};
    {
        _x params ["_pel", "_head", "_anim", "_life", "_on", "_in"];
        diag_log text format ["MPS|ST|%1|%2|%3|pelvis %4|head %5|%6|%7|on %8|in %9|camera %10 m", _me, _s select 1, _forEachIndex + 1, _pel apply {_x toFixed 2}, _head apply {_x toFixed 2}, _anim, _life, _on, _in,
            [round ((positionCameraToWorld [0, 0, 0]) distance (ASLToAGL _pel)), -1] select isDedicated];
    } forEach _seen;
    missionNamespace setVariable ["MPX_rep_" + _me, [MPL_sayN, _seen]];
    publicVariable ("MPX_rep_" + _me);
}];
