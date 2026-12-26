// Every machine: once a second, what changed in this machine's copy of each casualty, sent to the server.
// Classes of a name: 0 public, a number of seconds for one that is sent only now and then, a text (the reason) for one
// that is local on purpose, -1 for a name that is not in the source table.
SYN_cls = createHashMap;
{private _why = _x select 0; {SYN_cls set [_x, _why]} forEach (_x select 1)} forEach SYN_vLocal;
{SYN_cls set [_x, 0]} forEach SYN_vPublic;
{SYN_cls set [_x select 0, _x select 1]} forEach SYN_vAged;
// Things a player sees that are no variable of the mod.
{SYN_cls set [_x, 0]} forEach ["#anim", "#attached", "#vehicle", "#alive", "#life", "#place", "#things", "#hidden", "#speed", "#worn"];
{SYN_cls set [_x, "owner"]} forEach ["#recover"];
// Drawn by each client for itself: compared between the clients only.
SYN_drawn = ["#things", "#hidden", "#speed"];
// Local on purpose, but a new owner needs it: its value is followed over an owner change.
SYN_follow = ["acme_hypo_cumloss"];
// two test variables on the control casualty: one public, one that is deliberately different on every machine
SYN_cls set ["syn_probe_same", 0];
SYN_cls set ["syn_probe_differs", 0];

