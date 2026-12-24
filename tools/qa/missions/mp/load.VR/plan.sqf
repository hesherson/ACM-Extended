// Times, limits and places. The same on every machine.

// seconds of one hold: first the clean part (frame rate, network, objects), then the part with timed handlers
LOD_tClean = 20;
LOD_tTimed = 9;
// seconds after new casualties before a hold starts (they fall and settle for about 9 s)
LOD_tSettle = 10;

// Goals. run_mp.ps1 caps the server at 120 frames per second and the clients at 60.
LOD_goalServer = 50;     // server, average frames per second
LOD_goalClient = 45;     // client, average frames per second
LOD_goalWorst = 150;     // ms, the longest single frame in a hold
LOD_goalGrow = 1.6;      // cost per casualty at the most casualties, against the cost per casualty at the fewest

// what each block does: [name of the hold, casualties, "wound" or "full", owner]
LOD_steps = createHashMapFromArray [
    ["A", [["A0", 0, "wound", "server"], ["A5", 5, "wound", "server"], ["A15", 15, "wound", "server"], ["A30", 30, "wound", "server"]]],
    ["B", [["B0", 0, "full", "server"], ["B5", 5, "full", "server"], ["B15", 15, "full", "server"], ["B30", 30, "full", "server"]]],
    ["C", [["C0", 0, "wound", "server"], ["C15s", 15, "wound", "server"], ["C15p", 15, "wound", "player"]]]
];

// Places: two groups of 15, one for each medic. A group is 5 by 3.
// kind 0 SKED, 1 Talon, 2 Talon on the wheeled carrier: each with ventilator, oxygen from the medic, HPMK
// kind 3 on the ground with a non-rebreather mask and his own oxygen cylinder (no HPMK: it takes his gear off him)
// kind 4 SKED with HPMK, breathing by himself
// All kinds have two IVs, a running bag on a stand, an infusion, and a Tempus Pro that is on, with five sensors.
// Kinds 0 to 2 lie within 5 m of the middle, where the medic stands: that is as far as his oxygen reaches.
LOD_centre = [[4000, 4000, 0], [4017, 4000, 0]];
LOD_slots = [];
call {
    private _inner = [[0,0],[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[1,-1],[-1,1],[1,1]];
    private _outer = [[-2,0],[2,0],[-2,-1],[2,-1],[-2,1],[2,1]];
    private _in = [0, 0];
    private _out = [0, 0];
    for "_i" from 0 to 29 do {
        private _c = _i % 2;
        private _kind = _i % 5;
        private _at = [];
        if (_kind < 3) then {
            _at = _inner select (_in select _c);
            _in set [_c, (_in select _c) + 1];
        } else {
            _at = _outer select (_out select _c);
            _out set [_c, (_out select _c) + 1];
        };
        private _mid = LOD_centre select _c;
        LOD_slots pushBack [[(_mid select 0) + 2.6 * (_at select 0), (_mid select 1) + 3.0 * (_at select 1), 0], _kind, _c];
    };
};

// Three wounds, in turn. None of them kills at once.
LOD_wounds = [[0.35, "leftleg", "stab"], [0.35, "rightarm", "bullet"], [0.3, "rightleg", "bullet"]];

// Which casualties of a step are healed, killed and deleted afterwards: one third each.
// Every third holds the same number of each kind when the step has 15 or 30 casualties.
LOD_thirds = {
    params ["_n"];
    private _k = floor (_n / 3);
    private _r = [[], [], []];
    for "_i" from 0 to (_n - 1) do {(_r select ((floor (_i / (_k max 1))) min 2)) pushBack _i};
    _r
};
