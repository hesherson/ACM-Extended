# eFAST: where the picture's state comes from

For `ACME_fnc_efastState`, `ACME_fnc_efastUnder`, `ACME_fnc_efastImage`, `ACME_fnc_efastPanel`
(`efast-dev\source\acme_efast\functions\`). File and line references are to the mod's source,
`F:\ACM-Extended\_review\sked-field\source\addons\`, as read on 2026-12-10.

"Public" below means every machine has the value. "Public on the vitals sync" means the casualty's owner has it
at once and the other machines get it every 10 to 20 s (`core\overrides\fnc_handleUnitVitals.sqf:40`).

## The functions

```
[th, v] call ACME_fnc_efastUnder            -> HashMap   the map only, no patient
[patient, th, v] call ACME_fnc_efastState   -> HashMap   the map plus the patient
[stateHashMap] call ACME_fnc_efastImage     -> [key, path]
["layout", display] call ACME_fnc_efastPanel
["update", stateHashMap] call ACME_fnc_efastPanel
```

`th` = degrees round the trunk, + = the casualty's right. `v` = m along the trunk from spine3 toward the head.

`ACME_fnc_efastState` only reads: `getVariable` with a default, a type check on every value, no write, no call into
the mod. It works on any machine, on a unit the medical system never touched, on a dead unit and on `objNull`
(a null or dead patient: no breath, no pulse, nothing else). A variable of the wrong type reads as its default.

### Keys of the state

| Key | Type | Meaning |
|---|---|---|
| `structure` | text | what is under the probe, for the player: "Rib 4", "Intercostal space 3", "Sternal body", "Manubrium", "Xiphoid", "Below the costal margin", "Clavicle" |
| `view` | text | `rib`, `ics`, `bone`, `sub` |
| `side` | text | `left`, `right`, `midline`: the casualty's own |
| `sliding` | bool | no air under the probe, a breath moves the chest, and it reaches this lung |
| `lungPulse` | bool | no sliding, no air under the probe, a beating heart |
| `ptxFraction` | 0..1 | how much of the affected lung's space is air |
| `pleuralFluidL` | 0..1.5 | liters of pleural fluid |
| `rr` | number | breaths a minute that move the chest, 0 = none |
| `hr` | number | heart beats a minute, 0 = no beating heart |
| `airUnderProbe` | bool | the place is inside the air |
| `fluidUnderProbe` | bool | the place sees the fluid |
| `ptxSide`, `fluidSide` | text | `left`, `right`, or `""` when there is none or the mod has not picked a side |
| `tension` | bool | tension pneumothorax |
| `arrest` | bool | cardiac arrest |
| `ventilated` | bool | a ventilator is delivering breaths, or a bag is being squeezed |
| `mainstem` | bool | the tube sits in the right main bronchus |
| `line`, `rib`, `space`, `organ`, `cmUnderNotch` | | passed on from `ACME_fnc_efastUnder` |
| `lung` | bool | the map has lung behind the chest wall here (so a pleural line can be in the picture at all) |

`sliding` and `lungPulse` follow the contract's rule at every place, also over bone and below the costal margin.
A picture generator that wants them only where a pleural line is visible checks `lung` as well.

## The eight outputs

### 1. Structure under the probe

No mod variable. `ACME_fnc_efastUnder` is the SQF port of `efast-proof\tools\build_overlay.py` (`rib_free`, `rib`,
`under`) and `margin()` of `build_reach2.py`. It is a PROVISIONAL map: proportions hung on the sternal notch
(`ACME_EFAST_vN`, 0.11 m above spine3) and the costal margin table (`ACME_EFAST_marginTab`), with the rib tables
`ACME_EFAST_ribS` / `ACME_EFAST_ribM` (all in `data\nodes.sqf`). Nothing in it is measured on the model.

- `bone`: within 6 degrees of the midline (manubrium above 5 cm under the notch, sternal body to 17 cm, xiphoid
  below), or on the clavicle.
- `sub`: more cm under the notch than the costal margin at this angle.
- `rib`: within 0.7 cm of a rib's line (ribs 2 to 10; ribs 8 to 10 end where they meet the margin).
- `ics`: everything else; the space carries the number of the rib above it.

The port was checked offline against the Python on 8455 places (89 angles x 95 heights, under SQF-VM): same view,
side, rib, space, line, bone text, organ text and cm everywhere.

One addition to the proof: the clavicle. `under()` does not know it; the proof only draws it as a line. Here a
place within 0.8 cm of that line (6 to 75 degrees) is `bone` / "clavicle". It lies above the box's top edge, so
the probe cannot reach it today.

### 2. Side

Of the probe: from `th` (under 6 degrees = midline). No mod variable.

Of the injury: `ACM_breathing_Stethoscope_LungState`, see "Not stored per side".

### 3. Sliding, 4. Lung pulse

Computed, not stored: from air under the probe (5), breaths (7), heart (8) and:

| Variable | Written | Range | Net |
|---|---|---|---|
| `ACME_ETT_Mainstem` | `acm_extended\functions\fn_ettMigrationStateCommit.sqf:28`; cleared `fn_ettMainstemTick.sqf:29` | bool | public |
| `ACME_ETT_Inserted` | `acm_extended\functions\fn_ettAirwayStateCommit.sqf:66` | bool | public |

Model: `sliding` = not `airUnderProbe`, `rr` > 0, and not (mainstem and the probe on the left: the tube goes down
the right main bronchus, `fn_ettMainstemTick.sqf:3-5`, so the left lung gets no air and shows a lung pulse
instead). `lungPulse` = not `sliding`, not `airUnderProbe`, `hr` > 0.

### 5. Pneumothorax fraction

| Variable | Written | Range | Net |
|---|---|---|---|
| `ACME_ptx_state` | `acm_extended\functions\fn_ptxPublish.sqf:16` (only writer; the owner's worker `fn_ptxTensionTick.sqf:19`, a new injury `fn_ptxInjury.sqf:14`, adoption `fn_ptxEnsure.sqf`); removed `fn_megacodeChestInjury.sqf:13` | `[version 1, air 0..32, leak 0..1, stable s 0..86400, pressure 0..1, NCD patency 0..1, injury serial, last native air 0..4, residual air]` (`fn_ptxEnsure.sqf:2`, clamps `fn_ptxPublish.sqf:5-10`). Missing until the first chest injury. | public |
| `ACM_breathing_Pneumothorax_State` | `fn_ptxPublish.sqf:18` = min(air, 4), or 4 in tension (`:11`), through `breathing\functions\fnc_setRuntimeState.sqf:88`; also `breathing\functions\fnc_resetVariables.sqf:22`, `zeus\functions\fnc_inflictChestInjury.sqf:81`, `mission\functions\fnc_spawnCustomPatient.sqf:164,167` | 0..4, not a whole number in this mod | public |
| `ACM_breathing_TensionPneumothorax_State` | `fn_ptxPublish.sqf:18` (`fnc_setRuntimeState.sqf:89`); `fnc_resetVariables.sqf:23`; `zeus\functions\fnc_inflictChestInjury.sqf:82` | bool | public |

Air and leak are "normalized simulation quantities, not clinical volumes" (`fn_ptxStep.sqf:3`). Only the first 4
units of air are size: that is what the mod hands to everything else (breathing penalty, lung sounds). Above 4 it
is pressure building toward tension.

Model: `ptxFraction` = max(native state, min(air, 4)) / 4; 1 in tension. The larger of the two is taken because
Zeus and mission presets write the native state directly and the owner adopts it into `ACME_ptx_state` a moment
later.

`airUnderProbe`: the place is on `ptxSide`, over the lung (`lung`), and within 25 + 80 x fraction degrees of the
midline. Air rises to the front of a man on his back, so a small pneumothorax is seen beside the sternum only
(fraction 0.25, the mod's smallest injury: out to 45 degrees, the midclavicular line), a full one all the way
round (105 degrees).

### 6. Pleural fluid, liters

| Variable | Written | Range | Net |
|---|---|---|---|
| `ACM_breathing_Hemothorax_Fluid` | grows in `circulation\functions\fnc_getBloodVolumeChange.sqf:128` while `Hemothorax_State` > 0; drained `breathing\functions\fnc_Thoracostomy_drainLocal.sqf:60`, `acm_extended\functions\fn_thoraDrainBloodLocal.sqf:51`, `fn_thoraPassiveDrain.sqf:66` (through `fnc_setRuntimeState.sqf:84`); `fnc_resetVariables.sqf:28`; `zeus\functions\fnc_inflictChestInjury.sqf:93`; `mission\functions\fnc_applyPatientPreset.sqf:35` | 0..1.5 liters | growth: public on the vitals sync; drains and resets: public |
| `ACM_breathing_Hemothorax_State` | `breathing\functions\fnc_handleHemothorax.sqf:35,88`; `fnc_resetVariables.sqf:27`; Zeus, mission presets | 0..10, how hard the source bleeds | public |

`Hemothorax_State` is not read: it is the bleeding source, not what is in the chest. The picture shows the fluid.

Model: `pleuralFluidL` = the fluid, clamped 0..1.5. `fluidUnderProbe`: more than 0.05 l, the place is on
`fluidSide`, at least 75 - 35 x (fluid / 1.5) degrees from the midline, and no higher than 1 + 9 x (fluid / 1.5)
cm above the costal margin (anywhere below the margin at those angles counts: there the probe looks up at the
fluid through the liver or the spleen). Fluid sinks to the back and the base of a man on his back: a trace shows
at the flank just over the margin, 1.5 l from the midclavicular line outward and 10 cm up.

### 7. Breaths per minute

| Variable | Written | Range | Net |
|---|---|---|---|
| `ACM_breathing_RespirationRate` | `breathing\functions\fnc_updateRespirationRate.sqf:71` (owner, every vitals step); `fnc_resetVariables.sqf:64` | 0..80. Already holds what reaches the chest: the ventilator's rate while it drives (`:57-58`), the bag's rate while bagged (`:63`), 0 with a shut airway or airway spasm (`:68`) | public on the vitals sync; resets public. Missing on a unit with no vitals loop yet |
| `ACM_core_TargetVitals_RespirationRate` | `core\functions\fnc_generateTargetVitals.sqf:49` | resting rate | public |
| `ACME_vent_driving` | `acm_extended\functions\fn_ventDriveTick.sqf:673` (on), `:70`, `:681` (off); also `fn_ventPatientClear.sqf:20`, `fn_ventHardStopCommit.sqf:41`, `fn_ventBatteryTick.sqf:85`, `fn_ventPowerDown.sqf:14` | bool | public |
| `ACME_vent_effectiveRR` | `fn_ventDriveTick.sqf:352`; zeroed `:71`, `:682`, `fn_ventPatientClear.sqf:8` | breaths a minute delivered | public (sent when it moved by 0.25) |
| `ACME_vent_vte` | `fn_ventDriveTick.sqf:418`; `fn_ventManualBreathCommit.sqf:65`; `fn_ventSimpleManualBreath.sqf:63` | ml breathed out per breath | public |
| `ACME_sys_vent` | setting, missionNamespace | bool | |
| `ACM_breathing_BVM_provider` | `breathing\functions\fnc_setRuntimeState.sqf:73`; `fnc_resetVariables.sqf:42` | the unit holding the bag; the casualty himself while a ventilator drives (`core\functions\fnc_bvmActive.sqf:24`) | public |
| `ACME_bvm_lastBreathServer` | every accepted squeeze: `acm_extended\functions\fn_ownerDispatch.sqf:50`, `fn_resusCommit.sqf:177` | `serverTime` of the last breath | public |
| `ACME_bvm_rate` | `fn_ownerDispatch.sqf:59`, `fn_resusCommit.sqf:185` | 0..80, the provider's rate | public |
| `ACME_bvm_manualFreshSec` | missionNamespace, default 10 (`fn_bvmVentilating.sqf:15`) | s a squeeze counts | |
| `ACME_roc_paralyzed` | `acm_extended\functions\fn_rocParalysisCommit.sqf:10` | bool | public |
| `ACE_isUnconscious` (on the bag's holder) | ACE | bool | public |

Model: the mod's own read-only reading of it, `ACME_fnc_respirationRate`
(`acm_extended\functions\fn_respirationRate.sqf`), rebuilt from variables alone:

1. Dead or null: 0.
2. A ventilator drives (`ACME_sys_vent` and `ACME_vent_driving`): `ACME_vent_effectiveRR`, or 0 when
   `ACME_vent_vte` is 0 (a cycle that delivers nothing does not move the chest). `ventilated` = that rate > 0.
3. Otherwise 0 in a tension pneumothorax or with more than 1.4 l of fluid (the Check Breathing rule,
   `fn_respirationRate.sqf:17-18`).
4. Otherwise 0 in arrest, under paralysis or with a heart rate under 20, unless a bag is being squeezed
   (`fn_respirationRate.sqf:23-26`). A bag is being squeezed when its holder is alive, awake and not the casualty
   himself, and the last breath is younger than `ACME_bvm_manualFreshSec` (`fn_bvmVentilating.sqf`).
5. Otherwise `ACM_breathing_RespirationRate`; while bagged, at least `ACME_bvm_rate`. Under 1 counts as 0.

Two differences from `ACME_fnc_respirationRate`: a unit without `ACM_breathing_RespirationRate` (no vitals loop has
run on him) breathes at his resting rate (`ACM_core_TargetVitals_RespirationRate`, else 16) instead of 0; and the
airway and lung patency functions are not called, because the owner already puts their result into
`ACM_breathing_RespirationRate` (on another machine that can be up to 20 s old).

### 8. Heart rate

| Variable | Written | Range | Net |
|---|---|---|---|
| `ace_medical_heartRate` | `core\overrides\fnc_updateHeartRate.sqf:140`; `core\overrides\fnc_setCardiacArrestState.sqf:30` | 0..260. In arrest 0, or 100..120 while somebody does CPR (`fnc_updateHeartRate.sqf:60-67`: compressions, not beats) | public on the vitals sync, at once on large changes; missing on an untouched unit (reads 80) |
| `ace_medical_inCardiacArrest` | `core\overrides\fnc_setCardiacArrestState.sqf:28` | bool | public |
| `ACM_circulation_Cardiac_RhythmState` | `circulation\functions\fnc_handleCardiacArrest.sqf:46,75,100,116,133`; `fnc_handleCPR.sqf:129`; `fnc_handleReversibleCardiacArrest.sqf:18`; `fnc_resetVariables.sqf:67`; `core\overrides\fnc_handleUnitVitals.sqf:324-331` | 0 sinus, 1 asystole, 2 VF, 3 pulseless VT, 4 VT, 5 PEA (`main\script_macros.hpp:293-300`) | public |
| `ace_medical_CPR_provider` | ACE | unit | public; not read |

Model: `hr` = `ace_medical_heartRate`, and 0 when the casualty is dead, in arrest, the rhythm is 1, 2, 3 or 5, or
the number is under 1. CPR is deliberately not read: in arrest the answer is 0 whatever the compressions write
into the heart rate. `ACME_fnc_rhythmGet` (`acm_extended\functions\fn_rhythmGet.sqf`) only adds display rhythms
100..104 that exist while the native rhythm is sinus and there is no arrest, so they perfuse and change nothing here.

Not modeled: heart wall motion in PEA (the mod has no such state), and the real heart rate of a casualty who gets
CPR without being in arrest (the variable then holds the compression rate).

## Not stored per side

- **Pneumothorax air**: one pooled value (`ACME_ptx_state` air, `ACM_breathing_Pneumothorax_State`). No left or
  right amount exists anywhere.
- **Hemothorax fluid**: one pooled value (`ACM_breathing_Hemothorax_Fluid`). `acm_extended\functions\fn_stethoscopeTick.sqf:67`
  says the same in the mod's own words.
- **The only laterality is `ACM_breathing_Stethoscope_LungState`** `[right, left]` (order:
  `acm_extended\functions\fn_stethoscopeWeights.sqf:2`), each 0 normal, 1 reduced, 2 absent, 3 crackles. Written
  public at `breathing\functions\fnc_updateLungState.sqf:21,66` and `mission\functions\fnc_spawnCustomPatient.sqf:177`.
  The "affected" lung is the first one at 1 or 2 (`fnc_updateLungState.sqf:33`); when none is, the mod picks one
  **at random** the next time it finds air, tension or more than 0.3 l of fluid (`:34-36`, `:44-52`). So there is
  one affected side for air and fluid together, and it is a presentation value, not anatomy.
  `ACME_fnc_efastState` shows both pools on that side.
- **Chest-seal hole data** (`ACME_CS_holeData`, `acm_extended\functions\fn_chestSealGenHoles.sqf:267`,
  `fn_chestSealEdit.sqf:104`): each hole is `"front"` or `"back"` with a place on the body picture. Nothing ties a
  hole to the lung the air is in (`fn_ptxContext.sqf:29` only counts open and covered holes).
- **NCD sides** (`ACME_CS_ncdPlacedSides`, `fn_chestSealEdit.sqf:88,106`) and **thoracostomy sides**
  (`ACME_thora_<field>_<left|right>`, `fn_thoraSideStateCommit.sqf:16-28`) record where a procedure was done, not
  where the injury is. The physiology they feed is pooled: `fn_ptxContext.sqf:60-87` adds both sides' tracts and
  tubes into one outlet for the one pool, and `ACM_breathing_Thoracostomy_State` 0/1/2 is one value. A needle or a
  tube drains the same on either side. `ACME_ncd_iatrogenicSide` (`fn_chestSealEffectLocal.sqf:73`) is the side
  of a needle placed without need, again only a record.

Consequences for the picture:

- While `LungState` has no lung at 1 or 2, `ptxSide` / `fluidSide` are `""` and neither air nor fluid is shown
  anywhere, although `ptxFraction` / `pleuralFluidL` report them. This happens with a trace of fluid (0.3 l or
  less, no air), and with a hemothorax nobody has listened to yet: the fluid grows without `updateLungState` being
  called. The stethoscope solves that by asking the casualty's owner to refresh when it opens
  (`breathing\functions\fnc_useStethoscope.sqf:92`):
  `[_patient, "stethoscopeLungs", [[_patient] call ACME_fnc_clinicalEpoch]] call ACME_fnc_ownerDispatch;`
  **The scan needs the same line once at its start** (in `ACME_fnc_efastBegin`; it is a write through the mod's own
  endpoint, so it is not in the read-only state function). Without it a fresh hemothorax can scan as normal.
- A test that sets air or fluid by hand must also set `ACM_breathing_Stethoscope_LungState` (`[1, 0]` = right,
  `[0, 1]` = left), or read `ptxSide` / `fluidSide` from the returned state to know which side to scan.
- A casualty with air on one side and blood on the other cannot be shown: the mod cannot hold that.

## How the picture key is chosen

`ACME_fnc_efastImage`: key = `<view>_<state>_<frame>`, file `\acme_efast\data\img\<key>_co.paa`.

(Updated in pass 3: the pictures are generator draft 1 and move. DESIGN.md, "Picture and state", has the loop
table; this is the short form.)

- view: the state's `view`.
- state: `ptx` when `airUnderProbe`; else `fluid` (`pleuralFluidL` 0.6 or more) or `fluidlow` when
  `fluidUnderProbe`; else `norm` when `sliding`; else `pulse` when `lungPulse`; else `ptx` (absent sliding looks the
  same on the screen whatever its cause).
- frame: from the loop phases the tick puts into the state (`breathPhase`, `pulsePhase`, `flickerT`);
  `ACME_fnc_efastState` itself sets none of them. An explicit `frame` wins.
- A key without a file falls back: same view and state at frame 0, then `<view>_norm` at its frame, last
  `<view>_norm_0`.

With the draft 1 tiles that gives: air and absent sliding over a rib or an intercostal space, the lung pulse in an
intercostal space, fluid below the costal margin (left as well as right: the spleen is not drawn yet), everything
else the breathing or flickering plain loop of its view. Line 2 of the panel is empty (the key with the debug
setting on).

The key returned, and stored in `ACME_EFAST_panelKey`, is the key of the file actually shown.

## Plugging in a picture generator

- More pictures of the existing kinds: write the files under the same keys (`rib_ptx_0_co.paa`,
  `ics_fluid_0_co.paa`, `ics_norm_1_co.paa` ...) into `data\img\` and pack. Nothing else changes: each key is looked
  up once with `fileExists` and remembered in `ACME_EFAST_tileKnown` (the six tiles above are known without
  asking).
- Moving pictures: put `frame` into the state before it reaches `ACME_fnc_efastPanel` (in the tick, for example
  from the time and `rr` / `hr`). Frames that have no file fall back to frame 0.
- More states (no sliding, lung pulse, lung point, B-lines): add the state's name to the list of states in
  `fn_efastImage.sqf` (one `pushBack` under a condition on the state's keys) and write its files. Everything the
  conditions need is already in the state: `sliding`, `lungPulse`, `ptxFraction`, `tension`, `rr`, `hr`,
  `ventilated`, `mainstem`, `lung`, `organ`.
- Pictures drawn at run time instead of files (a procedural or `ui2texture` texture): return that texture's
  string as the path from `ACME_fnc_efastImage` with a key that changes when the picture must be set again. The
  panel sets the picture whenever the key changes and never looks at the path otherwise.

## The panel

`["layout", display]` places everything in whole screen pixels from the right edge (`safeZoneX + safeZoneW`,
`pixelW`, `pixelH`). Scale = round(screen height / 1080), at least 1; grid step = 8 px x scale.

| Part | idc | px at 1080 (x scale) |
|---|---|---|
| panel | 86710 | 320 wide, 392 high, 16 from the right edge, centered in height on the grid |
| header "ULTRASOUND" | 86711 | top 24 |
| picture | 86712 | 320 x 320 under the header, edge to edge |
| line 1 | 86713 | 24: "<structure>, <side> side" or "<structure>, midline" |
| line 2 | 86714 | 24: empty; the key with `ACME_EFAST_debug` on |
| hint | 86720 | 24 high strip, bottom center, 16 from the bottom edge, as wide as its text |
| surface | 86701 | the whole screen (`safeZoneXAbs, safeZoneY, safeZoneWAbs, safeZoneH`) |

Text is RobotoCondensed at 16 px x scale. Colors are the mod's roles from `main\ui_theme.hpp` as numbers: panel
`0.067 0.071 0.078` (alpha 0.92, hint 0.78), header `0.094 0.098 0.110`, ink `0.953 0.945 0.929`, secondary
`0.796 0.816 0.855`.

At 1920 x 1080: `ACME_EFAST_panelRect` = `[1584, 344, 320, 392]`, the picture `[1584, 368, 320, 320]`.

Left in missionNamespace: `ACME_EFAST_panelRect` (whole panel, px from the screen's top left),
`ACME_EFAST_panelPicRect` (the picture inside it), `ACME_EFAST_panelScale`, `ACME_EFAST_panelKey`. The display is
in uiNamespace `ACME_EFAST_display`.

`["update", state]` does nothing when the display is gone. It sets the picture and line 2 only when the key
changed and line 1 only when its text changed.
