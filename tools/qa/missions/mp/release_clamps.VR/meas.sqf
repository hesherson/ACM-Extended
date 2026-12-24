// Release clamps check (v1.4.1.2 C1 fix, fn_menuPos.sqf): where THIS machine puts the docked Talon's ACE main node
// (the node that holds "Release clamps and lift Talon"), against the middle of the litter (the mean of its four
// handles), in the litter's own axes. along = toward the head end (+) / the foot end (-); aside; up.
// Also what the old formula (over the casualty's spine3) gives, for comparison.
// MEAS|role|tag|along|aside|up|oldAlong|node model pos|lift offered here|patient|holder
MPS_meas = {
    params ["_o", "_tag"];
    if (isNull _o) exitWith {(format ["MEAS|%1|%2|null litter", profileName, _tag]) call MPS_log};
    private _cls = typeOf _o;
    private _tree = ace_interact_menu_ActNamespace getOrDefault [_cls, []];
    if (_tree isEqualTo []) then {[_o] call ace_interact_menu_fnc_compileMenu; _tree = ace_interact_menu_ActNamespace getOrDefault [_cls, []]};
    private _i = _tree findIf {((_x select 0) select 0) == "ACE_MainActions"};
    if (_i < 0) exitWith {(format ["MEAS|%1|%2|no main node on %3", profileName, _tag, _cls]) call MPS_log};
    (_tree select _i) params ["_act", "_kids"];
    private _target = _o; private _player = player; private _actionParams = _act select 6;
    private _pc = _act select 7;
    private _p = if (_pc isEqualType {}) then {call _pc} else {if (_pc isEqualType "") then {_o selectionPosition _pc} else {_pc}};
    private _hs = (getArray (configOf _o >> "acmeLitterHandles")) apply {_o selectionPosition [_x, "Memory"]};
    _hs params ["_hl", "_hr", "_fl", "_fr"];
    private _head = (_hl vectorAdd _hr) vectorMultiply 0.5; private _foot = (_fl vectorAdd _fr) vectorMultiply 0.5;
    private _mid = (_head vectorAdd _foot) vectorMultiply 0.5;
    private _ax = _head vectorDiff _foot; _ax set [2, 0]; _ax = vectorNormalized _ax;
    private _sd = [_ax select 1, -(_ax select 0), 0];
    private _d = _p vectorDiff _mid;
    private _pat = _o getVariable ["acme_sked_patient", objNull];
    private _old = if (isNull _pat) then {"-"} else {
        private _ch = _o worldToModelVisual (_pat modelToWorldVisual (_pat selectionPosition "spine3"));
        ((_ch vectorDiff _mid) vectorDotProduct _ax) toFixed 3};
    private _lift = (_kids findIf {((_x select 0) select 0) == "acme_talon_cartLift"}) >= 0;
    (format ["MEAS|%1|%2|%3|%4|%5|%6|%7|%8|%9|%10", profileName, _tag, (_d vectorDotProduct _ax) toFixed 3, (_d vectorDotProduct _sd) toFixed 3,
        (_d select 2) toFixed 3, _old, _p apply {_x toFixed 3}, _lift, name _pat, typeOf ([_o] call acme_sked_fnc_holder)]) call MPS_log;
};
"MPS_measReq" addPublicVariableEventHandler {params ["", "_v"]; _v params ["_n", "_o", "_tag"]; [_o, _tag] spawn MPS_meas};
