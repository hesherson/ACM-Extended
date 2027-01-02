/* One peripheral catheter. Head IV sites 0/1 are left/right EJ. Site 2
   belongs to the selected IJ side. Read only when the native cell, physical
   generation and owner-published record all agree. */
params [["_patient",objNull,[objNull]]];
if (isNull _patient) exitWith {[]};
private _line = _patient getVariable ["ACME_pijLine",[]];
if !(_line isEqualType [] && {count _line == 5}) exitWith {[]};
_line params ["_uid","_side","_gauge","_epoch","_id"];
if !(_uid isEqualType "" && {_uid != ""} && {_side in ["left","right"]}
    && {_gauge in [14,16,18,20]} && {_epoch isEqualTo ([_patient] call ACME_fnc_clinicalEpoch)}) exitWith {[]};
private _type = [2,1,5,6] select ([14,16,18,20] find _gauge);
private _head = (_patient getVariable ["ACM_circulation_IV_Placement",[]]) param [0,[]];
if ((_head param [2,0]) isNotEqualTo _type) exitWith {[]};
private _generation = (_patient getVariable ["ACME_medicationLineGenerations",createHashMap]) getOrDefault ["head:2",0];
if (_generation <= 0 || {_id isNotEqualTo [2,_generation,_type]}) exitWith {[]};
+_line
