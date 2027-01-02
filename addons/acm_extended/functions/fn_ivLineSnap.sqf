/* v1.4.1.2: a hung bag's line snapped (a held bag or an IV stand/550 cord bag pulled out of the line's reach;
 * fn_hangBagTick.sqf, fn_ivStandServer.sqf). What comes out depends on the IV the line runs into (mavis 2026-12-14):
 *   field IV (a second catheter seated through the primary IV's saline lock): only that external set comes out (the
 *     field catheter, its dressing, extension and tubing). The access IV, its saline lock and base dressing stay in.
 *   plain IV: the whole IV catheter setup comes out and the access is lost, as on a manual catheter pull.
 *   IO: nothing more than before (the line only pulls free).
 * Deterministic. The bags on that site go as on the matching manual step: disconnected at the site (field IV), or
 * off with the catheter (plain IV, leftover fluid to the receiver as on a pull).
 * Modes (_this select 0):
 *   ["peek", patient, part, line]                    -> 0 nothing comes out, 1 field IV only, 2 whole IV. Read only.
 *   ["send", patient, part, line, receiver]          -> peek, and if something comes out ask the patient's owner to
 *                                                       do it. Returns the line for the player ("IV line snapped...").
 *   ["snap", patient, part, line, receiver, epoch]   -> patient owner only (via ACME_fnc_ownerDispatch "ivLineSnap").
 * line = [site index, isIV, bag UID], as in ACME_hang_Line or an IV stand's bound line.
 * Only runs on a snap: no per-frame cost, one owner event per snapped line. */
params [["_mode","peek",[""]],["_patient",objNull,[objNull]],["_part","",[""]],["_line",[],[[]]],
    ["_receiver",objNull,[objNull]],["_epoch",-1,[0]]];
private _texts = ["IV line pulled free.", "IV line snapped. The field IV pulled out; the access IV stayed in.",
    "IV line snapped. The IV catheter pulled out."];
if (_mode == "send") exitWith {
    private _kind = ["peek",_patient,_part,_line] call ACME_fnc_ivLineSnap;
    if (_kind > 0) then {
        [_patient,"ivLineSnap",[_part,_line,_receiver,[_patient] call ACME_fnc_clinicalEpoch]] call ACME_fnc_ownerDispatch;
    };
    _texts select _kind
};
if (isNull _patient || {count _line < 2}) exitWith {0};
// Loading him into a vehicle never pulls the IV: the bag comes down, as it does from an IV stand.
if (!isNull ([_patient] call ACME_fnc_patientVehicle)) exitWith {0};
_part = toLowerANSI _part;
_line params [["_site",-1,[0]],["_iv",true,[true]]];
if (!_iv || {!(_site in [0,1,2])}) exitWith {0};
private _partIdx = ["head","body","leftarm","rightarm","leftleg","rightleg"] find _part;
if (_partIdx < 0) exitWith {0};
if ((((_patient getVariable ["ACM_circulation_IV_Placement",[]]) param [_partIdx,[]]) param [_site,0]) == 0) exitWith {0};
// The line must still run into this site. A second line on the same IV that snaps after the first did nothing more.
if (([_patient,_part,_line] call ACME_fnc_ivRunningBag) isEqualTo []) exitWith {0};
private _pij = _part == "head" && {_site == 2};
private _pijUid = if (_pij) then {([_patient] call ACME_fnc_pijLine) param [0,""]} else {""};
if (_pij && {_pijUid == "" || {(_line param [2,""]) == ""}}) exitWith {0};
private _marks = +(_patient getVariable ["ACME_IV_Marks",[]]);
private _mi = _marks findIf {
    (_x param [4,""]) == "hub"
        && {!_pij || {(_x param [14,""]) == _pijUid}}
        && {(if (toLowerANSI (_x param [0,""]) == "ej") then {"head"} else {toLowerANSI (_x param [0,""])}) == _part}
        && {([_x param [10,""]] call ACME_fnc_ivSiteIndex) == _site}
};
private _row = if (_mi >= 0) then {+(_marks select _mi)} else {[]};
private _state = +(_row param [15,[false,false,false,false]]);
private _kind = [2,1] select ((_state param [5,0]) > 0);
if (_mode != "snap") exitWith {_kind};
if (!local _patient || {_epoch >= 0 && {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)}}) exitWith {0};
private _who = [_receiver,_patient] select (isNull _receiver);
// The same field-IV breakaway as an EJ leaves the primary hub and lock
// intact. Only a full primary pull retires the peripheral IJ itself.
if (_pij && {_kind == 2}) exitWith {
    [0,2] select ([_patient,_who,_epoch,_pijUid,_line select 2] call ACME_fnc_pijRemove)
};
private _raw = _row param [0,_part];
isNil {
    [_patient,_part,_site] call ACME_fnc_ivAccessoryUnplug;
    if (_kind == 1) then {
        // the same end state as removing the field catheter by hand (fn_ivFieldTransition "removeSecondary")
        _state = [_state,"removeSecondary"] call ACME_fnc_ivFieldTransition;
        _row set [15,_state];
        _row set [16,[]];
        if (count _row > 17) then {_row set [17,""];};
        _marks set [_mi,_row];
        _patient setVariable ["ACME_IV_Marks",_marks,true];
        _patient setVariable ["ACME_IV_MarkVer",(_patient getVariable ["ACME_IV_MarkVer",0])+1,true];
    } else {
        // the same as a manual catheter pull (fn_ivCatheterPull.sqf), without the reach checks of a hand on the hub
        [_who,_patient,_part,0,true,_site,_epoch] call ACM_circulation_fnc_setIVLocal;
        if (_mi >= 0) then {
            private _sig = [_raw,_row select 1,_row select 2,_row select 3,_row select 10,_row select 7];
            [_patient,"remove",[_sig,format ["\acm_extended\ui\holes\hole%1_ca.paa",1+floor random 8]],_epoch] call ACME_fnc_ivMarkCommit;
        };
        _patient setVariable [format ["ACME_ivCompromised_%1_%2",_part,_site],nil,true];
    };
};
[_patient,"activity",["IV pulled out by a snapped line, %1","Field IV pulled out by a snapped line, %1"] select (_kind == 1),
    [[_raw,_row param [10,_site]] call ACME_fnc_ivLogSite]] call ace_medical_treatment_fnc_addToLog;
_kind
