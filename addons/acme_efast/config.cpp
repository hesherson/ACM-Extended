// ACME eFAST (dev only): handheld ultrasound chest scan. One extra PBO next to ACME, loaded as @acme_efast_dev.
// This file is packed as it stands (not binarized, not run through a preprocessor by tools/build_efast.py):
// no macros, no defines, no evaluated values. The one directive is the include of the generated gestures at the
// root, which the packer puts in place. Every base class used below is declared in its own scope first, and the
// addon that owns it is in requiredAddons.

class CfgPatches {
    class acme_efast {
        name = "ACME eFAST (dev only)";
        author = "mavis";
        units[] = {};
        weapons[] = {"ACME_HandheldUltrasound"};
        requiredVersion = 2.20;
        // A3_Ui_F: RscText, RscPicture, RscControlsGroupNoScrollbars, RscWebBrowser (the browser control needs
        // game 2.14 or later; requiredVersion 2.20 covers it, as in acme_atak). A3_Anims_F and A3_Anims_F_Config_Sdr:
        // CfgMovesBasic and CfgGesturesMale (GestureFreezeStand) for CfgGestures.hpp. cba_common:
        // CBA_MiscItem_ItemInfo. cba_settings and cba_xeh: the settings the preInit function registers.
        // ace_common: ACE_ItemCore. ace_medical_treatment: ace_medical_treatment_actions and CheckPulse.
        // ACM_Extended: the ACME function tag, the roll-to-back treatment runtime, ACME_CPR_Hold.
        requiredAddons[] = {
            "A3_Ui_F",
            "A3_Anims_F",
            "A3_Anims_F_Config_Sdr",
            "cba_main",
            "cba_common",
            "cba_xeh",
            "cba_settings",
            "ace_common",
            "ace_medical_treatment",
            "ACM_Extended"
        };
        version = "0.1.0";
        versionStr = "0.1.0";
        versionAr[] = {0, 1, 0};
    };
};

// Every function is ACME_fnc_<name>: the category goes into the mod's own tag class, as acme_tempusls does.
class CfgFunctions {
    class ACME {
        class efast {
            file = "\acme_efast\functions";
            class efastInit {
                preInit = 1;
            };
            class efastLib {};
            class efastCanScan {};
            class efastStart {};
            class efastBegin {};
            class efastTick {};
            class efastStop {};
            class efastMouseMove {};
            class efastMouseZ {};
            class efastMouseButton {};
            class efastPanel {};
            class efastImage {};
            class efastUnder {};
            class efastState {};
            class efastSyncInit {};
            class efastSyncSend {};
            class efastSyncRecv {};
            class efastSyncFrame {};
        };
    };
};

class CfgWeapons {
    class ACE_ItemCore;
    class CBA_MiscItem_ItemInfo;
    // The model is the placeholder probe the scan itself shows (tools/build_efast.py).
    class ACME_HandheldUltrasound: ACE_ItemCore {
        dlc = "ACM_Extended";
        scope = 2;
        scopeArsenal = 2;
        scopeCurator = 2;
        author = "mavis";
        displayName = "Handheld Ultrasound";
        descriptionShort = "Pocket ultrasound probe with a phone display, for chest scans";
        ACE_isMedicalItem = 1;
        picture = "\acme_efast\data\ui\ultrasound_ca.paa";
        model = "\acme_efast\data\probe.p3d";
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 8;
        };
    };
};

// The class is reopened without a parent because it has none where ACE defines it. CheckPulse is only a parent
// here, so it is declared and never reopened (a name may appear once per scope).
class ace_medical_treatment_actions {
    class CheckPulse;
    class ACME_ScanChestUltrasound: CheckPulse {
        displayName = "Scan Chest (Ultrasound)";
        displayNameProgress = "Preparing Ultrasound...";
        icon = "\acme_efast\data\ui\ultrasound_ca.paa";
        category = "examine";
        // 0 = everywhere (ACE's TREATMENT_LOCATIONS_ALL), restated so it does not hang on the parent
        treatmentLocations = 0;
        allowedSelections[] = {"Body"};
        items[] = {"ACME_HandheldUltrasound"};
        consumeItem = 0;
        // text = the name of a setting: 0 everyone, 1 medic, 2 doctor (fn_efastInit.sqf)
        medicRequired = "ACME_skillUltrasound";
        allowSelfTreatment = 0;
        treatmentTime = 1.5;
        condition = "[_medic, _patient] call ACME_fnc_efastCanScan";
        callbackStart = "";
        callbackProgress = "";
        callbackSuccess = "ACME_fnc_efastStart";
        callbackFailure = "";
        // no treatment animation: the scan puts the medic in its own kneel and arm poses once it begins
        animationMedic = "";
        animationMedicProne = "";
        animationMedicSelf = "";
        animationMedicSelfProne = "";
        sounds[] = {};
        litter[] = {};
        // ACM lays an unconscious casualty on his back while the progress bar runs, and takes him out of the
        // recovery position first: the chest is measured and the reach poses are built for a supine casualty.
        ACM_rollToBack = 1;
        ACM_cancelRecovery = 1;
        // the item has no ACM action-button class, so the menu shows the plain text button
        ACM_menuIcon = "";
    };
};

