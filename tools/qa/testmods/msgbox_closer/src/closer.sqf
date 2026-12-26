// preStart: report every display that opens on top of the main menu and close message boxes (test runs only)
[] spawn {
    private _seen = [];
    private _t0 = diag_tickTime;
    while {diag_tickTime - _t0 < 900} do {
        {
            private _d = _x;
            private _id = ctrlIDD _d;
            if !(_id in _seen) then {
                _seen pushBack _id;
                diag_log text format ["TS10FIX|display %1|%2", _id, ((allControls _d) apply {ctrlText _x}) select {_x != ""}];
            };
        } forEach allDisplays;
        private _m = uiNamespace getVariable ["RscMsgBox", displayNull];
        if (!isNull _m) then {diag_log text "TS10FIX|closing RscMsgBox"; _m closeDisplay 1;};
        uiSleep 0.25;
    };
};
