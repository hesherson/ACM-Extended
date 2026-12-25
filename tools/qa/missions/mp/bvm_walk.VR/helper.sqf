// The one who moves the litter. BWK_order = [number, role, thing, plan]; plan: ["go", action, seconds], ["turn", degrees, seconds],
// ["stand", seconds], ["drop"] lets go, ["take"] takes it up again, ["cpr"], ["cprStop"], ["aside"]. BWK_done tells which order is finished.
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join helper" call BWK_log;
disableUserInput true; player allowDamage false;
player setPosATL [3990, 3990, 0];
BWK_helperIn = player; publicVariable "BWK_helperIn";
BWH_dir = 0;
BWH_ask = {params ["_what", "_o"]; [player, _what, _o] call acme_sked_fnc_request; sleep 2.5};
BWH_take = {
    params ["_role", "_o"];
    switch (_role) do {
        case "cart": {
            private _back = getDir _o + 180;
            [(_o modelToWorldVisualWorld [0, -1.07, 0]) vectorAdd [0.6 * sin _back + 0.15, 0.6 * cos _back, 0], _back + 12] call BWK_to; sleep 0.8;
            ["cartPull", _o] call BWH_ask;
        };
        case "drag": {
            private _hp = [_o, "head"] call acme_sked_fnc_menuPos;
            private _sg = [-1, 1] select ((_hp select 1) > 0);
            [_o modelToWorldVisualWorld [_hp select 0, (_hp select 1) + 0.6 * _sg, 0], getDir _o + ([180, 0] select (_sg > 0)) + 180] call BWK_to; sleep 0.8;
            ["talonPickup", _o] call BWH_ask;
            player setDir (getDir player + 180);
        };
        case "side": {
            [_o, 0] call BWK_sideAt; sleep 0.8;
            ["takeSideL", _o] call BWH_ask;
            // both sides held: one of the two lifts it
            private _t = time;
            waitUntil {sleep 0.1; ({!isNull _x} count (_o getVariable ["acme_sked_bearers", []])) == 2 || {time - _t > 15}};
            ["lift", _o] call BWH_ask;
        };
    };
    BWH_dir = getDir player;
    (format ["helper has it %1 state %2 bearing %3", _role, !isNil {player getVariable "acme_drag_state"}, typeOf (player getVariable ["acme_sked_bearing", objNull])]) call BWK_log;
};
BWH_drop = {
    params ["_role", "_o"];
    player playActionNow "Stop"; sleep 0.3;
    if (_role == "side") then {[player, "setDown", _o] call acme_sked_fnc_request} else {
        if !(isNil {player getVariable "acme_drag_state"}) then {[player, true] call acme_sked_fnc_dragStop};
    };
};
private _last = 0;
while {true} do {
    waitUntil {sleep 0.05; !isNil "BWK_order" && {(BWK_order select 0) != _last}};
    BWK_order params ["_n", "_role", "_o", "_plan"];
    _last = _n;
    {
        _x params ["_kind", ["_a", 0], ["_s", 0]];
        private _t = time; private _next = 0;
        (format ["step|%1|%2|%3", _n, _forEachIndex, _x]) call BWK_log;
        switch (_kind) do {
            case "take": {[_role, _o] call BWH_take};
            case "drop": {[_role, _o] call BWH_drop};
            case "stand": {player playActionNow "Stop"; sleep _a};
            // compressions from the side the bagging medic is on
            case "cpr": {
                BWK_pair params ["_m", "_p"];
                (_p call BWK_axis) params ["_ax", "_hd", "_pv"];
                private _sd = [_ax select 1, -(_ax select 0), 0];
                if ((((getPosASL _m) vectorDiff _hd) vectorDotProduct _sd) < 0) then {_sd = _sd vectorMultiply -1};
                [((_hd vectorAdd _pv) vectorMultiply 0.5) vectorAdd (_sd vectorMultiply 1.2), ((_sd select 0) atan2 (_sd select 1)) + 180] call BWK_to; sleep 0.8;
                [player, _p] call ACM_circulation_fnc_beginCPR;
                [{(BWK_pair select 1) getVariable ["ACM_circulation_CPR_Medic", objNull] isEqualTo player}, 8] call BWK_wait;
                (format ["compressions %1, %2 m from him", animationState player, (player distance2D _m) toFixed 2]) call BWK_log;
            };
            // out of the way of whoever kneels at the head
            case "aside": {[player modelToWorldVisualWorld [2.5, 0, 0], getDir player] call BWK_to};
            case "cprStop": {player setVariable ["ACM_circulation_CPR_Loop", false]; player setVariable ["ACM_circulation_CPR_Cancel", true]};
            case "go": {
                private _from = getPosASL player;
                while {time - _t < _s} do {player setDir BWH_dir; if (time > _next) then {player playActionNow _a; _next = time + 0.4}; sleep 0.03};
                (format ["pace|%1|%2 m/s", _a, ((getPosASL player) distance2D _from) / _s toFixed 2]) call BWK_log;
            };
            case "turn": {
                private _from = BWH_dir;
                while {time - _t < _s} do {BWH_dir = _from + _a * ((time - _t) / _s); player setDir BWH_dir; if (time > _next) then {player playActionNow "WalkF"; _next = time + 0.4}; sleep 0.02};
                BWH_dir = _from + _a;
            };
        };
    } forEach _plan;
    player playActionNow "Stop";
    BWK_done = _n; publicVariable "BWK_done";
};
