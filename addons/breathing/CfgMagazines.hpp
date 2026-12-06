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
        // PR #35 sets empty cylinder tare to 85. Add ~0.608 kg for 425 L O2
        // (1.429 g/L at STP; one Arma mass unit is ~45.36 g).
        // Magazine ammo still represents oxygen charge, not physical item mass.
        mass = 98.4;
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
        // An aluminium M9 is ~0.72 kg lighter empty than the D (tare 69) and holds ~0.36 kg of O2
        // (255 L at 1.429 g/L), so full it is 77 in Arma mass units of ~45.36 g.
        mass = 77;
    };
};
