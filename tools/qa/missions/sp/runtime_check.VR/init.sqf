disableUserInput true;
acmepass_log = {diag_log text ("ACMEPASS|" + _this)};
[] spawn {
    waitUntil {time > 3};
    sleep 3;
    ("START") call acmepass_log;
    private _grp = createGroup west;
    private _pat = _grp createUnit ["B_Soldier_F", (player modelToWorld [0,1.2,0]), [], 0, "CAN_COLLIDE"];
    _pat disableAI "ALL";
    sleep 1;
    [_pat, true, 600, true] call ace_medical_fnc_setUnconscious;
    sleep 4;
    // A. capillary refill through ACE's treatment entry
    player setVariable ["ACME_capillaryPose", [], false];
    private _ok = [player, _pat, "leftarm", "CheckBloodPressure"] call ace_medical_treatment_fnc_canTreat;
    ("CAP_CANTREAT|" + str _ok) call acmepass_log;
    private _started = [player, _pat, "leftarm", "CheckBloodPressure"] call ace_medical_treatment_fnc_treatment;
    ("CAP_STARTED|" + str _started) call acmepass_log;
    sleep 1;
    ("CAP_POSE_DURING|" + str (player getVariable ["ACME_capillaryPose", "nil"]) + "|anim=" + animationState player) call acmepass_log;
    sleep 8;
    ("CAP_POSE_AFTER|" + str (player getVariable ["ACME_capillaryPose", "nil"])) call acmepass_log;
    ("CAP_LOG|" + str (_pat getVariable ["ace_medical_log_quick_view", []])) call acmepass_log;
    // B. two uid-less bags on one arm get distinct identities
    private _bags = createHashMap;
    _bags set ["leftarm", [["Saline",500,1,0,true,-1,500],["Saline",250,1,0,true,-1,250]]];
    _bags set ["body", [["Saline",500,1,0,true,-1,500]]];
    _pat setVariable ["ACM_circulation_IV_Bags", _bags, true];
    sleep 6;
    private _now = _pat getVariable ["ACM_circulation_IV_Bags", createHashMap];
    {
        (format ["BAGS|%1|%2", _x, _y apply {[_x select 0, _x select 1, _x param [8, "<none>"]]}]) call acmepass_log;
    } forEach _now;
    ("DONE") call acmepass_log;
    sleep 1;
    endMission "END1";
};
