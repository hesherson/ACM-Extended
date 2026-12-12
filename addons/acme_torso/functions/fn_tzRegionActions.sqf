// ACME torso zones (dev only): make torso procedures follow the picked region in the medical menu. Wraps the
// conditions in ace_medical_gui_actions (ACM's collectActions bakes each action's class name into its condition
// string) for the classes listed in config ACME_tz_regionActions: chest[] show unless Abdomen/groin is picked,
// abdomen[] show unless Chest is picked. Everything else shows for both. Safe to call again (wrapped ones are skipped).
if (isNil "ace_medical_gui_actions") exitWith {};
private _cfg = configFile >> "ACME_tz_regionActions";
private _chest = (getArray (_cfg >> "chest")) apply {toLowerANSI _x};
private _abdomen = (getArray (_cfg >> "abdomen")) apply {toLowerANSI _x};
{
    private _cond = _x param [2, {}];
    if (_cond isEqualType {}) then {
        private _s = str _cond;
        if (_s find "ACME_tz_region" < 0) then {
            private _parts = _s splitString "'";
            if (count _parts >= 3) then {
                private _cls = toLowerANSI (_parts select 1);
                private _check = switch (true) do {
                    case (_cls in _chest): {"((missionNamespace getVariable ['ACME_tz_region', -1]) != 1)"};
                    case (_cls in _abdomen): {"((missionNamespace getVariable ['ACME_tz_region', -1]) != 0)"};
                    default {""};
                };
                if (_check != "") then {
                    _x set [2, compile format ["%1 && {%2}", _check, _s select [1, count _s - 2]]];
                };
            };
        };
    };
} forEach ace_medical_gui_actions;

// File the sided NCD rows under the medical menu's Breathing group (ACM:E groups rows by display name).
if (!isNil "ACME_menuGroups") then {
    {
        if ((_x select 0) == "ventilation") then {
            private _names = _x select 3;
            {
                private _n = getText (configFile >> "ace_medical_treatment_actions" >> _x >> "displayName");
                if (_n != "" && {!(_n in _names)}) then {_names pushBack _n;};
            } forEach ["ACME_tz_PerformNCD_Right", "ACME_tz_PerformNCD_Left"];
        };
    } forEach ACME_menuGroups;
};
