#include "..\main\script_build.hpp"
// Exam gloves a medic wears while treating a casualty: 5 colors, each in 4 stages of blood (0 clean .. 3 soaked).
// Worn in the facewear slot, because that is the slot whose model the game binds to the whole man skeleton without
// taking up a vest, uniform or NVG. ACME_fnc_examGlovesOn puts a pair on (keeping the medic's own facewear and, for an
// ACE AX uniform, its gloves) and ACME_fnc_examGlovesOff gives them back. Not in the arsenal or random facewear.
// Model and pictures: tools/build_exam_gloves.py. The classes below must follow its COLORS and STAGES.

class CfgPatches {
    class acme_gloves {
        ACME_BUILD_CONFIG("acme_gloves");
        name = "ACME Exam Gloves";
        author = "mavis";
        units[] = {};
        weapons[] = {};
        requiredVersion = 2.18;
        requiredAddons[] = {"A3_Data_F", "A3_Anims_F_Config_Sdr", "cba_main", "cba_xeh", "cba_settings", "ace_common", "ace_medical_treatment", "ACM_Extended"};
        version = "1.0.0";
        versionStr = "1.0.0";
        versionAr[] = {1, 0, 0};
    };
};

class CfgFunctions {
    class ACME {
        class examGloves {
            file = "\acme_gloves\functions";
            class examGlovesPreInit {
                preInit = 1;
            };
            class examGlovesPostInit {
                postInit = 1;
            };
            class examGlovesOn {};
            class examGlovesOff {};
            class examGlovesBlood {};
            class examGlovesBloodFor {};
            class examGlovesClass {};
            class examGlovesTick {};
            class examGlovesUniformVariant {};
            class examGlovesUniformGloved {};
            class examGlovesUniformTwin {};
            class examGlovesHideSelections {};
            class examGlovesSwapUniform {};
            class examGlovesEngaged {};
            class examGlovesGesture {};
            class examGlovesDonFirst {};
            class examGlovesWear {};
        };
    };
};

// The gloves' hand gestures (ACME_fnc_examGlovesGesture): both arms only, so the legs keep walking. On: the right hand
// pulls the left cuff up, then the left the right. Off: each glove pinched at the cuff and ripped off. The _k files
// are made against the crouch's torso. RTMs: tools/build_glove_gestures.py.
class CfgMovesBasic {
    class ManActions {
        ACME_GlovesOn[] = {"ACME_GlovesOn", "Gesture"};
        ACME_GlovesOff[] = {"ACME_GlovesOff", "Gesture"};
        ACME_GlovesOnK[] = {"ACME_GlovesOnK", "Gesture"};
        ACME_GlovesOffK[] = {"ACME_GlovesOffK", "Gesture"};
        // empties the gesture layer (ACME_fnc_examGlovesGesture, before the first glove gesture after spawn)
        ACME_GlovesClear[] = {"GestureEmpty", "Gesture"};
    };
};

