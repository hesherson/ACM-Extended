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
        // Loadable only while empty and parked: fn_carrierMount/fn_carrierCommand/fn_carrierRoll clear
        // ace_cargo_canLoad on the object while a Talon is docked or someone is pushing it.
        ace_cargo_size = 4;
        ace_cargo_canLoad = 1;
        // B421: wheeled by the ACME drag (fn_dragLocal.sqf), like a Talon taken at its head end: the handles are
        // raised to one hand (acmeDragLift, with the Talon's one-handed hold), the wheels stay on the ground and
        // the rear legs come off it. The carrier, a docked Talon and its casualty all ride on the drag's carrier,
        // so they move smoothly on every machine. (Until B420 the server moved the carrier with setPosWorld every
        // frame and the docked Talon was seen to jump back onto it over and over.)
        acmeDragPoint = "handle_actions";
        acmeDragRearPair[] = {"axle_l0","axle_r0"};
        acmeDragLift = 0.26;
        acmeDragReach = 0.2;
        // Pulled (B423, "it will pivot off the front wheels and behave realistically ... allow the wheels to be the
        // pivot point", 2026-12-08): the handles stay in his hands behind him and the wheel axle follows them along the
        // carrier's own length, so it pivots on its wheels as a real cart does (fn_dragLocal.sqf). (B425: the push,
        // wheels ahead, is gone: "there is no need for a push ahead mode for the litter carrier as the normal pull
        // mode does what i want", 2026-12-08.)
        // Wheeled, it rides tilted back on its wheels (acmeDragLift), so its grips lean this far further out along it
        // than the point under them that the drag pins (0.164 m, measured in game: qa/b423-carrier).
        acmeGripLean = 0.164;
        // B425, how he holds it ("the character stands too close to the carrier resulting in them basically being
        // inside of it", 2026-12-08). Each pair is {empty, Talon docked} (fn_carrierHold.sqf). Empty he holds the
        // carrier's grips; with a Talon in the clamps he holds the TALON's head handles, which reach 0.35 m past the
        // grips (until B424 he held the grips and the Talon's handle ends were 10 cm inside him walking straight:
        // tools/carrier_pull_sim.py).
        // B426, one movement ("i could spin 360 but ... it will still always pivot off the wheels and not physically
        // turn the litter just because i spun around", 2026-12-09): it is steered about its wheels from a point this far
        // behind his feet, the point B424's pull pinned walking straight (his hand on the grips 0.364 m back, less
        // acmeGripLean). B424 swung that point round him on a 0.364 m circle as he turned on the spot (its wheels came
        // round up to 49 degrees in a full turn: tools/carrier_pull_sim.py); on 0.2 m it turns about 8 degrees, there
        // and back.
        acmeSteerReach = 0.2;
        // and it is kept clear of him by rolling it along its own length only, so the held point is this far from his
        // feet along the carrier, behind him or ahead of him (B425's 45 degree fold guard, which dragged the wheels
        // round with him, is gone)
        acmeHoldStandOff[] = {0.40, 0.42};
        // how much nearer the wheels than the pinned point the held point rides, m: the grips (acmeGripLean); the
        // Talon's head handles, 0.89 m up on the rails, worked out at the docked lift (carrier_pull_sim.lean_of)
        acmeHoldLean[] = {0.164, -0.267};
        // how far its handle end is raised, m: docked, only enough to take the rear legs 8 cm off the ground, so the
        // Talon's handles stay near his hand (at 0.26 they rode 1.21 m up)
        acmeHoldLift[] = {0.26, 0.10};
        // how quickly it rolls back to the stand-off, s (critically damped about three of these): never the steering
        acmeHoldEase = 0.05;
        class AnimationSources {
            class folded {source="user";animPeriod=.1;initPhase=0;};
            class locked {source="user"; animPeriod=0.4; initPhase=0;};
            class released {source="user"; animPeriod=.20; initPhase=0;};
            // (one turn a second at speed 1: fn_carrierRoll.sqf sets the speed from the way it rolls; the phase
            // counts whole turns and model.cfg loops it)
            class travel {source="user"; animPeriod=1; initPhase=0;};
            class hide_l {source="user"; animPeriod=0.01; initPhase=0;};
            class hide_r {source="user"; animPeriod=0.01; initPhase=0;};
        };
        class ACE_Actions {
            class cartDock {
                displayName = "Lower Talon into clamps";
                selection = "rail_seat";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\litter_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'cartDock',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'cartDock',_target] call acme_sked_fnc_request";
            };
            // ACE's own menu of the carrier (cargo: Load, Rename) sat at its origin, on the ground under the frame: it
            // is lifted to just under the rail tops (B423). Its children hide it while a litter is on (ace_cargo_canLoad).
            // B425: hidden while he holds a litter, when "Lower Talon into clamps" is offered 14 cm over it (rail_seat):
            // the two are never drawn together.
            class ACE_MainActions {
                displayName = "$STR_ace_interaction_MainAction";
                selection = "";
                position = "[0,0,0.75]";
                distance = ACME_LITTER_REACH;
                condition = "isNull ([_player] call acme_sked_fnc_carrierHeld)";
            };
            // (lifting a docked Talon off is in the Talon's head-end "Wheeled carrier" node, Talon.hpp)
            // B419 fix: the point between the handles sat 0.63 m up, under a docked Talon's head end and its
            // casualty, so ACE's line-of-sight test hid it beyond 1.2 m. It is only offered on an empty carrier: with a
            // Talon docked, the carrier's options are at the Talon's head handles (Talon.hpp, acme_talon_carrier).
            // (B422: on the handles themselves, "move the ace options for the carrier handles closer to the actual
            // handles", 2026-12-07: just over the bar ends, between them)
            // B423: exactly between the two grips, at grip height ("the interaction should be right between the
            // handles", 2026-12-08): the grips' middles (6 cm in from the bar ends, tools/build_wheeled_carrier.py,
            // side_frame) lie at [+/-0.283, -0.717, 0.634]. Every carrier option here is for an empty carrier only
            // ("the litter carrier options should only become available when the litter is off", 2026-12-08).
            // B425: one node on that spot, its options a list inside it ("the ace options stack right on top of each
            // other instead of making a list", 2026-12-09: B424's "Push (wheels ahead)" and "Pull" were two nodes on
            // the one point). As the docked Talon's node (Talon.hpp, acme_talon_carrier), ACE drops it (no statement)
            // when none of its options can run. One way to wheel it, the pull (the class keeps B423's name: the
            // server's action is still "cartPull"); a Talon lying beside it is mounted from here too.
            class cartHandles {
                displayName = "Wheeled carrier";
                position = "[0,-0.717,0.634]";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "isNull (_target getVariable ['acme_cartLitter',objNull])";
                statement = "";
                class cartPull {
                    displayName = "Wheel carrier";
                    icon = "\acm_extended\ui\actions\drag_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "isNull (_target getVariable ['acme_cartLitter',objNull]) && {[_player,'cartPull',_target] call acme_sked_fnc_carrierCan}";
                    statement = "[_player,'cartPull',_target] call acme_sked_fnc_request";
                };
                // B425: a Talon lying beside this parked, empty carrier goes into its clamps ("when a litter is near a
                // litter carrier, there should be the option to mount it, both for the litter carrier or the litter
                // itself", 2026-12-08)
                class cartMount {
                    displayName = "Mount litter";
                    icon = "\acm_extended\ui\actions\litter_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "[_player,'cartMount',_target] call acme_sked_fnc_carrierCan";
                    statement = "[_player,'cartMount',_target] call acme_sked_fnc_request";
                };
                class cartPark {
                    displayName = "Park and brake";
                    icon = "\acm_extended\ui\actions\set_down_ca.paa";
                    exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                    condition = "isNull (_target getVariable ['acme_cartLitter',objNull]) && {[_player,'cartPark',_target] call acme_sked_fnc_carrierCan}";
                    statement = "if (isNil {_player getVariable 'acme_drag_state'}) then {[_player,'cartPark',_target] call acme_sked_fnc_request} else {[_player,true] call acme_sked_fnc_dragStop}";
                };
            };
        };
    };
    // B437: what each machine draws in place of a carrier that is being wheeled (fn_cartShown.sqf): the same model, made
    // on that machine only and fixed on the drag's carrier, so the engine never moves it on its own. (Measured on a
    // dedicated server, B436: about once in one to three minutes of wheeling, the carrier itself was drawn 5 to 9 cm
    // ahead for one or two frames, on every machine at the same moment, while the Talon fixed on it went on smoothly.)
    // Not an ACME_WheeledLitterCarrier, so nothing that looks for carriers finds it.
    class ACME_WheeledLitterCarrier_Shown: NonStrategic {
        scope = 1;
        scopeCurator = 0;
        author = "ACM Extended";
        displayName = "";
        model = "\acme_talon\carrier\wheel_carrier.p3d";
        destrType = "DestructNo";
        class AnimationSources {
            class folded {source="user";animPeriod=.1;initPhase=0;};
            class locked {source="user"; animPeriod=0.4; initPhase=0;};
            class released {source="user"; animPeriod=.20; initPhase=0;};
            class travel {source="user"; animPeriod=1; initPhase=0;};
            class hide_l {source="user"; animPeriod=0.01; initPhase=0;};
            class hide_r {source="user"; animPeriod=0.01; initPhase=0;};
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
        ace_cargo_size = 3;
        ace_cargo_canLoad = 1;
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
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'caseOpen',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'caseOpen',_target] call acme_sked_fnc_request";
            };
            class caseClose {
                displayName = "Close and latch case";
                selection = "chest_actions";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\handle_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'caseClose',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'caseClose',_target] call acme_sked_fnc_request";
            };
            class frameOut {
                displayName = "Lift folded frame out of case";
                selection = "frame_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\unfold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'frameOut',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'frameOut',_target] call acme_sked_fnc_request";
            };
            class spreadFrame {
                displayName = "Spread frame and lock braces";
                selection = "frame_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\unfold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'spreadFrame',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'spreadFrame',_target] call acme_sked_fnc_request";
            };
            class foldFrame {
                displayName = "Release braces and fold frame";
                selection = "frame_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\fold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'foldFrame',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'foldFrame',_target] call acme_sked_fnc_request";
            };
            class frameIn {
                displayName = "Stow folded frame";
                selection = "frame_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\fold_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'frameIn',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'frameIn',_target] call acme_sked_fnc_request";
            };
            class wheelLOut {
                displayName = "Fit left wheel";
                selection = "wheel_l_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\rig_setup_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelLOut',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelLOut',_target] call acme_sked_fnc_request";
            };
            class wheelROut {
                displayName = "Fit right wheel";
                selection = "wheel_r_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\rig_setup_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelROut',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelROut',_target] call acme_sked_fnc_request";
            };
            class wheelRIn {
                displayName = "Stow right wheel";
                selection = "wheel_r_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\rig_remove_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelRIn',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelRIn',_target] call acme_sked_fnc_request";
            };
            class wheelLIn {
                displayName = "Stow left wheel";
                selection = "wheel_l_point";
                distance = ACME_LITTER_REACH;
                icon = "\acm_extended\ui\actions\rig_remove_ca.paa";
                exceptions[] = {"isNotDragging","isNotCarrying","acme_sked_notBearing"};
                condition = "[_player,'wheelLIn',_target] call acme_sked_fnc_carrierCan";
                statement = "[_player,'wheelLIn',_target] call acme_sked_fnc_request";
            };
        };
    };
