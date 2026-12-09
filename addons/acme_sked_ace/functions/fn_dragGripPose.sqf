/*
 * Which one-handed hold a rescuer shows while he drags or carries (a SKED by its strap, a litter by its handles, a
 * casualty by the collar), as this machine sees him. (B417, 2026-12-04: "fix the weapon swap when dragging one
 * handed with the litter and sked because the animation makes it so the rifle stays in our hands while we pull out
 * the pistol".)
 *
 * The hold is a gesture, and a gesture lies over every state of the body. ACME_DragRifleGrip does not only bend the
 * left arm: its mask (ACME_DragRifleHand, config.cpp) has the bone "Weapon", so that the rifle hangs in the right
 * hand alone. The game changes weapons in the body's states, not in a gesture: handGunOn leads from a rifle state
 * through AmovPercMstpSrasWrflDnon_AmovPercMstpSrasWpstDnon (its file carries the bone "Weapon", and the rifle with
 * it, onto the back) and ..._end (showHandGun = 1: the pistol comes out) to AmovPercMstpSrasWpstDnon, all three with
 * the mask "weaponSwitching" so that the legs keep walking. While the rifle hold lay over those states the rifle
 * stayed in his hand and the pistol was drawn beside it. Until B416 the hold was chosen by currentWeapon alone, five
 * times a second.
 *
 * So the rifle hold is right only while the rifle is the weapon in hand AND the body is in a state of the rifle
 * and of no other weapon. From the first frame of a change of weapons (a state that names two weapons), and with a
 * pistol, a launcher, binoculars or empty hands, it is ACME_CollarGrip: the left arm alone (mask ACME_CollarHand),
 * which leaves the rifle, the pistol and the right arm to the game's own states: the rifle slung on the back and
 * the pistol in the free hand, or the rifle carried to the back and brought forward again by the game's own change.
 * No state of the body is set here or anywhere in the drag, so he is in the game's state for the weapon he holds
 * at every moment, also when he lets go.
 *
 * Arguments: 0: rescuer, 1: [the hold without the rifle, the hold with it] (default: the drag's two).
 * Returns: the gesture <STRING>.
 */
params ["_unit", ["_holds", ["ACME_CollarGrip", "ACME_DragRifleGrip"]]];
private _weapon = currentWeapon _unit;
private _state = toLowerANSI animationState _unit;
private _rifle = _weapon != "" && {_weapon == primaryWeapon _unit}
    && {(_state find "wrfl") >= 0}
    && {(["wpst", "wnon", "wlnr", "wbin"] findIf {(_state find _x) >= 0}) < 0};
_holds select _rifle
