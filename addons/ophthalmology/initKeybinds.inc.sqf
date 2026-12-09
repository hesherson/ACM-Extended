#include "\a3\ui_f\hpp\defineDIKCodes.inc"

if (!hasInterface) exitWith {};

[CBA_SETTINGS_CAT, QGVAR(blinking), LLSTRING(blink_action),
{
    if !(missionNamespace getVariable [QGVAR(enable), false]) exitWith {};
    if (isNull ACE_player || {!local ACE_player} || {!alive ACE_player}
        || {ACE_player getVariable ["ACE_isUnconscious",false]}) exitWith {};

    if (CBA_missionTime < (missionNamespace getVariable [QGVAR(nextBlink), -1])) exitWith {};
    GVAR(nextBlink) = CBA_missionTime + 0.4;

    [0.2, false] call FUNC(effectEyeBlink);

    // Blinking always works some light grit out; with luck (probability_treatment_dust) it clears more.
    // A heavy foreign body does not blink out: it clears slowly on its own or with eyewash.
    private _dustInjuryLight = ACE_player getVariable [QGVAR(dustInjuryLight), 0];
    if (_dustInjuryLight > 0) then {
        private _clear = 0.4;
        if ((random 100) < GVAR(probability_treatment_dust)) then {_clear = _clear + 0.5;};
        ACE_player setVariable [QGVAR(dustInjuryLight), ((_dustInjuryLight - _clear) max 0), true];
    };
}, "",
[DIK_F, [true, true, false]], false] call CBA_fnc_addKeybind;
// [DIK, [shift, ctrl, alt]]
