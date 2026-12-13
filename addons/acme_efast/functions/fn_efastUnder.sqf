// ACME eFAST (dev only): what lies under a place on the chest map.
//   [th, v] call ACME_fnc_efastUnder -> HashMap
// th = degrees round the trunk axis (0 = midline, + = the casualty's right), v = m along the trunk from spine3
// toward the head: the same chest map the probe moves on.
//
// Pass 6: the map is the rib cage of a scanned adult skeleton (data\cage.sqf, BodyParts3D), the same table the live
// picture (usrender.js, cageBands and under()) uses, so the label, the stored picture and the live picture agree.
// Bands between the 2-degree rows are interpolated as the renderer does.
// (pass 6 run fix: the two rows are _rowA/_rowB; SQF names ignore case, so _A was the same variable as _a)
//
// Keys:
//   "view"          "bone" (sternum), "rib" (a rib or its cartilage under the contact point), "ics" (between two
//                   ribs), "sub" (below the costal margin, including the heart window under the xiphoid)
//   "side"          "left" | "right" | "midline": the casualty's own
//   "rib"           the rib's number in the "rib" view, else 0
//   "space"         the intercostal space's number in the "ics" view, else 0
//   "line"          "midline", "parasternal", "midclavicular", "anterior axillary", "mid-axillary", "posterior axillary"
//   "bone"          "rib 4", "costal cartilage 5", "intercostal space 3", "sternal body", "under the xiphoid", ...
//   "organ"         what a probe would look at there
//   "cmUnderNotch"  cm along the trunk under the sternal notch, one decimal
//   "cmMargin"      the costal margin at this angle, cm under the notch
//   "lung"          true where the map has lung behind the chest wall (a rib or a space down to the 6th, at the
//                   flank down to the 8th)
params [["_th", 0, [0]], ["_v", 0, [0]]];

private _a = abs _th;
private _d = (ACME_EFAST_vN - _v) * 100;
private _dm = _d * 10;

// the costal margin, cm under the notch
private _tab = ACME_EFAST_cageMargin;
private _n = count _tab;
private _margin = (_tab select (_n - 1)) select 1;
private _found = false;
for "_i" from 1 to (_n - 1) do {
    if (!_found) then {
        (_tab select _i) params ["_t1", "_d1"];
        if (_a <= _t1) then {
            (_tab select (_i - 1)) params ["_t0", "_d0"];
            _margin = _d0 + (_d1 - _d0) * (_a - _t0) / (_t1 - _t0);
            _found = true;
        };
    };
};

// the bands at this angle: [top mm, bottom mm, code], interpolated between the 2-degree rows
private _rows = ACME_EFAST_cageBands;
private _f = ((_a min 140) max 0) / 2;
private _i = floor _f min ((count _rows) - 2);
private _t = _f - _i;
private _rowA = _rows select _i;
private _rowB = _rows select (_i + 1);
private _twin = {
    params ["_row", "_b"];
    private _hit = [];
    {
        if (_hit isEqualTo [] && {(_x select 2) == (_b select 2)} && {abs ((_x select 0) - (_b select 0)) < 15} && {abs ((_x select 1) - (_b select 1)) < 15}) then {_hit = _x;};
    } forEach _row;
    _hit
};
private _bands = [];
{
    private _m = [_rowB, _x] call _twin;
    if !(_m isEqualTo []) then {
        _bands pushBack [(_x select 0) + ((_m select 0) - (_x select 0)) * _t, (_x select 1) + ((_m select 1) - (_x select 1)) * _t, _x select 2];
    } else {
        if (_t < 0.5) then {_bands pushBack _x;};
    };
} forEach _rowA;
if (_t >= 0.5) then {
    {
        if (([_rowA, _x] call _twin) isEqualTo []) then {_bands pushBack _x;};
    } forEach _rowB;
};

