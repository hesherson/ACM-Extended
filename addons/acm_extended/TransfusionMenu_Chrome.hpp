// B276 background layer: every surface stays behind native action labels and the shared body map.
class ACME_TxDetails: ACME_TransfusionRoundedFrame { idc = 86403; };
// Fixed draw order: tubing under the opaque popovers, with buttons above both.
class ACME_TxYRail: RscText {
    idc = 86184;
    x = "safeZoneX - 1";
    y = "safeZoneY - 1";
    w = 0;
    h = 0;
    colorBackground[] = {0.63,0.68,0.75,0.7};
};
class ACME_TxYTop: ACME_TxYRail { idc = 86185; };
class ACME_TxYBottom: ACME_TxYRail { idc = 86186; };
class ACME_TxPiggybackRail: ACME_TxYRail {
    idc = 86220;
    colorBackground[] = {0.79,0.73,0.89,0.85};
};
class ACME_TxPiggyback1: ACME_TxPiggybackRail { idc = 86221; };
class ACME_TxPiggyback2: ACME_TxPiggybackRail { idc = 86222; };
class ACME_TxPiggyback3: ACME_TxPiggybackRail { idc = 86223; };
class ACME_TxPiggyback4: ACME_TxPiggybackRail { idc = 86224; };
class ACME_TxPiggyback5: ACME_TxPiggybackRail { idc = 86225; };
class ACME_TxPiggyback6: ACME_TxPiggybackRail { idc = 86226; };
class ACME_TxPiggyback7: ACME_TxPiggybackRail { idc = 86227; };
class ACME_TxBagPopup: ACME_TransfusionRoundedFrame { idc = 86401; };
class ACME_TxInfusionPopup: ACME_TransfusionRoundedFrame { idc = 86402; };
class ACME_TxButton_86006: ACME_TransfusionRoundedFrame { idc = 86410; };
class ACME_TxButton_86007: ACME_TransfusionRoundedFrame { idc = 86411; };
class ACME_TxButton_86146: ACME_TransfusionRoundedFrame { idc = 86412; };
class ACME_TxButton_86120: ACME_TransfusionRoundedFrame { idc = 86413; };
class ACME_TxButton_86147: ACME_TransfusionRoundedFrame { idc = 86414; };
class ACME_TxButton_86121: ACME_TransfusionRoundedFrame { idc = 86415; };
class ACME_TxButton_86122: ACME_TransfusionRoundedFrame { idc = 86416; };
class ACME_TxButton_86131: ACME_TransfusionRoundedFrame { idc = 86417; };
class ACME_TxButton_86132: ACME_TransfusionRoundedFrame { idc = 86418; };
class ACME_TxButton_86133: ACME_TransfusionRoundedFrame { idc = 86419; };
class ACME_TxButton_86134: ACME_TransfusionRoundedFrame { idc = 86420; };
class ACME_TxButton_86141: ACME_TransfusionRoundedFrame { idc = 86421; };
class ACME_TxButton_86142: ACME_TransfusionRoundedFrame { idc = 86422; };
class ACME_TxButton_86143: ACME_TransfusionRoundedFrame { idc = 86423; };
class ACME_TxButton_86144: ACME_TransfusionRoundedFrame { idc = 86424; };
class ACME_TxButton_86148: ACME_TransfusionRoundedFrame { idc = 86425; };
class ACME_TxButton_86149: ACME_TransfusionRoundedFrame { idc = 86426; };
class ACME_TxButton_86170: ACME_TransfusionRoundedFrame { idc = 86427; };
class ACME_TxButton_86172: ACME_TransfusionRoundedFrame { idc = 86428; };
class ACME_TxButton_86194: ACME_TransfusionRoundedFrame { idc = 86429; };
class ACME_TxButton_86195: ACME_TransfusionRoundedFrame { idc = 86430; };
class ACME_TxButton_86197: ACME_TransfusionRoundedFrame { idc = 86431; };
class ACME_TxButton_86198: ACME_TransfusionRoundedFrame { idc = 86432; };
class ACME_TxButton_86212: ACME_TransfusionRoundedFrame { idc = 86433; };
class ACME_TxButton_86214: ACME_TransfusionRoundedFrame { idc = 86434; };
class ACME_TxHeaderRule: RscText { idc = 86404; x = "safeZoneX - 1"; y = "safeZoneY - 1"; w = 0; h = 0; colorBackground[] = {0.20,0.20,0.20,1}; };
class ACME_TxLeftRule: ACME_TxHeaderRule { idc = 86405; };
class ACME_TxRightRule: ACME_TxHeaderRule { idc = 86406; };
// Vertical hairlines between the side columns and the body map.
class ACME_TxColumnRuleLeft: ACME_TxHeaderRule { idc = 86407; };
class ACME_TxColumnRuleRight: ACME_TxHeaderRule { idc = 86408; };
