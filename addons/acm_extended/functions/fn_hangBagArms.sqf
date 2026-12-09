/* B430, two bags up (one per hand): the arm gesture for the hands a provider has bags in.
 * ACME_hang_Hand is the hand of the first bag (0 right, the default; 1 left, after the right bag came down and the
 * left one stayed up); a second bag (ACME_hang2_Active) is in the other hand.
 * _what: "hold"  = the held state for the hands in use
 *        "down"  = every raised arm lowers (the hold ends)
 *        "raise" = the free arm rises beside the one that keeps holding
 *        "drop"  = one of two arms lowers and the other keeps holding (_hand: the hand that lowers)
 * Returns the standing ManActions name (fn_hangBagGesture.sqf picks the crouch version). */
params [["_medic", objNull, [objNull]], ["_what", "hold", [""]], ["_hand", 0, [0]]];
private _first = _medic getVariable ["ACME_hang_Hand", 0];
private _two = _medic getVariable ["ACME_hang2_Active", false];
switch (_what) do {
    case "hold": {
        if (_two) then {"ACME_HangBag2Hold"} else {
            [missionNamespace getVariable ["ACME_hang_gesture", "ACME_HangBagArmHold"], "ACME_HangBagLArmHold"] select _first
        }
    };
    case "down": {
        if (_two) then {"ACME_HangBag2Down"} else {
            [missionNamespace getVariable ["ACME_hang_gestureOut", "ACME_HangBagArmDown"], "ACME_HangBagLArmDown"] select _first
        }
    };
    case "raise": {["ACME_HangBag2LUp", "ACME_HangBag2RUp"] select _first};
    case "drop": {["ACME_HangBag2RDown", "ACME_HangBag2LDown"] select _hand};
    default {""};
};
