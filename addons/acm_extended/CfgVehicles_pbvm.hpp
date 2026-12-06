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
//                          "o2_barb" = the hose barb's tip (D [-0.050, 0.056, 0.204], M9 [-0.050, 0.056, 0.133];
//                          tools/build_o2_tanks.py). ACME_O2_M9_Visual: the same for the shorter M9.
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
// The M9 ("C") cylinder: the same across, 277 mm long (tools/build_o2_tanks.py writes both).
class ACME_O2_M9_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_o2_m9.p3d";
};
class ACME_O2_Tube_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_o2_tube_segment.p3d";
};
// The non-rebreather mask (B409, tools/build_nrb_mask.py; placed by ACME_fnc_nrbVisualTick).
//   ACME_NRB_Mask_Visual   on the face as the Pocket BVM's mask: origin the middle of where it lies, +z out of the
//                          face, +y to the top of the head; "o2_inlet" the oxygen nipple's tip, "bag" the green
//                          collar's end, where the bag hangs.
//   ACME_NRB_Bag_Visual    the reservoir bag with oxygen in it, from its neck (origin) along +z, flat, +y its upper
//                          side; ACME_NRB_BagLimp_Visual the same bag empty.
class ACME_NRB_Mask_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_nrb_mask.p3d";
};
class ACME_NRB_Bag_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_nrb_bag.p3d";
};
class ACME_NRB_BagLimp_Visual: ACME_PBVM_Visual_Base {
    model = "\acm_extended\models\acme_nrb_bag_limp.p3d";
};
