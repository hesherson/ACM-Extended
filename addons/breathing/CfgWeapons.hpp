class CfgWeapons {
    class ACE_ItemCore;
    class CBA_MiscItem_ItemInfo;

    class ACME_ChestSeal: ACE_ItemCore {
        dlc = "ACM_Extended";
        scope = 2;
        author = "mavis";
        picture = QPATHTOF(ui\chestseal_ca.paa);
        displayName = CSTRING(ChestSeal);
        descriptionShort = CSTRING(ChestSeal_Desc);
        ACE_isMedicalItem = 1;
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 0.856;
        };
    };

    class ACME_PulseOximeter: ACME_ChestSeal {
        picture = QPATHTOF(ui\pulseoximeter_ca.paa);
        displayName = CSTRING(PulseOximeter);
        descriptionShort = CSTRING(PulseOximeter_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 1.6;
        };
    };

    class ACME_Stethoscope: ACME_ChestSeal {
        picture = QPATHTOF(ui\stethoscope_ca.paa);
        displayName = CSTRING(Stethoscope);
        descriptionShort = CSTRING(Stethoscope_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 3.125;
        };
    };

    class ACME_NCDKit: ACME_ChestSeal {
        picture = QPATHTOF(ui\ncdkit_ca.paa);
        displayName = CSTRING(NCDKit);
        descriptionShort = CSTRING(NCDKit_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 0.625;
        };
    };

    class ACME_ChestTubeKit: ACME_ChestSeal {
        picture = QPATHTOF(ui\chestTubeKit_ca.paa);
        displayName = CSTRING(ChestTubeKit);
        descriptionShort = CSTRING(ChestTubeKit_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 6.125;
        };
    };

    class ACME_ThoracostomyKit: ACME_ChestSeal {
        picture = QPATHTOF(ui\thoracostomyKit_ca.paa);
        displayName = CSTRING(ThoracostomyKit);
        descriptionShort = CSTRING(ThoracostomyKit_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 3.3;
        };
    };

    class ACME_PocketBVM: ACME_ChestSeal {
        picture = QPATHTOF(ui\pocketBVM_ca.paa);
        displayName = CSTRING(PocketBVM);
        descriptionShort = CSTRING(PocketBVM_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 10.1125;
        };
    };

    // The Pocket BVM as it is carried: closed in its screw canister. It is opened and put together the first time
    // breaths are given with it (fnc_useBVM), and is then an ACME_PocketBVM. ("make the Pocket BVM (Stored) a thing",
    // 2026-11-23.)
    class ACME_PocketBVM_Stored: ACME_PocketBVM {
        picture = QPATHTOF(ui\pocketBVM_stored_ca.paa);
        model = "\acm_extended\models\acme_pbvm_canister.p3d";
        displayName = CSTRING(PocketBVM_Stored);
        descriptionShort = CSTRING(PocketBVM_Stored_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 9;
        };
    };

    /*class ACM_PocketBVM_Packed: ACME_PocketBVM {
        picture = QPATHTOF(ui\pocketbvm_p_ca.paa);
        displayName = "Pocket BVM (Packaged)";
        descriptionShort = "desc short";
        descriptionUse = "desc use";
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 2.5;
        };
    };*/

    // Left out for now: the Pocket BVM takes oxygen itself ("let's just delete omit the normal BVM for now",
    // 2026-11-23). Kept hidden so loadouts that hold one still load; it works as a Pocket BVM.
    class ACME_BVM: ACME_PocketBVM {
        scope = 1;
        scopeArsenal = 0;
        picture = QPATHTOF(ui\bvm_ca.paa);
        displayName = CSTRING(BVM);
        descriptionShort = CSTRING(BVM_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 12;
        };
    };

    class ACME_OxygenTank_425_Empty: ACME_ChestSeal {
        scope = 1;
        picture = QPATHTOF(ui\oxygentank_ca.paa);
        // the tank itself where it is put down, turned for an item of this kind, which lies with its model's z up
        // (tools/build_o2_tanks.py model_item; B409)
        model = "\acm_extended\models\acme_o2_dcyl_item.p3d";
        displayName = CSTRING(OxygenTank_425_Empty);
        descriptionShort = CSTRING(OxygenTank_425_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 85;
        };
    };

    class ACME_OxygenTank_255_Empty: ACME_ChestSeal {
        scope = 1;
        picture = QPATHTOF(ui\oxygentank_m9_ca.paa);
        model = "\acm_extended\models\acme_o2_m9_item.p3d";
        displayName = CSTRING(OxygenTank_255_Empty);
        descriptionShort = CSTRING(OxygenTank_255_Desc);
        class ItemInfo: CBA_MiscItem_ItemInfo {
            mass = 69;
        };
    };
};