class CfgGesturesMale {
    class Default;
    class BlendAnims {
        ACME_GlovesArms[] = {
            "LeftShoulder", 1, "LeftArm", 1, "LeftArmRoll", 1, "LeftForeArm", 1, "LeftForeArmRoll", 1, "LeftHand", 1,
            "LeftHandRing", 1, "LeftHandPinky1", 1, "LeftHandPinky2", 1, "LeftHandPinky3", 1,
            "LeftHandRing1", 1, "LeftHandRing2", 1, "LeftHandRing3", 1,
            "LeftHandMiddle1", 1, "LeftHandMiddle2", 1, "LeftHandMiddle3", 1,
            "LeftHandIndex1", 1, "LeftHandIndex2", 1, "LeftHandIndex3", 1,
            "LeftHandThumb1", 1, "LeftHandThumb2", 1, "LeftHandThumb3", 1,
            "RightShoulder", 1, "RightArm", 1, "RightArmRoll", 1, "RightForeArm", 1, "RightForeArmRoll", 1, "RightHand", 1,
            "RightHandRing", 1, "RightHandPinky1", 1, "RightHandPinky2", 1, "RightHandPinky3", 1,
            "RightHandRing1", 1, "RightHandRing2", 1, "RightHandRing3", 1,
            "RightHandMiddle1", 1, "RightHandMiddle2", 1, "RightHandMiddle3", 1,
            "RightHandIndex1", 1, "RightHandIndex2", 1, "RightHandIndex3", 1,
            "RightHandThumb1", 1, "RightHandThumb2", 1, "RightHandThumb3", 1
        };
    };
    class States {
        class GestureFreezeStand;
        class ACME_GlovesOn: GestureFreezeStand {
            file = "\acme_gloves\anim\acme_gloves_on.rtm";
            mask = "ACME_GlovesArms";
            looped = 0;
            speed = -1.6;
            disableWeapons = 1;
            enableOptics = 0;
            canPullTrigger = 0;
            leftHandIKCurve[] = {0};
            rightHandIKCurve[] = {0};
            connectTo[] = {"GestureEmpty", 0.1};
            interpolateTo[] = {"GestureEmpty", 0.15};
        };
        class ACME_GlovesOff: ACME_GlovesOn {
            file = "\acme_gloves\anim\acme_gloves_off.rtm";
            speed = -1.0;
        };
        class ACME_GlovesOnK: ACME_GlovesOn {
            file = "\acme_gloves\anim\acme_gloves_on_k.rtm";
        };
        class ACME_GlovesOffK: ACME_GlovesOff {
            file = "\acme_gloves\anim\acme_gloves_off_k.rtm";
        };
    };
};

