/*
 * Where a rescuer is local: what he holds hangs at the height of his hands (the ends of a Talon or a wheeled carrier, a
 * lifted litter, what is lifted in front; not a tow or a casualty dragged by the collar, which work prone). Prone as he takes
 * hold, he gets up. Who lies down afterwards, or cannot get up, lets go: otherwise it hangs in the air over him.
 * (B451: knocked out and awake again a rescuer lies prone. He took the foot end like that, it was held at 0.4 of his eye
 * height, 15 cm off the ground, the litter hung aslant between the two, and after a few metres it was set down.)
 * Arguments: 0: rescuer, 1: he takes hold now <BOOL> (default: false; false: asked again and again while he holds it).
 * Returns: may he go on holding it <BOOL>.
 */
params [["_unit", objNull], ["_begins", false]];
if (isNull _unit || {!local _unit} || {!alive _unit} || {!isNull objectParent _unit} || {_unit getVariable ["ACE_isUnconscious", false]}) exitWith {true};
private _now = diag_tickTime;
if (_begins) then {
    // (three seconds to get up; none for the legs an abdominal tourniquet has taken, or for one a blast has just thrown down)
    private _cannot = _unit getVariable ["ACME_AAJT_zone3", false] || {(_unit getVariable ["ACME_blast_stanceToken", []]) isNotEqualTo []};
    _unit setVariable ["acme_sked_feet", [_now + ([3, 0] select _cannot), -10, -1, false]];
};
private _stance = stance _unit;
if (_stance != "PRONE") exitWith {
    if (_stance in ["STAND", "CROUCH"] && {(_unit getVariable ["acme_sked_feet", []]) isNotEqualTo []}) then {_unit setVariable ["acme_sked_feet", []];};
    true
};
(_unit getVariable ["acme_sked_feet", []]) params [["_until", -1], ["_told", -10], ["_lay", -1], ["_said", false]];
if (_lay < 0) then {_lay = _now;};
private _rises = _now < _until;
if (_rises && {_now - _told >= 1}) then {
    _told = _now;
    _unit playActionNow "PlayerStand";
};
private _holds = _rises || {_now - _lay < 0.5};
if (!_holds && {!_said}) then {
    _said = true;
    if (hasInterface && {_unit isEqualTo (call ace_common_fnc_player)}) then {["You cannot hold this lying down.", 2, _unit] call ace_common_fnc_displayTextStructured;};
};
_unit setVariable ["acme_sked_feet", [_until, _told, _lay, _said]];
_holds
