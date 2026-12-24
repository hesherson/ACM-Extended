/* Owner-only preparation of immutable source-funded return descriptors.
 * [mode,patient,request,bags] -> [valid,products]. No inventory mutation here.
 * Fresh products carry donor facts directly; no old session registry ID survives. */
params ["_mode","_patient","_request","_bags"];
if !(_mode in ["remove","pull","discard"] && {_request isEqualType ""} && {_request != ""} && {count _request <= 128}
    && {_bags isEqualType []} && {count _bags <= 32}) exitWith {[false,[]]};
private _products = [];
// B444: filled collection kits leave as real fresh whole blood bags (server-numbered donor items, transferable
// through Gear and labeled with their blood type), funded separately by the caller: [volume, donor facts] each.
private _freshGrants = [];
private _ok = true;
{
    if !(_x isEqualType [] && {count _x >= 7}) exitWith {_ok = false;};
    private _bag = _x;
    // This bag used tubing retained on the patient's installed apparatus. Its
    // exact-volume used product must not silently acquire an administration set.
    private _bagOnly = (_bag param [11,""]) isEqualTo "bagOnly";
    if (([0,1,2,3,4,5,6] findIf {isNil {_bag select _x}}) >= 0) exitWith {_ok = false;};
    _bag params ["_type","_remaining","_access","","","_blood","_volume"];
    if !(_type isEqualType "" && {_remaining isEqualType 0} && {finite _remaining} && {_remaining >= 0}
        && {_volume isEqualType 0} && {finite _volume} && {_volume > 0} && {_remaining <= _volume}
        && {_access isEqualType 0} && {finite _access} && {_blood isEqualType 0} && {finite _blood}) exitWith {_ok = false;};
    // Reattached used products can have a smaller actual fill at field 6.
    // Field 9 retains their manufacturer's capacity; neither value is a refill.
    private _capacity = _bag param [9,_volume];
    if !(_capacity isEqualType 0 && {finite _capacity} && {_capacity > 0}
        && {_capacity >= _remaining} && {_capacity <= 1e6}) then {_capacity = _volume;};
    private _useClock=[_bag,"native","get"] call ACME_fnc_bloodUseRow;
    private _timedBlood=_type in ["Blood","FreshBlood"] && {_useClock isNotEqualTo []};
    private _returned = if (_mode == "remove") then {[_remaining] call ACM_circulation_fnc_getReturnVolume} else {_remaining};
    private _administeredBlood = _type in ["Blood","FreshBlood"];
    if (_administeredBlood) then {_returned=_remaining;};
    if (_mode == "remove" && {_type == "FBTK"}) then {
        private _tol = missionNamespace getVariable ["ACME_fbtk_fullToleranceMl",1];
        if (!(_tol isEqualType 0) || {!finite _tol}) then {_tol = 1;};
        _tol = (_tol max 0) min 5;
        if (_remaining >= ((_volume - _tol) max 0)) then {_returned = _volume;};
    };
    if (_type in ["ACME_Empty","ACME_EmptySaline"]) then {_returned = 0;};
    private _fresh = [];
    if (_type == "FreshBlood") then {
        private _entry = [_bag param [7,-1],_bag param [10,[],[[]]],_blood] call ACME_fnc_freshBloodResolve;
        _fresh = if (_entry isEqualTo []) then {["freshMissingV1"]} else {["freshV1",_entry select 3,_entry select 4,_entry select 2]};
        if (_entry isNotEqualTo []) then {_blood = _entry select 2;} else {if !(_blood in [0,1,2,3,4,5,6,7]) then {_blood = -1;};};
        // Returning a partial fresh bag never rounds away donor-bearing product.
        _returned = _remaining;
    };
    if (_type == "FBTK" && {_returned > 0}) then {
        _blood = [_patient] call ACM_circulation_fnc_generateBloodType;
        _fresh = ["freshV1",alive _patient,([true] call ACME_fnc_clinicalClock),_blood];
        _type = "FreshBlood";
        if (_mode == "remove" && {_returned in [250,500]}) then {
            _freshGrants pushBack [_returned,+_fresh];
            _returned = 0;
        };
    };
    if (_returned > 0 && {_type != "FBTK"}) then {
        if (_mode != "remove" || {_type == "FreshBlood"} || {_administeredBlood}) then {
            private _id = format ["used_%1:%2:%3",_mode,_request,_forEachIndex];
            private _name = switch (_type) do {
                case "ACME_SalineY": {"Saline"}; case "PlasmaLyte": {"Plasma-Lyte A"};
                case "FreshBlood": {"Fresh blood"}; default {_type};
            };
            private _row = [_id,_type,_returned,_access,_blood,_capacity,_name,-1];
            if (_type == "FreshBlood") then {_row pushBack _fresh;};
            if (_bagOnly) then {
                if (count _row == 8) then {_row pushBack [];};
                _row pushBack "bagOnly";
            };
            if (_timedBlood) then {_row=[_row,"used","set",0,_useClock] call ACME_fnc_bloodUseRow;};
            if (_administeredBlood) then {
                while {count _row < 11} do {_row pushBack ([[], "", []] select (count _row - 8));};
                _row pushBack [[_patient,_request] call ACME_fnc_bloodRecipientKey, name _patient];
            };
            _products pushBack ["used",_row];
        } else {
            private _class = [_type,_returned,_blood] call ACM_circulation_fnc_formatFluidBagName;
            if !(_class isEqualType "" && {_class != ""} && {isClass (configFile >> "CfgWeapons" >> _class)}) exitWith {_ok = false;};
            _products pushBack ["item",_class];
        };
    };
    if (_mode == "remove" && {_type == "FBTK"} && {_returned <= 0}) then {
        private _class = format ["ACME_FieldBloodTransfusionKit_%1",_volume];
        if !(isClass (configFile >> "CfgWeapons" >> _class)) exitWith {_ok = false;};
        _products pushBack ["item",_class];
    };
} forEach _bags;
if (_ok) then {_ok = [_products] call ACME_fnc_resourceReturnProductsValid;};
[_ok,if (_ok) then {_products} else {[]},if (_ok) then {_freshGrants} else {[]}]
