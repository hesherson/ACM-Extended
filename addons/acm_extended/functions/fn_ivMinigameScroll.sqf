// thread the catheter off the needle with the mouse wheel.
// call it as [_dir] call ACME_fnc_ivMinigameScroll, where _dir is 1 for up and -1 for down.
// The first forward notch commits the current tip position, including a miss.
// frames 07 to 11 are the catheter sliding forward off the needle, in twenty percent steps.
params [["_dir", 0]];
if (_dir == 0) exitWith { false };
private _site = uiNamespace getVariable ["ACME_IV_InsSite",""];
if (_site in ["usneck","uslimb"] && {_dir > 0} && {(uiNamespace getVariable ["ACME_IV_InsStage",""]) == "advance"}) then {
    private _d = uiNamespace getVariable ["ACME_IV_DLG",displayNull];
    private _guide = _d getVariable ["ACME_IV_USNeedle",[]];
    if (count _guide >= 5 && {uiNamespace getVariable ["ACME_IV_InsFunded",false]}) then {
        // Re-score now, so passing through a vein never latches an old hit.
        // Cancellation, a blocked path or an occupied slot returns no route.
        private _route = ["advance",_d,uiNamespace getVariable ["ACME_IV_InsProg",0],0] call ACME_fnc_ivUSNeedle;
        private _valid = if (_site == "uslimb") then {_route == "limb"} else {_route in ["ej","pij"]};
        if (_valid) then {
            private _selected = switch (_route) do {
                case "limb": {(_guide select 0) select 4};
                case "pij": {["pijmiss","pij"] select (uiNamespace getVariable ["ACME_IV_InsHit",false])};
                default {""};
            };
            uiNamespace setVariable ["ACME_IV_InsSite",_selected];
            uiNamespace setVariable ["ACME_IV_InsFrame",6];
            uiNamespace setVariable ["ACME_IV_InsStage","thread"];
            _d setVariable ["ACME_IV_USSeated",true];
        } else {
            // Give feedback only when threading is blocked. Keep the scan
            // free of site names and live aiming prompts.
            private _reason = _d getVariable ["ACME_IV_USAimText",""];
            if (_reason != "") then {(_d displayCtrl 86503) ctrlSetText _reason;};
        };
    };
};
if ((uiNamespace getVariable ["ACME_IV_InsStage", ""]) != "thread") exitWith { false };

private _f = uiNamespace getVariable ["ACME_IV_InsFrame", 6];
// scrolling back withdraws the catheter, but never past the seated needle.
_f = (_f + _dir) max 6 min 11;
if (_f == (uiNamespace getVariable ["ACME_IV_InsFrame", 6])) exitWith { true };
uiNamespace setVariable ["ACME_IV_InsFrame", _f];

private _cath = uiNamespace getVariable ["ACME_IV_CathCtrl", controlNull];
if (!isNull _cath) then {
    [_cath, ([(uiNamespace getVariable ["ACME_IV_InsGauge", 16]),
                        (uiNamespace getVariable ["ACME_IV_InsSuffix", ""]), _f] call ACME_fnc_ivCathTex)] call ACME_fnc_ivCathSetFrame;
};

private _dlg = uiNamespace getVariable ["ACME_IV_DLG", displayNull];
if (!isNull _dlg) then {
    if (_f >= 11) then {
        (_dlg displayCtrl 86503) ctrlSetText "Catheter is hubbed. Right click to separate the needle from it.";
    } else {
        (_dlg displayCtrl 86503) ctrlSetText format ["Threading. %1 percent.", (_f - 6) * 20];
    };
};
true
