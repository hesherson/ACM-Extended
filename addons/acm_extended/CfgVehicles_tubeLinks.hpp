// B438: IV line and oxygen hose links (fn_pinnedCord.sqf). Made with createVehicleLocal on each player's own machine
// (never on a server, never sent over the network), simulation off, attached to one hidden local parent per line
// and moved by attachTo. Moving a local simple object costs time in proportion to how many local simple objects
// exist (19.5 ms for one hose's 120 links with 1,800 about, measured), moving these does not (0.17 ms).
// Include INSIDE class CfgVehicles, after class ThingX.
class ACME_TubeLink_Base: ThingX {
    author = "mavis";
    scope = 1;
    scopeCurator = 0;
    displayName = "";
    model = "\A3\Weapons_F\empty.p3d";
    destrType = "DestructNo";
    armor = 100000;
    mapSize = 0.01;
    SLX_XEH_DISABLED = 1;
    ace_dragging_canDrag = 0;
    ace_dragging_canCarry = 0;
    ace_cargo_canLoad = 0;
    ace_cargo_hasCargo = 0;
    class ACE_Actions {};
    class ACE_SelfActions {};
    class EventHandlers {};
    class DestructionEffects {};
};
class ACME_TubeLink_Parent: ACME_TubeLink_Base {};
class ACME_TubeLink_Cord: ACME_TubeLink_Base {model = "\acm_extended\models\acme_cord_link.p3d";};
class ACME_TubeLink_O2: ACME_TubeLink_Base {model = "\acm_extended\models\acme_o2_link.p3d";};
// B441: the Megacode Kelly laptop cable (fn_megacodeCableLocal.sqf), thin and dark.
class ACME_TubeLink_Cable: ACME_TubeLink_Base {model = "\acm_extended\models\acme_cable_link.p3d";};
class ACME_TubeLink_O2Tube: ACME_TubeLink_Base {model = "\acm_extended\models\acme_o2_tube_link.p3d";};
class ACME_TubeLink_IV: ACME_TubeLink_Base {model = "\acm_extended\models\acme_iv_link.p3d";};
class ACME_TubeLink_IV_Blood: ACME_TubeLink_Base {model = "\acm_extended\models\acme_iv_link_blood.p3d";};
class ACME_TubeLink_IV_Plasma: ACME_TubeLink_Base {model = "\acm_extended\models\acme_iv_link_plasma.p3d";};
class ACME_TubeLink_IV_Propofol: ACME_TubeLink_Base {model = "\acm_extended\models\acme_iv_link_propofol.p3d";};
class ACME_TubeLink_QTTS: ACME_TubeLink_Base {model = "\acm_extended\models\qtts_link.p3d";};
class ACME_TubeLink_QTTS_Blood: ACME_TubeLink_Base {model = "\acm_extended\models\qtts_link_blood.p3d";};
class ACME_TubeLink_QTTS_Plasma: ACME_TubeLink_Base {model = "\acm_extended\models\qtts_link_plasma.p3d";};
class ACME_TubeLink_QTTS_Propofol: ACME_TubeLink_Base {model = "\acm_extended\models\qtts_link_propofol.p3d";};
class ACME_TubeLink_Luer: ACME_TubeLink_Base {model = "\acm_extended\models\iv_luer_lock.p3d";};
