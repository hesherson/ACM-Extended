/* What very fast breathing of his own costs a casualty in oxygen: the factor on his oxygen target, 1 = nothing (B452).
 *
 * ACM's oxygen step worked a factor out for a rate above the target rate and threw it away: the line had no
 * assignment, so fast breathing never did anything. Tuned before it was switched on (offline, the rate follows the
 * missing oxygen, so the two settle together):
 *   - ACM's gain for moderately fast breathing (up to 1.3 between the target rate and 30 a minute) is NOT taken over. It
 *     would lift a casualty who lies at 80 % today to 95 %, and so undo most of what a blocked airway, a collapsed lung
 *     or lost blood do.
 *   - Only the loss is used, and gentler than ACM's (10 % less from 38 a minute): nothing up to 34 a minute, then
 *     falling to 6 % less at 44 a minute and above. A casualty with blast lung or aspiration who lies at 90 % settles
 *     at about 87 %, one at 80 % at about 75 %; an awake casualty at 60 % at about 57 %. Up to 75 % nothing changes for a
 *     casualty without such a lung injury, because his rate stays under 34.
 *   - Not for breaths that a ventilator or a squeezed bag delivers: those have their own rules.
 *   - Not for a player who is only out of breath. ACE's fatigue raises his rate by itself (an empty stamina bar gives
 *     25 a minute, a long march under load more than 34): while that alone would bring him over the start, it costs
 *     nothing. The offline tuning had no exertion in it.
 * Numbers for mission makers: ACME_fastBreathingLoss = [from this rate, full loss at this rate, largest loss 0..1].
 * [casualty, breaths a minute, is a bag being squeezed for him, breaths a minute that his exertion alone asks for (0)]
 */
params ["_patient", ["_rate", 0], ["_bagged", false], ["_exertionRate", 0]];
if (_bagged || {_patient getVariable ["ACME_vent_driving", false]}) exitWith {1};

(missionNamespace getVariable ["ACME_fastBreathingLoss", [34, 44, 0.06]]) params [["_from", 34], ["_to", 44], ["_most", 0.06]];
if (_rate <= _from || {_most <= 0} || {_exertionRate > _from}) exitWith {1};
1 - ((_most min 1) * ((((_rate - _from) / ((_to - _from) max 0.1)) min 1)))
