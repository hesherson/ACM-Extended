/*
 * B407: marks the units this machine owns that a player is near. ACME_fnc_sliceDue keeps those at the full
 * cadence; an AI casualty with no player within ACME_perf_hotRadius (default 50 m) is ticked at the cold cadence.
 * Called four times a second; each call looks at a quarter of the players, so each player is swept once a second.
 */
if !(missionNamespace getVariable ["ACME_perf_aiLod", true]) exitWith {};
// a client that owns nobody but its own player has nothing to mark
if (!isServer && {hasInterface} && {count (missionNamespace getVariable ["ACME_clinical_ownedUnits", []]) < 2}) exitWith {};
private _phase = ((missionNamespace getVariable ["ACME_slice_sweepPhase", 0]) + 1) % 4;
ACME_slice_sweepPhase = _phase;
private _radius = missionNamespace getVariable ["ACME_perf_hotRadius", 50];
private _until = CBA_missionTime + 3;
{
    if (_forEachIndex % 4 == _phase && {alive _x} && {!(_x isKindOf "HeadlessClient_F")}) then {
        {
            if (_x isKindOf "CAManBase") then {
                if (local _x) then {_x setVariable ["ACME_perf_hotUntil", _until];};
            } else {
                {if (local _x) then {_x setVariable ["ACME_perf_hotUntil", _until];};} forEach (crew _x);
            };
        } forEach (_x nearEntities [["CAManBase", "LandVehicle", "Air", "Ship"], _radius]);
    };
} forEach allPlayers;
