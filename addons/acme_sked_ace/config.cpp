#include "..\main\script_build.hpp"
// How far from its point every ACE action on a SKED, a Talon and the wheeled carrier is offered: one reach for all of
// them (mavis 2026-12-11). Conditions that measure to the thing use fn_reach.sqf against the same 3 m.
#define ACME_LITTER_REACH 3
// SKED litter for ACE 3: lay out, strap a casualty in, drag (ACE), carry as a team, load into vehicles.
// Needs ACE 3 (medical, dragging, interaction) and CBA. Skipped without them; the models in acme_sked still work.
// Adapted from the supplied SKED model package for the shared transport runtime.

class CfgPatches {
    class acme_sked_ace {
        ACME_BUILD_CONFIG("acme_sked_ace");
        name = "ACME SKED: litter";
        author = "mavis";
        requiredVersion = 2.10;
        requiredAddons[] = {"acme_sked", "acme_talon", "cba_main", "ace_common", "ace_interact_menu", "ace_interaction", "ace_dragging", "ace_medical_treatment", "A3_Structures_F_Mil_Helipads", "A3_Weapons_F", "A3_Props_F_Orange_Humanitarian_Camps"};
        skipWhenMissingDependencies = 1;
        units[] = {"ACME_Talon_Open", "ACME_Talon_Folded", "ACME_WheeledLitterCarrier", "ACME_WheelCase", "Weapon_ACME_TalonCarryBag"};
        weapons[] = {"ACME_DragStraps", "ACME_TestZone_Talon", "ACME_TalonCarryBag", "ACME_TalonCarryBag_Pack", "ACME_SKEDCarryBag"};
    };
};

class ACME_HoistPaths {
#include "hoistPaths.hpp"
};

class CfgFunctions {
    class acme_sked {
        tag = "acme_sked";
        class sked {
            file = "\acme_sked_ace\functions";
            class talonPole {};
            class talonPoleMenu {};
            class adjustPole {};
            class align {};
            class auditTransport {};
            class bearerLimits {};
            class patientRoot {};
            class patientPose {};
            class placeLocal {};
            class gearDrop {};
            class gearHide {};
            class ownLoadout {};
            class gearShow {};
            class gearLook {};
            class gearLookApply {};
            class carrierParked {};
            class carrierHeld {};
            class hoistRig {};
            class hoistNear {};
            class hoistVisual {};
            class hoistLink {};
            class hoistFrame {};
            class attachInLitterFrame {};
            class hoistDraw {};
            class hoistReach {};
            class seatCarabiner {};
            class hoistHandle {};
            class hoistSwing {};
            class hoistSlack {};
            class hoistCabin {};
            class skedWaist {};
            class carrierCan {};
            class carrierCommand {};
            class carrierHold {};
            class carrierMount {};
            class carrierPair {};
            class carrierRoll {};
            class cartSoundLocal {};
            class cartSoundLevel {};
            class carryBand {};
            class carryBandEnd {};
            class carryCan {};
            class carryNear {};
            class carryRearLocal {};
            class adjustCarryHeight {};
            class soloLiftAllowed {};
            class carryRearStop {};
            class carrySrvBegin {};
            class carrySrvEnd {};
            class dragAction {};
            class dragCan {};
            class frontCan {};
            class reach {};
            class frontCarry {};
            class attachHeading {};
            class glide {};
            class glideServer {};
            class holder {};
            class ridesOn {};
            class seatMake {};
            class cartSeat {};
            class moveStart {};
            class moveWrap {};
            class cartShown {};
            class frontRelease {};
            class dragCasualtyDown {};
            class dragClimbing {};
            class tooDeep {};
            class isCaptive {};
            class handsFree {};
            class handsLetGo {};
            class holding {};
            class handsTaken {};
            class onFeet {};
            class dragDustLocal {};
            class dragSoundLocal {};
            class dragFree {};
            class dragGround {};
            class dragSupport {};
            class dragLie {};
            class clearSpot {};
            class liftClear {};
            class dragLocal {};
            class dragWebbingLocal {};
            class dragHand {};
            class dragDrawWebbing {};
            class towWebbingLocal {};
            class towRest {};
            class towPickup {};
            class towSaveDrop {};
            class towTrajectory {};
            class updateDragGrip {};
            class dragGripPose {};
            class dragOnto {};
            class dragPace {};
            class dragSrvBegin {};
            class dragSrvEnd {};
            class dragStart {};
            class dragStop {};
            class dragStrapAim {};
            class dragEquipment {};
            class dragStrapClass {};
            class paceApply {};
            class orientLocal {};
            class freeHold {};
            class freeRelease {};
            class placeAbort {};
            class strapBegin {};
            class strapAbort {};
            class srvStrapAbort {};
            class preferredLitter {};
            class traceTransport {};
            class applyLocal {};
            class request {};
            class sendLocal {};
            class attachLocal {};
            class bearerLocal {};
            class bearerRelease {};
            class canHandleEmpty {};
            class canLayOutItem {};
            class canLift {};
            class canStrapIn {};
            class canStrapNearest {};
            class canTakeHandle {};
            class canSideLift {};
            class canUnstrap {};
            class canUnstrapLitter {};
            class findCasualty {};
            class findLitter {};
            class loadPatientActions {};
            class hpmkSwap {};
            class layOut {};
            class layOutItem {};
            class deployInventoryLitter {};
            class storeInventoryLitter {};
            class letGo {};
            class lift {};
            class loadLocal {};
            class transferKind {};
            class transferSelect {};
            class isFieldCot {};
            class menuPos {};
            class menuClear {};
            class hpmkActions {};
            class transferHint {};
            class transferLabel {};
            class pickUp {};
            class place {};
            class poseGuard {};
            class holdWake {};
            class securedPose {};
            class resumeFall {};
            class endFall {};
            class joinCasualties {};
            class reattach {};
            class releaseLocal {};
            class rollUp {};
            class selPos {};
            class setDown {};
            class slideCan {};
            class slideLocal {};
            class srvDragOff {};
            class srvDragOn {};
            class srvLetGo {};
            class srvLift {};
            class srvLoad {};
            class stageHpmk {};
            class srvRelease {};
            class srvRestore {};
            class srvSetDown {};
            class srvStow {};
            class srvTakeHandle {};
            class srvUnstrap {};
            class strapAnim {};
            class strapArcs {};
            class strapProgress {};
            class strapStage {};
            class strapFit {};
            class strapProfile {};
            class strapIn {};
            class strapNearest {};
            class strapActions {};
            class takeHandle {};
            class srvTakeSide {};
            class talonBag {};
            class skedBag {};
            class talonWorn {};
            class talonSteps {};
            class talonTransition {};
            class unstrap {};
            class unstrapLitter {};
            class unstrapTime {};
            class vehicleGap {};
            class vehicleLitter {};
            class vehicleLitterActions {};
            class vehicleLitterKinds {};
            class vehicleLitterClear {};
            class vehicleLitterNear {};
            class vehicleReach {};
            class vehicleLitterSpot {};
            class vehicleSeated {};
            class vehicleStands {};
            class srvVehicleLitter {};
            class srvVehicleLost {};
            class validCasualty {};
        };
    };
};

