// Take a medic's exam gloves off and give back what was there before: the own facewear and, when it was changed for
// its variant without gloves, the own uniform. Where the medic is local (where the gloves were put on). When the
// gloves were already replaced by something else (someone put a gas mask on the medic, the arsenal), that is left on
// and the own facewear goes into the medic's inventory instead.
// The gloves are pulled off with the quick doffing gesture (about 1 s, upper body only, the medic keeps moving) and
// come off when the hands have done it (2026-12-11, mavis: "when the gloves are taken off ... the doffing animation
// quickly plays instead of them just appearing off the hands"). Where no gesture can play (in a vehicle, prone,
// unconscious, dead, or gestures turned off with ACME_examGloves_gestures) they come off at once.
// _rip: kept for old callers (the medic walked away from the casualty); it is the same doff now.
// _now: off at once, no gesture: death (the body and a respawn's saved loadout keep the own gear), the arsenal
// opening (it must see the own gear), the gloves already replaced by something else.
params ["_unit", ["_rip", false], ["_now", false]];
if (isNull _unit) exitWith {};
if (!local _unit) exitWith {};
if (!_now) exitWith {
    if (_unit getVariable ["ACME_examGloves_ripping", false]) exitWith {};
    if ((_unit getVariable ["ACME_examGloves_state", []]) isEqualTo []) exitWith {[_unit, false, true] call ACME_fnc_examGlovesOff;};
    if !([_unit, "off"] call ACME_fnc_examGlovesGesture) exitWith {[_unit, false, true] call ACME_fnc_examGlovesOff;};
    _unit setVariable ["ACME_examGloves_ripping", true];
    [{
        params ["_unit"];
        // a treatment begun during the doff keeps the pair on (ACME_fnc_examGlovesOn cancels the doff)
        if !(_unit getVariable ["ACME_examGloves_ripping", false]) exitWith {};
        _unit setVariable ["ACME_examGloves_ripping", nil];
        [_unit, false, true] call ACME_fnc_examGlovesOff;
    }, [_unit], 0.9] call CBA_fnc_waitAndExecute;
};
_unit setVariable ["ACME_examGloves_ripping", nil];
private _state = _unit getVariable ["ACME_examGloves_state", []];
private _facewear = _unit getVariable ["ACME_examGloves_facewear", ""];
if (_state isNotEqualTo []) then {_facewear = _state select 0;};
_unit setVariable ["ACME_examGloves_state", nil];
_unit setVariable ["ACME_examGloves_holds", nil];
_unit setVariable ["ACME_examGloves_facewear", nil, true];
ACME_examGloves_units = (missionNamespace getVariable ["ACME_examGloves_units", []]) - [_unit];

private _worn = goggles _unit;
if (getNumber (configFile >> "CfgGlasses" >> _worn >> "ACME_examGloves") == 1) then {
    removeGoggles _unit;
    if (_facewear isNotEqualTo "") then {_unit addGoggles _facewear;};
} else {
    if (_facewear isNotEqualTo "" && {_worn isNotEqualTo _facewear}) then {
        [_unit, _facewear] call ace_common_fnc_addToInventory;
    };
};
if (_state isNotEqualTo []) then {
    _state params ["", "_ownUniform", "_variant"];
    // back to the own uniform only if the variant is still what is worn (it may have been changed since)
    if (_ownUniform isNotEqualTo "" && {uniform _unit isEqualTo _variant}) then {
        [_unit, _ownUniform] call ACME_fnc_examGlovesSwapUniform;
    };
    // the uniform's own gloves, when they were hidden and the uniform is still the one worn
    if (uniform _unit isEqualTo (_state param [12, ""])) then {
        {_unit setObjectTextureGlobal _x;} forEach (_state param [11, []]);
    };
};
