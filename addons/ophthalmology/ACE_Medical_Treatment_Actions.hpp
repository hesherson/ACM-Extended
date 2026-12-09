class ACEGVAR(medical_treatment,actions) {
    class BasicBandage;
    class EyeWash: BasicBandage {
        displayName = CSTRING(eyewash_display);
        displayNameProgress = CSTRING(eyewash_action);
        category = "bandage";
        treatmentLocations = TREATMENT_LOCATIONS_ALL;
        allowedSelections[] = {"Head"};
        allowSelfTreatment = 1;
        medicRequired = QGVAR(eyewash_medic_required);
        treatmentTime = QGVAR(eyewash_treatment_time);
        // ACE uses the first listed item the medic or patient carries, so list the smallest bag first.
        items[] = {
            "ACE_salineIV_250",
            "ACE_salineIV_500",
            "ACE_salineIV"
        };
        condition = QFUNC(canWashEyes);
        callbackSuccess = QFUNC(treatmentAdvanced_eyewash);
        callbackFailure = "";
        callbackProgress = "";
        consumeItem = 1;
        animationPatient = "";
        animationPatientUnconscious = "AinjPpneMstpSnonWrflDnon_rolltoback";
        animationPatientUnconsciousExcludeOn[] = {"ainjppnemstpsnonwrfldnon"};
        animationMedic = "AinvPknlMstpSlayWrflDnon_medicOther";
        animationMedicProne = "AinvPpneMstpSlayW[wpn]Dnon_medicOther";
        animationMedicSelf = "AinvPknlMstpSlayW[wpn]Dnon_medic";
        animationMedicSelfProne = "AinvPpneMstpSlayW[wpn]Dnon_medic";
        litter[] = {};
    };

    class EyeWashWater: EyeWash {
        displayName = CSTRING(eyewash_display_water);
        items[] = {
            "ACE_Canteen_Half",
            "ACE_WaterBottle_Half",
            "ACE_Canteen",
            "ACE_WaterBottle"
        };
        // Part of the water is used, not the whole container; the callback swaps it for a less full one.
        consumeItem = 0;
        callbackSuccess = QFUNC(treatmentAdvanced_eyewashWater);
    };

    class EyeWasher: EyeWash {
        displayName = CSTRING(eyewasher_display_item);
        items[] = {"ACME_Eyewasher"};
    };

    class RemoveEyeShield: EyeWash {
        displayName = CSTRING(eyeshield_remove);
        displayNameProgress = CSTRING(eyeshield_remove_action);
        medicRequired = 0;
        treatmentTime = 2;
        items[] = {};
        consumeItem = 0;
        condition = QFUNC(canRemoveEyeShield);
        callbackSuccess = QFUNC(removeEyeShield);
    };

    class EyeShield: EyeWash {
        displayName = CSTRING(eyeshield_display);
        displayNameProgress = CSTRING(eyeshield_action);
        medicRequired = QGVAR(eyeshield_medic_required);
        treatmentTime = QGVAR(eyeshield_treatment_time);
        items[] = {
            "ACME_EyeCover"
        };
        condition = QFUNC(eyeShieldCondition);
        // The native ocular transaction reserves a funded ACE/EFAK receipt in callbackStart.
        // ACE must not debit the item a second time or manufacture an unscoped failure refund.
        consumeItem = 0;
        callbackStart = QFUNC(shieldStart);
        callbackProgress = QFUNC(shieldProgress);
        callbackFailure = QFUNC(shieldCancel);
        callbackSuccess = QFUNC(treatmentAdvanced_eyeShield);
    };
};
