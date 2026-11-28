/* [patient] -> is he being ventilated through the BVM channel right now.
 *
 * Manual breaths (2026-11-27): a bag in a provider's hands ventilates only while he squeezes it. ACM_core_fnc_bvmActive
 * says "a provider has the bag on the face" (it also marks the provider as busy, so it stays as it is); this says
 * "and breaths are going in": one within ACME_bvm_manualFreshSec (10 s). Every body system that counts bagging as
 * ventilation asks here, so holding the bag without squeezing it does nothing for the casualty.
 * A ventilator, whose provider on this channel is the casualty himself, is ventilating whenever it is active.
 * The stamp is ACME_bvm_lastBreathServer (serverTime, public, written by the casualty's owner for every accepted
 * breath), so every machine gives the same answer.
 */
params [["_patient", objNull, [objNull]]];
if (isNull _patient) exitWith {false};
if !([_patient] call ACM_core_fnc_bvmActive) exitWith {false};
if ((_patient getVariable ["ACM_breathing_BVM_provider", objNull]) isEqualTo _patient) exitWith {true};
(serverTime - (_patient getVariable ["ACME_bvm_lastBreathServer", -1e9])) < (missionNamespace getVariable ["ACME_bvm_manualFreshSec", 10])
