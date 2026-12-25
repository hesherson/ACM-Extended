/* The hemoglobin behind the SpHb tile, in g/dL to 0.1. The same dilution that the oxygen delivery uses (fn_oxygenDelivery.sqf
 * in acm_extended, keep both in step): fluid without cells thins the blood, bleeding alone does not. Reads only, never writes.
 * _this is [_unit]. */
params ["_u"];
private _blood = _u getVariable ["ACM_circulation_Blood_Volume", 6];
private _saline = (_u getVariable ["ACM_circulation_Saline_Volume", 0]) max 0;
private _plasma = (_u getVariable ["ACM_circulation_Plasma_Volume", 0]) max 0;
// Saline leaves the vessels with the time, so part of it does not thin the blood any more.
private _anchor = _u getVariable ["ACME_do2_dilution", []];
if (count _anchor != 3) then {_anchor = [_saline, _saline, CBA_missionTime];};
_anchor params ["_thin", "_was", "_at"];
_thin = _thin * (2 ^ (-((CBA_missionTime - _at) max 0) / ((missionNamespace getVariable ["ACME_do2_crystalloidHalfLife", 1200]) max 1)));
if (_was > 0 && {_saline < _was}) then {_thin = _thin * _saline / _was;};
_thin = ((_thin + ((_saline - _was) max 0)) max 0) min _saline;
(round (145 * ((_blood / ((_blood + _thin + _plasma) max 0.1)) min 1))) / 10
