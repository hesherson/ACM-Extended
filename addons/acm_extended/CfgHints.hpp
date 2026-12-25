// The pages of the field manual (main menu or Esc, Field Manual). Read only when a page is opened.
// In the texts (stringtable.xml): %1 small gap, %2 bullet, %3 and %4 around a key or a menu entry.
// Keys are written as their defaults. Change a page when a control or a menu path changes.
class CfgHints {
    class ACME {
        displayName = "ACM Extended";
        class WhereThings {
            displayName = "$STR_ACME_Manual_WhereThings_Title";
            description = "$STR_ACME_Manual_WhereThings_Text";
            tip = "$STR_ACME_Manual_WhereThings_Tip";
            arguments[] = {};
            logicalOrder = 1;
        };
        class Keys {
            displayName = "$STR_ACME_Manual_Keys_Title";
            description = "$STR_ACME_Manual_Keys_Text";
            tip = "$STR_ACME_Manual_Keys_Tip";
            arguments[] = {};
            logicalOrder = 2;
        };
        class IVAccess {
            displayName = "$STR_ACME_Manual_IVAccess_Title";
            description = "$STR_ACME_Manual_IVAccess_Text";
            tip = "$STR_ACME_Manual_IVAccess_Tip";
            arguments[] = {};
            logicalOrder = 3;
        };
        class HangBag {
            displayName = "$STR_ACME_Manual_HangBag_Title";
            description = "$STR_ACME_Manual_HangBag_Text";
            tip = "";
            arguments[] = {};
            logicalOrder = 4;
        };
        class Intubation {
            displayName = "$STR_ACME_Manual_Intubation_Title";
            description = "$STR_ACME_Manual_Intubation_Text";
            tip = "$STR_ACME_Manual_Intubation_Tip";
            arguments[] = {};
            logicalOrder = 5;
        };
        class Ventilator {
            displayName = "$STR_ACME_Manual_Ventilator_Title";
            description = "$STR_ACME_Manual_Ventilator_Text";
            tip = "$STR_ACME_Manual_Ventilator_Tip";
            arguments[] = {};
            logicalOrder = 6;
        };
        class Chest {
            displayName = "$STR_ACME_Manual_Chest_Title";
            description = "$STR_ACME_Manual_Chest_Text";
            tip = "";
            arguments[] = {};
            logicalOrder = 7;
        };
        class Litters {
            displayName = "$STR_ACME_Manual_Litters_Title";
            description = "$STR_ACME_Manual_Litters_Text";
            tip = "";
            arguments[] = {};
            logicalOrder = 8;
            image = "\acme_talon\data\talon_carry_bag_x_ca.paa";
        };
        class Blood {
            displayName = "$STR_ACME_Manual_Blood_Title";
            description = "$STR_ACME_Manual_Blood_Text";
            tip = "$STR_ACME_Manual_Blood_Tip";
            arguments[] = {};
            logicalOrder = 9;
        };
        class Monitors {
            displayName = "$STR_ACME_Manual_Monitors_Title";
            description = "$STR_ACME_Manual_Monitors_Text";
            tip = "";
            arguments[] = {};
            logicalOrder = 10;
        };
    };
};
