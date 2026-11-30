/* Display-only physical stock for one refresh. Count each cargo class once.
   [] requests the exact single-item fallback when a partial EFAK API is installed. */
params ["_holder"];
private _counts = createHashMap;
if (isNull _holder) exitWith {[_counts]};
private _kitCounts = createHashMap;
private _addCargo = {
    params ["_container", "_worn"];
    if (isNull _container) exitWith {};
    (getItemCargo _container) params ["_classes","_amounts"];
    {
        private _n = _amounts select _forEachIndex;
        _counts set [_x, (_counts getOrDefault [_x,0]) + _n];
        if (_worn && {local _holder} && {alive _holder} && {toLowerANSI _x find "acme_ivstartkit_" == 0}) then {
            {
                _kitCounts set [_x, (_kitCounts getOrDefault [_x,0]) + _n];
            } forEach getArray (configFile >> "CfgWeapons" >> _x >> "ACME_ivStartKitContents");
        };
    } forEach _classes;
};
if !(_holder isKindOf "CAManBase") exitWith {[_holder,false] call _addCargo; [_counts]};
if (!isNil "efak_medical_fnc_countItem" && {isNil "efak_medical_fnc_listItems"}) exitWith {[]};
{[_x,true] call _addCargo} forEach [uniformContainer _holder, vestContainer _holder, backpackContainer _holder];
if (!isNil "efak_medical_fnc_countItem") then {
    {
        if (getNumber (configFile >> "CfgWeapons" >> _x >> "ACM_isVial") > 0) then {
            _counts set [_x, [_holder,_x] call efak_medical_fnc_countItem];
        };
    } forEach ([_holder,0] call efak_medical_fnc_listItems);
};
{_counts set [_x, (_counts getOrDefault [_x,0]) + _y]} forEach _kitCounts;
[[_holder] call ACME_fnc_carrierInventoryGet,false] call _addCargo;
[_counts]
