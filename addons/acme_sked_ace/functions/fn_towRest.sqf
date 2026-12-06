// Model-space position for the pickup action and reach check. The client
// follows the actual falling handle. The server uses the published drop.
params ["_body"];
private _handle = _body getVariable ["acme_sked_towHandle",objNull];
if (!isNull _handle) exitWith {_body worldToModelVisual (ASLToAGL getPosWorldVisual _handle)};
private _saved = _body getVariable ["acme_sked_towDrop",[]];
if (_saved isNotEqualTo []) exitWith {_saved select 0};
getArray (configOf _body >> "acmeTowRest")
