    class ACME_WheeledLitterCarrier: NonStrategic {
        scope = 2;
        scopeCurator = 2;
        author = "ACM Extended";
        displayName = "NAR Wheeled Litter Carrier";
        model = "\acme_talon\carrier\wheel_carrier.p3d";
        editorCategory = "EdCat_Supplies";
        editorSubcategory = "ACM_core_EditorCategory";
        destrType = "DestructNo";
        ace_dragging_canCarry = 0;
        ace_dragging_canDrag = 0;
        ace_cargo_canLoad = 0;
        class AnimationSources {
            class folded {source="user";animPeriod=.1;initPhase=0;};
            class locked {source="user"; animPeriod=0.4; initPhase=0;};
            class released {source="user"; animPeriod=.20; initPhase=0;};
            class travel {source="user"; animPeriod=0.05; initPhase=0;};
            class hide_l {source="user"; animPeriod=0.01; initPhase=0;};
            class hide_r {source="user"; animPeriod=0.01; initPhase=0;};
        };
        class ACE_Actions {
            class cartDock {
                displayName = "Lower Talon into clamps";
                selection = "rail_seat";
                distance = 3;
                icon = "\acm_extended\ui\actions\litter_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'cartDock',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'cartDock',_target] call acme_sked_fnc_request";
            };
            class cartLift {
                displayName = "Release clamps and lift Talon";
                selection = "rail_seat";
                distance = 3;
                icon = "\acm_extended\ui\actions\lift_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'cartLift',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'cartLift',_target] call acme_sked_fnc_request";
            };
            class cartPush {
                displayName = "Release brakes and push";
                selection = "handle_actions";
                distance = 3;
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'cartPush',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'cartPush',_target] call acme_sked_fnc_request";
            };
            class cartPark {
                displayName = "Park and brake";
                selection = "handle_actions";
                distance = 3;
                icon = "\acm_extended\ui\actions\set_down_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'cartPark',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'cartPark',_target] call acme_sked_fnc_request";
            };
        };
    };
    class ACME_WheelCase: ACME_SKED_Base {
        scope = 2;
        scopeCurator = 2;
        author = "ACM Extended";
        displayName = "NAR Wheeled Litter Carrier (transport case)";
        model = "\acme_talon\carrier\wheel_case.p3d";
        editorCategory = "EdCat_Supplies";
        editorSubcategory = "ACM_core_EditorCategory";
        destrType = "DestructNo";
        ace_dragging_canCarry = 0;
        ace_dragging_canDrag = 0;
        ace_cargo_canLoad = 0;
        class AnimationSources {
            class lid {source="user"; animPeriod=1; initPhase=0;};
            class latches {source="user"; animPeriod=0.65; initPhase=0;};
            class hide_packed_l {source="user"; animPeriod=0.01; initPhase=0;};
            class hide_packed_r {source="user"; animPeriod=0.01; initPhase=0;};
            class hide_packed_frame {source="user"; animPeriod=0.01; initPhase=0;};
        };
        class ACE_Actions {
            class caseOpen {
                displayName = "Unlatch and open case";
                selection = "chest_actions";
                distance = 3;
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'caseOpen',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'caseOpen',_target] call acme_sked_fnc_request";
            };
            class caseClose {
                displayName = "Close and latch case";
                selection = "chest_actions";
                distance = 3;
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'caseClose',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'caseClose',_target] call acme_sked_fnc_request";
            };
            class frameOut {
                displayName = "Lift folded frame out of case";
                selection = "frame_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\unfold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'frameOut',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'frameOut',_target] call acme_sked_fnc_request";
            };
            class spreadFrame {
                displayName = "Spread frame and lock braces";
                selection = "frame_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\unfold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'spreadFrame',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'spreadFrame',_target] call acme_sked_fnc_request";
            };
            class foldFrame {
                displayName = "Release braces and fold frame";
                selection = "frame_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\fold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'foldFrame',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'foldFrame',_target] call acme_sked_fnc_request";
            };
            class frameIn {
                displayName = "Stow folded frame";
                selection = "frame_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\fold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'frameIn',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'frameIn',_target] call acme_sked_fnc_request";
            };
            class wheelLOut {
                displayName = "Fit left wheel";
                selection = "wheel_l_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\rig_setup_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelLOut',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelLOut',_target] call acme_sked_fnc_request";
            };
            class wheelROut {
                displayName = "Fit right wheel";
                selection = "wheel_r_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\rig_setup_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelROut',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelROut',_target] call acme_sked_fnc_request";
            };
            class wheelRIn {
                displayName = "Stow right wheel";
                selection = "wheel_r_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\rig_remove_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelRIn',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelRIn',_target] call acme_sked_fnc_request";
            };
            class wheelLIn {
                displayName = "Stow left wheel";
                selection = "wheel_l_point";
                distance = 3;
                icon = "\acm_extended\ui\actions\rig_remove_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelLIn',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelLIn',_target] call acme_sked_fnc_request";
            };
        };
    };
