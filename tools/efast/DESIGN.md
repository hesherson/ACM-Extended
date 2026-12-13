# ACME eFAST dev addon: design contract

Dev-only addon `acme_efast` (one extra PBO, loaded as the local mod `@acme_efast_dev` next to ACME).
Handheld ultrasound: an ACE medical action on the torso opens a scan mode in which the medic moves a 3D probe
over the casualty's chest with the mouse and a flat panel mirrors the phone's picture (moving pictures, generator draft 1).

This file is the contract every source file is written against. Names here are fixed.

## Hard rules (all writers and reviewers)

- Write only inside `F:\ACM-Extended\_review\efast-dev\`, and only the files you own (table below).
- Everything else is read-only. In particular nothing may be added or changed under
  `F:\ACM-Extended\_review\sked-field\source`, `F:\ACM-Extended\addons`, `F:\ACM-Extended\.hemttout`,
  `F:\ACM-Extended\_review\efast-proof`. Running Python that imports from the mod's tools: `python -B` only.
- No git commands that change anything (no add, commit, checkout, stash, push). No deletes. No videos.
- Never start Arma or any game process, never touch the mouse or keyboard of the PC. The hidden test run is done
  by the coordinator alone.
- Use absolute paths; do not `cd` into other trees.
- American English in every string a player can read. No em dashes in player-facing text.
- Follow the mod's conventions (read them, read-only): `F:\ACM-Extended\_review\sked-field\source\addons\`.
  Main addon `acm_extended` (CfgPatches class `ACM_Extended`), function tag `ACME`, comments in plain lower-case
  prose are common there. Comment the *why* of anything measured or non-obvious.

## Where things are

| Path | What |
|---|---|
| `efast-dev\source\acme_efast\` | addon source; packed as-is into the PBO (prefix `acme_efast`) |
| `efast-dev\source\acme_efast\data\nodes.sqf` | generated constants (do not edit): box, 24 reach poses, phone pose, camera, rib tables |
| `efast-dev\gen1\tiles_v1.zip`, `gen1\png\` | generator draft 1: 100 frames, 512 x 512. `tools\tiles_gen1.py` unpacks them into `gen1\png` and converts them into `data\img\` (run it again after a new zip; `build_efast.py` without `--pack` would write the old placeholders back over them) |
| `efast-dev\source\acme_efast\data\r0..r23.rtm, phone.rtm, probe.p3d, img\*_co.paa, ui\ultrasound_ca.paa` | generated |
| `efast-dev\source\acme_efast\CfgGestures.hpp` | generated; `#include`d by config.cpp (the packer inlines includes) |
| `efast-dev\tools\build_efast.py` | builds data and packs the PBO (`python -B build_efast.py --pack` packs only). Packs every file under source except `.hpp` and `.png`. Config is NOT binarized and NOT preprocessed: **no macros, no `#define`, no `__EVAL` in config.cpp**; only `#include "CfgGestures.hpp"`. SQF files are preprocessed by the game as usual (CfgFunctions), so `#define` in SQF is fine. |
| `efast-proof\EF2.VR\ef2.sqf, fn.sqf, nodes.sqf` | proof 2, the working reference for all geometry (read-only) |
| `efast-proof\tools\build_overlay.py` | the provisional rib map (`under()`), to be ported to SQF |
| `efast-proof\results2.txt` | what proof 2 measured |
| `efast-proof\run_ws.ps1` | the hidden-test runner (copied to `efast-dev\run_ws.ps1`, with `Ws47.ps1`) |

## Files and owners

