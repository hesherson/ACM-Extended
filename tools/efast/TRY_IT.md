# Try the ultrasound chest scan (dev build)

This is a development build. It is one extra local mod, `@acme_efast_dev`, that sits next to the ACME build you
normally play. It changes no file of ACME and is not part of main.

## 1. Load it

1. Close Arma.
2. Arma 3 Launcher, MODS tab, "+ Local mod", pick the folder
   `F:\ACM-Extended\_review\efast-dev\@acme_efast_dev` and tick it. It shows as "ACME eFAST (dev only)".
3. Leave everything else as you normally play: CBA_A3, ace and your local ACME build
   (`F:\ACM-Extended\.hemttout\release`) must be loaded too.
4. PLAY. The PBO is not signed: fine in single player and when you host; a server that checks signatures will
   refuse it.

To remove it again: untick it in the launcher. Nothing else was installed.

## 2. Get to a casualty

1. Main menu, TUTORIALS, "ACME Testing Zone".
2. The item: at the training desk open the ACE Arsenal and take "Handheld Ultrasound" (miscellaneous items), or
   open the debug console (Esc) and run `player addItem "ACME_HandheldUltrasound"`.
3. A casualty: at the training laptop, ACE interaction (Windows key), "Spawn Patient", pick a case. For a chest
   finding use one of the chest presets (simple pneumothorax, tension pneumothorax, hemothorax, massive hemothorax).
4. The casualty must lie **on the ground**, on his back (unconscious, or laid down), not on a litter and not
   carried. The scan is not offered on a litter in this build.

## 3. Scan

1. Open the ACE medical menu on the casualty (default H), select the **torso**.
2. On the examine tab choose **Scan Chest (Ultrasound)**. If it is missing: Esc, Options, Addon Options,
   "ACME: Airway & Breathing", "Ultrasound (dev)": set "Required Training" to Everyone, and check "Allow" is on.
3. You kneel at his right side, phone in the left hand, probe in the right, and see the chest from your own eyes.

| Input | What it does |
|---|---|
| Move the mouse | The probe follows the cursor over the chest, from the collarbones down to the costal margin and round both flanks as far as his arms allow |
| Mouse wheel | Turns the probe 15 degrees per notch (the orange ridge is the marker side) |
| Right mouse button or Esc | Ends the scan and gives you back your normal view |

The square panel at the right edge of the screen mirrors the phone. The pictures are a first generated draft
(not real scans) and they move: the lung slides with each of his breaths, at his breathing rate. They change with
what is under the probe (rib, space between ribs, sternum, below the costal margin) and with his state:

| Under the probe | What you should see |
|---|---|
| Normal lung, breathing (or bagged) | the bright pleural line sliding with each breath |
| Pneumothorax on that side, near the front | no sliding at all, only the grain flickers |
| Not breathing, heart beating | no sliding, the pleural line pulses with each heartbeat (lung pulse) |
| Not breathing, no heartbeat | no sliding, as over a pneumothorax (on screen the two look the same) |
| Low on the flank, below the costal margin, hemothorax side | dark fluid above the diaphragm, more with a bigger bleed |
| Sternum | bone shadow, no lung |

The panel names only the structure and the side, never a finding: reading the picture is up to you.
Known gaps of this draft: the left side below the costal margin shows the liver picture, not the spleen; the
collarbones are above the area the probe can reach.

## 4. Things to try, and settings

Addon Options, "ACME: Airway & Breathing", "Ultrasound (dev)":

- "Mouse": "Probe follows the cursor" (default) or "Relative mouse movement" with its own sensitivity. If one feels
  wrong, try the other and tell me which.
- "Debug Log": also shows the picture's name on the panel's second line (that gives the finding away; for testing).
- "View": the medic's forward at the top (default; the casualty lies across the picture as you see him kneeling at
  his side) or the casualty's head at the top.

The scan also ends by itself if you are killed or knocked out, or if the casualty is moved or picked up.
