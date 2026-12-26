#include "..\script_component.hpp"
/*
 * Author: ACME
 * A sealed vehicle that took gas in through a door becomes clean again in clean air (B452). (SERVER)
 *
 * Such a vehicle was contaminated for the rest of the mission: it never kept gas out again. The server looks at the
 * contaminated vehicles every 30 s. One that has stood or driven outside every gas zone for
 * ACME_cbrn_vehicleAirOutMinutes (5) without a break is clean again and keeps the next gas out. Back in a zone, the
 * count starts again. 0 keeps a vehicle contaminated for the whole mission, as before.
 * Cost: one look at each vehicle's flag every 30 s on the server, one sent value when a vehicle becomes clean.
 *
 * Arguments:
 * None
 *
 * Return Value:
 * None
 *
 * Example:
 * [] call ACM_CBRN_fnc_vehicleAirOut;
 *
 * Public: No
 */

if (!isServer) exitWith {};
private _minutes = missionNamespace getVariable ["ACME_cbrn_vehicleAirOutMinutes", 5];
if (_minutes <= 0) exitWith {};
private _dirty = vehicles select {_x getVariable [QGVAR(Vehicle_Contaminated_State), false]};
if (_dirty isEqualTo []) exitWith {};
private _zones = [];
{
    private _list = missionNamespace getVariable [format ["ACM_CBRN_%1_HazardZones", toLower _x], createHashMap];
    {_zones pushBack ((_list get _x) select 1);} forEach (keys _list);
} forEach GVAR(HazardType_Array);
{
    private _vehicle = _x;
    // (the count is the server's own and is not sent)
    private _since = _vehicle getVariable [QGVAR(Vehicle_CleanAirSince), -1];
    if ((_zones findIf {_vehicle inArea _x}) >= 0) then {
        if (_since >= 0) then {_vehicle setVariable [QGVAR(Vehicle_CleanAirSince), -1];};
    } else {
        if (_since < 0) then {
            _vehicle setVariable [QGVAR(Vehicle_CleanAirSince), CBA_missionTime];
        } else {
            if (CBA_missionTime - _since >= _minutes * 60) then {
                _vehicle setVariable [QGVAR(Vehicle_Contaminated_State), false, true];
                // (nobody was inside to say that the gas had ended: without this the next door would contaminate it again)
                if (_vehicle getVariable [QGVAR(Vehicle_Exposed_State), false]) then {
                    _vehicle setVariable [QGVAR(Vehicle_Exposed_State), false, true];
                };
                _vehicle setVariable [QGVAR(Vehicle_CleanAirSince), -1];
            };
        };
    };
} forEach _dirty;
