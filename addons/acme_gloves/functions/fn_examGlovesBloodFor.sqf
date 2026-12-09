// How much blood a treatment puts on the gloves (before the casualty's bleeding and the setting scale it): by the
// treatment's class name, first match wins, so that looking, listening and measuring put none. 1 is soaked through.
params [["_classname", "", [""]]];
private _name = toLowerANSI _classname;
if (_name isEqualTo "") exitWith {0};
// no blood: assessment, monitoring, moving and the like (checked first: "MeasureBloodPressure" is no bandage)
if (["check", "measure", "diagnos", "assess", "examin", "inspect", "listen", "stethoscope", "pulse", "monitor",
    "bloodpressure", "pressurecuff", "aed", "ecg", "spo2", "capnograph", "carry", "drag", "load", "litter", "sked",
    "talon", "hpmk", "blanket", "splint", "collar", "headelev", "recovery", "roll", "flip", "position"]
    findIf {_name find _x > -1} > -1) exitWith {0};
private _table = [
    ["thoracostomy", 0.35], ["chesttube", 0.30], ["thora", 0.30], ["incision", 0.25], ["surgicalairway", 0.30],
    ["cric", 0.30], ["surgical", 0.25], ["stitch", 0.18], ["suture", 0.18], ["packing", 0.20], ["pack", 0.16],
    ["quikclot", 0.15], ["hemostatic", 0.15], ["celox", 0.15], ["combatgauze", 0.15], ["gauze", 0.13],
    ["bandage", 0.12], ["dressing", 0.12], ["chestseal", 0.12], ["seal", 0.10], ["directpressure", 0.08],
    ["pressure", 0.08], ["wrap", 0.06], ["junctional", 0.12], ["tourniquet", 0.05], ["needle", 0.04],
    ["decompress", 0.04], ["cannula", 0.03], ["ivstart", 0.03], ["insertiv", 0.03], ["placeiv", 0.03], ["io", 0.03],
    ["iv", 0.03], ["transfus", 0.02], ["blood", 0.02], ["suction", 0.04], ["accuvac", 0.04]
];
private _i = _table findIf {_name find (_x select 0) > -1};
if (_i > -1) exitWith {(_table select _i) select 1};
// an ACE bandage of a mod we do not know by name
[0, 0.12] select (getText (configFile >> "ace_medical_treatment_actions" >> _classname >> "category") == "bandage")
