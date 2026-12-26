// B443b: every player answers each look the actor asks for (MPS_look = [n, from ASL, to ASL, caption, units]):
// a still from that place by its own camera (<role>_<n>.png), and what this machine knows of each casualty (VIS line):
// clothes, model, face, hidden, where his head is drawn against where he is, and whether a ray from the camera
// to his chest meets him (if he is drawn, it does).
MPL_role = profileName;
MPL_last = -1;
MPL_vis = {
    params ["_n", "_cap", "_u", "_from"];
    if (isNull _u) exitWith {(format ["VIS|%1|%2|%3|null", MPL_role, _n, _cap]) call MPS_log;};
    private _at = getPosWorldVisual _u;
    private _head = _u modelToWorldVisualWorld (_u selectionPosition ["head", "HitPoints"]);
    private _chest = _u modelToWorldVisualWorld (_u selectionPosition ["spine3", "HitPoints"]);
    private _hits = (lineIntersectsSurfaces [_from, _chest vectorAdd ((_chest vectorDiff _from) vectorMultiply 0.05), objNull, objNull, true, 6, "VIEW", "FIRE"]) apply {
        private _o = _x select 2; private _p = _x select 3;
        if (_o isEqualTo _u || {_p isEqualTo _u}) then {"HIM"} else {typeOf _o}};
    private _lit = _u getVariable ["acme_sked_litter", objNull];
    private _pel = if (isNull _lit) then {"-"} else {
        private _q = _lit worldToModelVisual (_u modelToWorldVisual (_u selectionPosition ["pelvis", "HitPoints"]));
        format ["%1/%2", ((_q select 2) - getNumber (configOf _lit >> "acmeLitterBedHeight")) toFixed 2, (_q select 0) toFixed 2]};
    (format ["PEL|%1|%2|%3|%4|pelvis over bed/aside %5", MPL_role, _n, _cap, name _u, _pel]) call MPS_log;
    (format ["VIS|%1|%2|%3|%4|uni %5|vest %6|model %7|face %8|hidden %9|sim %10|on %11|anim %12|head-at %13|chest-at %14|ray %15|tex %16|local %17|alive %18",
        MPL_role, _n, _cap, name _u, uniform _u, vest _u, (getModelInfo _u) select 0, face _u, isObjectHidden _u, simulationEnabled _u,
        typeOf attachedTo _u, animationState _u, (_head distance _at) toFixed 2, (_chest distance _at) toFixed 2, _hits,
        getObjectTextures _u, local _u, alive _u]) call MPS_log;
};
addMissionEventHandler ["EachFrame", {
    private _l = missionNamespace getVariable ["MPS_look", []];
    if (_l isEqualTo [] || {(_l select 0) == MPL_last}) exitWith {};
    MPL_last = _l select 0;
    _l spawn {
        params ["_n", "_from", "_to", "_cap", "_units"];
        private _c = "camera" camCreate ASLToAGL _from;
        _c camSetFov 0.6; _c cameraEffect ["internal", "back"];
        _c camSetTarget ASLToAGL _to; _c camCommit 0;
        sleep 1;
        {[_n, _cap, _x, _from] call MPL_vis} forEach _units;
        screenshot format ["%1_%2.png", MPL_role, _n];
        sleep 0.4;
        _c cameraEffect ["terminate", "back"]; camDestroy _c;
        if (!isNil "MPW_cam") then {MPW_cam cameraEffect ["internal", "back"];};
    };
}];
