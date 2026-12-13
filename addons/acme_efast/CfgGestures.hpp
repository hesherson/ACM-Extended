// written by tools/build_efast.py: do not edit
class CfgMovesBasic {
    class ManActions {
        ACME_EFAST_R0[] = {"ACME_EFAST_R0", "Gesture"};
        ACME_EFAST_R1[] = {"ACME_EFAST_R1", "Gesture"};
        ACME_EFAST_R2[] = {"ACME_EFAST_R2", "Gesture"};
        ACME_EFAST_R3[] = {"ACME_EFAST_R3", "Gesture"};
        ACME_EFAST_R4[] = {"ACME_EFAST_R4", "Gesture"};
        ACME_EFAST_R5[] = {"ACME_EFAST_R5", "Gesture"};
        ACME_EFAST_R6[] = {"ACME_EFAST_R6", "Gesture"};
        ACME_EFAST_R7[] = {"ACME_EFAST_R7", "Gesture"};
        ACME_EFAST_R8[] = {"ACME_EFAST_R8", "Gesture"};
        ACME_EFAST_R9[] = {"ACME_EFAST_R9", "Gesture"};
        ACME_EFAST_R10[] = {"ACME_EFAST_R10", "Gesture"};
        ACME_EFAST_R11[] = {"ACME_EFAST_R11", "Gesture"};
        ACME_EFAST_R12[] = {"ACME_EFAST_R12", "Gesture"};
        ACME_EFAST_R13[] = {"ACME_EFAST_R13", "Gesture"};
        ACME_EFAST_R14[] = {"ACME_EFAST_R14", "Gesture"};
        ACME_EFAST_R15[] = {"ACME_EFAST_R15", "Gesture"};
        ACME_EFAST_R16[] = {"ACME_EFAST_R16", "Gesture"};
        ACME_EFAST_R17[] = {"ACME_EFAST_R17", "Gesture"};
        ACME_EFAST_R18[] = {"ACME_EFAST_R18", "Gesture"};
        ACME_EFAST_R19[] = {"ACME_EFAST_R19", "Gesture"};
        ACME_EFAST_R20[] = {"ACME_EFAST_R20", "Gesture"};
        ACME_EFAST_R21[] = {"ACME_EFAST_R21", "Gesture"};
        ACME_EFAST_R22[] = {"ACME_EFAST_R22", "Gesture"};
        ACME_EFAST_R23[] = {"ACME_EFAST_R23", "Gesture"};
        ACME_EFAST_Phone[] = {"ACME_EFAST_Phone", "Gesture"};
    };
};
class CfgGesturesMale {
    class Default;
    class BlendAnims {
        ACME_EFAST_ArmL[] = {"LeftShoulder", 1, "LeftArm", 1, "LeftArmRoll", 1, "LeftForeArm", 1, "LeftForeArmRoll", 1, "LeftHand", 1, "LeftHandRing", 1, "LeftHandPinky1", 1, "LeftHandPinky2", 1, "LeftHandPinky3", 1, "LeftHandRing1", 1, "LeftHandRing2", 1, "LeftHandRing3", 1, "LeftHandMiddle1", 1, "LeftHandMiddle2", 1, "LeftHandMiddle3", 1, "LeftHandIndex1", 1, "LeftHandIndex2", 1, "LeftHandIndex3", 1, "LeftHandThumb1", 1, "LeftHandThumb2", 1, "LeftHandThumb3", 1};
        ACME_EFAST_Arms[] = {"RightShoulder", 1, "RightArm", 1, "RightArmRoll", 1, "RightForeArm", 1, "RightForeArmRoll", 1, "RightHand", 1, "RightHandRing", 1, "RightHandPinky1", 1, "RightHandPinky2", 1, "RightHandPinky3", 1, "RightHandRing1", 1, "RightHandRing2", 1, "RightHandRing3", 1, "RightHandMiddle1", 1, "RightHandMiddle2", 1, "RightHandMiddle3", 1, "RightHandIndex1", 1, "RightHandIndex2", 1, "RightHandIndex3", 1, "RightHandThumb1", 1, "RightHandThumb2", 1, "RightHandThumb3", 1, "LeftShoulder", 1, "LeftArm", 1, "LeftArmRoll", 1, "LeftForeArm", 1, "LeftForeArmRoll", 1, "LeftHand", 1, "LeftHandRing", 1, "LeftHandPinky1", 1, "LeftHandPinky2", 1, "LeftHandPinky3", 1, "LeftHandRing1", 1, "LeftHandRing2", 1, "LeftHandRing3", 1, "LeftHandMiddle1", 1, "LeftHandMiddle2", 1, "LeftHandMiddle3", 1, "LeftHandIndex1", 1, "LeftHandIndex2", 1, "LeftHandIndex3", 1, "LeftHandThumb1", 1, "LeftHandThumb2", 1, "LeftHandThumb3", 1};
    };
    class States {
        class GestureFreezeStand;
        class ACME_EFAST_Phone: GestureFreezeStand {
            file = "\acme_efast\data\phone.rtm";
            mask = "ACME_EFAST_ArmL";
            looped = 1;
            speed = -1000000;
            disableWeapons = 1;
            enableOptics = 0;
            canPullTrigger = 0;
            leftHandIKCurve[] = {0};
            rightHandIKCurve[] = {0};
            connectTo[] = {};
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R0: ACME_EFAST_Phone {
            file = "\acme_efast\data\r0.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R1: ACME_EFAST_Phone {
            file = "\acme_efast\data\r1.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R2: ACME_EFAST_Phone {
            file = "\acme_efast\data\r2.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R3: ACME_EFAST_Phone {
            file = "\acme_efast\data\r3.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R4: ACME_EFAST_Phone {
            file = "\acme_efast\data\r4.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R5: ACME_EFAST_Phone {
            file = "\acme_efast\data\r5.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R6: ACME_EFAST_Phone {
            file = "\acme_efast\data\r6.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R7: ACME_EFAST_Phone {
            file = "\acme_efast\data\r7.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R8: ACME_EFAST_Phone {
            file = "\acme_efast\data\r8.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R9: ACME_EFAST_Phone {
            file = "\acme_efast\data\r9.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R10: ACME_EFAST_Phone {
            file = "\acme_efast\data\r10.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R11: ACME_EFAST_Phone {
            file = "\acme_efast\data\r11.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R12: ACME_EFAST_Phone {
            file = "\acme_efast\data\r12.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R13: ACME_EFAST_Phone {
            file = "\acme_efast\data\r13.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R14: ACME_EFAST_Phone {
            file = "\acme_efast\data\r14.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R15: ACME_EFAST_Phone {
            file = "\acme_efast\data\r15.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R16: ACME_EFAST_Phone {
            file = "\acme_efast\data\r16.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R17: ACME_EFAST_Phone {
            file = "\acme_efast\data\r17.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R18: ACME_EFAST_Phone {
            file = "\acme_efast\data\r18.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R19: ACME_EFAST_Phone {
            file = "\acme_efast\data\r19.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R20: ACME_EFAST_Phone {
            file = "\acme_efast\data\r20.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R21: ACME_EFAST_Phone {
            file = "\acme_efast\data\r21.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R22: ACME_EFAST_Phone {
            file = "\acme_efast\data\r22.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R23", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
        class ACME_EFAST_R23: ACME_EFAST_Phone {
            file = "\acme_efast\data\r23.rtm";
            mask = "ACME_EFAST_Arms";
            interpolateTo[] = {"ACME_EFAST_R0", 0.02, "ACME_EFAST_R1", 0.02, "ACME_EFAST_R2", 0.02, "ACME_EFAST_R3", 0.02, "ACME_EFAST_R4", 0.02, "ACME_EFAST_R5", 0.02, "ACME_EFAST_R6", 0.02, "ACME_EFAST_R7", 0.02, "ACME_EFAST_R8", 0.02, "ACME_EFAST_R9", 0.02, "ACME_EFAST_R10", 0.02, "ACME_EFAST_R11", 0.02, "ACME_EFAST_R12", 0.02, "ACME_EFAST_R13", 0.02, "ACME_EFAST_R14", 0.02, "ACME_EFAST_R15", 0.02, "ACME_EFAST_R16", 0.02, "ACME_EFAST_R17", 0.02, "ACME_EFAST_R18", 0.02, "ACME_EFAST_R19", 0.02, "ACME_EFAST_R20", 0.02, "ACME_EFAST_R21", 0.02, "ACME_EFAST_R22", 0.02, "ACME_EFAST_Phone", 0.02, "GestureEmpty", 0.1};
        };
    };
};
