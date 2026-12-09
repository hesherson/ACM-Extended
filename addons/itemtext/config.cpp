#include "..\main\script_build.hpp"
// Late-loaded, low-risk config corrections owned by ACM Extended.
// Requiring ACM_Extended guarantees the base item and treatment-action classes already exist before these patches.
class CfgPatches {
    class ACM_itemtext {
        ACME_BUILD_CONFIG("itemtext");
        version = "1.4.0";
        name = "ACME Late Config Patches";
        units[] = {};
        weapons[] = {};
        requiredVersion = 2.18;
        requiredAddons[] = {"ACM_Extended"};
        author = "mavis";
    };
};

// Direct Pressure owns its provider pose in the ACME runtime. Do not let the CheckPulse parent inject an ACE
// treatment animation first, because that inherited animation can perform a weapon draw/holster transition before
// callbackSuccess starts ACME_DirectPressureHold. Emptying all four animation properties makes the button go
// directly from the current provider state into the ACME-owned hold without a scripted weapon-selection prelude.
class ace_medical_treatment_actions {
    // restate ACME_DirectPressure's own parent from ACM_Extended. a modify without it resets the base class
    // (RPT: Updating base class CheckPulse->'') and the action loses everything it inherits from CheckPulse.
    class CheckPulse;
    class ACME_DirectPressure: CheckPulse {
        animationMedic = "";
        animationMedicProne = "";
        animationMedicSelf = "";
        animationMedicSelfProne = "";
    };
};
