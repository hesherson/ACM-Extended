// Pocket BVM and oxygen visuals (models by tools/build_pocket_bvm.py). Include INSIDE class CfgVehicles.
// Local props made with createVehicleLocal and fixed with attachTo: static ("house" simulation, as NonStrategic and
// the SKED drag carrier), so they neither fall nor jitter when moved every frame; no geometry, no damage.
//
// Attach frames (model axes x right, y up, z forward; memory points in the models' Memory LODs):
//   ACME_PBVM_Mask_Visual  origin = middle of the cushion's contact on the face, +z out of the face, +y to the top of
//                          the head; "port" = [0, -0.0062, 0.0631] = top centre of the 22 mm connector, whose axis
//                          is [0, -0.5, 0.866], 30 deg toward the chin ("port_axis" is 0.05 m along it).
//   ACME_PBVM_Bag_Visual   origin = the valve's patient port (put it on the mask's "port"), bag along +z (set the bag's
//                          +z to the mask's connector axis); "o2_inlet" = [0.052, 0, 0.255] tip of the green nipple.
//                          animateSource ["squeeze", 0..1] and ["reservoir", 0..1] (below 0.05 collapsed).
//   ACME_O2_DCyl_Visual    origin on the ground under the cylinder's middle, axis along z, regulator at +z;
//                          "o2_barb" = [0.087, 0.055, 0.235] (the Ventway cylinder, tools/build_o2_cylinder_from_ventway.py).
//   ACME_O2_Tube_Visual    one 0.036 m tubing segment along +y from its origin (as iv_line_segment.p3d).
class NonStrategic;
class ACME_PBVM_Visual_Base: NonStrategic {
    author = "mavis";
    scope = 1;
    scopeCurator = 0;
    displayName = "";
    destrType = "DestructNo";
    armor = 100000;
    mapSize = 0.1;
    class DestructionEffects {};
    class AnimationSources {};
};
class ACME_PBVM_Mask_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_pbvm_mask.p3d";
};
class ACME_PBVM_Bag_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_pbvm_bag.p3d";
    class AnimationSources {
        class squeeze {
            source = "user";
            animPeriod = 0.001;
            initPhase = 0;
        };
        class reservoir {
            source = "user";
            animPeriod = 0.001;
            initPhase = 0;
        };
    };
};
class ACME_O2_DCyl_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_o2_dcyl.p3d";
};
class ACME_O2_Tube_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_o2_tube_segment.p3d";
};
