// Used only by the local point selector. Commit validation stays on the server.
params ["_actor","_source","_dest"];
if (isNull _dest || {_source == _dest}) exitWith {"Aim at an empty cot, litter or vehicle"};
if (_actor distance _source > 8) exitWith {"Stay within 8 m of the patient"};
private _bed = [_dest] call acme_sked_fnc_isFieldCot || {_dest isKindOf "ACME_SKED_Open"};
if (!_bed && {!(_dest isKindOf "AllVehicles") || {_dest isKindOf "CAManBase"}}) exitWith {"Aim at an empty cot, litter or vehicle"};
if (!_bed && {!isNull attachedTo _source}) exitWith {"Release clamps and set the Talon down first"};
if (_bed && {_source distance _dest > 8}) exitWith {"Destination must be within 8 m of the patient"};
if (_bed) exitWith {
    if (_actor distance _dest > 3.5) then {"Move within 3.5 m of the cot or litter"} else {"Choose a free cot or deployed litter"}
};
if !([_source,_dest] call acme_sked_fnc_vehicleReach) exitWith {"Bring the patient closer to the vehicle"};
if !([_actor,_dest] call acme_sked_fnc_vehicleReach) exitWith {"Move closer to the vehicle"};
if (abs speed _dest >= 4) exitWith {"Wait for the vehicle to stop"};
"No available seat or cabin space"
