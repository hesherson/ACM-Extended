// B426: held at its head handles a Talon moves one way (fn_dragLocal.sqf, the pivot hold; B425's separate "ahead"
// mode and its limits are gone): steered from a point acmeSteerReach behind his feet, it pivots on its foot end and is
// kept acmeHoldStandOff from his feet along itself, ahead of him when he faces it and behind him when he walks away,
// rolled back to that over about three of acmeHoldEase seconds. (A second rescuer at the foot end: the carry, as before.)
#define ACME_TALON_GEOMETRY \
    model = "\acme_talon\talon_open.p3d"; \
    mapSize = 2.3; \
    acmeLitterOpen = "ACME_Talon_Open"; \
    acmeLitterUnstrapTime = 2.75; \
    acmeLitterOccupied = "ACME_Talon_Occupied"; \
    acmeLitterChestPoint = "strap_chest"; \
    acmeLitterChest[] = {0, 0.55}; \
    acmeLitterBedHeight = 0.124; \
    acmeLitterPose = "ACME_Litter_Talon"; \
    acmeLitterCoveredPose = "ACME_Litter_Side"; \
    acmeLitterBag[] = {0, -0.36, 0.116}; \
    acmeLitterHandles[] = {"handle_hl", "handle_hr", "handle_fl", "handle_fr"}; \
    acmeLitterExtraCrew = 1; \
    acmeLitterStow[] = {0.58, 1.99, 0.46}; \
    acmeDragLift = 0.65; \
    acmeDragStrap = 0; \
    acmeStrapFitSources[] = {}; \
    acmeStrapArcBare[] = {"\acme_talon\talon_strap_legs_bare.p3d", "\acme_talon\talon_strap_chest_bare.p3d"}; \
    acmeStrapArcUniform[] = {"\acme_talon\talon_strap_legs_uniform.p3d", "\acme_talon\talon_strap_chest_uniform.p3d"}; \
    acmeStrapArcLight[] = {"\acme_talon\talon_strap_legs_uniform.p3d", "\acme_talon\talon_strap_chest_light.p3d"}; \
    acmeStrapArcPlate[] = {"\acme_talon\talon_strap_legs_uniform.p3d", "\acme_talon\talon_strap_chest_plate.p3d"}; \
    acmeStrapArcHeavy[] = {"\acme_talon\talon_strap_legs_uniform.p3d", "\acme_talon\talon_strap_chest_heavy.p3d"}; \
    acmeStrapArcPadded[] = {"\acme_talon\talon_strap_legs_padded.p3d", "\acme_talon\talon_strap_chest_uniform.p3d"}; \
    acmeStrapArcCasual[] = {"\acme_talon\talon_strap_legs_casual.p3d", "\acme_talon\talon_strap_chest_uniform.p3d"}; \
    acmeStrapArcHpmk[] = {"\acme_talon\talon_strap_legs_hpmk.p3d", "\acme_talon\talon_strap_chest_hpmk.p3d"}; \
    acmeStrapArcHpmkOpen[] = {"\acme_talon\talon_strap_legs_hpmk.p3d", "\A3\Weapons_F\empty.p3d"}; \
    acmeStrapArcSources[] = {"strap_legs_over", "strap_chest_over"}; \
    acmeHpmkStaged = "\acme_hpmk\hpmk_staged_talon.p3d"; \
    acmeHpmkUnder = "\acme_hpmk\hpmk_under_talon.p3d"; \
    acmeDragReach = 0.38;     acmeSteerReach = 0.2;     acmeHoldStandOff = 0.45;     acmeHoldEase = 0.05;     acmeHoldPushAlign = 0.6; \
    ace_dragging_canCarry = 1; \
    ace_dragging_carryPosition[] = {0, 1.4, 0.8}; \
    ace_dragging_carryDirection = 0; \
    ace_dragging_ignoreWeightCarry = 1

    class ACME_Talon_Open: ACME_SKED_Open {
        ACME_TALON_GEOMETRY;
        displayName = "Talon II (deployed)";
        ace_dragging_canDrag = 0;
        ace_cargo_size = 4;
        class AnimationSources {
            class fold {source = "user"; animPeriod = 12; initPhase = 0;};
            class handles {source = "user"; animPeriod = 4; initPhase = 0;};
            // a strap of the deck is taken up and closed over the casualty (fn_strapArcs.sqf)
            class strap_legs_over {source = "user"; animPeriod = 0.01; initPhase = 0;};
            class strap_chest_over {source = "user"; animPeriod = 0.01; initPhase = 0;};
            // r7: the deck fabric sags under a casualty (model.cfg occupied_sag); empty, it is flat
            class occupied {source = "user"; animPeriod = 0.01; initPhase = 0;};
        };
        class ACE_Actions: ACE_Actions {
            // (the Talon has no tow strap: the SKED's node at the strap's end is never there; "Drag" is at the head end)
            class acme_drag_strap: acme_drag_strap {condition = "false";};
            // The two ends of the litter have a point each, over their handles: what is done by the handles is
            // there ("move the options for grabbing handles to each end of the talon, and just keep the Load
            // Patient option and folding options in the middle", 2026-11-20).
            #include "TalonPole.hpp"
            class acme_talon_head {
                displayName = "Drag from Head";
                icon = "\acm_extended\ui\actions\drag_ca.paa";
                position = "[_target,[_target, 'head'] call acme_sked_fnc_menuPos,'head'] call acme_sked_fnc_menuClear";
                distance = ACME_LITTER_REACH;
                condition = "[_player,_target] call acme_sked_fnc_dragCan";
                statement = "[_player,'talonHead',_target] call acme_sked_fnc_request";
                // B425: lying by a parked, empty wheeled carrier, it goes into the carrier's clamps from here ("when a
                // litter is near a litter carrier, there should be the option to mount it, both for the litter carrier
                // or the litter itself", 2026-12-08): inside the node at its handles, never a second node on that spot.
                class acme_talon_mount {
                    displayName = "Mount Talon on Carrier";
                    icon = "\acm_extended\ui\actions\litter_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartMount',_target] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartMount',_target] call acme_sked_fnc_request";
                };
            };
            class acme_talon_foot: acme_talon_head {
                displayName = "Drag from Feet";
                statement = "[_player,'talonFoot',_target] call acme_sked_fnc_request";
                position = "[_target,[_target, 'foot'] call acme_sked_fnc_menuPos,'foot'] call acme_sked_fnc_menuClear";
            };
            // B419 fix: docked on the NAR wheeled carrier the Talon is attached to it, so the end actions above are
            // gone (acme_sked_fnc_dragCan wants it unattached) and the carrier's own points lie under the bed. The
            // head end, over the carrier's pickup handles (acme_sked_fnc_carrierMount), offers the carrier instead.
            // Both carrier actions sit in one node: two roots on the same spot stack and only one can be picked.
            // ACE drops this parent (no statement) when neither child can run.
            class acme_talon_carrier: acme_talon_head {
                displayName = "Wheeled Carrier";
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                // (B422: on the carrier's handles, as the carrier's own points are, not over the Talon's head end)
                // (B423: between the carrier's two grips.) B425: at the Talon's own head handles, between them at hand
                // height ("the ace interaction option also needs to be near the litter [...] handles, not on the litter
                // carrier itself when there is a litter on top", 2026-12-08): docked, those are what he holds
                // (WheelCarrier.hpp, acmeHoldStandOff). Shown while the Talon is in a carrier's clamps; its children decide:
                // wheel and lift when it is parked, park for the one wheeling it (the carrier's own options are hidden
                // while a litter is on it).
                position = "[_target,[_target, 'headGrip'] call acme_sked_fnc_menuPos,'head'] call acme_sked_fnc_menuClear";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "private _cart = [_target] call acme_sked_fnc_holder; typeOf _cart == 'ACME_WheeledLitterCarrier' && {(_cart getVariable ['acme_cartLitter',objNull]) isEqualTo _target}";
                statement = "";
                // (docked, it is never mounted again from here)
                class acme_talon_mount: acme_talon_mount {condition = "false";};
                // B425: one way to wheel it (B424's "Push (wheels ahead)" is gone)
                class acme_talon_cartPull {
                    displayName = "Wheel Carrier";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartPull',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartPull',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request";
                };
                // (B443: lifting it off is at its middle, ACE_MainActions: the handles offer the wheeling only, and park and
                // brake to the one wheeling it, mavis 2026-12-13)
                class acme_talon_cartPark: acme_talon_cartPull {
                    displayName = "Park and Brake";
                    icon = "\acm_extended\ui\actions\set_down_ca.paa";
                    condition = "[_player,'cartPark',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan";
                    statement = "if (isNil {_player getVariable 'acme_drag_state'}) then {[_player,'cartPark',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request} else {[_player,true] call acme_sked_fnc_dragStop}";
                };
            };
            class ACE_MainActions: ACE_MainActions {
                displayName = "Talon II";
                icon = "\acm_extended\ui\actions\litter_ca.paa";
                selection = "";
                // B443: docked on the wheeled carrier, the Talon is lifted off from its middle ("the release litter option
                // can be in the middle of the litter not on the handles list", mavis 2026-12-13)
                class acme_cartHelp {
                    displayName = "Park to Access Litter";
                    condition = "typeOf ([_target] call acme_sked_fnc_holder) == 'ACME_WheeledLitterCarrier' && {!([_target] call acme_sked_fnc_carrierParked)}";
                    statement = "['Use Park and brake at the head handles first.',3] call ace_common_fnc_displayTextStructured";
                };
                class acme_talon_cartLift {
                    displayName = "Release Clamps and Lift Talon";
                    icon = "\acm_extended\ui\actions\lift_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request";
                };
                class acme_sked_rollUp: acme_sked_rollUp {
                    displayName = "Fold Talon II";
                    condition = "isNull (_target getVariable ['acme_talon_pole',objNull]) && {[_player,_target] call acme_sked_fnc_canHandleEmpty}";
                    icon = "\acm_extended\ui\actions\fold_ca.paa";
                    statement = "[_player, 'foldTalon', _target] call acme_sked_fnc_request";
                };
            };
        };
    };
    class ACME_Talon_Occupied: ACME_SKED_Wrapped {
        ACME_TALON_GEOMETRY;
        scope = 1;
        displayName = "Talon II (occupied)";
        ace_dragging_canDrag = 0;
        // both straps are closed over the casualty: the ones on the deck are not there
        class AnimationSources {
            // (the handles are pushed in when the litter lies in a helicopter: fn_srvVehicleLitter.sqf)
            class handles {source = "user"; animPeriod = 4; initPhase = 0;};
            class strap_legs_over {source = "user"; animPeriod = 0.01; initPhase = 1;};
            class strap_chest_over {source = "user"; animPeriod = 0.01; initPhase = 1;};
            // r7: the deck fabric sags under the casualty (model.cfg occupied_sag)
            class occupied {source = "user"; animPeriod = 0.01; initPhase = 1;};
        };
        class ACE_Actions: ACE_Actions {
            // (the Talon has no tow strap: the SKED's node at the strap's end is never there; "Drag" is at the head end)
            class acme_drag_strap: acme_drag_strap {condition = "false";};
            class acme_sked_takeHandle: acme_sked_takeHandle {condition = "false";};
            class acme_sked_side0: acme_sked_side0 {condition = "false";};
            class acme_sked_side1: acme_sked_side1 {condition = "false";};
            // The two ends of the litter have a point each, over their handles: what is done by the handles is
            // there ("move the options for grabbing handles to each end of the talon, and just keep the Load
            // Patient option and folding options in the middle", 2026-11-20).
            #include "TalonPole.hpp"
            class acme_talon_head {
                displayName = "Drag from Head";
                icon = "\acm_extended\ui\actions\drag_ca.paa";
                position = "[_target,[_target, 'head'] call acme_sked_fnc_menuPos,'head'] call acme_sked_fnc_menuClear";
                distance = ACME_LITTER_REACH;
                condition = "[_player,_target] call acme_sked_fnc_dragCan";
                statement = "[_player,'talonHead',_target] call acme_sked_fnc_request";
                // B425: lying by a parked, empty wheeled carrier, it goes into the carrier's clamps from here ("when a
                // litter is near a litter carrier, there should be the option to mount it, both for the litter carrier
                // or the litter itself", 2026-12-08): inside the node at its handles, never a second node on that spot.
                class acme_talon_mount {
                    displayName = "Mount Talon on Carrier";
                    icon = "\acm_extended\ui\actions\litter_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartMount',_target] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartMount',_target] call acme_sked_fnc_request";
                };
            };
            class acme_talon_foot: acme_talon_head {
                displayName = "Drag from Feet";
                statement = "[_player,'talonFoot',_target] call acme_sked_fnc_request";
                position = "[_target,[_target, 'foot'] call acme_sked_fnc_menuPos,'foot'] call acme_sked_fnc_menuClear";
            };
            // B419 fix: docked on the NAR wheeled carrier the Talon is attached to it, so the end actions above are
            // gone (acme_sked_fnc_dragCan wants it unattached) and the carrier's own points lie under the bed. The
            // head end, over the carrier's pickup handles (acme_sked_fnc_carrierMount), offers the carrier instead.
            // Both carrier actions sit in one node: two roots on the same spot stack and only one can be picked.
            // ACE drops this parent (no statement) when neither child can run.
            class acme_talon_carrier: acme_talon_head {
                displayName = "Wheeled Carrier";
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                // (B422: on the carrier's handles, as the carrier's own points are, not over the Talon's head end)
                // (B423: between the carrier's two grips.) B425: at the Talon's own head handles, between them at hand
                // height ("the ace interaction option also needs to be near the litter [...] handles, not on the litter
                // carrier itself when there is a litter on top", 2026-12-08): docked, those are what he holds
                // (WheelCarrier.hpp, acmeHoldStandOff). Shown while the Talon is in a carrier's clamps; its children decide:
                // wheel and lift when it is parked, park for the one wheeling it (the carrier's own options are hidden
                // while a litter is on it).
                position = "[_target,[_target, 'headGrip'] call acme_sked_fnc_menuPos,'head'] call acme_sked_fnc_menuClear";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "private _cart = [_target] call acme_sked_fnc_holder; typeOf _cart == 'ACME_WheeledLitterCarrier' && {(_cart getVariable ['acme_cartLitter',objNull]) isEqualTo _target}";
                statement = "";
                // (docked, it is never mounted again from here)
                class acme_talon_mount: acme_talon_mount {condition = "false";};
                // B425: one way to wheel it (B424's "Push (wheels ahead)" is gone)
                class acme_talon_cartPull {
                    displayName = "Wheel Carrier";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartPull',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartPull',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request";
                };
                // (B443: lifting it off is at its middle, ACE_MainActions: the handles offer the wheeling only, and park and
                // brake to the one wheeling it, mavis 2026-12-13)
                class acme_talon_cartPark: acme_talon_cartPull {
                    displayName = "Park and Brake";
                    icon = "\acm_extended\ui\actions\set_down_ca.paa";
                    condition = "[_player,'cartPark',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan";
                    statement = "if (isNil {_player getVariable 'acme_drag_state'}) then {[_player,'cartPark',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request} else {[_player,true] call acme_sked_fnc_dragStop}";
                };
            };
            class ACE_MainActions: ACE_MainActions {
                displayName = "Talon II";
                icon = "\acm_extended\ui\actions\litter_ca.paa";
                selection = "";
                // B443: docked on the wheeled carrier, the Talon is lifted off from its middle ("the release litter option
                // can be in the middle of the litter not on the handles list", mavis 2026-12-13)
                class acme_cartHelp {
                    displayName = "Park to Access Litter";
                    condition = "typeOf ([_target] call acme_sked_fnc_holder) == 'ACME_WheeledLitterCarrier' && {!([_target] call acme_sked_fnc_carrierParked)}";
                    statement = "['Use Park and brake at the head handles first.',3] call ace_common_fnc_displayTextStructured";
                };
                class acme_talon_cartLift {
                    displayName = "Release Clamps and Lift Talon";
                    icon = "\acm_extended\ui\actions\lift_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartLift',([_target] call acme_sked_fnc_holder)] call acme_sked_fnc_request";
                };
                // (the handles are taken at the ends)
            };
        };
    };
    // The litter in four parts, one for each segment: they show the fold and the unfold in place of the litter
    // (fn_talonTransition.sqf; why four: acme_talon, tools/build_talon_fold_parts.py).
    // (static, nothing to collide with; until 2026-12-11 they borrowed these from the drag's carrier, now a logic unit)
    class ACME_Talon_FoldPart_1: NonStrategic {
        author = "mavis";
        scope = 1;
        scopeCurator = 0;
        displayName = "";
        destrType = "DestructNo";
        model = "\acme_talon\talon_fold_1.p3d";
        class AnimationSources {
            class fold {source = "user"; animPeriod = 12; initPhase = 0;};
            class handles {source = "user"; animPeriod = 4; initPhase = 0;};
            // All four pieces inherit the rig's hide animations. Keep the webbing visible during the fold.
            class strap_legs_over {source = "user"; animPeriod = 0.01; initPhase = 0;};
            class strap_chest_over {source = "user"; animPeriod = 0.01; initPhase = 0;};
        };
    };
    class ACME_Talon_FoldPart_2: ACME_Talon_FoldPart_1 {model = "\acme_talon\talon_fold_2.p3d";};
    class ACME_Talon_FoldPart_3: ACME_Talon_FoldPart_1 {model = "\acme_talon\talon_fold_3.p3d";};
    class ACME_Talon_FoldPart_4: ACME_Talon_FoldPart_1 {model = "\acme_talon\talon_fold_4.p3d";};
    class ACME_Talon_Folded: ACME_SKED_Base {
        scope = 2;
        scopeCurator = 2;
        displayName = "Talon II (folded)";
        model = "\acme_talon\talon_folded.p3d";
        mapSize = 0.6;
        ace_dragging_canCarry = 1;
        ace_dragging_carryPosition[] = {0, 0.7, 0.9};
        ace_cargo_size = 2;
        ace_cargo_canLoad = 1;
        class ACE_Actions {
            class ACE_MainActions {
                displayName = "Talon II";
                icon = "\acm_extended\ui\actions\litter_ca.paa";
                selection = "center";
                distance = ACME_LITTER_REACH;
                condition = "true";
                class acme_drag {
                    displayName = "Drag Behind You";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_dragCan";
                    statement = "[_player, _target] call acme_sked_fnc_dragStart";
                };
                class acme_talon_pack {
                    displayName = "Take Folded Talon II";
                    icon = "\acm_extended\ui\actions\pickup_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canHandleEmpty";
                    statement = "[_player, _target] call acme_sked_fnc_pickUp";
                };
                class acme_talon_bagPack {
                    displayName = "Pack into Carry Bag";
                    icon = "\acm_extended\ui\actions\pickup_ca.paa";
                    condition = "['canGround', _player, _target] call acme_sked_fnc_talonBag";
                    statement = "['ground', _player, _target] call acme_sked_fnc_talonBag";
                };
                class acme_talon_unfold {
                    displayName = "Deploy Talon II";
                    icon = "\acm_extended\ui\actions\unfold_ca.paa";
                    condition = "[_player, _target] call acme_sked_fnc_canHandleEmpty";
                    statement = "[_player, 'deployTalon', _target] call acme_sked_fnc_request";
                };
            };
        };
    };
#undef ACME_TALON_GEOMETRY