| Owner | Files |
|---|---|
| A (skeleton) | `source\acme_efast\config.cpp`, `functions\fn_efastInit.sqf` |
| B (scan core) | `functions\fn_efastLib.sqf` (exists: mechanical port of proof `fn.sqf`; B owns it from here), `fn_efastCanScan.sqf`, `fn_efastStart.sqf`, `fn_efastBegin.sqf`, `fn_efastTick.sqf`, `fn_efastStop.sqf`, `fn_efastMouseMove.sqf`, `fn_efastMouseZ.sqf`, `fn_efastMouseButton.sqf` |
| C (picture and state) | `functions\fn_efastPanel.sqf`, `fn_efastImage.sqf`, `fn_efastUnder.sqf`, `fn_efastState.sqf`, `efast-dev\STATE_HOOKS.md` |
| D (multiplayer) | `functions\fn_efastSyncInit.sqf`, `fn_efastSyncSend.sqf`, `fn_efastSyncRecv.sqf`, `fn_efastSyncFrame.sqf` |
| E (test rig) | `efast-dev\EF3.VR\*` (mission), `efast-dev\tools\collect3.py` |

## config.cpp (A)

- `class CfgPatches { class acme_efast { requiredAddons[] = {"ACM_Extended", ...the ACE/CBA patches the item and
  action classes need...}; units[] = {}; weapons[] = {"ACME_HandheldUltrasound"}; ... } }`.
- CfgFunctions, exactly this list (file = `\acme_efast\functions`, tag class `ACME`, category class `efast`), so that
  every function is `ACME_fnc_<name>`:
  `efastInit` (preInit = 1), `efastLib`, `efastCanScan`, `efastStart`, `efastBegin`, `efastTick`, `efastStop`,
  `efastMouseMove`, `efastMouseZ`, `efastMouseButton`, `efastPanel`, `efastImage`, `efastUnder`, `efastState`,
  `efastSyncInit`, `efastSyncSend`, `efastSyncRecv`, `efastSyncFrame`.
  (Pattern: `acme_tempusls\config.cpp` adds its own category to `class ACME` the same way.)
- Item `ACME_HandheldUltrasound` (CfgWeapons, from `ACE_ItemCore`, `CBA_MiscItem_ItemInfo`), displayName
  "Handheld Ultrasound", `ACE_isMedicalItem = 1`, picture `\acme_efast\data\ui\ultrasound_ca.paa`, model
  `\acme_efast\data\probe.p3d` (placeholder), mass about 8. Pattern: `acme_tempusls\config.cpp` `ACME_TempusLS_Item`.
- Treatment action `ACME_ScanChestUltrasound: CheckPulse` in `ACE_Medical_Treatment_Actions`:
  displayName "Scan Chest (Ultrasound)", displayNameProgress "Preparing Ultrasound...", `category = "examine"`,
  `allowedSelections[] = {"Body"}`, `items[] = {"ACME_HandheldUltrasound"}`, `consumeItem = 0`,
  `medicRequired = "ACME_skillUltrasound"`, `allowSelfTreatment = 0`, `treatmentTime = 1.5`, empty animations,
  `condition` calls `ACME_fnc_efastCanScan` with `[_medic, _patient]` (same form the mod's other actions use),
  `callbackSuccess = "ACME_fnc_efastStart"`, `ACM_rollToBack = 1` (ACM lays the casualty on his back).
  Pattern: `acm_extended\config.cpp`, e.g. `ACME_ManualRemovePlateCarrier`, `ACME_InspectChest`.
- `#include "CfgGestures.hpp"` at the root (it carries `CfgMovesBasic` and `CfgGesturesMale`).
- Dialog `ACME_EFAST_Dialog`, idd **86700** (check it is unused in the mod), `movingEnable = 0`,
  `enableSimulation = 1`, `onLoad = "['layout', _this select 0] call ACME_fnc_efastPanel;"`,
  `onUnload = "['dialog closed'] call ACME_fnc_efastStop;"`. Controls, all placed by script at load
  (config positions may be zero); the mod's flat look (see how B363 styled ACM-owned interfaces, `ACM_UI_PANEL` etc.
  and copy the literal color values, since macros are not available here):

  | idc | class | what |
  |---|---|---|
  | 86701 | `RscControlsGroupNoScrollbars` | `EF_Surface`: transparent, covers the whole screen, takes the mouse. The mod's convention (see `fn_chestSealInit.sqf` around line 134, `fn_laryngoInit.sqf` around line 389): a controls group's `MouseMoving`/`MouseHolding` report the cursor in dialog UI coordinates, correct in every display mode; one cursor source only. Declared first so the panel draws over it. |
  | 86710 | `RscText` | panel background |
  | 86711 | `RscText` | panel header ("ULTRASOUND") |
  | 86712 | `RscPicture` | the mirrored picture (square) |
  | 86713 | `RscText` | line 1: structure and side |
  | 86714 | `RscText` | line 2: empty; the picture's key with the debug setting on |
  | 86720 | `RscText` | hint at the bottom center: "Move mouse: probe   Wheel: rotate   Right mouse button or Esc: finish" |

