// Menus test (single player). It opens every dialog, walks every ACE menu and turns every setting.
// Every line in the RPT starts with "MNU|". The last line is "MNU|DONE|passes|fails".
[] spawn {
    disableSerialization;
    waitUntil {sleep 0.1; !isNull player && {time > 3}};
    sleep 3;
    // A doctor, or every window that needs training is refused, as it should be for a rifleman.
    player setVariable ["ace_medical_medicClass", 2, true];
    call compile preprocessFileLineNumbers "lib.sqf";
    call compile preprocessFileLineNumbers "rows.sqf";
    call compile preprocessFileLineNumbers "dialogs.sqf";
    call compile preprocessFileLineNumbers "tree.sqf";
    call compile preprocessFileLineNumbers "block.sqf";
    // The test must end even if a block hangs: this second script writes the DONE line on its own.
    private _limit = 60 + 480 * count MNU_blocks;
    MNU_over = false;
    MNU_doneSent = false;
    [_limit] spawn {
        params ["_limit"];
        private _t = diag_tickTime;
        waitUntil {sleep 1; MNU_over || {diag_tickTime - _t > _limit}};
        if (!MNU_over) then {["whole test ends in time", false, format ["still at '%1' after %2 s", MNU_ctx, _limit]] call MNU_check};
        call MNU_done;
    };
    // A sign of life every 20 s. The runner stops a run whose RPT stands still for 120 s.
    [] spawn {
        while {!MNU_over} do {
            sleep 20;
            (format ["alive at %1 s, %2 fps, now: %3", round diag_tickTime, round diag_fps, MNU_ctx]) call MNU_info;
        };
    };
    (format ["start, blocks %1, ACE %2, game %3", MNU_blocks, getText (configFile >> "CfgPatches" >> "ace_main" >> "versionStr"), productVersion param [2, 0]]) call MNU_info;
    ["the treatment check in use is this mod's own", "ACM_core_treatmentRecords" in str ace_medical_treatment_fnc_canTreat, ""] call MNU_check;
    call MNU_selfTest;
    {
        private _letter = _x;
        private _file = format ["blk%1.sqf", _letter];
        if (fileExists _file) then {
            [_letter, compile preprocessFileLineNumbers _file, 450] call MNU_runBlock;
        } else {
            [format ["block %1", _letter], "no file " + _file] call MNU_skip;
        };
    } forEach MNU_blocks;
    MNU_over = true;
    call MNU_done;
};
