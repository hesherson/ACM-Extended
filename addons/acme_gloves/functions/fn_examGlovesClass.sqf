// The nitrile gloves' facewear class for a color (its index 0..4, as in the ACME_examGloves_color setting), a stage
// of blood (0 clean .. 6 soaked) and of tearing (0 whole, 1 nicked, 2 split, 3 torn open, 4..6 stripped fingers). acme_gloves/config.cpp
// has one class for each (written by tools/build_exam_gloves.py).
params [["_color", 0, [0]], ["_stage", 0, [0]], ["_tear", 0, [0]]];
private _names = ["Blue", "Purple", "Black", "Khaki", "Grey"];
_tear = (_tear max 0) min 6;
format ["ACME_ExamGloves_%1_%2%3", _names select ((_color max 0) min 4), (_stage max 0) min 6, ["", format ["_T%1", _tear]] select (_tear > 0)]