#include "CfgGestures.hpp"

class RscText;
class RscPicture;
class RscControlsGroupNoScrollbars;
class RscWebBrowser;
// The live picture (pass 4, made this way in pass 6b): web\efast_panel.html, packed as \acme_efast\ui\efast_panel.html,
// a renderer that draws the scan from a model of the trunk. The layout makes it with ctrlCreate (idc 86715) on the scan
// dialog after the picture, so it draws over it, at the picture's own rectangle, and loads the page into it. Entry for
// entry acme_atak's ACME_ATAK_Web, which runs its page on the same machine where the old dialog-declared control (zero
// size, disabled before loading) never sent a message. It stays enabled until the page says efast:loaded or
// efast:ready, then it is disabled so the cursor over the panel reaches the surface. Until the page says it has drawn
// (efast:ready), and for good when it does not within 3 s, the stored picture under it is the panel.
class ACME_EFAST_Web: RscWebBrowser {
    idc = -1;
    allowExternalURL = 0;
    url = "";
    x = 0;
    y = 0;
    w = 0.1;
    h = 0.1;
    colorBackground[] = {0, 0, 0, 1};
};

// The scan mode's dialog. It has no background and dims nothing: the 3D view (the medic's own view of the chest)
// stays visible, the dialog only gives the mouse cursor and holds the flat panel that mirrors the phone.
// Every panel control is placed at load by ACME_fnc_efastPanel ("layout") on a pixel grid, so the positions here
// are zero. The colors are the mod's flat theme (main/ui_theme.hpp) written out, since macros are not available:
// panel 0.067 0.071 0.078, surface 0.094 0.098 0.110, ink 0.953 0.945 0.929, secondary 0.796 0.816 0.855.
// Text heights are in screen pixels (16 at 1080, times the same whole scale factor the layout uses); the layout
// sets font and height again by script (fn_efastPanel.sqf), so the two agree.
class ACME_EFAST_Dialog {
    idd = 86700;
    movingEnable = 0;
    enableSimulation = 1;
    onLoad = "uiNamespace setVariable ['ACME_EFAST_display', _this select 0]; ['layout', _this select 0] call ACME_fnc_efastPanel;";
    onUnload = "uiNamespace setVariable ['ACME_EFAST_display', displayNull]; ['dialog closed'] call ACME_fnc_efastStop;";
    class controlsBackground {};
    class controls {
        // Transparent, over the whole screen, takes the mouse. A controls group and not a static, so that it gets
        // mouse events: its MouseMoving and MouseHolding report the cursor in dialog UI coordinates, correct in
        // every display mode (the mod's convention, fn_chestSealInit.sqf). The one cursor source of the scan.
        // Declared first so that the panel draws over it. The handlers are added by script (ACME_fnc_efastBegin).
        class EF_Surface: RscControlsGroupNoScrollbars {
            idc = 86701;
            x = "safeZoneXAbs";
            y = "safeZoneY";
            w = "safeZoneWAbs";
            h = "safeZoneH";
            colorBackground[] = {0, 0, 0, 0};
            class Controls {};
        };
        class EF_PanelBack: RscText {
            idc = 86710;
            style = 0;
            x = 0;
            y = 0;
            w = 0;
            h = 0;
            text = "";
            shadow = 0;
            colorText[] = {0.953, 0.945, 0.929, 1};
            colorBackground[] = {0.067, 0.071, 0.078, 0.92};
            font = "RobotoCondensed";
            sizeEx = "16 * pixelH * (1 max (round ((getResolution select 1) / 1080)))";
        };
        class EF_Header: EF_PanelBack {
            idc = 86711;
            text = "ULTRASOUND";
            colorBackground[] = {0.094, 0.098, 0.110, 1};
        };
        // Black until the first "update" sets a tile.
        class EF_Picture: RscPicture {
            idc = 86712;
            style = 48;
            x = 0;
            y = 0;
            w = 0;
            h = 0;
            text = "#(argb,8,8,3)color(0,0,0,1)";
            colorText[] = {1, 1, 1, 1};
            colorBackground[] = {0, 0, 0, 0};
        };
        // (pass 6b: the live picture's browser control is no longer declared here. It is made by the layout with
        // ctrlCreate from ACME_EFAST_Web (top of this file), the way acme_atak makes ACME_ATAK_Web: see fn_efastPanel.sqf.)
        class EF_Line1: EF_PanelBack {
            idc = 86713;
            colorBackground[] = {0, 0, 0, 0};
        };
        class EF_Line2: EF_Line1 {
            idc = 86714;
            colorText[] = {0.796, 0.816, 0.855, 1};
        };
        class EF_Hint: EF_PanelBack {
            idc = 86720;
            style = 2;
            text = "Move mouse: probe   Wheel: rotate   Right mouse button or Esc: finish";
            colorBackground[] = {0.067, 0.071, 0.078, 0.78};
        };
    };
};
