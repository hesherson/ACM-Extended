// ACME eFAST (dev only): which picture the panel shows for a state, and which frame of its loop.
//   [stateHashMap] call ACME_fnc_efastImage -> [key, path]
//   ["all"] call ACME_fnc_efastImage        -> [[key, path], ...] every tile in the PBO (the panel preloads them)
// stateHashMap = what ACME_fnc_efastState returns, plus the loop phases the tick puts in (see "Frame" below).
// Read here: "view", "airUnderProbe", "fluidUnderProbe", "pleuralFluidL", "sliding", "lungPulse", "breathPhase",
// "pulsePhase", "flickerT" and an optional "frame". A missing key reads as the plain picture of an intercostal space.
//
// Key = <view>_<state>_<frame>, file = \acme_efast\data\img\<key>_co.paa. The pictures are generator draft 1
// (efast-dev\gen1, 512 x 512), not placeholders any more.
//   view   "rib" | "ics" | "bone" | "sub"   (ACME_fnc_efastUnder)
//   state  air under the probe -> "ptx"
//          else fluid under the probe -> "fluid" from 0.6 l of pleural fluid, else "fluidlow"
//          else sliding -> "norm"
//          else a lung pulse -> "pulse"
//          else (no breath, no heartbeat, no air) -> "ptx" as well: absent sliding alone looks the same on the
//          screen, and it is not specific for a pneumothorax (Volpicelli 2012); the panel does not claim one.
//          A view that has no tiles for that state shows its own "norm" (so: air and no-sliding over a rib or an
//          intercostal space only, fluid below the costal margin only, the lung pulse in an intercostal space only,
//          bone always plain).
//   frame  by the loop the tiles were made as (ACME_EFAST_tileLoops):
//          "breath"  16 frames, one breath (inspiration to 38 %, expiration to 85 %, then the pause):
//                    floor (breathPhase * 16). The tick advances breathPhase by rr / 60 per second; at rr 0 the
//                    frame holds.
//          "heart"   8 frames, one heartbeat: floor (pulsePhase * 8), pulsePhase advanced by hr / 60 per second.
//          "flicker" 4 frames of grain only, about 8 a second: floor (flickerT * 8) mod 4.
//          An explicit "frame" in the state wins. A frame without a file falls back to frame 0 of that state.
// Left side below the costal margin: the same sub pictures as the right (liver); the spleen is a KNOWN GAP.
//
// Existence of a file is asked once per key with fileExists and remembered in ACME_EFAST_tileKnown. A later
// generator writes more files under the same keys; a new loop is one more line in ACME_EFAST_tileLoops.
params [["_st", createHashMap]];

if (isNil "ACME_EFAST_tileKnown") then {ACME_EFAST_tileKnown = createHashMap;};
if (isNil "ACME_EFAST_tileLoops") then {
    // view_state -> [frames, loop]: what generator draft 1 made (gen1\gen_efast.py)
    ACME_EFAST_tileLoops = createHashMapFromArray [
        ["ics_norm", [16, "breath"]], ["rib_norm", [16, "breath"]], ["sub_norm", [16, "breath"]],
        ["sub_fluidlow", [16, "breath"]], ["sub_fluid", [16, "breath"]],
        ["ics_pulse", [8, "heart"]],
        ["ics_ptx", [4, "flicker"]], ["rib_ptx", [4, "flicker"]], ["bone_norm", [4, "flicker"]]
    ];
};
private _has = {
    private _h = ACME_EFAST_tileKnown get _this;
    if (isNil "_h") then {
        _h = fileExists format ["\acme_efast\data\img\%1_co.paa", _this];
        ACME_EFAST_tileKnown set [_this, _h];
    };
    _h
};

if (_st isEqualTo "all") exitWith {
    private _all = [];
    {
        private _vs = _x;
        for "_i" from 0 to (((ACME_EFAST_tileLoops get _vs) select 0) - 1) do {
            private _k = format ["%1_%2", _vs, _i];
            if (_k call _has) then {_all pushBack [_k, format ["\acme_efast\data\img\%1_co.paa", _k]];};
        };
    } forEach (keys ACME_EFAST_tileLoops);
    _all
};

// typed reads with defaults
private _get = {
    params ["_k", "_d"];
    if !(_st isEqualType createHashMap) exitWith {_d};
    private _v = _st get _k;
    if (isNil "_v") exitWith {_d};
    if !(_v isEqualType _d) exitWith {_d};
    _v
};
private _view = ["view", "ics"] call _get;
if !(_view in ["rib", "ics", "bone", "sub"]) then {_view = "ics";};
private _state = call {
    if (["airUnderProbe", false] call _get) exitWith {"ptx"};
    if (["fluidUnderProbe", false] call _get) exitWith {["fluidlow", "fluid"] select ((["pleuralFluidL", 0] call _get) >= 0.6)};
    if (["sliding", true] call _get) exitWith {"norm"};
    if (["lungPulse", false] call _get) exitWith {"pulse"};
    "ptx"
};
private _frameSet = ["frame", -1] call _get;

// the frame of a view_state's loop
private _frameOf = {
    private _lp = ACME_EFAST_tileLoops get _this;
    if (isNil "_lp") exitWith {0};
    _lp params ["_n", "_kind"];
    private _f = call {
        if (_kind == "breath") exitWith {floor ((["breathPhase", 0] call _get) * _n)};
        if (_kind == "heart") exitWith {floor ((["pulsePhase", 0] call _get) * _n)};
        floor ((["flickerT", 0] call _get) * 8)
    };
    ((_f mod _n) + _n) mod _n
};

private _key = format ["%1_norm_0", _view];
{
    private _vs = format ["%1_%2", _view, _x];
    private _f = if (_frameSet >= 0 && {_frameSet == _frameSet}) then {round _frameSet} else {_vs call _frameOf};
    private _try = format ["%1_%2", _vs, _f];
    if (_try call _has) exitWith {_key = _try;};
    _try = format ["%1_0", _vs];
    if (_try call _has) exitWith {_key = _try;};
} forEach ([[_state, "norm"], ["norm"]] select (_state == "norm"));

[_key, format ["\acme_efast\data\img\%1_co.paa", _key]]
