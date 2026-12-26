#include "..\script_component.hpp"
/*
 * Author: ACM Extended Fork
 * GUI-owned integration point for restoring ACE medical-menu refresh after a procedure display closes.
 *
 * B453: the restored refresh belongs to the menu that is open now. Until then ACE's bare menuPFH was added, tied to
 * no display. One frame after a menu opens its own renderer drives it and the global handle is -1
 * (fn_registerMedicalMenuOpenRuntime.sqf), so every call with a menu open added one beside the live renderer, and
 * the menu's close removes only the handler its display owns (overrides\fnc_onMenuClose.sqf). The bare one then ran
 * to the end of the mission and called closeDialog 0 whenever the player was out of reach of the last menu's
 * casualty, or a chest seal, IV or thoracostomy screen was up: progress bars ended at once and screens shut on
 * their first frame (four players, 2026-12-25: still so 5 min later).
 */
private _display = uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull];
if (isNull _display) exitWith {false};
if !((missionNamespace getVariable ["ace_medical_gui_menuPFH", -1]) isEqualTo -1) exitWith {false};
if (isNil "ace_medical_gui_fnc_menuPFH") exitWith {false};
// this menu's own renderer runs: there is nothing to restore
private _renderer = uiNamespace getVariable ["ACME_medicalMenuRendererPFH", -1];
if (_renderer isEqualType 0 && {_renderer >= 0}) exitWith {false};
// recorded on the display, so that the menu's close removes it; and it ends itself once that menu is gone or replaced
private _pfh = [{
    params ["_args", "_idPFH"];
    _args params ["_display"];
    if (isNull _display || {_display isNotEqualTo (uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull])}) exitWith {
        [_idPFH] call CBA_fnc_removePerFrameHandler;
        if ((missionNamespace getVariable ["ace_medical_gui_menuPFH", -1]) isEqualTo _idPFH) then {
            missionNamespace setVariable ["ace_medical_gui_menuPFH", -1];
        };
    };
    call ace_medical_gui_fnc_menuPFH;
}, 0, [_display]] call CBA_fnc_addPerFrameHandler;
_display setVariable ["ACME_medicalMenuPFH", _pfh];
missionNamespace setVariable ["ace_medical_gui_menuPFH", _pfh];
true