class CfgRemoteExec {
    class Functions {
        class acme_sked_fnc_request {allowedTargets = 2; jip = 0;};
        class acme_sked_fnc_applyLocal {allowedTargets = 0; jip = 0;};
        class acme_sked_fnc_talonBag {allowedTargets = 0; jip = 0;};
        class acme_sked_fnc_skedBag {allowedTargets = 1; jip = 0;};
    };
};

class Extended_PreInit_EventHandlers {
    class acme_sked_ace {
        init = "call compile preprocessFileLineNumbers '\acme_sked_ace\XEH_preInit.sqf'";
    };
};
class Extended_PostInit_EventHandlers {
    class acme_sked_ace {
        init = "call compile preprocessFileLineNumbers '\acme_sked_ace\XEH_postInit.sqf'";
    };
};

// Poses of a casualty on a litter (tools/build_litter_poses.py). The trunk and head are those of ACM_LyingState;
// only the limbs differ.
class CfgMovesBasic {
    class ManActions {
        ACME_CollarGrip[] = {"ACME_CollarGrip", "Gesture"};
        ACME_DragRifleGrip[] = {"ACME_DragRifleGrip", "Gesture"};
    };
};
class CfgMovesMaleSdr: CfgMovesBasic {
    class States {
        class ainjppnemstpsnonwrfldnon;
        class ACME_Litter_Side: ainjppnemstpsnonwrfldnon {
            file = "\acme_sked_ace\anim\acme_litter_side.rtm";
            speed = -100;
            looped = 1;
            disableWeapons = 1;
            disableWeaponsLong = 1;
            showWeaponAim = 0;
            canPullTrigger = 0;
            duty = 0.2;
            limitGunMovement = 0;
            aiming = "aimingNo";
            aimingBody = "aimingUpNo";
            head = "headNo";
            actions = "NoActions";
            leaning = "empty";
            legs = "empty";
            variantsAI[] = {};
            headBobMode = 0;
            headBobStrength = 0;
            enableDirectControl = 0;
            ConnectTo[] = {};
            forceAim = 1;
            InterpolateTo[] = {};
        };
        class ACME_Litter_Talon: ACME_Litter_Side { file = "\acme_sked_ace\anim\acme_litter_talon.rtm"; };
        class ACME_Litter_Side_SKED: ACME_Litter_Side { file = "\acme_sked_ace\anim\acme_litter_sked.rtm"; };
        class ACME_Litter_Side_SKED_Covered: ACME_Litter_Side { file = "\acme_sked_ace\anim\acme_litter_sked_covered.rtm"; };
        class ACME_Drag_Rest: ACME_Litter_Side { interpolationSpeed = 2.4; file = "\acme_sked_ace\anim\acme_drag_rest.rtm"; };
        class ACME_Drag_Limp: ACME_Drag_Rest { file = "\acme_sked_ace\anim\acme_drag_limp.rtm"; };
        class ACME_Drag_Trail_Left: ACME_Drag_Rest { file = "\acme_sked_ace\anim\acme_drag_trail_left.rtm"; };
        class ACME_Drag_Trail_Right: ACME_Drag_Rest { file = "\acme_sked_ace\anim\acme_drag_trail_right.rtm"; };
    };
};

