// ACME eFAST (dev only): preInit. Registers the settings, loads the generated constants and the chest map library,
// puts every session variable in its idle state and registers the multiplayer event.
// It runs on every machine, a dedicated server and a headless client included: the two global settings must exist
// there for CBA to hand them to the clients, the rest is plain data and code, and nothing here touches a display,
// the player or a camera.

#define EF_CAT ["ACME: Airway & Breathing", "Ultrasound (dev)"]

// ---- settings ----------------------------------------------------------------------------------------------------
// each variable gets its default before it is registered, so code that reads it before CBA has set it (another
// preInit, a condition that runs early) never meets nil.

// global (1): the server's value for everyone. gates new scans only; a running scan is not cut off.
if (isNil "ACME_allowUltrasound") then {ACME_allowUltrasound = true;};
["ACME_allowUltrasound", "CHECKBOX", ["Allow Handheld Ultrasound", "Allow new chest scans with the handheld ultrasound. Development build: the pictures on the panel are a first generated draft."], EF_CAT, true, 1, {}] call CBA_fnc_addSetting;

// the treatment action reads this by name (medicRequired = "ACME_skillUltrasound" in config.cpp)
if (isNil "ACME_skillUltrasound") then {ACME_skillUltrasound = 1;};
["ACME_skillUltrasound", "LIST", ["Handheld Ultrasound: Required Training", "Minimum ACE medical trait for scanning a chest with the handheld ultrasound."], EF_CAT, [[0, 1, 2], ["Everyone", "Medic", "Doctor"], 1], 1, {}] call CBA_fnc_addSetting;

// client (0): each player's own. read every frame of a scan, so a change takes effect at once.
if (isNil "ACME_EFAST_mouseMode") then {ACME_EFAST_mouseMode = 0;};
["ACME_EFAST_mouseMode", "LIST", ["Ultrasound: Probe Control", "Probe follows the cursor: the probe goes to the place on the chest under the mouse cursor. Relative mouse movement: each mouse stroke pushes the probe over the skin in that direction."], EF_CAT, [[0, 1], ["Probe follows the cursor", "Relative mouse movement"], 0], 0, {}] call CBA_fnc_addSetting;

// m of skin per unit of mouse movement (proof 2 ran at 0.4)
if (isNil "ACME_EFAST_sens") then {ACME_EFAST_sens = 0.4;};
["ACME_EFAST_sens", "SLIDER", ["Ultrasound: Mouse Sensitivity", "How far the probe travels for a mouse stroke. Used with relative mouse movement only."], EF_CAT, [0.05, 3, 0.4, 2], 0, {}] call CBA_fnc_addSetting;

if (isNil "ACME_EFAST_viewMode") then {ACME_EFAST_viewMode = 0;};
["ACME_EFAST_viewMode", "LIST", ["Ultrasound: View Orientation", "Which way is up in the scan view. Medic's forward at the top: the casualty lies across the picture, as the medic sees him. Casualty's head at the top: the chest stands upright in the picture."], EF_CAT, [[0, 1], ["Medic's forward at the top", "Casualty's head at the top"], 0], 0, {}] call CBA_fnc_addSetting;

if (isNil "ACME_EFAST_debug") then {ACME_EFAST_debug = false;};
["ACME_EFAST_debug", "CHECKBOX", ["Ultrasound: Debug Log", "Write lines starting with ACME_EFAST| to the RPT log while scanning."], EF_CAT, false, 0, {}] call CBA_fnc_addSetting;

// ---- generated constants, then the library that is built on them ---------------------------------------------------
// nodes.sqf: the chest box, the 24 reach poses, the phone pose, the camera, the rib tables (tools/build_efast.py)
call compile preprocessFileLineNumbers "\acme_efast\data\nodes.sqf";
// cage.sqf: the scanned rib cage and costal margin for ACME_fnc_efastUnder (pass 6; same table as the live picture)
call compile preprocessFileLineNumbers "\acme_efast\data\cage.sqf";

// CBA has already put the player's sensitivity in ACME_EFAST_sens above. The library only gives a missing setting
// its default (proof 2's copy set 0.4 outright); the value is carried across the call all the same.
private _sens = ACME_EFAST_sens;
if (isNil "ACME_fnc_efastLib") then {
    diag_log text "ACME_EFAST| init: ACME_fnc_efastLib is missing, the scan cannot work";
} else {
    call ACME_fnc_efastLib;
};
ACME_EFAST_sens = _sens;

// ---- session state, idle (missionNamespace; only the scanning medic's machine ever changes it) ---------------------
ACME_EFAST_on = false;                              // a scan is running here
ACME_EFAST_med = objNull; ACME_EFAST_cas = objNull; // medic (the local player), casualty
ACME_EFAST_th = 0; ACME_EFAST_v = 0; ACME_EFAST_psi = 0;    // probe place on the chest map and its rotation
ACME_EFAST_fr = [];                                 // chest frame of this frame [spine3 ASL, right, up, normal]
ACME_EFAST_cur = [];                                // [skin point, skin normal, probe axis, marker direction, fitted point]
ACME_EFAST_reachCur = -1;                           // reach pose shown (0..23), -1 none
ACME_EFAST_probe = objNull; ACME_EFAST_phone = objNull; ACME_EFAST_cam = objNull;
ACME_EFAST_cursor = [];                             // last cursor from the surface control, [] before the first event
ACME_EFAST_cursorTest = [];                         // test hook: [x, y] is used instead of the cursor
ACME_EFAST_camPause = false;                        // test hook: true = the tick leaves the camera alone
ACME_EFAST_stopReason = "";
ACME_EFAST_fitMs = 0;
// (the panel, fn_efastPanel.sqf: key of the picture shown; the WHOLE panel in px [x, y, w, h]; the picture inside it)
ACME_EFAST_panelKey = ""; ACME_EFAST_panelRect = [0, 0, 0, 0]; ACME_EFAST_panelPicRect = [0, 0, 0, 0];

// displays live in uiNamespace only, and that namespace outlasts a mission: no stale display from the last one
if (hasInterface) then {uiNamespace setVariable ["ACME_EFAST_display", displayNull];};

// ---- multiplayer -------------------------------------------------------------------------------------------------
if (isNil "ACME_fnc_efastSyncInit") then {
    diag_log text "ACME_EFAST| init: ACME_fnc_efastSyncInit is missing, other players will not see the probe";
} else {
    call ACME_fnc_efastSyncInit;
};

if (ACME_EFAST_debug) then {
    diag_log text format ["ACME_EFAST| init: %1 reach poses, interface %2, server %3, dedicated %4",
        count (missionNamespace getVariable ["ACME_EFAST_nodes", []]), hasInterface, isServer, isDedicated];
};
