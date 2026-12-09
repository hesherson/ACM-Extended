// Upper-arm geometry provides shoulder and elbow positions but no stable memory
// attachment. Express the cuff frame directly in its animated parent's space.
params ["_frame","_patient"];
private _update = {
    params ["_frame","_patient","_previous"];
    private _shoulder = _patient selectionPosition "rightarm";
    private _arm = (_patient selectionPosition "rightforearm") vectorDiff _shoulder;
    private _at = _shoulder vectorAdd (_arm vectorMultiply 0.48);
    private _along = vectorNormalized _arm;
    private _outside = _shoulder vectorDiff (_patient selectionPosition "leftarm");
    private _up = vectorNormalized (_along vectorCrossProduct _outside);
    if (vectorMagnitude _up < 0.01) then {
        _up = vectorNormalized (_along vectorCrossProduct ((_patient selectionPosition "neck") vectorDiff (_patient selectionPosition "pelvis")));
    };
    if (_previous isEqualTo [] || {_at distance (_previous select 0) > 0.002} || {_along vectorDotProduct (_previous select 1) < 0.9995} || {_up vectorDotProduct (_previous select 2) < 0.9995}) then {
        _frame attachTo [_patient,_at];
        _frame setVectorDirAndUp [_along,_up];
        _previous resize 3;
        _previous set [0,_at];
        _previous set [1,_along];
        _previous set [2,_up];
    };
};
private _previous = [];
[_frame,_patient,_previous] call _update;
[{
    params ["_args","_handle"];
    _args params ["_frame","_patient","_previous","_update"];
    if (isNull _frame || {isNull _patient}) exitWith {[_handle] call CBA_fnc_removePerFrameHandler};
    [_frame,_patient,_previous] call _update;
},0,[_frame,_patient,_previous,_update]] call CBA_fnc_addPerFrameHandler;