class CfgGlasses {
    class None;
    class ACME_ExamGloves_Base: None {
        author = "mavis";
        scope = 0;
        scopeArsenal = 0;
        scopeCurator = 0;
        displayName = "Exam Gloves";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        identityTypes[] = {};
        mass = 1;
        // camo is the glove; camo1..3 are small hidden triangles inside the forearm that keep the color's other
        // blood stages loaded, so a change of stage shows at once (tools/build_exam_gloves.py, PRELOAD)
        hiddenSelections[] = {"camo", "camo1", "camo2", "camo3"};
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        // not eyewear: no lens, no protection, no overlay
        ACE_Protection = 0;
        ACE_Resistance = 0;
        ACE_Overlay = "";
        ACE_OverlayDirt = "";
        ACE_OverlayCracked = "";
        ACE_TintAmount = 0;
        ACME_examGloves = 1;
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 0;
    };
    // ---- generated by tools/build_exam_gloves.py (glasses_classes): do not edit by hand
    class ACME_ExamGloves_Blue_0: ACME_ExamGloves_Base {
        scope = 2;
        scopeArsenal = 2;
        displayName = "Nitrile Gloves (Blue)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Blue_1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, light)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Blue_2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Blue_3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, blood-soaked)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_3_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Blue_0_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, clean, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Blue_1_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, light, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Blue_2_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Blue_3_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, blood-soaked, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_3_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Blue_0_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, clean, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Blue_1_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, light, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Blue_2_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Blue_3_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, blood-soaked, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_3_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Blue_0_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, clean, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Blue_1_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, light, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Blue_2_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, bloodied, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_2_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Blue_3_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Blue, blood-soaked, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_blue_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_blue_3_co.paa", "\acme_gloves\data\exam_glove_blue_0_co.paa", "\acme_gloves\data\exam_glove_blue_1_co.paa", "\acme_gloves\data\exam_glove_blue_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "blue";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Purple_0: ACME_ExamGloves_Base {
        scope = 2;
        scopeArsenal = 2;
        displayName = "Nitrile Gloves (Purple)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Purple_1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, light)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Purple_2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Purple_3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, blood-soaked)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_3_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Purple_0_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, clean, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Purple_1_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, light, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Purple_2_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Purple_3_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, blood-soaked, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_3_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Purple_0_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, clean, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Purple_1_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, light, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Purple_2_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Purple_3_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, blood-soaked, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_3_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Purple_0_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, clean, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Purple_1_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, light, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Purple_2_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, bloodied, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_2_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Purple_3_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Purple, blood-soaked, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_purple_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_purple_3_co.paa", "\acme_gloves\data\exam_glove_purple_0_co.paa", "\acme_gloves\data\exam_glove_purple_1_co.paa", "\acme_gloves\data\exam_glove_purple_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "purple";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Black_0: ACME_ExamGloves_Base {
        scope = 2;
        scopeArsenal = 2;
        displayName = "Nitrile Gloves (Black)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Black_1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, light)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Black_2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Black_3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, blood-soaked)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_3_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Black_0_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, clean, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Black_1_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, light, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Black_2_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Black_3_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, blood-soaked, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_3_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Black_0_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, clean, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Black_1_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, light, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Black_2_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Black_3_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, blood-soaked, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_3_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Black_0_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, clean, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Black_1_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, light, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Black_2_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, bloodied, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_2_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Black_3_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Black, blood-soaked, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_black_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_black_3_co.paa", "\acme_gloves\data\exam_glove_black_0_co.paa", "\acme_gloves\data\exam_glove_black_1_co.paa", "\acme_gloves\data\exam_glove_black_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "black";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Khaki_0: ACME_ExamGloves_Base {
        scope = 2;
        scopeArsenal = 2;
        displayName = "Nitrile Gloves (Khaki)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Khaki_1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, light)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Khaki_2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Khaki_3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, blood-soaked)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_3_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Khaki_0_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, clean, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Khaki_1_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, light, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Khaki_2_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Khaki_3_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, blood-soaked, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_3_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Khaki_0_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, clean, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Khaki_1_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, light, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Khaki_2_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Khaki_3_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, blood-soaked, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_3_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Khaki_0_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, clean, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Khaki_1_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, light, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Khaki_2_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, bloodied, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_2_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Khaki_3_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Khaki, blood-soaked, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_khaki_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_khaki_3_co.paa", "\acme_gloves\data\exam_glove_khaki_0_co.paa", "\acme_gloves\data\exam_glove_khaki_1_co.paa", "\acme_gloves\data\exam_glove_khaki_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "khaki";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Grey_0: ACME_ExamGloves_Base {
        scope = 2;
        scopeArsenal = 2;
        displayName = "Nitrile Gloves (Gray)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Grey_1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, light)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Grey_2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Grey_3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, blood-soaked)";
        model = "\acme_gloves\exam_gloves.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_3_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 0;
    };
    class ACME_ExamGloves_Grey_0_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, clean, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Grey_1_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, light, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Grey_2_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Grey_3_T1: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, blood-soaked, nicked)";
        model = "\acme_gloves\exam_gloves_t1.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_3_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 1;
    };
    class ACME_ExamGloves_Grey_0_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, clean, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Grey_1_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, light, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Grey_2_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Grey_3_T2: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, blood-soaked, split)";
        model = "\acme_gloves\exam_gloves_t2.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_3_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 2;
    };
    class ACME_ExamGloves_Grey_0_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, clean, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 0;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Grey_1_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, light, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 1;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Grey_2_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, bloodied, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_2_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_3_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_2.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_3.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 2;
        ACME_examGlovesTear = 3;
    };
    class ACME_ExamGloves_Grey_3_T3: ACME_ExamGloves_Base {
        scope = 1;
        displayName = "Nitrile Gloves (Gray, blood-soaked, torn)";
        model = "\acme_gloves\exam_gloves_t3.p3d";
        picture = "\acme_gloves\data\ui\exam_gloves_grey_ca.paa";
        hiddenSelectionsTextures[] = {"\acme_gloves\data\exam_glove_grey_3_co.paa", "\acme_gloves\data\exam_glove_grey_0_co.paa", "\acme_gloves\data\exam_glove_grey_1_co.paa", "\acme_gloves\data\exam_glove_grey_2_co.paa"};
        hiddenSelectionsMaterials[] = {"\acme_gloves\data\exam_glove_3.rvmat", "\acme_gloves\data\exam_glove_0.rvmat", "\acme_gloves\data\exam_glove_1.rvmat", "\acme_gloves\data\exam_glove_2.rvmat"};
        ACME_examGlovesColor = "grey";
        ACME_examGlovesStage = 3;
        ACME_examGlovesTear = 3;
    };
    // ---- end generated
};
