/* B452: "Give Drawn Syringe" on the casualty: the body map with the medic's own drawn syringes, the last chosen one in front.
   A drawn syringe was given through the drawing window first, and from there to the body map.
   [casualty, body part] call ACME_fnc_skOpenGive -> true when it opens */
params [["_patient",objNull,[objNull]],["_bodyPart","",[""]]];
private _medic = call ACME_fnc_controlledProvider;
if (isNull _medic || {isNull _patient}) exitWith {false};
private _store = [_medic] call ACME_fnc_skStoreEnsureIds;
private _idx = if (_store isEqualTo []) then {-1} else {[_store] call ACME_fnc_skSelectedIndex};
if (_idx < 0) exitWith {
    ["You have no drawn syringe.",2,_medic,13] call ace_common_fnc_displayTextStructured;
    false
};
private _row = _store select _idx;
private _size = _row param [1,10,[0]];
if !(_size in [1,3,5,10]) then {_size = 10;};
// (as from the self menu, fn_skOpenStoredSyringe.sqf: this one is what opens the body map instead of the drawing page)
uiNamespace setVariable ["ACME_SK_OpenCarouselId",_row param [11,"",[""]]];
ACME_infusion_pendingContext = nil;
[_size,_patient,_bodyPart] call ACME_fnc_skOpenDraw;
true
