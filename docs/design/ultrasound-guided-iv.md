# Ultrasound-guided IV access

Proposal for `dev`. This draft makes no gameplay changes.

## Player experience

A medic with the experimental handheld ultrasound could select a probe in
the IV minigame and sweep it across the selected arm. The scan would show a
cross-section of the vessels under the probe. Moving off a vessel would move
it out of view. The player would still aim the catheter and complete the
existing IV interaction, including the possibility of a missed attempt.

## How it would fit

- Reuse the [eFAST handheld](../../addons/acme_efast/config.cpp) and its
  display conventions. Keep the chest scan, its positioning rules and its
  images separate from the arm view.
- Draw from the [IV site's vein set](../../addons/acm_extended/functions/fn_ivVeinSet.sqf)
  so the image and the [puncture check](../../addons/acm_extended/functions/fn_ivMinigameClick.sqf)
  agree. The scan should never place a line on its own.
- Keep ordinary IV access available without the experimental addon, equipment
  or training. Leave supply use and multiplayer treatment updates with the
  existing IV code.

## Checks for a playable prototype

- Compare the scan with the actual target on both arms and across site changes.
- Confirm that cancelling or switching patients clears the probe view and
  leaves no stale input handlers. Check that a chest scan still works afterward.
- Have two clients observe the same attempt. Verify that the line state agrees
  and supplies are accounted for once, including on a miss or interruption.

## Questions for review

Should the first prototype reuse the chest scan's training setting or have
its own? Should the probe stay in position while the player moves the needle,
or should the player control both during insertion?