class CfgWeapons {
    class ACE_ItemCore;
    class CBA_MiscItem_ItemInfo;
    class Launcher;
    class Launcher_Base_F: Launcher {
        class WeaponSlotsInfo;
    };
    // The Talon II in its carry bag, worn in the launcher slot and where a launcher sits, beside a backpack
    // (tools/build_talon_carry_bag.py). It cannot be fired
    // or held: fn_talonBag.sqf keeps it out of the hands. Mass: the folded Talon II (85) and about 1 lb of bag.
    // The slot's model is blank (2026-12-13): every machine draws the bag itself on the wearer's upper spine, and
    // lying in a weapon holder on the ground (fn_talonWorn.sqf), because the engine puts the slot where the
    // animation's launcher bone is, which some animation packs (the 10th SFG ones) carry 7 to 10 cm low.
    class ACME_TalonCarryBag: Launcher_Base_F {
        scope = 2;
        scopeArsenal = 2;
        author = "mavis";
        displayName = "NAR Talon® II 90C Bag";
        descriptionShort = "A folded Talon II in its NAR carrier, worn in the launcher slot. Self-interact > ACME Functions > Litters and Transport: Place Folded Talon II, or Unpack Talon II from Carry Bag.";
        model = "\A3\Weapons_F\empty.p3d";
        // Named *_x_ca like vanilla gear pictures: the game also looked the picture up with its last word swapped
        // for "x" (talon_carry_x_ca.paa, "not found" box, 2026-12-08), which this name survives unchanged.
        picture = "\acme_talon\data\talon_carry_bag_x_ca.paa";
        baseWeapon = "ACME_TalonCarryBag";
        magazines[] = {};
        modes[] = {};
        canLock = 0;
        class WeaponSlotsInfo: WeaponSlotsInfo {
            mass = 95;
        };
    };
    // The same bag worn with a backpack (v5): right beside the pack's left side instead of on the left half of the
    // back (fn_talonWorn.sqf draws talon_carry_bag_pack.p3d for it). Never chosen by hand: fn_talonBag.sqf "fit"
    // swaps between the two as a backpack comes and goes.
    class ACME_TalonCarryBag_Pack: ACME_TalonCarryBag {
        scope = 1;
        scopeArsenal = 0;
    };
    class ACME_SKEDCarryBag: ACME_TalonCarryBag {
        displayName = "SKED Rescue Stretcher Bag";
        descriptionShort = "Carry a packed SKED over the left shoulder. Self-interact > ACME Functions > Litters and Transport: Lay Out SKED, Set Down SKED Bag or Stow SKED in Inventory.";
        picture = "\acme_sked\data\ui\sked_bag_x_ca.paa";
        baseWeapon = "ACME_SKEDCarryBag";
        class WeaponSlotsInfo: WeaponSlotsInfo {mass = 65;};
    };
    class ACME_TestZone_Talon: ACE_ItemCore {
        scope = 2;
        scopeArsenal = 2;
        ACE_isMedicalItem = 0;
        author = "mavis";
        displayName = "Talon II (folded)";
        descriptionShort = "Folded litter for one casualty. Self-interact > ACME Functions > Litters and Transport: Place Folded Talon II.";
        model = "\acme_talon\talon_folded.p3d";
        picture = "\acme_sked\data\ui\icon_sked_ca.paa";
        class ItemInfo: CBA_MiscItem_ItemInfo {mass = 85;};
    };
    class ACME_DragStraps: ACE_ItemCore {
        scope = 2;
        scopeArsenal = 2;
        author = "mavis";
        displayName = "Drag Straps";
        descriptionShort = "Reusable webbing for dragging a casualty without a plate carrier.";
        picture = "\acme_sked_ace\anim\drag_straps_ca.paa";
        model = "\acme_sked_ace\anim\drag_straps_packed.p3d";
        ACE_isMedicalItem = 0;
        class ItemInfo: CBA_MiscItem_ItemInfo { mass = 4; };
    };
};
class CfgSounds {
    class ACME_EmptyLitterGravel {
        name = "ACME_EmptyLitterGravel";
        sound[] = {"\A3\Sounds_F\vehicles2\armor\shared\tires01\Tires_Gravel_Slow_EXT.wss",0.15,0.9,18};
        titles[] = {};
    };
    class ACME_TalonGravel {
        name = "ACME_TalonGravel";
        sound[] = {"\A3\Sounds_F\vehicles2\armor\shared\tires01\Tires_Gravel_Slow_EXT.wss",0.5,0.9,35};
        titles[] = {};
    };
};
class CfgGesturesMale {
    class BlendAnims {
        ACME_TowReach[] = {"Spine",1,"Spine1",1,"Spine2",1,"Spine3",1,"Neck",1,"Neck1",1,
            "LeftShoulder",1,"LeftArm",1,"LeftArmRoll",1,"LeftForeArm",1,"LeftForeArmRoll",1,"LeftHand",1,
            "LeftHandThumb1",1,"LeftHandThumb2",1,"LeftHandThumb3",1,"LeftHandIndex1",1,"LeftHandIndex2",1,"LeftHandIndex3",1,
            "LeftHandMiddle1",1,"LeftHandMiddle2",1,"LeftHandMiddle3",1,"LeftHandRing1",1,"LeftHandRing2",1,
            "LeftHandRing3",1,"LeftHandPinky1",1,"LeftHandPinky2",1,"LeftHandPinky3",1};
        ACME_HoistHands[] = {"Pelvis",1,
            "LeftUpLeg",1,"LeftUpLegRoll",1,"LeftLeg",1,"LeftLegRoll",1,"LeftFoot",1,"LeftToeBase",1,
            "RightUpLeg",1,"RightUpLegRoll",1,"RightLeg",1,"RightLegRoll",1,"RightFoot",1,"RightToeBase",1,
            "Spine",1,"Spine1",1,"Spine2",1,"Spine3",1,"Neck",1,"Neck1",1,"Head",1,
            "LeftShoulder",1,"LeftArm",1,"LeftArmRoll",1,"LeftForeArm",1,"LeftForeArmRoll",1,"LeftHand",1,
            "LeftHandThumb1",1,"LeftHandThumb2",1,"LeftHandThumb3",1,"LeftHandIndex1",1,"LeftHandIndex2",1,"LeftHandIndex3",1,
            "LeftHandMiddle1",1,"LeftHandMiddle2",1,"LeftHandMiddle3",1,"LeftHandRing1",1,"LeftHandRing2",1,
            "LeftHandRing3",1,"LeftHandPinky1",1,"LeftHandPinky2",1,"LeftHandPinky3",1,
            "RightShoulder",1,"RightArm",1,"RightArmRoll",1,"RightForeArm",1,"RightForeArmRoll",1,"RightHand",1,
            "RightHandThumb1",1,"RightHandThumb2",1,"RightHandThumb3",1,"RightHandIndex1",1,"RightHandIndex2",1,"RightHandIndex3",1,
            "RightHandMiddle1",1,"RightHandMiddle2",1,"RightHandMiddle3",1,"RightHandRing1",1,"RightHandRing2",1,
            "RightHandRing3",1,"RightHandPinky1",1,"RightHandPinky2",1,"RightHandPinky3",1};
        ACME_TowPickup[] = {"Pelvis",1,"Spine",1,"Spine1",1,"Spine2",1,"Spine3",1,"Neck",1,"Neck1",1,
            "LeftUpLeg",1,"LeftUpLegRoll",1,"LeftLeg",1,"LeftLegRoll",1,"LeftFoot",1,"LeftToeBase",1,
            "RightUpLeg",1,"RightUpLegRoll",1,"RightLeg",1,"RightLegRoll",1,"RightFoot",1,"RightToeBase",1,
            "LeftShoulder",1,"LeftArm",1,"LeftArmRoll",1,"LeftForeArm",1,"LeftForeArmRoll",1,"LeftHand",1,
            "LeftHandThumb1",1,"LeftHandThumb2",1,"LeftHandThumb3",1,"LeftHandIndex1",1,"LeftHandIndex2",1,"LeftHandIndex3",1,
            "LeftHandMiddle1",1,"LeftHandMiddle2",1,"LeftHandMiddle3",1,"LeftHandRing1",1,"LeftHandRing2",1,
            "LeftHandRing3",1,"LeftHandPinky1",1,"LeftHandPinky2",1,"LeftHandPinky3",1};
        ACME_DragRifleHand[] = {"LeftShoulder",1,"LeftArm",1,"LeftArmRoll",1,"LeftForeArm",1,"LeftForeArmRoll",1,"LeftHand",1,
            "LeftHandThumb1",1,"LeftHandThumb2",1,"LeftHandThumb3",1,"LeftHandIndex1",1,"LeftHandIndex2",1,"LeftHandIndex3",1,
            "LeftHandMiddle1",1,"LeftHandMiddle2",1,"LeftHandMiddle3",1,"LeftHandRing1",1,"LeftHandRing2",1,
            "LeftHandRing3",1,"LeftHandPinky1",1,"LeftHandPinky2",1,"LeftHandPinky3",1,"Weapon",1};
        ACME_CollarHand[] = {"LeftShoulder",1,"LeftArm",1,"LeftArmRoll",1,"LeftForeArm",1,"LeftForeArmRoll",1,"LeftHand",1,
            "LeftHandThumb1",1,"LeftHandThumb2",1,"LeftHandThumb3",1,"LeftHandIndex1",1,"LeftHandIndex2",1,"LeftHandIndex3",1,
            "LeftHandMiddle1",1,"LeftHandMiddle2",1,"LeftHandMiddle3",1,"LeftHandRing1",1,"LeftHandRing2",1,
            "LeftHandRing3",1,"LeftHandPinky1",1,"LeftHandPinky2",1,"LeftHandPinky3",1};
    };
    class States {
        class GestureEmpty;
        class ACME_TransferHold: GestureEmpty {
            mask = "empty";
            looped = 1;
            disableWeapons = 1;
            disableWeaponsLong = 1;
            disableWeaponsShort = 1;
            canPullTrigger = 0;
        };
        class ACME_DragGripRelease: GestureEmpty {
            mask = "empty";
            looped = 0;
            speed = -0.08;
            disableWeapons = 0;
            disableWeaponsLong = 0;
            disableWeaponsShort = 0;
            canPullTrigger = 1;
            enableOptics = 1;
        };
        class ACME_DragHandOpen: ACME_DragGripRelease {
            file = "\acme_sked_ace\anim\acme_drag_hand_open.rtm";
            mask = "ACME_CollarHand";
            leftHandIKCurve[] = {0,0,0.72,0,1,1};
            rightHandIKCurve[] = {1};
            speed = -0.32;
            interpolateTo[] = {};
        };
        class GestureFreezeStand;
        class ACME_CollarGrip: GestureFreezeStand {
            file = "\acme_sked_ace\anim\acme_drag_grip.rtm";
            mask = "ACME_CollarHand";
            leftHandIKCurve[] = {0};
            looped = 1;
            speed = -1;
            canPullTrigger = 1;
            disableWeapons = 0;
            disableWeaponsLong = 0;
            disableWeaponsShort = 0;
            enableOptics = 1;
            rightHandIKCurve[] = {1};
            interpolateTo[] = {"ACME_DragGripRelease",0.15};
        };
        class ACME_HoistReach: ACME_CollarGrip {
            file = "\acme_sked_ace\anim\sked_hoist_reach.rtm";
            mask = "ACME_HoistHands";
            rightHandIKCurve[] = {0};
            disableWeapons = 1;
            speed = -100000;
            looped = 0;
            canPullTrigger = 0;
            #include "HoistReach.hpp"
        };
        class ACME_HoistReachStand: ACME_HoistReach {
            file = "\acme_sked_ace\anim\sked_hoist_reach_stand.rtm";
        };
        class ACME_TowPickupStand: ACME_CollarGrip {
            file = "\acme_sked_ace\anim\sked_pickup_standing.rtm";
            mask = "ACME_TowPickup";
            looped = 0;
            speed = -1.266667; // 30 moving intervals and 8 held at 30 Hz
            canPullTrigger = 0;
            interpolateTo[] = {"ACME_CollarGrip",0.18,"ACME_DragRifleGrip",0.18};
        };
        class ACME_TowPickupKneel: ACME_TowPickupStand {
            mask = "ACME_TowReach";
            #include "TowPickupKneel.hpp"
            file = "\acme_sked_ace\anim\sked_pickup_crouched.rtm";
        };
        class ACME_TowPickupProne: ACME_TowPickupStand {
            file = "\acme_sked_ace\anim\sked_pickup_prone.rtm";
            mask = "ACME_TowReach";
            #include "TowPickupProne.hpp"
        };
        class ACME_O2Carry: ACME_CollarGrip {
            file = "\acme_sked_ace\anim\acme_o2_carry.rtm";
        };
        class ACME_O2CarryRifle: ACME_O2Carry {
            mask = "ACME_DragRifleHand";
        };
        class ACME_DragRifleGrip: ACME_CollarGrip {
            file = "\acme_sked_ace\anim\acme_drag_rifle_grip.rtm";
            mask = "ACME_DragRifleHand";
        };
    };
};
class CBA_Extended_EventHandlers;
class CfgVehicles {
    class ThingX;
    class NonStrategic;
    class Land_IntravenStand_01_base_F;
    class ACME_Talon_IVPost: NonStrategic {
        scope = 1;
        scopeCurator = 0;
        displayName = "Talon IV pole sleeve";
        model = "\acme_talon\talon_iv_post.p3d";
        ace_dragging_canDrag = 0;
        ace_dragging_canCarry = 0;
    };
    class ACME_Talon_IVPole: Land_IntravenStand_01_base_F {
        scope = 1;
        scopeCurator = 0;
        displayName = "NAR adjustable IV pole";
        model = "\acme_talon\talon_iv_head.p3d";
        simulation = "house";
        ace_dragging_canDrag = 0;
        ace_dragging_canCarry = 0;
        ACME_litterStand = 1;
        ACME_hookSeats[] = {{0,.091972,-.036},{0,-.091972,-.036}};
        hiddenSelections[] = {};
        hiddenSelectionsTextures[] = {};
    };
    class Logic;
    class Weapon_Base_F;
    // the carry bag on the ground, for Eden and Zeus
    class Weapon_ACME_TalonCarryBag: Weapon_Base_F {
        scope = 2;
        scopeCurator = 2;
        author = "mavis";
        displayName = "NAR Talon® II 90C Bag";
        editorCategory = "EdCat_Weapons";
        editorSubcategory = "EdSubcat_Launchers";
        vehicleClass = "WeaponsSecondary";
        class TransportWeapons {
            class ACME_TalonCarryBag {
                weapon = "ACME_TalonCarryBag";
                count = 1;
            };
        };
    };
    // What a dragged thing hangs on while he drags it (fn_dragLocal.sqf): an invisible logic unit, made with
    // createUnit and set in the world every frame where the drag runs. (Until 2026-12-11 a static helper hung on
    // the rescuer with its place on him sent anew every frame. Measured on a dedicated server, 2026-12-11: other
    // players got those places late and in bursts, so what hung on it swung round with him on every turn and
    // snapped back, 14 to 19 cm a frame. A static thing set in the world never moved for them at all; a logic unit
    // set in the world each frame was drawn 0.05 s late and smooth, 1 to 2 cm, and a man lying on it is drawn
    // every frame.)
    // B437: what a litter rides while it is lifted or set down (fn_glide.sqf): the same kind of logic unit, of its own
    // class so that nothing that looks for the drag's carrier takes it for one.
    class ACME_GlideCarrier: Logic {
        author = "mavis";
        scope = 1;
        scopeCurator = 0;
        displayName = "";
    };
    // B439: a seat point (fn_seatMake.sqf): an invisible logic fixed on a wheeled carrier's clamps, or on a rescuer who
    // holds a load with Lift in Front, and turned there before anything sits on it, so that what sits on it is fixed on
    // it without a turn of its own.
    class ACME_SeatPoint: Logic {
        author = "mavis";
        scope = 1;
        scopeCurator = 0;
        displayName = "";
    };
    class ACME_DragCarrier: Logic {
        author = "mavis";
        scope = 1;
        scopeCurator = 0;
        displayName = "";
    };
    // ACE reads the drag, carry and cargo properties at init through CBA's extended event handlers.
    class ACME_SKED_Base: ThingX {
        author = "mavis";
        dlc = "ACM_Extended";
        class EventHandlers {
            class CBA_Extended_EventHandlers: CBA_Extended_EventHandlers {};
        };
    };
    class ACME_SKED_Pack: ACME_SKED_Base {
        class ACE_Actions {
            class ACE_MainActions {
                displayName = "SKED";
                icon = "\acm_extended\ui\actions\sled_ca.paa";
                selection = "";
                distance = ACME_LITTER_REACH;
                condition = "true";
                class acme_sked_pickUp {
                    displayName = "Take SKED";
                    icon = "\acm_extended\ui\actions\pickup_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canHandleEmpty";
                    statement = "[_player, _target] call acme_sked_fnc_pickUp";
                };
                class acme_sked_bag_Ground {
                    displayName = "Sling SKED Over Shoulder";
                    icon = "\acm_extended\ui\actions\pickup_ca.paa";
                    condition = "['canGround', _player, _target] call acme_sked_fnc_skedBag";
                    statement = "['Ground', _player, _target] call acme_sked_fnc_skedBag";
                };
                class acme_sked_layOutPack {
                    displayName = "Lay Out SKED";
                    icon = "\acm_extended\ui\actions\unfold_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canHandleEmpty";
                    statement = "[_player, _target] call acme_sked_fnc_layOut";
                };
            };
        };
    };
    class ACME_SKED_Rolled: ACME_SKED_Pack {
        class ACE_Actions: ACE_Actions {
            class ACE_MainActions: ACE_MainActions {};
        };
    };
    class ACME_SKED_Open: ACME_SKED_Base {
        class ACE_Actions {
            // The tow grip can land to either side of the litter.
            // (B445: 25 cm over the handle, not on the ground where grass hid it: "the handle to be easier to find
            // and grab", mavis 2026-12-13; the same action is in the SKED menu too, acme_sked_towHandle)
            class acme_drag_strap {
                displayName = "Grab Tow Handle";
                icon = "\acm_extended\ui\actions\drag_ca.paa";
                position = "([_target] call acme_sked_fnc_towRest) vectorAdd [0, 0, 0.25]";
                distance = ACME_LITTER_REACH;
                condition = "[_player, _target] call acme_sked_fnc_dragCan";
                statement = "[_player, _target] call acme_sked_fnc_dragStart";
            };
            class ACE_MainActions {
                displayName = "SKED";
                icon = "\acm_extended\ui\actions\sled_ca.paa";
                selection = "center";
                // (over the litter, not on its deck among the casualty's own points: fn_menuPos.sqf)
                position = "[_target,[_target, 'mid'] call acme_sked_fnc_menuPos,'mid'] call acme_sked_fnc_menuClear";
                distance = ACME_LITTER_REACH;
                condition = "true";
                // B445: the tow handle from the SKED's own menu as well (fn_dragStart.sqf steps him in to it)
                class acme_sked_towHandle {
                    displayName = "Grab Tow Handle";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    condition = "getNumber (configOf _target >> 'acmeDragStrap') > 0 && {[_player, _target] call acme_sked_fnc_dragCan}";
                    statement = "[_player, _target] call acme_sked_fnc_dragStart";
                };
                // (the entry itself loads the casualty nearest the litter, and names him; another one is chosen below it)
                class acme_sked_strapNearest {
                    displayName = "Load Casualty";
                    modifierFunction = "private _near = [_target, _player] call acme_sked_fnc_findCasualty; if (!isNull _near) then {(_this select 3) set [1, format ['Load Casualty (%1)', [_near, false, true] call ace_common_fnc_getName]]}";
                    icon = "\acm_extended\ui\actions\load_patient_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canStrapNearest";
                    statement = "[_player, _target] call acme_sked_fnc_strapNearest";
                    insertChildren = "[_target, _player] call acme_sked_fnc_strapActions";
                };
                class acme_sked_rollUp {
                    displayName = "Roll Up SKED";
                    icon = "\acm_extended\ui\actions\fold_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canHandleEmpty";
                    statement = "[_player, _target] call acme_sked_fnc_rollUp";
                };
                // An HPMK laid out ready on the empty litter: who is loaded onto it next is wrapped in it at once
                // (fn_stageHpmk.sqf). The Talon II has these two from here.
                class acme_sked_stageHpmk {
                    displayName = "Stage HPMK";
                    icon = "\acm_extended\ui\actions\stage_blanket_ca.paa";
                    condition = "!(_target getVariable ['acme_sked_hpmkStaged', false]) && {([_player, 'ACME_HPMK', false] call ACME_fnc_itemCount) > 0} && {getText (configOf _target >> 'acmeHpmkStaged') != ''} && {[_player, _target] call acme_sked_fnc_canHandleEmpty}";
                    statement = "[_player, _target, 'start'] call acme_sked_fnc_stageHpmk";
                };
                class acme_sked_unstageHpmk {
                    displayName = "Take Staged HPMK";
                    icon = "\acm_extended\ui\actions\take_blanket_ca.paa";
                    condition = "(_target getVariable ['acme_sked_hpmkStaged', false]) && {[_player, _target] call acme_sked_fnc_canHandleEmpty}";
                    statement = "[_player, _target, 'start'] call acme_sked_fnc_stageHpmk";
                };
            };
        };
    };
    class ACME_SKED_Wrapped: ACME_SKED_Base {
        class ACE_Actions {
            // The tow grip can land to either side of the litter.
            // (B445: 25 cm over the handle, not on the ground where grass hid it: "the handle to be easier to find
            // and grab", mavis 2026-12-13; the same action is in the SKED menu too, acme_sked_towHandle)
            class acme_drag_strap {
                displayName = "Grab Tow Handle";
                icon = "\acm_extended\ui\actions\drag_ca.paa";
                position = "([_target] call acme_sked_fnc_towRest) vectorAdd [0, 0, 0.25]";
                distance = ACME_LITTER_REACH;
                condition = "[_player, _target] call acme_sked_fnc_dragCan";
                statement = "[_player, _target] call acme_sked_fnc_dragStart";
            };
            // B435: a SKED lifted by its two long sides, one person on each (fn_srvTakeSide.sqf)
            class acme_sked_takeHandle {
                displayName = "Grab Nearest Free Handle";
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                distance = ACME_LITTER_REACH;
                position = "[_target,[_target, 'grip'] call acme_sked_fnc_menuPos,'grip'] call acme_sked_fnc_menuClear";
                condition = "[_player, _target] call acme_sked_fnc_canTakeHandle";
                statement = "[_player, _target] call acme_sked_fnc_takeHandle";
            };
            class acme_sked_side0 {
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                displayName = "Lift Left Side (2 People)";
                modifierFunction = "if (_target getVariable ['acme_sked_side',false]) then {(_this select 3) set [1,'Join Lift - Left Side']}";
                position = "[_target,[_target, 'side0'] call acme_sked_fnc_menuPos,'side0'] call acme_sked_fnc_menuClear";
                distance = ACME_LITTER_REACH;
                condition = "[_player, _target, 0] call acme_sked_fnc_canSideLift";
                statement = "[_player, 'takeSideL', _target] call acme_sked_fnc_request";
            };
            class acme_sked_side1: acme_sked_side0 {
                displayName = "Lift Right Side (2 People)";
                modifierFunction = "if (_target getVariable ['acme_sked_side',false]) then {(_this select 3) set [1,'Join Lift - Right Side']}";
                position = "[_target,[_target, 'side1'] call acme_sked_fnc_menuPos,'side1'] call acme_sked_fnc_menuClear";
                condition = "[_player, _target, 1] call acme_sked_fnc_canSideLift";
                statement = "[_player, 'takeSideR', _target] call acme_sked_fnc_request";
            };
            class acme_hoistSlings {
                displayName = "Hoist Slings";
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                distance = ACME_LITTER_REACH;
                position = "private _hook = _target getVariable ['acme_hoistHook',objNull]; if (isNull _hook) then {getArray (configFile >> 'ACME_HoistPaths' >> 'restPin')} else {_target worldToModelVisual (_hook modelToWorldVisual (getArray (configFile >> 'ACME_HoistPaths' >> 'hookPoint')))}";
                condition = "_target getVariable ['acme_hoistRigged',false] && {isNull attachedTo _target} && {(_target getVariable ['acme_slingWork',[]]) isEqualTo []}";
                class acme_hookHorizontal {
                    displayName = "Clip to Rescue Hoist";
                    icon = "\acm_extended\ui\actions\handle_ca.paa";
                    condition = "_target getVariable ['acme_hoistRigged',false] && {isNull (_target getVariable ['acme_hoistHook',objNull])} && {!isNull ([_target] call acme_sked_fnc_hoistNear)}";
                    statement = "[_player,'hookSlings',_target,[_target] call acme_sked_fnc_hoistNear] call acme_sked_fnc_request";
                };
                class acme_unrigHorizontal {
                    displayName = "Put Slings Away";
                    icon = "\acm_extended\ui\actions\handle_ca.paa";
                    condition = "_target getVariable ['acme_hoistRigged',false] && {isNull (_target getVariable ['acme_hoistHook',objNull])} && {isNull attachedTo _target}";
                    statement = "[_player,'unrigSlings',_target] call acme_sked_fnc_request";
                };
                class acme_unhookHorizontal {
                    displayName = "Unclip Rescue Hoist";
                    condition = "!isNull (_target getVariable ['acme_hoistHook',objNull]) && {isNull attachedTo _target}";
                    statement = "[_player,'unhookSlings',_target] call acme_sked_fnc_request";
                };
            };
            class ACE_MainActions {
                displayName = "SKED";
                icon = "\acm_extended\ui\actions\sled_ca.paa";
                selection = "center";
                // (over the litter, not on its deck among the casualty's own points: fn_menuPos.sqf)
                position = "[_target,[_target, 'mid'] call acme_sked_fnc_menuPos,'mid'] call acme_sked_fnc_menuClear";
                distance = ACME_LITTER_REACH;
                condition = "true";
                // B445: the tow handle from the SKED's own menu as well (fn_dragStart.sqf steps him in to it)
                class acme_sked_towHandle {
                    displayName = "Grab Tow Handle";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    condition = "getNumber (configOf _target >> 'acmeDragStrap') > 0 && {[_player, _target] call acme_sked_fnc_dragCan}";
                    statement = "[_player, _target] call acme_sked_fnc_dragStart";
                };
                class acme_releaseWaistTow {
                    displayName = "Release Tow Handle from Waist";
                    icon = "\acm_extended\ui\actions\handle_ca.paa";
                    condition = "_target getVariable ['acme_waistStowed',false] && {!(_target getVariable ['acme_hoistRigged',false])} && {isNull attachedTo _target}";
                    statement = "[_player,'releaseWaist',_target] call acme_sked_fnc_request";
                };
                class acme_rigHorizontal {
                    displayName = "Stage Lift Slings";
                    icon = "\acm_extended\ui\actions\handle_ca.paa";
                    condition = "typeOf _target == 'ACME_SKED_Wrapped' && {!(_target getVariable ['acme_hoistRigged',false])} && {[_player,_target] call acme_sked_fnc_canUnstrapLitter} && {isNull attachedTo _target} && {count (_target getVariable ['acme_strap_arcs',[]]) >= 5} && {((_target getVariable ['acme_sked_patient',objNull]) getVariable ['ACME_hpmk_state','']) != 'exposed'}";
                    statement = "[_player,'rigSlings',_target] call acme_sked_fnc_request";
                };
                class acme_sked_transfer {
                    displayName = "Load into Vehicle or Move to Litter";
                    icon = "\acm_extended\ui\actions\transfer_ca.paa";
                    // (B422: also from a Talon docked on a parked wheeled carrier, to another litter or a cot;
                    // fn_transferKind.sqf: not to a vehicle from there)
                    condition = "(isNull attachedTo _target || {[_target] call acme_sked_fnc_carrierParked}) && {[_player,_target] call acme_sked_fnc_canUnstrapLitter}";
                    statement = "[_player,_target] call acme_sked_fnc_transferSelect";
                };
                class acme_blanket {
                    displayName = "HPMK";
                    icon = "\acm_extended\ui\items\HPMK_ca.paa";
                    condition = "[_player,_target] call acme_sked_fnc_canUnstrapLitter";
                    insertChildren = "[_target,_player] call acme_sked_fnc_hpmkActions";
                };
                class acme_sked_unloadVehicle {
                    displayName = "Unload Litter";
                    icon = "\acm_extended\ui\actions\vehicle_unload_ca.paa";
                    condition = "[_target getVariable ['acme_sked_inVehicle', objNull]] call acme_sked_fnc_vehicleStands";
                    statement = "[_player, _target, _target getVariable ['acme_sked_inVehicle', objNull]] call acme_sked_fnc_vehicleLitter";
                };
                class acme_sked_unstrapObj {
                    displayName = "Unstrap Casualty";
                    icon = "\acm_extended\ui\actions\unstrap_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canUnstrapLitter";
                    statement = "[_player, _target] call acme_sked_fnc_unstrapLitter";
                };
            };
        };
    };

