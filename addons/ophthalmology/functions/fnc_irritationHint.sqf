#include "..\script_component.hpp"
/*
 * Author: mavis
 * One-time hint, the first time the local player gets grit in the eyes this mission:
 * it clears on its own, blinking (shown with the player's actual key) clears it faster,
 * and eyewash clears it at once.
 *
 * Return Value:
 * None
 *
 * Public: No
 */
if (!hasInterface || {missionNamespace getVariable [QGVAR(irritationHintShown), false]}) exitWith {};
GVAR(irritationHintShown) = true;

private _keyText = "Ctrl+Shift+F";
if (!isNil "CBA_fnc_getKeybind" && {!isNil "CBA_fnc_localizeKey"}) then {
    private _entry = [LSTRING(cba_name), QGVAR(blinking)] call CBA_fnc_getKeybind;
    if (!isNil "_entry" && {_entry isEqualType []} && {count _entry > 5}) then {
        private _bind = _entry select 5; // first keybind: [DIK code, [shift, ctrl, alt]]
        if (_bind isEqualType [] && {count _bind == 2} && {(_bind select 0) > 0}) then {
            private _localized = _bind call CBA_fnc_localizeKey;
            if (_localized isEqualType "" && {_localized != ""}) then {_keyText = _localized;};
        };
    };
};

[format [LLSTRING(irritation_hint), _keyText], 2.5, ACE_player, 14] call ACEFUNC(common,displayTextStructured);