## Settings (A, in fn_efastInit.sqf; CBA_fnc_addSetting, category "ACME: Airway & Breathing", sub "Ultrasound (dev)")

| Variable | Type | Default | Scope |
|---|---|---|---|
| `ACME_allowUltrasound` | CHECKBOX | true | global (1) |
| `ACME_skillUltrasound` | LIST 0/1/2 Everyone/Medic/Doctor | 1 | global (1) |
| `ACME_EFAST_mouseMode` | LIST 0 "Probe follows the cursor" / 1 "Relative mouse movement" | 0 | client (0) |
| `ACME_EFAST_sens` | SLIDER 0.05..3, 2 decimals | 0.4 | client; relative mode only |
| `ACME_EFAST_viewMode` | LIST 0 "Medic's forward at the top" / 1 "Casualty's head at the top" | 0 | client |
| `ACME_EFAST_debug` | CHECKBOX | false | client; RPT lines `ACME_EFAST| ...` |

`fn_efastInit.sqf` (preInit): settings; `call compile preprocessFileLineNumbers "\acme_efast\data\nodes.sqf"`;
`call ACME_fnc_efastLib`; set the session variables below to their idle values; `call ACME_fnc_efastSyncInit`.
It must be safe on a dedicated server and a headless client.

## Session state (missionNamespace, on the scanning medic's machine)

