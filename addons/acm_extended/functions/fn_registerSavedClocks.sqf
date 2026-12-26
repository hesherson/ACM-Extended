/*
 * A saved game keeps the mission's variables, but diag_tickTime is the age of the running Arma: after a restart it
 * begins again near 0, and everything that waited for a tick of the old Arma stood still until the new one was as old
 * (monitor leads, a new bag and mask, drag dust and sounds: possibly hours). Once, at start: when a save is loaded, all
 * of these are due at once. Nothing happens in a mission that is never saved, as on a server.
 */
if (!isNil "ACME_savedClocksEH") exitWith {};
ACME_savedClocksEH = addMissionEventHandler ["Loaded", {
    {missionNamespace setVariable [_x, 0];} forEach [
        "ACME_eqCableScanAt", "ACME_eqCableRetryAt", "ACME_bvmVisScanAt", "acme_cartSound_next", "acme_drag_dustNext",
        "acme_drag_soundNext", "ACME_coolerAutoStoreSuppressUntil"
    ];
    {
        private _entry = _x;
        if ((_entry param [9, 0]) > 0) then {_entry set [9, 0.01];};
        if (count _entry > 13) then {_entry set [13, 0];};
        private _cylinder = _entry param [3, objNull];
        if (!isNull _cylinder) then {_cylinder setVariable ["ACME_o2CheckAt", 0];};
    } forEach (values (missionNamespace getVariable ["ACME_bvmVisuals", createHashMap]));
    {if ((_x param [7, 0]) > 0) then {_x set [7, 0.01];};} forEach (values (missionNamespace getVariable ["ACME_nrbVisuals", createHashMap]));
    {_x setVariable ["acme_cartSound", nil];} forEach (entities "ACME_WheeledLitterCarrier");
    {
        private _unit = _x;
        {_unit setVariable [_x, nil];} forEach ["acme_drag_ontoAt", "acme_drag_gripSent", "ACME_hpmk_poseAt", "ACME_hpmk_poseAgain", "acme_sked_gearReturning", "ACME_bvmVisualSearch"];
    } forEach (allUnits + allDeadMen);
}];
