#include "..\main\script_build.hpp"
#include "script_component.hpp"

class CfgPatches {
    class ADDON {
        ACME_BUILD_CONFIG("mission");
        name = COMPONENT_NAME;
        units[] = {
            QGVAR(TrainingPatient),
            QGVAR(TrainingCivilian),
            "ACME_ModuleFullHealFacility",
            "ACME_ModuleElevationOverride"
        };
        weapons[] = {"ACME_TestZone_Talon"};
        requiredVersion = REQUIRED_VERSION;
        requiredAddons[] = {
            "A3_Characters_F",
            "cba_main",
            "ace_main",
            "ace_medical_treatment",
            "ACM_main",
            "acme_sked_ace"
        };
        author = AUTHOR;
        VERSION_CONFIG;
    };
};

class CfgWeapons {
    class ItemCore;
    class InventoryItem_Base_F;
    class ACME_TestZone_Talon: ItemCore {
        scope = 1;
        author = "mavis";
        displayName = "Talon II (folded)";
        descriptionShort = "Use Equipment in the self-interaction menu to place the folded litter.";
        model = "\acme_talon\talon_folded.p3d";
        picture = "\acme_sked\data\ui\icon_sked_ca.paa";
        class ItemInfo: InventoryItem_Base_F {mass = 160;};
    };
};

#include "CfgVehicles.hpp"
#include "CfgFactionClasses.hpp"
#include "CfgEventHandlers.hpp"
#include "RscDisplayMain.hpp"

class CfgMissions {
    class Missions
    {
        class ACM_TestZone
        {
            directory = "x\ACM\addons\mission\ACM_TestZone.VR";
            author = "mavis";
            overviewPicture = "\acm_extended\ui\ACME_logo.paa";
            overviewText = "#1 Malpractice Simulator™";
        };
    };
    class MPMissions
    {
        class ACM_TestZone
        {
            directory = "x\ACM\addons\mission\ACM_TestZone.VR";
            author = "mavis";
            overviewPicture = "\acm_extended\ui\ACME_logo.paa";
            overviewText = "#1 Malpractice Simulator™";
        };
    };
};
