class CfgMagazines {
    class CA_Magazine;

    class ACME_OxygenTank_425: CA_Magazine {
        dlc = "ACM_Extended";
        scope = 2;
        author = "mavis";
        picture = QPATHTOF(ui\oxygentank_ca.paa);
        // the cylinder itself where it is put down (tools/build_o2_tanks.py)
        model = "\acm_extended\models\acme_o2_dcyl.p3d";
        displayName = CSTRING(OxygenTank_425);
        descriptionShort = CSTRING(OxygenTank_425_Desc);
        ACE_isMedicalItem = 1;
        ACE_asItem = 1;
        count = 283;
        // D cylinder and regulator (3 kg) plus 425 L of oxygen at 1.429 g/L.
        // Ammo tracks charge. The empty item drops the gas mass when exhausted.
        mass = 79.5;
    };

    // The M9 (C) cylinder holds 255 L. Its count keeps the D's ~1.5 L per unit (255/170), so every
    // consumer spends the same litres per unit whichever tank it draws from.
    class ACME_OxygenTank_255: CA_Magazine {
        dlc = "ACM_Extended";
        scope = 2;
        author = "mavis";
        picture = QPATHTOF(ui\oxygentank_m9_ca.paa);
        model = "\acm_extended\models\acme_o2_m9.p3d";
        displayName = CSTRING(OxygenTank_255);
        descriptionShort = CSTRING(OxygenTank_255_Desc);
        ACE_isMedicalItem = 1;
        ACE_asItem = 1;
        count = 170;
        // M9 cylinder and regulator (2.1 kg) plus 255 L of oxygen.
        mass = 54.3;
    };
};
