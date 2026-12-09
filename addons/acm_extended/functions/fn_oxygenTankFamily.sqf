// Return the matching tank row index for magazines using the same oxygen charge scale.
params ["_class", "_types"];
if (isNil "ACME_oxygenTankFamilyCache") then {ACME_oxygenTankFamilyCache = createHashMap;};
private _row = ACME_oxygenTankFamilyCache get _class;
if (isNil "_row") then {
    _row = _types findIf {(_x select 0) == _class};
    if (_row < 0) then {
        private _magazines = configFile >> "CfgMagazines";
        private _capacity = getNumber (_magazines >> _class >> "count");
        _row = _types findIf {
            _capacity == (_x select 2) && {_class isKindOf [_x select 0, _magazines]}
        };
    };
    ACME_oxygenTankFamilyCache set [_class, _row];
};
_row
