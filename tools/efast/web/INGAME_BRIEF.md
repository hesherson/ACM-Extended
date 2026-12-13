# eFAST pass 4: live renderer in the scan panel (dev addon only)

Goal: the scan panel's picture is drawn live by `efast_panel.html` in a browser control, in place of the 100 stored
PAA frames. The stored frames stay in the PBO as the fallback.

Work only in `F:\ACM-Extended\_review\efast-dev\`. Nothing under `_review\sked-field\source`, `F:\ACM-Extended\addons`,
`.hemttout` or any git state changes. No deploy. One test Arma at most, through `run_ws.ps1` (window station
launcher), low resolution, closed afterward. Check first that no other arma3 or hemtt of another thread is running.

## Files delivered (in `efast-dev\web\`)
- `efast_panel.html`: self-contained page (renderer inlined, about 43 KB). Put it in the PBO as
  `\acme_efast\ui\efast_panel.html` (add it to `tools\build_efast.py`).
- `usrender.js`, `build_panel.py`: source of the page, for reference. Do not edit the HTML by hand.

## Page API (all through `ctrlWebBrowserAction ["ExecJS", ...]`)
- `efast.set(th, v, psi, rr, hr, 'ptxSide', ptxFraction, 'fluidSide', fluidL, 'still', blines, breathPhase, pulsePhase)`
  - th, v, psi: `ACME_EFAST_th`, `ACME_EFAST_v`, `ACME_EFAST_psi` as they are (same coordinates as the chest map).
  - sides are `right`, `left` or empty. `still` = side of a lung that is not ventilated (state key `mainstem`: the left
    lung with a right mainstem tube), else empty. `blines` 0 for now.
  - from the state hash map: `rr`, `hr`, `ptxSide`, `ptxFraction`, `fluidSide`, `pleuralFluidL`.
  - breathPhase, pulsePhase: `ACME_EFAST_breathPh`, `ACME_EFAST_pulsePh` (the page jumps only when it has drifted).
- `efast.mode('auto')` is the default: shallow lung setting on the chest, deep setting at the flank and below the ribs.
- `efast.stats()` answers with `alert('efast:stats:MS:BEAMS:FRAMES')`.
- The page calls `alert('efast:ready')` after its first drawn frame.

## Changes to make
1. `config.cpp`: a control `ACME_EFAST_Web : RscWebBrowser` (idc 86715) in the scan dialog, declared after picture
   86712. Copy the base class import and `requiredVersion` handling from `acme_atak`'s `ACME_ATAK_Web`
   (sked-field source, read only).
2. `fn_efastPanel.sqf` layout: place 86715 exactly on the picture rectangle, `ctrlEnable false` (the mouse must keep
   driving the probe when the cursor is over the panel), load with
   `ctrlWebBrowserAction ["OpenDataAsURL", loadFile "\acme_efast\ui\efast_panel.html"]`, add the `JSDialog` handler the
   way `fn_atakOpened` / `fn_atakMessage` do (return true, defer work one frame). On `efast:ready` set the display
   variable `ACME_EFAST_webReady` and hide 86712. Until then, and for good if no ready arrives within 3 s, the PAA
   picture stays (log it under debug).
3. `fn_efastPanel.sqf` update: with `ACME_EFAST_webReady`, send one `efast.set(...)` per update (15 a second) and skip
   the tile lookup; `ACME_EFAST_panelKey` becomes `"web"`. Format numbers with enough digits (v to 4 places).
4. `fn_efastStop.sqf`: nothing new unless the control needs closing; the dialog closes it.

## One hidden test (keep it short)
- Start a scan through the real action. PASS when: ready arrives within 3 s; `efast.stats()` answers with a frame
  time under 45 ms and a rising frame count 2 s apart; the probe still follows the cursor with the cursor over the
  panel; stopping the scan leaves no control or handler behind; 0 script errors.
- Move the probe to the right upper chest, the breastbone and the right flank and take one screenshot each if
  screenshots work (they failed in pass 3 with DX11 E_FAIL; one retry, then go on without).
- Write `PASS4_RESULT.md` in `efast-dev\` (what passed, what failed, frame times, what was not checked) and build the
  PBO to `@acme_efast_dev\addons\acme_efast.pbo` as before.

## Known limits to report, not fix
- The browser control is marked experimental by Bohemia; note the game version it ran on.
- If the control cannot be made click-through, say so and leave the tile panel active.