SYN_classOf = {
    // [name in lower case]
    params ["_n"];
    private _c = SYN_cls getOrDefault [_n, -2];
    if !(_c isEqualTo -2) exitWith {_c};
    _c = -1;
    {
        if ((_n find (_x select 0)) == 0) exitWith {_c = _x select 2};
    } forEach SYN_vStart;
    // handles of running loops and what the owner sent last: only his own machine uses them
    if (_c isEqualTo -1 && {(["_pfh", "_forkpublished", "_forkpublishowner"] findIf {(reverse _n) find (reverse _x) == 0}) >= 0}) then {_c = "owner"};
    SYN_cls set [_n, _c];
    _c
};
// Any value as numbers, texts, booleans and lists: it can travel and be compared.
SYN_canon = {
    params ["_v"];
    if (isNil "_v") exitWith {"#nil"};
    private _type = typeName _v;
    switch (true) do {
        case (_type == "SCALAR"): {if (finite _v) then {_v} else {"#notfinite"}};
        case (_type == "BOOL"): {_v};
        case (_type == "STRING"): {_v select [0, 300]};
        case (_type == "ARRAY"): {
            private _out = [];
            {_out pushBack (if (isNil "_x") then {"#nil"} else {[_x] call SYN_canon})} forEach _v;
            _out
        };
        case (_type == "HASHMAP"): {
            private _byText = createHashMap;
            {_byText set [str _x, _x]} forEach (keys _v);
            private _names = keys _byText;
            _names sort true;
            private _out = [];
            {
                private _one = _v get (_byText get _x);
                _out pushBack [_x, if (isNil "_one") then {"#nil"} else {[_one] call SYN_canon}];
            } forEach _names;
            _out
        };
        case (_type == "OBJECT"): {
            private _id = netId _v;
            if (isNull _v) then {"#none"} else {if (_id in ["", "0:0"]) then {"#local " + typeOf _v} else {"#" + _id}}
        };
        case (_type == "GROUP"): {if (isNull _v) then {"#none"} else {"#" + netId _v}};
        case (_type == "CODE"): {"#code " + str (count str _v)};
        default {"#" + _type};
    }
};
SYN_pseudo = {
    params ["_p"];
    private _pos = getPosWorld _p;
    private _things = ((attachedObjects _p) apply {toLowerANSI typeOf _x}) - ["acme_tubelink_parent"]; // (ends of a monitor's leads: each machine draws its own, only within 20 m)
    _things sort true;
    private _veh = objectParent _p;
    [
        ["#anim", toLowerANSI animationState _p],
        ["#attached", [attachedTo _p] call SYN_canon],
        ["#vehicle", [[_veh] call SYN_canon, if (isNull _veh) then {-1} else {_veh getCargoIndex _p}]],
        ["#alive", alive _p],
        ["#life", lifeState _p],
        ["#place", (_pos apply {(round (_x * 20)) / 20}) + [round getDir _p]],
        ["#things", _things],
        ["#hidden", isObjectHidden _p],
        ["#speed", (round ((getAnimSpeedCoef _p) * 50)) / 50],
        ["#worn", [uniform _p, vest _p, backpack _p, headgear _p, goggles _p]]
    ]
};
// what was sent last: label -> [text of the raw value by name, text of the sent value by name, spare, own local names]
SYN_sent = createHashMap;
SYN_sample = {
    params ["_label", "_p"];
    private _st = SYN_sent getOrDefault [_label, []];
    private _full = _st isEqualTo [];
    if (_full) then {_st = [createHashMap, createHashMap, false, []]; SYN_sent set [_label, _st]};
    _st params ["_raw", "_can", "", "_ownNames"];
    // the control: every machine gives its own copy another value, and the comparison has to notice it
    if (_full && {"_none" in _label}) then {_p setVariable ["syn_probe_differs", SYN_me]};
    private _isOwner = local _p;
    private _changes = [];
    private _here = createHashMap;
    private _locals = [];
    {
        private _n = toLowerANSI _x;
        if ((_n select [0, 3]) in ["acm", "ace", "syn"]) then {
            private _c = [_n] call SYN_classOf;
            private _local = _c isEqualType "";
            if (_local && {_isOwner} && {_c == "owner"}) then {_locals pushBack _n};
            if (!_local || {_n in SYN_follow}) then {
                _here set [_n, true];
                private _v = _p getVariable _x;
                private _t = if (isNil "_v") then {"#nil"} else {str _v};
                if (_t isNotEqualTo (_raw getOrDefault [_n, ""])) then {
                    _raw set [_n, _t];
                    private _cv = if (isNil "_v") then {"#nil"} else {[_v] call SYN_canon};
                    private _ct = str _cv;
                    if (_ct isNotEqualTo (_can getOrDefault [_n, ""])) then {_can set [_n, _ct]; _changes pushBack [_n, _cv]};
                };
            };
        };
    } forEach (allVariables _p);
    {
        _x params ["_n", "_cv"];
        _here set [_n, true];
        private _ct = str _cv;
        if (_ct isNotEqualTo (_can getOrDefault [_n, ""])) then {_can set [_n, _ct]; _raw set [_n, _ct]; _changes pushBack [_n, _cv]};
    } forEach ([_p] call SYN_pseudo);
    // the owner says whether the mod still has work to take over after an owner change
    private _rec = if (_isOwner && {!isNil "ACME_fnc_ownerRegisterNeedsRecovery"}) then {[_p] call ACME_fnc_ownerRegisterNeedsRecovery} else {"-"};
    if (isNil "_rec") then {_rec = "-"};
    if ((str _rec) isNotEqualTo (_can getOrDefault ["#recover", ""])) then {_can set ["#recover", str _rec]; _changes pushBack ["#recover", _rec]};
    _here set ["#recover", true];
    // a variable that is gone
    {
        if !(_x in _here) then {_can deleteAt _x; _raw deleteAt _x; _changes pushBack [_x, "#nil"]};
    } forEach (keys _can);
    // the names only the owner keeps: the server compares the lists of the old and the new owner
    if (_isOwner) then {
        _locals sort true;
        if (_locals isNotEqualTo _ownNames) then {
            _st set [3, _locals];
            ["SYN_kept", [_label, SYN_me, _locals]] call CBA_fnc_serverEvent;
        };
    };
    ["SYN_smp", [SYN_me, _label, call SYN_clock, _isOwner, _changes, _full]] call CBA_fnc_serverEvent;
};
// SYN_cas: [[label, object], ...], sent by the server
if (isNil "SYN_cas") then {SYN_cas = []};
SYN_sampleMs = 0;
[] spawn {
    waitUntil {sleep 0.2; time > 0.5 && {!isNil "SYN_base"}};
    while {true} do {
        private _t0 = diag_tickTime;
        private _busy = 0;
        {
            _x params ["_label", "_p"];
            if (!isNull _p) then {
                isNil {private _t = diag_tickTime; [_label, _p] call SYN_sample; _busy = _busy + diag_tickTime - _t};
            };
            sleep 0.01;
        } forEach (+SYN_cas);
        SYN_sampleMs = SYN_sampleMs max (_busy * 1000);
        sleep ((1 - (diag_tickTime - _t0)) max 0.05);
    };
};
// ---- the pulse of a casualty under compressions, every frame: it must not fall to 0 while somebody presses ----
// (once a second is too seldom: after an owner change it was 0 for less than a second)
SYN_pulseWas = createHashMap; SYN_pulseFalls = [];
SYN_fPulseFalls = {SYN_pulseFalls};
SYN_sPulseFalls = {SYN_pulseFalls};
[{
    {
        _x params ["_label", "_p"];
        if ((_label find "_cpr") > 0 && {!isNull _p}) then {
            private _hr = _p getVariable ["ace_medical_heartRate", 0];
            private _by = _p getVariable ["ace_medical_CPR_provider", objNull];
            (SYN_pulseWas getOrDefault [_label, [0, objNull]]) params ["_was", "_byWas"];
            if (_hr == 0 && {_was > 0} && {alive _by} && {_by isEqualTo _byWas}) then {
                SYN_pulseFalls pushBack [_label, _was toFixed 0, local _p];
                (format ["PULSE|%1|%2|fell from %3 to 0 under compressions|his owner here %4", SYN_me, _label, _was toFixed 1, local _p]) call SYN_info;
            };
            SYN_pulseWas set [_label, [_hr, _by]];
        };
    } forEach SYN_cas;
}] call CBA_fnc_addPerFrameHandler;