    #include "Talon.hpp"
    #include "WheelCarrier.hpp"

    // Self actions: lay out a SKED from the inventory; for a rescuer on a handle, lift, set down, let go.
    class Man;
    class CAManBase: Man {
        class ACE_Actions {
            // A claimed litter has no ACE menu for other players. Put this action at its free end on the lead's menu.
            class acme_carry_freeEnd {
                displayName = "Join Carry at Free End";
                icon = "\acm_extended\ui\actions\drag_ca.paa";
                distance = ACME_LITTER_REACH;
                condition = "[_player,_target getVariable ['acme_drag_target',objNull]] call acme_sked_fnc_carryCan";
                position = "private _lit = _target getVariable ['acme_drag_target',objNull]; if (isNull _lit) exitWith {[0,0,0]}; private _end = ['foot','head'] select (_lit getVariable ['acme_carry_footFirst',false]); _target worldToModelVisual (_lit modelToWorldVisual ([_lit,[_lit,_end] call acme_sked_fnc_menuPos,_end] call acme_sked_fnc_menuClear))";
                statement = "[_player,'carryRear',_target getVariable ['acme_drag_target',objNull]] call acme_sked_fnc_request";
            };
            class ACE_MainActions {
                class acme_drag {
                    displayName = "Drag Behind You";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_dragCan";
                    statement = "[_player, _target] call acme_sked_fnc_dragStart";
                };
                class acme_sked_transferPatient {
                    displayName = "Load into Vehicle or Move to Litter";
                    icon = "\acm_extended\ui\actions\transfer_ca.paa";
                    condition = "_player != _target && {[_target getVariable ['acme_sked_litter',objNull]] call acme_sked_fnc_isFieldCot} && {private _lit = _target getVariable ['acme_sked_litter',objNull]; isNull attachedTo _lit || {[_lit] call acme_sked_fnc_carrierParked}} && {[_player,_target getVariable ['acme_sked_litter',objNull]] call acme_sked_fnc_canUnstrapLitter}";
                    statement = "[_player,_target getVariable ['acme_sked_litter',objNull]] call acme_sked_fnc_transferSelect";
                };
                class acme_sked_loadAtHips {
                    displayName = "Load Onto Nearby Litter or SKED";
                    selection = "pelvis";
                    distance = 3.5;
                    icon = "\acm_extended\ui\actions\load_patient_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canStrapIn";
                    statement = "[_player, [_target] call acme_sked_fnc_findLitter, _target] call acme_sked_fnc_strapNearest";
                    insertChildren = "[_target,_player] call acme_sked_fnc_loadPatientActions";
                };
            };
        };
        class ACE_SelfActions {
            // v1.4.1.2: every ACME self action sits in the one "ACME Functions" category (CAManBase > ACE_SelfActions > ACM_Equipment,
            // core addon). Its root excepts dragging, carrying and acme_sked_notBearing, so the litter team rows still show.
            class ACM_Equipment {
                class ACME_Cat_Transport {
                    class acme_carry_take {
                        displayName = "Join Carry at Free End";
                        icon = "\acm_extended\ui\actions\handle_ca.paa";
                        condition = "!isNull ([_player] call acme_sked_fnc_carryNear)";
                        statement = "[_player, 'carryRear', [_player] call acme_sked_fnc_carryNear] call acme_sked_fnc_request";
                    };
                    // (B443c: the foot end is let go with a right click, as every other carry: XEH_postInit.sqf)
                    class acme_talon_bagPack {
                        displayName = "Pack Talon II into Carry Bag";
                        icon = "\acm_extended\ui\actions\pickup_ca.paa";
                        condition = "['canPack', _player] call acme_sked_fnc_talonBag";
                        statement = "['pack', _player] call acme_sked_fnc_talonBag";
                    };
                    class acme_talon_bagUnpack {
                        displayName = "Unpack Talon II from Carry Bag";
                        icon = "\acm_extended\ui\actions\unfold_ca.paa";
                        condition = "['canUnpack', _player] call acme_sked_fnc_talonBag";
                        statement = "['unpack', _player] call acme_sked_fnc_talonBag";
                    };
                    class acme_talon_placeFolded {
                        displayName = "Place Folded Talon II";
                        icon = "\acm_extended\ui\actions\set_down_ca.paa";
                        condition = "[_player, 'ACME_TestZone_Talon'] call acme_sked_fnc_canLayOutItem";
                        statement = "[_player, 'ACME_TestZone_Talon'] call acme_sked_fnc_layOutItem";
                    };
                    class acme_sked_bag_Sling {
                        displayName = "Sling SKED Over Shoulder";
                        icon = "\acm_extended\ui\actions\pickup_ca.paa";
                        condition = "['canSling', _player] call acme_sked_fnc_skedBag";
                        statement = "['Sling', _player] call acme_sked_fnc_skedBag";
                    };
                    class acme_sked_bag_Store {
                        displayName = "Stow SKED in Inventory";
                        icon = "\acm_extended\ui\actions\unfold_ca.paa";
                        condition = "['canStore', _player] call acme_sked_fnc_skedBag";
                        statement = "['Store', _player] call acme_sked_fnc_skedBag";
                    };
                    class acme_sked_bag_SetDown {
                        displayName = "Set Down SKED Bag";
                        icon = "\acm_extended\ui\actions\set_down_ca.paa";
                        condition = "['canSetDown', _player] call acme_sked_fnc_skedBag";
                        statement = "['SetDown', _player] call acme_sked_fnc_skedBag";
                    };
                    class acme_sked_layOutItem {
                        displayName = "Lay Out SKED";
                        icon = "\acm_extended\ui\actions\unfold_ca.paa";
                        condition = "[_player] call acme_sked_fnc_canLayOutItem";
                        statement = "[_player] call acme_sked_fnc_layOutItem";
                    };
                    class acme_cart_park {
                        displayName = "Park and Brake";
                        icon = "\acm_extended\ui\actions\set_down_ca.paa";
                        condition = "!isNull (_player getVariable ['acme_cartInHand',objNull])";
                        statement = "if (isNil {_player getVariable 'acme_drag_state'}) then {[_player,'cartPark',_player getVariable ['acme_cartInHand',objNull]] call acme_sked_fnc_request} else {[_player,true] call acme_sked_fnc_dragStop}";
                    };
                    class acme_drag_letGo {
                        displayName = "Let Go";
                        modifierFunction = "private _lit = _player getVariable ['acme_drag_target',objNull]; if (!isNull _lit && {getNumber (configOf _lit >> 'acmeDragStrap') > 0}) then {(_this#3) set [1,'Release Tow Handle']}";
                        icon = "\acm_extended\ui\actions\release_ca.paa";
                        condition = "!isNil {_player getVariable 'acme_drag_state'} && {isNull (_player getVariable ['acme_cartInHand',objNull])}";
                        statement = "[_player, true] call acme_sked_fnc_dragStop";
                        exceptions[] = {"isNotDragging", "isNotCarrying", "acme_sked_notBearing"};
                    };
                    class acme_sked_diagnostics {
                        displayName = "Audit Nearby Medical Transport";
                        icon = "\acm_extended\ui\actions\report_ca.paa";
                        condition = "missionNamespace getVariable ['acme_sked_debug', false]";
                        statement = "[_player] call acme_sked_fnc_auditTransport";
                        exceptions[] = {"acme_sked_notBearing"};
                    };
                    class acme_sked_carry {
                        displayName = "Litter Team";
                        icon = "\acm_extended\ui\actions\litter_ca.paa";
                        condition = "!isNull (_player getVariable ['acme_sked_bearing', objNull])";
                        statement = "";
                        exceptions[] = {"acme_sked_notBearing"};
                        class acme_sked_lift {
                            exceptions[] = {"acme_sked_notBearing"};
                            displayName = "Lift Litter";
                            icon = "\acm_extended\ui\actions\lift_ca.paa";
                            condition = "[_player] call acme_sked_fnc_canLift";
                            statement = "[_player] call acme_sked_fnc_lift";
                        };
                        // Keep right click as the shortcut, including during the partner wait.
                        class acme_sked_cancelWait {
                            exceptions[] = {"acme_sked_notBearing"};
                            displayName = "Waiting for Partner - Let Go";
                            icon = "\acm_extended\ui\actions\release_ca.paa";
                            condition = "private _lit = _player getVariable ['acme_sked_bearing',objNull]; _lit getVariable ['acme_sked_side',false] && {!(_lit getVariable ['acme_sked_lifted',false])}";
                            statement = "[_player] call acme_sked_fnc_letGo";
                        };
                    };
                };
            };
        };
    };
};
