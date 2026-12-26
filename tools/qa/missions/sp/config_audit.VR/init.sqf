// Config audit for the mod-wide content pass. Read-only: it logs, then ends the mission.
disableUserInput true;
acmepass_log = {diag_log text ("ACMEPASS|" + _this)};

[] spawn {
    waitUntil {time > 3};
    sleep 2;
    ("START") call acmepass_log;
    private _isOurs = {
        params ["_cfg"];
        private _n = toLowerANSI configName _cfg;
        (_n find "acme_") == 0 || {(_n find "acm_") == 0} || {(configSourceAddonList _cfg) findIf {
            private _a = toLowerANSI _x; (_a find "acm") == 0 || {(_a find "acme") == 0} || {(_a find "dd1380") == 0}
        } >= 0}
    };
    private _pathOk = {
        params ["_p"];
        if (_p == "") exitWith {true};
        if ((_p select [0,1]) == "#") exitWith {true};
        private _q = _p;
        if ((_q select [0,1]) == "\") then {_q = _q select [1];};
        if ((_q find ".") < 0) then {_q = _q + ".paa";};
        fileExists _q
    };
    private _allItems = createHashMap;
    {
        private _root = _x;
        {
            _allItems set [toLowerANSI configName _x, _root];
        } forEach ("true" configClasses (configFile >> _root));
    } forEach ["CfgWeapons","CfgMagazines","CfgVehicles","CfgGlasses"];

    // 1. items and objects that the mod defines
    private _names = createHashMap;
    {
        private _root = _x;
        {
            private _cfg = _x;
            if !([_cfg] call _isOurs) then {continue};
            if (getNumber (_cfg >> "scope") < 2) then {continue};
            private _cn = configName _cfg;
            private _dn = getText (_cfg >> "displayName");
            if (_dn == "") then {(format ["ITEM_NO_NAME|%1|%2", _root, _cn]) call acmepass_log;};
            private _pic = getText (_cfg >> "picture");
            if (_root != "CfgVehicles" || {_cn isKindOf "Bag_Base"}) then {
                if (_pic == "") then {(format ["ITEM_NO_PICTURE|%1|%2", _root, _cn]) call acmepass_log;}
                else {if !([_pic] call _pathOk) then {(format ["ITEM_PICTURE_MISSING|%1|%2|%3", _root, _cn, _pic]) call acmepass_log;};};
            };
            private _model = getText (_cfg >> "model");
            if (_model != "" && {!([_model] call _pathOk)} && {!fileExists (_model + ".p3d")} && {!fileExists ((_model select [1]) + ".p3d")}) then {
                (format ["ITEM_MODEL_MISSING|%1|%2|%3", _root, _cn, _model]) call acmepass_log;
            };
            if (_root != "CfgVehicles") then {
                private _mass = 0;
                {if (isNumber _x) exitWith {_mass = getNumber _x;};} forEach [_cfg >> "ItemInfo" >> "mass", _cfg >> "WeaponSlotsInfo" >> "mass", _cfg >> "mass"];
                if (_mass <= 0) then {(format ["ITEM_NO_MASS|%1|%2|%3", _root, _cn, _mass]) call acmepass_log;};
                if (getText (_cfg >> "descriptionShort") == "") then {(format ["ITEM_NO_DESC|%1|%2", _root, _cn]) call acmepass_log;};
            };
            if (_dn != "") then {
                private _k = toLowerANSI _dn;
                private _prev = _names getOrDefault [_k, []];
                _prev pushBack (_root + ">" + _cn);
                _names set [_k, _prev];
            };
            {
                private _sub = _x;
                {
                    private _item = getText (_x >> "name");
                    if (_item != "" && {!(toLowerANSI _item in _allItems)}) then {(format ["CARGO_UNKNOWN|%1|%2|%3", _cn, configName _sub, _item]) call acmepass_log;};
                } forEach ("true" configClasses (_cfg >> _sub));
            } forEach ["TransportItems","TransportMagazines","TransportWeapons","TransportBackpacks"];
        } forEach ("true" configClasses (configFile >> _root));
    } forEach ["CfgWeapons","CfgMagazines","CfgVehicles","CfgGlasses"];
    {
        if (count _y > 1) then {(format ["ITEM_DUP_NAME|%1|%2", _x, _y]) call acmepass_log;};
    } forEach _names;

    // 2. treatment actions
    private _acts = "true" configClasses (configFile >> "ace_medical_treatment_actions");
    private _cats = ["bandage","medication","airway","advanced","examine","surgery","death","triage","drugs","toggle","shock","diagnose"];
    {
        private _cfg = _x;
        private _cn = configName _cfg;
        private _parent = inheritsFrom _cfg;
        private _cond = getText (_cfg >> "condition");
        if (isNull _parent) then {(format ["ACTION_ROOT|%1|cond=%2|cat=%3|dn=%4|src=%5", _cn, _cond, getText (_cfg >> "category"), getText (_cfg >> "displayName"), configSourceAddonList _cfg]) call acmepass_log;};
        if (_cond == "false") then {continue};
        if (getText (_cfg >> "displayName") == "") then {(format ["ACTION_NO_NAME|%1", _cn]) call acmepass_log;};
        private _cat = getText (_cfg >> "category");
        if !(toLowerANSI _cat in _cats) then {(format ["ACTION_ODD_CATEGORY|%1|%2", _cn, _cat]) call acmepass_log;};
        {
            if (_x isEqualType "" && {_x != ""} && {!(toLowerANSI _x in _allItems)}) then {(format ["ACTION_ITEM_UNKNOWN|%1|%2", _cn, _x]) call acmepass_log;};
        } forEach (getArray (_cfg >> "items"));
        private _icon = getText (_cfg >> "icon");
        if !([_icon] call _pathOk) then {(format ["ACTION_ICON_MISSING|%1|%2", _cn, _icon]) call acmepass_log;};
        {
            private _f = getText (_cfg >> _x);
            if (_f != "" && {(_f find "ACME_fnc_") >= 0}) then {
                {
                    if (isNil {missionNamespace getVariable _x}) then {(format ["ACTION_FN_NIL|%1|%2", _cn, _x]) call acmepass_log;};
                } forEach ((_f splitString " ;[](){},'""=+-*/!&|<>") select {(_x find "ACME_fnc_") == 0});
            };
        } forEach ["callbackStart","callbackProgress","callbackSuccess","callbackFailure","condition","treatmentTime"];
    } forEach _acts;
    (format ["ACTIONS|%1", count _acts]) call acmepass_log;

    // 3. ACME functions compiled
    private _nf = 0; private _bad = 0;
    {
        private _tag = configName _x;
        {
            {
                _nf = _nf + 1;
                private _v = missionNamespace getVariable [format ["%1_fnc_%2", _tag, configName _x], nil];
                if (isNil "_v" || {!(_v isEqualType {})}) then {_bad = _bad + 1; (format ["FN_NOT_COMPILED|%1_fnc_%2", _tag, configName _x]) call acmepass_log;};
            } forEach ("true" configClasses _x);
        } forEach ("true" configClasses _x);
    } forEach (("true" configClasses (configFile >> "CfgFunctions")) select {(toLowerANSI configName _x) in ["acme","acme_sked","acm_extended"]});
    (format ["FUNCTIONS|%1|bad=%2", _nf, _bad]) call acmepass_log;

    // 4. capillary refill check (the fix in this pass)
    private _cr = configFile >> "ace_medical_treatment_actions" >> "CheckBloodPressure";
    (format ["CAPILLARY|parent=%1|start=%2|success=%3|mbp_parent=%4|mbp_start=%5|orphan=%6",
        configName inheritsFrom _cr, getText (_cr >> "callbackStart"), getText (_cr >> "callbackSuccess"),
        configName inheritsFrom (configFile >> "ace_medical_treatment_actions" >> "MeasureBloodPressure"),
        getText (configFile >> "ace_medical_treatment_actions" >> "MeasureBloodPressure" >> "callbackStart"),
        isClass (configFile >> "ace_medical_treatment_actions" >> "CheckCapillaryRefill")]) call acmepass_log;
    ("DONE") call acmepass_log;
    sleep 1;
    endMission "END1";
};
