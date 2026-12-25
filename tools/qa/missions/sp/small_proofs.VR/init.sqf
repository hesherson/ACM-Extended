// Small things that once failed without a word (single player): each one is played with the real functions.
// Every line in the RPT starts with "SMA|". The last line is "SMA|DONE|passes|fails".
SMA_log = {diag_log text ("SMA|" + _this)};
SMA_pass = 0; SMA_fail = 0;
SMA_case = {
    params ["_name", "_ok", "_text"];
    if (_ok) then {SMA_pass = SMA_pass + 1} else {SMA_fail = SMA_fail + 1};
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _name, _text]) call SMA_log;
};
[] spawn {
    waitUntil {sleep 0.1; !isNull player && {time > 3}};
    player allowDamage false;

    // 1. The pain of an infection builds up to the ceiling of its stage. It stood still at a few percent.
    ACM_infection_infectionEnabled = true;
    {
        _x params ["_stage", "_ceiling"];
        private _u = (createGroup civilian) createUnit ["B_Soldier_F", player modelToWorld [3 * _stage, 6, 0], [], 0, "NONE"];
        _u disableAI "ALL";
        sleep 1;
        _u setVariable ["ace_medical_bandagedWounds", createHashMapFromArray [["leftarm", [[20, 1, 0, 0.2]]]], true];
        for "_i" from 1 to _stage do {[_u, _i] call ACM_infection_fnc_applyInfectionStage;};
        private _curve = [];
        for "_i" from 1 to 14 do {
            // (one of these every 30 s in play)
            _u setVariable ["ACM_infection_Infection_NextCheck", 0, true];
            [_u] call ACM_infection_fnc_handleInfectionPFH;
            _curve pushBack ((_u getVariable ["ace_medical_pain", 0]) toFixed 2);
            sleep 0.05;
        };
        private _pain = _u getVariable ["ace_medical_pain", 0];
        [format ["infection stage %1 hurts up to %2", _stage, _ceiling], abs (_pain - _ceiling) < 0.03, format ["stage %1, pain %2", _u getVariable ["ACM_infection_Infection_Stage", -1], _curve joinString " "]] call SMA_case;
        deleteVehicle _u;
    } forEach [[1, 0.3], [2, 0.5], [3, 0.7]];

    // 2. A light on the weapon stands once in the light menu. It stood there twice.
    player addWeapon "arifle_MX_F";
    private _fits = compatibleItems "arifle_MX_F";
    private _lights = _fits select {getText (configFile >> "CfgWeapons" >> _x >> "ACE_Flashlight_Colour") != ""};
    if (_lights isEqualTo []) then {
        "no light of this mod set that fits the rifle has a colour for ACE: nothing to count" call SMA_log;
    } else {
        player addPrimaryWeaponItem (_lights select 0);
        player addItem "ACE_Flashlight_XL50";
        sleep 0.5;
        private _list = ([objNull, player] call ace_map_fnc_compileFlashlightMenu) + ([] call ACME_fnc_lightExtras);
        private _names = _list apply {private _n = (_x select 0) select 0; if ((_n find "ACME_light_") == 0) then {_n select [11]} else {_n}};
        ["a light on the weapon is listed once", ({_x == (_lights select 0)} count _names) == 1, str _names] call SMA_case;
    };
    (format ["DONE|%1|%2", SMA_pass, SMA_fail]) call SMA_log;
};
