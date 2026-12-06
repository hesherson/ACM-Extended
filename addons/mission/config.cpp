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
        weapons[] = {};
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
        class ACM_TestZone_Carriers: ACM_TestZone {
            directory = "x\ACM\addons\mission\ACM_TestZone_Carriers.VR";
            overviewText = "Train in a field hospital equipped with six wheeled Talon litters and IV poles.";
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
        class ACM_TestZone_Carriers: ACM_TestZone {
            directory = "x\ACM\addons\mission\ACM_TestZone_Carriers.VR";
            overviewText = "Train in a field hospital equipped with six wheeled Talon litters and IV poles.";
        };
    };
};