| Variable | Meaning |
|---|---|
| `ACME_EFAST_on` | bool, a scan is running here |
| `ACME_EFAST_med`, `ACME_EFAST_cas` | medic (the local player), casualty |
| `ACME_EFAST_th`, `ACME_EFAST_v`, `ACME_EFAST_psi` | probe place on the chest map (degrees round the trunk, + = casualty's right; m along the trunk from spine3 toward the head) and its rotation about the skin normal, degrees |
| `ACME_EFAST_fr` | chest frame of this frame `[spine3 ASL(world), right, up, normal]` |
| `ACME_EFAST_cur` | `[skin point (world), skin normal, probe axis, marker direction, fitted point]`, set by the tick |
| `ACME_EFAST_reachCur` | index of the reach pose shown (0..23), -1 none |
| `ACME_EFAST_probe`, `ACME_EFAST_phone`, `ACME_EFAST_cam` | local objects; objNull when idle |
| `ACME_EFAST_cursor` | last cursor from the surface control, dialog UI coords `[x, y]`, `[]` before the first event |
| `ACME_EFAST_cursorTest` | test hook: when it is an array of two numbers it is used instead of `ACME_EFAST_cursor` |
| `ACME_EFAST_camPause` | test hook: true = the tick leaves the camera alone (another camera has the view) |
| `ACME_EFAST_stopReason` | text of the last stop |
| `ACME_EFAST_fitMs` | ms the chest measurement and fit took at the last start |
| `ACME_EFAST_panelKey`, `ACME_EFAST_panelRect` | (C) key of the picture shown; its rectangle in px `[x, y, w, h]` |
| `ACME_EFAST_breathPh`, `ACME_EFAST_pulsePh`, `ACME_EFAST_rrNow`, `ACME_EFAST_hrNow`, `ACME_EFAST_phAt` | the picture's loop phases (0..1), the rates that advance them, the last advance (kept by the tick) |
| on the casualty: `ACME_EFAST_scannedBy` (public) | the medic scanning him, objNull otherwise |

Displays and controls live in `uiNamespace` only (`disableSerialization` where held in locals):
`uiNamespace getVariable "ACME_EFAST_display"`.

## Scan core (B)

Port from proof 2 (`ef2.sqf`): bone resolving (`EFP_resolve`, `EFP_bp`, `EFP_bw`), `EFP_frame`, `EFP_rayRho`,
`EFP_sampleAll`, `EFP_put`, the body of `EFP_tick`, the medic placement and props of `EFP_p_setup`/`EFP_p_props`,
the fit of `EFP_p_surface` (fixed passes: round 7, along 4, as proof 2 ended), `EFP_limits`, box center.
The library `fn_efastLib.sqf` already holds the port of `fn.sqf`.

- `ACME_fnc_efastCanScan` `[_medic, _patient]` -> bool. True when: `ACME_allowUltrasound`; both on foot;
  the patient lies (ACE unconscious or the mod's lying state; read how the mod tells, e.g. `ACM_core_Lying_State`);
  the patient is not attached to anything (litter, carried, dragged) and not in a vehicle; no scan running here;
  nobody else scans him. Cheap: ACE calls it every frame the menu is open.
- `ACME_fnc_efastStart` = the action's `callbackSuccess` (`[_medic, _patient, _bodyPart, ...]`). Keeps the ACE
  medical menu from reopening the way the mod's own mini-games do (`fn_ivMinigameOpen.sqf`, `fn_chestSealOpen.sqf`:
  `ace_medical_gui_pendingReopen = false`, close display 38580), waits until the casualty is on his back and still
  (ACM rolls him because of `ACM_rollToBack = 1`; read `fn_registerTreatmentRollRuntime.sqf`,
  `ACME_fnc_rollProviderStart`, `ACME_fnc_treatmentPatientSettle` and do not fight them; if after about 2.5 s an
  unconscious casualty is still not in the mod's supine state, put him there the way proof 2 did, through the
  global `ace_common_switchMove` event), then calls `ACME_fnc_efastBegin`.
- `ACME_fnc_efastBegin` `[_medic, _patient]`: resolve bones; measure the chest (rays, unscheduled) and fit; limits;
  box center; weapon away the way CPR does (`circulation\functions\fnc_beginCPR.sqf` around lines 246-304:
  `ace_weaponselect_fnc_putWeaponAway`, attach twice + setDir, kneel); place the medic at the casualty's right
  with proof 2's formula (the reach poses are built for exactly that place), attached to the casualty;
  `ACME_CPR_Hold` (global, as the mod switches moves); local probe (`createSimpleObject ["\acme_efast\data\probe.p3d", ...]`,
  local) and phone (`Land_MobilePhone_smart_F`, attached to the medic at `ACME_EFAST_phonePose`); start gesture
  `ACME_EFAST_R<n>` for the start place (box center, th 0); camera (`"camera" camCreate`, `cameraEffect ["internal", "back"]`,
  `showCinemaBorder false`); `createDialog "ACME_EFAST_Dialog"`; add the handlers by script (surface:
  MouseMoving, MouseHolding, MouseButtonDown, MouseZChanged; display: MouseZChanged, MouseButtonDown, KeyDown if
  needed); per-frame handler; set `ACME_EFAST_on`; `["begin"] call ACME_fnc_efastSyncSend`.
  Remember what must be restored: `cameraView`, the weapon the medic held, his animation.
- `ACME_fnc_efastTick` (every frame while on):
  1. frame from the bones; 2. camera (unless `ACME_EFAST_camPause`); 3. input in cursor mode; 4. clamp;
  5. probe placement (`EFP_tick` body); 6. nearest reach pose with the 6 mm hysteresis, `playActionNow` (global effect);
  7. about 15 times a second: advance the loop phases from the last state (breath by `rr / 60` per second, heart by
     `hr / 60`), then `private _st = [ACME_EFAST_cas, ACME_EFAST_th, ACME_EFAST_v] call ACME_fnc_efastState; ["update", _st] call ACME_fnc_efastPanel;`
  8. `["tick"] call ACME_fnc_efastSyncSend` (D throttles); 9. watchdog.
- **The medic's view** (the only view): camera position `eye + d * ACME_EFAST_camAlong + [0, 0, ACME_EFAST_camUp]`
  with `eye = medic modelToWorldVisualWorld ACME_EFAST_headPoint` (a constant of the pose, so the view does not
  bob), `d` = unit vector from `eye` to the box center on the sternum; looking along `d`; field of view
  `ACME_EFAST_camFov`; up direction from an explicit hint, never from a target: `ACME_EFAST_viewMode` 0 = the
  medic's forward (level, no roll; the casualty lies across the picture, as the medic sees him), 1 = the casualty's
  head direction (the chest upright in the picture). Re-applied every frame with `setPosASL` + `setVectorDirAndUp`
  (proof 2: `EFP_view`, `EFP_viewA`, `EFP_x_camHold`).
- **Input.** Screen points come from the game (`worldToScreen`, UI coordinates; converted to px with
  `pixelW`/`pixelH` or the safe zone so that x and y have the same scale). `ACME_EFAST_scrVirt` `[th, v]` -> UI
  coords of the probe's *virtual* screen point: the real projected skin point for |th| <= `ACME_EFAST_jacTh`, and
  beyond that the point at the limit carried on linearly with the screen direction read there (the skin turns
  edge-on at the flank; proof 2 kept the front's directions for the same reason).
  - Cursor mode (default): each frame the probe moves over the skin so that its virtual screen point goes to the
    cursor (2x2 solve with the screen Jacobian, step limited to `ACME_EFAST_stepMax` per frame). No cursor yet = no move.
  - Relative mode: `ACME_fnc_efastMouseMove` with `[display, dx, dy]` as proof 2's `EFP_fnc_mouseMoving`,
    sensitivity `ACME_EFAST_sens`.
  - `ACME_fnc_efastMouseZ` `[[ctrlOrDisplay, z], source]`: 15 degrees per notch; the same notch arriving from both
    the surface and the display in one frame counts once.
  - `ACME_fnc_efastMouseButton`: right button (1) ends the scan. Esc closes the dialog, and `onUnload` ends it.
  - Scripted drivers for the test, through the same code paths: `ACME_EFAST_goto` `[th, v]` (relative mode, as
    proof 2) and, for cursor mode, setting `ACME_EFAST_cursorTest = [th, v] call ACME_EFAST_scrVirt`.
  - The box: as proof 2, but the probe may go 3 cm below the costal margin (so the picture below the margin can
    be reached): lower clamp `(th call ACME_EFAST_vBot) - 0.03`.
- `ACME_fnc_efastStop` `[reason]`: safe to call any number of times, from any path (right button, dialog unload,
  watchdog, death). Ends: per-frame handler; dialog (if still open); camera (`cameraEffect ["terminate", "back"]`,
  `camDestroy`, the medic's own `cameraView` back); probe and phone deleted; gesture ended the way the mod ends its
  held gestures (grep the mod, e.g. the hang-bag gesture code: `GestureEmpty`); medic detached where he is, facing
  as he was; if alive and awake: kneeling unarmed `AmovPknlMstpSnonWnonDnon` the way CPR ends (`fnc_beginCPR.sqf`
  around line 445-475), weapon back if the mod does that after CPR; `ACME_EFAST_scannedBy` cleared;
  `["end"] call ACME_fnc_efastSyncSend`; all session variables idle. The casualty is left as he lies.
- Watchdog (in the tick): medic dead or unconscious; casualty null, in a vehicle, attached to something, moved more
  than 0.25 m from where the scan started, or no longer lying; dialog gone; medic no longer attached to the
  casualty. Each stops with its own reason text.

## Picture and state (C)

- `ACME_fnc_efastUnder` `[th, v]` -> HashMap: `"view"` (`"rib"` | `"ics"` | `"bone"` | `"sub"`), `"side"`
  (`"left"` | `"right"` | `"midline"`; the casualty's own), `"rib"` (number or 0), `"space"` (intercostal space
  number or 0), `"line"` (e.g. `"midclavicular"`), `"bone"` (text), `"organ"` (text), `"cmUnderNotch"`.
  SQF port of `efast-proof\tools\build_overlay.py` (`rib_free`, `rib`, `under`), with the tables
  `ACME_EFAST_ribS`, `ACME_EFAST_ribM`, `ACME_EFAST_vN`, `ACME_EFAST_marginTab` from nodes.sqf. PROVISIONAL map; say so.
  `"bone"` view = sternum or clavicle; `"sub"` = below the costal margin.
- `ACME_fnc_efastState` `[patient, th, v]` -> HashMap, read-only on the patient:
  `"structure"` (readable text), `"view"`, `"side"`, `"sliding"` (bool), `"lungPulse"` (bool), `"ptxFraction"`
  (0..1 of the affected lung), `"pleuralFluidL"`, `"rr"` (breaths a minute actually moving the chest), `"hr"`,
  plus `"airUnderProbe"`, `"fluidUnderProbe"` (bools: does the picture at this place show it), `"ptxSide"`,
  `"fluidSide"`, `"tension"`, `"arrest"`, `"ventilated"`, `"mainstem"`.
  Variables found in the mod (verify each by reading, then document in `STATE_HOOKS.md` with file and line):
  `ACME_ptx_state` (`[ver, air 0..32, leak, stableSec, pressure, ncdPatency, injurySerial, lastNativeAir, residualAir]`,
  not per side), `ACM_breathing_Pneumothorax_State` (0..4), `ACM_breathing_TensionPneumothorax_State`,
  `ACM_breathing_Hemothorax_State` (0..10), `ACM_breathing_Hemothorax_Fluid` (liters, max 1.5, not per side),
  `ACM_breathing_Stethoscope_LungState` (`[right, left]`, 0 normal 1 reduced 2 absent 3 crackles: the only
  laterality there is), `ACM_breathing_RespirationRate`, ventilator `ACME_vent_*`, BVM `ACM_breathing_BVM_provider`,
  `ACME_ETT_Mainstem`, `ace_medical_heartRate`, `ace_medical_inCardiacArrest`, `ACM_circulation_Cardiac_RhythmState`,
  CPR `ace_medical_CPR_provider`. Model (keep simple, document it): air collects in front (supine): a place shows
  air when it is on the affected side and within the part of the front the fraction has reached (grows from the
  anterior chest toward the side as the fraction grows); sliding = no air under the probe and the chest is being
  moved by a breath (own or given); lung pulse = no sliding, no air under the probe, a beating heart; fluid collects
  at the back and base: shown low and lateral on the affected side, the more fluid the higher it reaches.
  `STATE_HOOKS.md` must say plainly which states are NOT stored per side.
- `ACME_fnc_efastImage` `[stateHashMap]` -> `[key, path]`; `["all"]` -> every tile in the PBO as `[key, path]`.
  Key `view_state_frame`, path `\acme_efast\data\img\<key>_co.paa`. The pictures are generator draft 1
  (`gen1\tiles_v1.zip`, 100 frames of 512 x 512), as loops:

  | view_state | frames | loop |
  |---|---|---|
  | `ics_norm`, `rib_norm`, `sub_norm` | 16 | one breath, lung sliding (inspiration to 38 %, expiration to 85 %, then the pause); `sub` = lung base through the liver |
  | `sub_fluidlow` (about 0.3 l), `sub_fluid` (about 1.2 l) | 16 | one breath, fluid above the diaphragm |
  | `ics_pulse` | 8 | one heartbeat, no breathing: lung pulse |
  | `ics_ptx`, `rib_ptx` | 4 | no sliding at all, grain flicker only |
  | `bone_norm` | 4 | sternum or clavicle, grain flicker only |

  Picture state: air under the probe -> `ptx`; else fluid under the probe -> `fluid` from `pleuralFluidL` 0.6 up,
  else `fluidlow`; else sliding -> `norm`; else lung pulse -> `pulse`; else (no breath, no heartbeat, no air) `ptx`
  too, because absent sliding alone looks the same on the screen (and it is not specific for a pneumothorax,
  Volpicelli 2012). A view without tiles for that state shows its own `norm`: fluid shows below the costal margin
  only, the lung pulse in an intercostal space only, bone always plain.
  Frame: breath loops `floor (breathPhase * 16)`, pulse `floor (pulsePhase * 8)`, flicker `floor (flickerT * 8) mod 4`
  (about 8 a second). The phases come from the tick (step 7): a rate of 0 holds the frame. An explicit `frame` in the
  state wins; a frame without a file falls back to frame 0 of that state, then to `<view>_norm_0`. Each key is
  looked up once with `fileExists` and remembered in `ACME_EFAST_tileKnown`; the loops are listed in
  `ACME_EFAST_tileLoops`.
  **Known gap:** the casualty's left side below the costal margin shows the same `sub` pictures as the right (liver);
  it should show the spleen.
- `ACME_fnc_efastPanel` `["layout", display]` and `["update", stateHashMap]`. Native, square, flat panel on an
  8 px grid (grid step = 8 px times a whole scale factor, `max 1, round (screen height / 1080)`), at the right screen
  edge, vertically centered, no rounded corners, no gradients: header strip, square picture 320 px (at 1080), two
  text lines. Pixel-exact via `pixelW`/`pixelH` from the screen's right edge (`safeZoneX + safeZoneW`). Also places
  the hint (86720) and the full-screen surface (86701: `safeZoneXAbs, safeZoneY, safeZoneWAbs, safeZoneH`).
  "layout" also preloads: every tile once on its own picture control at full size inside the surface group (drawn
  under the panel's opaque picture), removed by "update" 1.5 s later, so that no frame is loaded at its first use.
  "update" sets the picture only when the key changed, the two lines, `ACME_EFAST_panelKey`, `ACME_EFAST_panelRect`.
  Line 1: structure and side. Line 2: empty, nothing on the panel names a finding; with `ACME_EFAST_debug` on it
  shows the key.

## Multiplayer (D): untested by design, say so in the code header

- The scanning machine sends about 10 times a second (CBA global event `ACME_efast_sync`): medic, casualty, the
  probe's position and two direction vectors in the casualty's model space (taken from `ACME_EFAST_cur`: skin
  point, axis, marker direction; the probe model's own axes: see `EFP_put` and how the tick calls it), psi, reach
  pose index, a counter. `["begin"]` and `["end"]` send at once.
- Other machines with an interface: on the first packet create a local probe and phone for that medic, then every
  frame place the probe interpolated between the last two packets (shown about one send interval late), in the
  casualty's model space; phone attached to the medic at `ACME_EFAST_phonePose`. Removed on "end", when either unit
  is null, or 2 s without a packet. Arm poses need nothing here if `playActionNow` already has a global effect
  (check the command's locality in the mod's use and the BIKI notes in memory; if not global, play the pose here).
- The scanning machine ignores its own packets. No work on a dedicated server or headless client. JIP: not handled.
- `ACME_fnc_efastSyncInit` registers the event; `ACME_fnc_efastSyncSend` `[mode]`; `ACME_fnc_efastSyncRecv` is the
  event body; `ACME_fnc_efastSyncFrame` the per-frame placement on receivers.

## Test rig (E): one hidden run, driven by script

- Mission `efast-dev\EF3.VR` (`mission.sqm` as proof 2's: one player, VR), `description.ext`
  (`briefing = 0; debriefing = 0;`), `init.sqf`, `ef3.sqf`. Log lines `EFT| ...`, the last one `EFT| DONE`
  (runner: `-DonePattern 'EFT\| DONE'`). Every step is its own phase with a time limit (proof 2: `EFP_phase`), so
  an error in one step does not stop the rest. `disableUserInput true` during the run.
- Runs with `-Build 'F:\ACM-Extended\_review\exam-gloves-qa\fix47\@b432;F:\ACM-Extended\_review\efast-dev\@acme_efast_dev'`,
  1920 x 1080.
- Under the test's window station the SQF `screenshot` holds the 3D scene only: dialogs and the panel are never in
  a still. The mission therefore logs, for each still, the panel key, the picture's path, the panel rectangle in
  px and the two text lines (read back from the controls), and `tools\collect3.py` draws the panel onto the still
  offline from `tools\out\img\<key>_co.png`, marked "panel drawn in offline" in the caption.
- Steps: realistic medic (uniform, vest, helmet, rifle, the item `ACME_HandheldUltrasound`); casualty AI in
  uniform, no vest, ACE unconscious, on the ground 3 m ahead; action available? (`ace_medical_treatment_fnc_canTreat`),
  start through the real action (`[_med, _cas, "body", "ACME_ScanChestUltrasound"] call ace_medical_treatment_fnc_treatment`);
  log what the start set up; drive the probe in cursor mode (`ACME_EFAST_cursorTest`) to a rib, an intercostal
  space, the sternum, the near flank (found with `ACME_fnc_efastUnder`), wheel notches through
  `ACME_fnc_efastMouseZ`; stills of the medic's view at each (4), one more in view mode 1, the other-player view
  x 2 (own test camera with `ACME_EFAST_camPause = true`; proof 2 `EFP_viewO` and one from the other side),
  relative mode through `ACME_EFAST_goto`; state function and picture key with a few sets of patient variables
  set by the test; exit by closing the dialog (the Esc path), then check everything is restored (camera on the
  player, his `cameraView`, animation, gesture, probe/phone gone, detached, dialog gone, handlers gone); still
  after the exit (x 1, plus one from outside); then start again and exit by the right-button handler; again and
  move the casualty 2 m away; again and knock the medic unconscious; each time the same restore check.
- `tools\collect3.py <run folder>`: reads the RPT and the screenshots of the run, writes the stills as JPG into
  `efast-dev\shots3\` (1920 wide, panel drawn in), a contact sheet `shots3\sheet.jpg` (at most 1920 px wide, under
  2 MB, captions under each still: the 4 medic's views, 2 other-player views, 1 after the exit), and
  `efast-dev\results3.txt` with the checks in plain words.

## Facts measured earlier (do not rediscover)

- A scripted camera needs `setPosASL` + `setVectorDirAndUp` every frame; the game's projection matched a pinhole
  with focal length `720 / fov` px at 1920 wide to 0.1 px (16:9).
- `attachTo` + `setDir` must be done twice or the unit faces wrong for some frames.
- A unit attached to something that is itself attached plays animations at double speed: ground casualties only.
- The chest is measured on the casualty's FIRE geometry (`lineIntersectsSurfaces ... "FIRE"`), skin = fit - 8 mm;
  clothing and vests are not in it.
- An untouched AI has no ACE vitals loop until it has a wound. Scripted treatments take the body part in lower case.
- The mod ends held gestures with `GestureEmpty`.
- In ACME_CPR_Hold the medic's head point is `ACME_EFAST_headPoint` in his own axes; the box center on the
  sternum is near `[-0.042, 0.725, 0.19]` there; he is attached near `[-0.743, 0.136, -0.001]`, dir 82, in the
  casualty's axes.
- SQF-VM for offline checks: `F:/ACM-Extended/_review/b411-tests/sqfvm/sqfvm_windows_x64/sqfvm.exe -a --suppress-welcome --input-sqf <file>`
  (no real time, no displays; many game commands are unknown to it and read as parse errors: judge with care).
