/*
 * Is he in handcuffs, or does he hold his hands up (ACE captives)?
 * Arguments: 0: unit. Returns: <BOOL>.
 */
params [["_unit", objNull]];
_unit getVariable ["ace_captives_isHandcuffed", false] || {_unit getVariable ["ace_captives_isSurrendering", false]}
