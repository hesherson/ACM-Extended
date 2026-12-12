#include "..\main\script_build.hpp"
// ACME torso zones (DEV ONLY). Gives every torso hit a real place (side, upper/lower chest, upper/lower abdomen,
// pelvis, front/back) on top of ACE's single "Body" part, keeps ACM's one pleural air pool and one blood pool but
// records which lung holds them, and splits the medical menu torso into those zones. ACE treatment stays on "Body".
class CfgPatches {
    class acme_torso {
        ACME_BUILD_CONFIG("acme_torso");
        name = "ACME Torso Zones (dev)";
        author = "ACME";
        units[] = {};
        weapons[] = {};
        requiredVersion = 2.20;
        requiredAddons[] = {"cba_main", "cba_common", "cba_xeh", "ace_common", "ace_medical_engine", "ace_medical_gui", "ace_medical_treatment", "ACM_breathing", "ACM_circulation", "ACM_gui", "ACM_Extended"};
        version = "1.0.0";
        versionStr = "1.0.0";
        versionAr[] = {1, 0, 0};
    };
};
class CfgFunctions {
    class ACME {
        class torso {
            file = "\acme_torso\functions";
            class tzInit {postInit = 1;};
            class tzFrame {};
            class tzLocate {};
            class tzZone {};
            class tzHitPart {};
            class tzHitPartRecv {};
            class tzCapture {};
            class tzRefine {};
            class tzChestFactor {};
            class tzVents {};
            class tzPleuraRead {};
            class tzPleuraCommit {};
            class tzPleuraAdd {};
            class tzPleuraSet {};
            class tzPleuraMove {};
            class tzSideShare {};
            class tzOnlyTractSide {};
            class tzTubeDrain {};
            class tzLungState {};
            class tzSides {};
            class tzSpots {};
            class tzActive {};
            class tzLabel {};
            class tzBodyImage {};
            class tzRegionActions {};
            class tzRegionOf {};
            class tzInjuryList {};
            class tzReset {};
        };
    };
};
// HitPart fires on the SHOOTER's machine with the exact point of impact; the handler forwards it to the patient
// owner. One handler per unit, run only when a unit is actually hit.
class Extended_HitPart_EventHandlers {
    class CAManBase {
        class acme_torso {
            hitPart = "_this call ACME_fnc_tzHitPart";
        };
    };
};

// Invisible click target for the torso in the medical menu (picks Chest or Abdomen/groin by cursor position) in the medical menu (same transparent style as ACE's body part buttons).
class RscButton;
class ACME_tz_RegionButton: RscButton {
    idc = -1;
    text = "";
    colorBackground[] = {0, 0, 0, 0};
    colorBackgroundActive[] = {0, 0, 0, 0};
    colorBackgroundDisabled[] = {0, 0, 0, 0};
    colorFocused[] = {0, 0, 0, 0};
    colorShadow[] = {0, 0, 0, 0};
    colorBorder[] = {0, 0, 0, 0};
    offsetX = 0;
    offsetY = 0;
    offsetPressedX = 0;
    offsetPressedY = 0;
};

// Torso procedures per menu region (class names in ace_medical_treatment_actions). chest[] are hidden while
// Abdomen/groin is picked, abdomen[] while Chest is picked; anything not listed shows for both.
class ACME_tz_regionActions {
    chest[] = {"InspectChest", "ACME_InspectChest", "UseStethoscope", "MeasureBloodPressureStethoscope",
        "ApplyChestSeal", "ACME_ApplyChestSeal", "ACME_BurpChestSeal", "PerformNCD", "ACME_tz_PerformNCD_Right",
        "ACME_tz_PerformNCD_Left", "ACME_PerformNARSPEAR", "PerformThoracostomy", "PerformThoracostomy_Kit",
        "ACME_PerformThoracostomy", "ACME_AdjustThoracostomy", "ACME_InsertChestTube", "ACME_DrainFluid_ACCUVAC",
        "ACME_DrainFluid_SuctionBag", "ACME_ResealChestTube", "ACME_CloseIncision", "ACME_SutureChestTube",
        "AED_ApplyPads", "InsertIO_FAST1", "RemoveIO_FAST1", "CPR", "ACME_ExposeChestHPMK", "ACME_CoverChestHPMK",
        "ACME_SwapVentBattery"};
    abdomen[] = {"ACME_ApplyAAJT_Zone3", "ACME_RemoveAAJT_Zone3"};
};

// Sided needle decompression. ACM's own "Perform NCD" (NCD kit) has no side, so in dev it is replaced by a Right
// and a Left action; only the side that holds the air is relieved, the wrong side gets a new small puncture.
// (The NAR SPEAR and the chest-seal step already take their side from where the needle is placed.)
class ACE_Medical_Treatment_Actions {
    class CheckBreathing;
    class ApplyChestSeal: CheckBreathing {};
    class PerformNCD: ApplyChestSeal {
        condition = "false";
    };
    class ACME_tz_PerformNCD_Right: PerformNCD {
        displayName = "Perform NCD (Right Chest)";
        condition = "ACM_breathing_pneumothoraxEnabled && {_patient getVariable ['ACM_breathing_ChestInjury_State', false]}";
        callbackSuccess = "[_medic, _patient, 'right'] call ACM_breathing_fnc_performNCD";
    };
    class ACME_tz_PerformNCD_Left: ACME_tz_PerformNCD_Right {
        displayName = "Perform NCD (Left Chest)";
        callbackSuccess = "[_medic, _patient, 'left'] call ACM_breathing_fnc_performNCD";
    };
};
