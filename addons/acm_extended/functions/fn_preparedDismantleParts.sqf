/* B443: the parts a prepared IV set returns when it is dismantled, or [] when it may not be.
 * Only a set built fresh by this medic and never on a patient qualifies: a single spiked bag ("set:") or a Y set
 * ("yset:") with no casualty tie, no used-bag leg, no fresh donor blood and no medication mixed in. Its parts are
 * the IV line or Y tubing plus every bag, exactly what the build took, and a LifeWarmer Quantum fitted since. Blood that
 * has expired on the line comes back spoiled: taking a set apart never makes it good again. */
params [["_set",[],[[]]],["_med",[],[[]]]];
_set params [["_id",""],["_bloodClass",""],["_bloodAction",""],["_salineClass",""],["_salineAction",""],["_tied",""],
    ["_label",""],["_cold",false],["_kind",""],["_bloodExactVol",0],["_salineExactVol",0]];
if !(_id isEqualType "" && {_kind isEqualType ""} && {_tied isEqualType ""}) exitWith {[]};
if !(_kind in ["yset","blood","saline","premixed"]) exitWith {[]};
if ((_id find "set:") != 0 && {(_id find "yset:") != 0}) exitWith {[]};
if (_tied != "" || {_med isNotEqualTo []}) exitWith {[]};
if (!(_bloodExactVol isEqualType 0) || {!(_salineExactVol isEqualType 0)} || {_bloodExactVol > 0} || {_salineExactVol > 0}) exitWith {[]};
if (_bloodAction isEqualType "" && {(_bloodAction find "FreshBloodBag_") == 0}) exitWith {[]};
private _parts = [["ACME_IVLine","ACME_YTubing"] select (_kind == "yset"), _bloodClass];
if (_kind == "yset") then {_parts pushBack _salineClass;};
if ([_set,"prepared","expired"] call ACME_fnc_bloodUseRow) then {_parts set [1,[_bloodClass] call ACME_fnc_bloodSpoiledClass];};
if ((_set param [14,""]) isNotEqualTo "") then {_parts pushBack "ACME_BloodWarmer";};
if ((_parts findIf {!(_x isEqualType "") || {_x == ""}}) >= 0) exitWith {[]};
_parts
