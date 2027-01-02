/* Assistance applies only to a visible, locked scan of this insertion site.
   A fresh slice also prevents stale guidance after a change of face or equipment. */
params ["_d","_site","_u","_v"];
private _lock = _d getVariable ["ACME_IV_USLock",[]];
if (count _lock != 5 || {!(_d getVariable ["ACME_IV_USReady",false])}) exitWith {[]};
_lock params ["_pu","_pv","_part","_face","_at"];
if (_part != (uiNamespace getVariable ["ACME_IV_BodyPart",""]) ||
    {_face != (uiNamespace getVariable ["ACME_IV_View",""])} ||
    {_at != _site} || {abs (_pv - _v) > 0.05} || {!([_d] call ACME_fnc_ivUSAllowed)}) exitWith {[]};
private _scan = [_pu,_pv] call ACME_fnc_ivUSScan;
if (_scan isEqualTo []) exitWith {[]};
_scan params ["_found","_span","_veins"];
// Project the puncture into the same coordinates as the scan. Limb strips
// run at a fixed U. Only the neck axis moves along the length of a vessel.
private _heading = if (_part == "ej") then {_scan select 15} else {0};
if (_site != _found || {abs (_u - _pu - (_v-_pv)*tan _heading) > 0.5 * _span}) exitWith {[]};
// The click has already validated skin, tier and side. The bevel can enter
// tissue away from the vein and cross it at the probe, even near a branch end.
// An empty B-mode slice is still a guided puncture with a possible miss.
if ((_d getVariable ["ACME_IV_USVariant",1]) == 2) exitWith {
    ["B",_pu,_pv,_span,_veins,_scan select 7,_scan select 8,_heading,(_scan select 3)+(_scan select 9)]
};
// The legacy assist has no movable tip and still requires a vein at entry.
private _entry = [_u,_v] call ACME_fnc_ivUSScan;
if (_entry isEqualTo [] || {(_entry select 0) != _site}) exitWith {[]};
private _entryIds = (_entry select 2) apply {_x select 5};
private _visible = _veins select {(_x select 5) in _entryIds};
if (_visible isEqualTo []) exitWith {[]};
["A",_pu,_pv,_span,_visible,_scan select 7,_scan select 8,_heading]