private _side = if (_a < 6) then {"midline"} else {["left", "right"] select (_th > 0)};
private _line = if (_a < 6) then {"midline"} else {
    if (_a < 22) then {"parasternal"} else {
        if (_a < 55) then {"midclavicular"} else {
            if (_a < 80) then {"anterior axillary"} else {
                if (_a < 98) then {"mid-axillary"} else {"posterior axillary"}
            }
        }
    }
};

private _view = "";
private _bone = "";
private _rib = 0;
private _space = 0;

// the sternum first
{
    if (_view == "" && {floor ((_x select 2) / 16) == 3} && {_dm >= (_x select 0)} && {_dm <= (_x select 1)}) then {
        _view = "bone";
        _bone = if (_d < 4.5) then {"manubrium"} else {["xiphoid", "sternal body"] select (_d < 14)};
    };
} forEach _bands;

if (_view == "") then {
    if (_d > _margin) then {
        _view = "sub";
        _bone = ["below the costal margin", "under the xiphoid"] select (_a < 30);
    } else {
        private _above = 0;
        {
            private _ty = floor ((_x select 2) / 16);
            private _k = (_x select 2) mod 16;
            if (_ty != 3) then {
                if (_view == "" && {_dm >= (_x select 0)} && {_dm <= (_x select 1)}) then {
                    _view = "rib"; _rib = _k;
                    _bone = format [["rib %1", "costal cartilage %1"] select (_ty == 2), _k];
                };
                if ((_x select 1) < _dm && {_k > _above}) then {_above = _k;};
            };
        } forEach _bands;
        if (_view == "") then {
            _view = "ics";
            _space = _above max 1;
            _bone = format ["intercostal space %1", _space];
            // at the flank, below the lung's lower edge the probe looks through the space at liver or spleen
            private _le = ACME_EFAST_lungEdge;
            private _edge = (_le select ((count _le) - 1)) select 1;
            private _got = false;
            for "_j" from 1 to ((count _le) - 1) do {
                if (!_got) then {
                    (_le select _j) params ["_u1", "_e1"];
                    if (_a <= _u1) then {(_le select (_j - 1)) params ["_u0", "_e0"]; _edge = _e0 + (_e1 - _e0) * (_a - _u0) / (_u1 - _u0); _got = true;};
                };
            };
            if (_a >= 55 && {_d > _edge + 1}) then {_view = "sub"; _bone = _bone + " (below the lung)";};
        };
    };
};

private _k = _space max _rib;
private _right = _side == "right";
private _organ = "";
if (_view == "bone") then {
    _organ = ["bone; great vessels", "bone; heart behind the lower half"] select (_d > 7);
} else {
    if (_view == "sub" && {_a < 30}) then {
        _organ = "heart (subxiphoid view), liver in front";
    } else {
        if (!_right && {_a < 55} && {_k >= 3} && {_k <= 5}) then {
            _organ = ["heart apex / lung edge", "heart (parasternal window)"] select (_a < 30);
        } else {
            if (_k > 0 && {_k <= ([6, 4] select (_a < 55))}) then {
                _organ = "lung: pleural line (pneumothorax view)";
            } else {
                if (_k > 0 && {_k <= ([8, 6] select (_a < 55))}) then {
                    _organ = if (_a >= 55) then {"lung base and diaphragm (hemothorax view)"} else {
                        ["heart apex / stomach", "liver dome under lung"] select _right
                    };
                } else {
                    _organ = if (_a >= 55) then {
                        ["spleen, left kidney (LUQ view)", "liver, right kidney (RUQ view)"] select _right
                    } else {
                        ["stomach / spleen tip", "liver"] select _right
                    };
                };
            };
        };
    };
};

createHashMapFromArray [
    ["view", _view],
    ["side", _side],
    ["rib", _rib],
    ["space", _space],
    ["line", _line],
    ["bone", _bone],
    ["organ", _organ],
    ["cmUnderNotch", (round (_d * 10)) / 10],
    ["cmMargin", _margin],
    ["lung", _view != "sub" && {_k > 0} && {_k <= ([8, 6] select (_a < 55))}]
]
