/*
 * ACE's canTreat (ace/addons/medical_treatment/functions/fnc_canTreat.sqf) with the same rules.
 * A held interaction key asks this for every treatment on every body part, about 1200 checks once a second for each
 * casualty in reach, and that was felt as a stutter of 60 ms (190 ms in a vehicle). Two things are different:
 * - a treatment's config is read, and its condition text compiled, once and not at every check;
 * - training, weapon, supplies, place and water are looked at once a frame for all body parts (treatmentMemo), and
 *   before the condition, which is the dear part.
 * No answer is kept longer than the frame.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: Body Part <STRING>
 * 3: Treatment <STRING>
 *
 * Return Value:
 * Can Treat <BOOL>
 *
 * Public: No
 */
params ["_medic", "_patient", "_bodyPart", "_classname"];

if (isNil "ACM_core_treatmentRecords") then {ACM_core_treatmentRecords = createHashMap};
private _record = ACM_core_treatmentRecords getOrDefault [_classname, 0];
if (_record isEqualTo 0) then {
    private _entry = configFile >> "ace_medical_treatment_actions" >> _classname;
    _record = [];
    if (isClass _entry) then {
        // A number may be written as the name of a setting: the name is kept and looked up at each check.
        private _fnc_number = {if (isText _this) then {getText _this} else {getNumber _this}};
        private _text = getText (_entry >> "condition");
        // One plain word is the name of a function or a setting, anything else is an expression.
        private _isName = _text != "" && {(_text splitString " ()[]{}<>=!&|,;:+-*/%^'""") isEqualTo [_text]};
        _record = [
            _entry,
            getArray (_entry >> "allowedSelections") apply {toLowerANSI _x},
            ["", _text] select _isName,
            compile _text,
            (_entry >> "allowSelfTreatment") call _fnc_number,
            (_entry >> "medicRequired") call _fnc_number,
            getArray (_entry >> "items"),
            (_entry >> "treatmentLocations") call _fnc_number,
            getNumber (_entry >> "allowedUnderwater") == 1,
            parseNumber (getText (_entry >> "category") != "examine")
        ];
    };
    ACM_core_treatmentRecords set [_classname, _record];
};
if (_record isEqualTo []) exitWith {false};

private _memo = [_medic, _patient] call ACM_core_fnc_treatmentMemo;
private _general = (_memo select 4) getOrDefault [_classname, 0];
if (_general isEqualTo 0) then {
    _record params ["_config", "", "", "", "_self", "_training", "_items", "_locations", "_underwater", "_kind"];
    private _fnc_value = {if (_this isEqualType "") then {missionNamespace getVariable [_this, 0]} else {_this}};
    private _fnc_trained = {
        if (_this in [0, 1, 2]) then {(_memo select 7) select _this} else {[_medic, _this] call ace_medical_treatment_fnc_isMedic}
    };
    _general = (_memo select 5) && {
        // In Zeus the rest does not matter.
        (_memo select 6) || {
            (
                _medic isNotEqualTo _patient || {
                    switch (_self call _fnc_value) do {
                        case 1: {true};
                        case 2: {2 call _fnc_trained};
                        default {false};
                    }
                }
            ) && {
                (_training call _fnc_value) call _fnc_trained
            } && {
                private _weapon = _memo select 8;
                if ((_weapon select _kind) isEqualTo 0) then {
                    _weapon set [_kind, [_medic, _patient, _config] call ace_medical_treatment_fnc_canTreat_holsterCheck];
                };
                _weapon select _kind
            } && {
                _items isEqualTo [] || {
                    if ((_memo select 9) isEqualTo 0) then {
                        // Cache loose inventory, carrier and vehicle cargo once per frame.
                        private _supplies = [];
                        {
                            _supplies append ([_x, 1] call ace_common_fnc_uniqueItems);
                            {
                                if (!isNull _x) then {_supplies append itemCargo _x; _supplies append magazineCargo _x};
                            } forEach [[_x] call ACME_fnc_carrierInventoryGet, objectParent _x];
                        } forEach ([[_medic, _patient], [_medic]] select (ace_medical_treatment_allowSharedEquipment == 2));
                        _memo set [9, _supplies arrayIntersect _supplies];
                    };
                    _items findAny (_memo select 9) != -1 || {
                        // EFAK's ACE override also checks usable kits, including nearby ground kits.
                        !isNil "efak_medical_fnc_countItem" && {[_medic, _patient, _items] call ace_medical_treatment_fnc_hasItem}
                    }
                }
            } && {
                private _fnc_vehicle = {_medic call ace_medical_treatment_fnc_isInMedicalVehicle || {_patient call ace_medical_treatment_fnc_isInMedicalVehicle}};
                private _fnc_facility = {_medic call ace_medical_treatment_fnc_isInMedicalFacility || {_patient call ace_medical_treatment_fnc_isInMedicalFacility}};
                switch (_locations call _fnc_value) do {
                    case 0: {true};
                    case 1: {call _fnc_vehicle};
                    case 2: {call _fnc_facility};
                    case 3: {call _fnc_vehicle || {call _fnc_facility}};
                    default {false};
                }
            } && {
                _underwater || {!(_memo select 10)}
            }
        }
    };
    (_memo select 4) set [_classname, _general];
    // The other body parts need not come this far.
    if (!_general) then {(_memo select 3) set [_classname, false]};
};
if (!_general) exitWith {false};

private _selections = _record select 1;
if !("all" in _selections || {_bodyPart in _selections}) exitWith {false};

private _config = _record select 0;
private _condition = _record select 3;
private _conditionName = _record select 2;
if (_conditionName != "") then {_condition = missionNamespace getVariable [_conditionName, _condition]};
if (_condition isEqualType {}) then {
    _condition = if (_condition isEqualTo {}) then {true} else {call _condition};
};
!isNil "_condition" && {_condition}
