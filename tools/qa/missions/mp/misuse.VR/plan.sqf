// The test plan. Every block: [letter, kind, seconds it may use, needs the helper, cells].
// kind "lanes": the three players share the cells. A cell is [way of holding, interruption].
// kind "pair": actor (A) and helper (B) hold one thing together. The first letter of the interruption says who has it.
// kind "race": all three players act in the same frame.
// kind "leave": the helper holds something and his game is killed (run with -Rejoin).
// kind "two": while holding one thing, can he take a second one?
// kind "hands": his stance after care, holds that wait or end for a second procedure, a casualty taken out of reach (hands.sqf).
//
// Ways of holding:
//  towE towL  SKED by the tow strap, empty and loaded      talE talL  Talon by one end, empty and loaded
//  frnL       loaded Talon lifted in front                 carE carL  wheeled carrier, empty and with a loaded Talon
//  man        the mod's drag of a casualty                 acd acc    ACE drag and ACE carry of a casualty
//  ack        ACE carry of an open SKED                    bag        IV bag held up
//  cpr bvm    chest compressions, bag valve mask           csl ivm    chest seal and IV minigames
//  suc lar tho  suction, laryngoscope, thoracostomy        dpr        direct pressure on a leg
//  nrb ven    oxygen mask and ventilator connected
//  two sid    SKED by both ends, by both sides             tlk        Talon by both ends
//
// Interruptions:
//  rel  none, let go the normal way (control)   idl  nothing held at all (control)
//  car hel boa tur  gets in as driver, helicopter passenger, boat driver, gunner (the game's own get-in action)
//  pul  moved into a vehicle by script          unc  knocked out           die  dies and respawns
//  wat  deep water      lad  climbs a ladder    fal  thrown up 4.5 m and falls
//  wep  weapon change   inv  opens his inventory   cuf  handcuffed by someone else
//  pdi  casualty dies   pwa  casualty wakes up  pde  casualty is deleted   plo  someone else loads the casualty
//  lde  the litter or carrier is deleted        lve  someone else loads it as vehicle cargo
//  ltd  the Talon on the carrier is deleted     lin  the IV line is taken out     wal  walks 12 m away
//
// Left out on purpose:
//  towL talE talL carE carL frnL with hel, boa, tur (some also inv): the same code path as the empty SKED and "car"
//  minigames with car, wat, lad, fal, wep, inv: their dialog takes the input, the player cannot do these
//  nrb ven with cuf, wat, lad, fal: they stay on the casualty, only distance, vehicle, death and the casualty matter
//  acd acc with vehicles other than "car", with ladder and fall: ACE's own code, only the mod's hooks are of interest
//  two people at the sides of a Talon: the mod does not offer it
private _x2 = {
    // interruptions outside, ways inside: the first cells of a block cover every way of holding
    params ["_rows"];
    private _out = [];
    private _most = selectMax (_rows apply {count (_x select 1)});
    for "_i" from 0 to (_most - 1) do {
        {
            _x params ["_hold", "_ints"];
            if (_i < count _ints) then {_out pushBack [_hold, _ints select _i]};
        } forEach _rows;
    };
    _out
};
[
    ["A", "lanes", 345, false, [["idl", "idl"]] + ([[
        ["towE", ["rel", "car", "cuf", "unc", "die", "lve", "lde", "hel", "wat", "lad", "tur", "boa", "pul", "fal", "wep", "inv"]],
        ["towL", ["rel", "car", "cuf", "unc", "die", "plo", "pde", "pdi", "pwa", "lde", "lad", "wat", "lve", "pul", "fal", "wep"]]
    ]] call _x2)],
    ["B", "lanes", 345, false, [["idl", "idl"]] + ([[
        ["talE", ["rel", "car", "cuf", "unc", "die", "lve", "lde", "lad", "wat", "pul", "fal", "wep", "inv"]],
        ["talL", ["rel", "car", "cuf", "unc", "die", "plo", "pde", "pdi", "pwa", "lde", "lad", "wat"]]
    ]] call _x2)],
    ["C", "lanes", 360, false, [["idl", "idl"]] + ([[
        ["carE", ["rel", "car", "cuf", "unc", "die", "lve", "lde", "lad", "wat", "pul", "fal", "wep", "inv"]],
        ["carL", ["rel", "car", "cuf", "unc", "die", "plo", "pde", "pdi", "pwa", "lde", "ltd", "lad", "wat"]],
        ["spec", ["seatS", "seatT", "cargoE", "cargoC", "cargoB"]]
    ]] call _x2)],
    ["D", "lanes", 345, false, [["idl", "idl"]] + ([[
        ["man", ["rel", "car", "cuf", "unc", "die", "plo", "pde", "pdi", "pwa", "lad", "wat", "pul", "fal", "wep", "inv"]],
        ["frnL", ["rel", "car", "cuf", "unc", "die", "pde", "pwa", "lde", "lad", "wat", "pdi", "pul", "wep", "inv"]]
    ]] call _x2)],
    ["E", "lanes", 360, false, [["idl", "idl"]] + ([[
        ["acd", ["rel", "car", "cuf", "unc", "die", "plo", "pde", "pdi", "pwa", "wat"]],
        ["acc", ["rel", "car", "cuf", "unc", "die", "plo", "pde", "pdi", "pwa", "wat"]],
        ["ack", ["rel", "car", "cuf", "unc", "die", "lde", "lve", "wat"]]
    ]] call _x2)],
    ["F", "lanes", 345, false, [["idl", "idl"]] + ([[
        ["bag", ["rel", "car", "cuf", "unc", "die", "pde", "pdi", "plo", "lin", "pwa", "lad", "wat", "pul", "fal", "wep", "inv"]],
        ["cpr", ["rel", "car", "cuf", "unc", "die", "pde", "pdi", "plo", "pwa", "pul", "wep", "inv"]]
    ]] call _x2)],
    ["G", "lanes", 360, false, [["idl", "idl"]] + ([[
        ["csl", ["rel", "unc", "die", "pde", "pul", "cuf", "plo", "pdi", "pwa"]],
        ["ivm", ["rel", "unc", "die", "pde", "pul", "cuf", "plo"]],
        ["suc", ["rel", "unc", "die", "pde", "pul", "cuf"]],
        ["lar", ["rel", "unc", "die", "pde", "pul", "cuf"]],
        ["tho", ["rel", "unc", "die", "pde", "pul", "pdi"]]
    ]] call _x2)],
    ["H", "lanes", 385, false, [["idl", "idl"]] + ([[
        ["bvm", ["rel", "car", "cuf", "unc", "die", "pde", "pdi", "plo", "pwa", "pul", "wep", "inv"]],
        ["dpr", ["rel", "car", "cuf", "unc", "die", "pde", "plo", "wal"]],
        ["nrb", ["rel", "car", "unc", "die", "pde", "pdi", "plo", "wal"]],
        ["ven", ["rel", "car", "unc", "die", "pde", "pdi", "plo", "wal"]]
    ]] call _x2)],
    ["I", "pair", 400, true, [["two", "rel"], ["two", "Acar"], ["two", "Acuf"], ["two", "Aunc"], ["two", "Bunc"], ["two", "Adie"], ["two", "pde"], ["two", "lde"]]],
    ["J", "pair", 400, true, [["tlk", "rel"], ["tlk", "Acar"], ["tlk", "Bcar"], ["tlk", "Aunc"], ["tlk", "Bunc"], ["tlk", "Adie"], ["tlk", "Bdie"], ["tlk", "pde"]]],
    ["K", "pair", 400, true, [["sid", "rel"], ["tlk", "Acuf"], ["tlk", "Bcuf"], ["sid", "Aunc"], ["sid", "Bdie"], ["tlk", "Alad"], ["sid", "pde"], ["tlk", "lde"]]],
    ["L", "race", 330, true, ["towE", "towL", "talE", "frnL", "carE", "ends", "unstrap", "acc", "mix"]],
    ["M", "race", 330, true, ["pick", "ground", "bagT", "sling", "bag", "cpr", "bvm", "loadtow", "strap2"]],
    ["N", "leave", 400, true, ["towL", "talL", "rear"]],
    ["O", "leave", 400, true, ["frnL", "carL", "patient"]],
    ["P", "two", 700, false, [["dpx", "x"], ["tlt", "x"], ["towE", "x"], ["talE", "x"], ["frnL", "x"], ["carE", "x"], ["man", "x"], ["ack", "x"], ["bag", "x"], ["cpr", "x"], ["bvm", "x"], ["acd", "x"], ["towL", "x"], ["acc", "x"]]],
    ["Q", "leave", 300, true, ["man", "bag"]],
    ["R", "leave", 300, true, ["cpr", "bvm"]],
    ["S", "hands", 720, true, ["upright", "dressing", "pressure", "bagging", "compressions", "vehicle", "seated", "othercpr", "window", "raisedbag", "armbag", "farmoved", "nearmoved"]],
    ["T", "two", 330, false, [["tlt", "x"], ["bag", "x"], ["dpx", "x"]]],
    ["U", "race", 200, true, ["splint", "splinton", "oxi"]]
]
