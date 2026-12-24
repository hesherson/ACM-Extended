// B443b: the third player. In at the start, out when the actor logs JIPGO, back in (join in progress); answers looks.
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player}};
(format ["join helper jip %1", didJIP]) call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4024, 3988, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_helperIn = player; publicVariable "MPX_helperIn";
MPX_helperJip = player; publicVariable "MPX_helperJip";
// (B443c: where each casualty's pelvis is drawn here, twice a second for the first 90 s)
[] spawn {
    private _t = time;
    while {time - _t < 90} do {
        {
            private _u = missionNamespace getVariable [_x, objNull];
            private _lit = if (isNull _u) then {objNull} else {_u getVariable ["acme_sked_litter", objNull]};
            if (!isNull _lit) then {
                private _q = _lit worldToModelVisual (_u modelToWorldVisual (_u selectionPosition ["pelvis", "HitPoints"]));
                (format ["HPEL|%1|%2|%3|%4|on %5", (time - _t) toFixed 2, _x, ((_q select 2) - getNumber (configOf _lit >> "acmeLitterBedHeight")) toFixed 2, (_q select 0) toFixed 2, typeOf attachedTo _u]) call MPS_log;
            };
        } forEach ["MPX_pat", "MPX_pat2", "MPX_pat3"];
        sleep 0.5;
    };
};
