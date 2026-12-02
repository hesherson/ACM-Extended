# ACM Extended (ACM:E)

ACM Extended is an Arma 3 medical mod built on Blue’s Advanced Combat Medicine (ACM). ACM expands ACE Medical with systems for airway management, breathing, circulation and casualty evacuation. ACM:E builds on that foundation with hands-on procedures and equipment that stays with the patient. One medic can work the bag while another does compressions, then the team can move the casualty on a litter with an IV still running.

Load **CBA_A3, ACE3 and ACM:E** together. The ACM:E Workshop download includes the ACM base. [Main Workshop download](https://steamcommunity.com/sharedfiles/filedetails/?id=3749759934) · [Dev Workshop download](https://steamcommunity.com/sharedfiles/filedetails/?id=3800798331) · [Original ACM project](https://github.com/BlueTheKing/ACM)

## What ACM:E adds to ACM

* **CPR and breathing.** Give each rescue breath with a click, use your watch to time breaths and compressions, and switch roles with another medic. Airway devices are visible on the casualty. D and M9 oxygen cylinders supply masks and breathing equipment.
* **IVs and blood.** Start and dress a line, spike a bag, or build Y-tubing with blood and a saline flush. Hold the bag up yourself or hang it from an IV pole. If you pull a blood bag, it keeps the patient’s name, blood type and remaining volume so you can rehang it on the same casualty.
* **Medication and clotting.** Draw a measured dose in the Narc Box, give a slow IV push or prepare an infusion. The reworked clotting system tracks the effect of TXA. During cardiac arrest, a new systemic dose waits for blood flow, and compressions move it into circulation gradually.
* **Monitoring and assessment.** Connect the Tempus Pro monitor and Tempus LS defibrillator, listen to different areas of the chest with a stethoscope, and record findings on a casualty card. Burns, wound infections, sepsis and eye injuries give the team more to assess over the course of a mission.
* **Casualty transport.** Carry a packed SKED or Talon II in your inventory and deploy it through ACE. Strap the casualty in, drag the SKED or take opposite ends of the Talon with a teammate. The Talon has a raised CPR position so you can keep doing compressions on the litter.
* **Training and persistent missions.** Spawn casualties in the Testing Zone, follow their vitals from the instructor panel and review the treatment timeline afterward. Mission makers can use persistence to carry patient records and equipment state across sessions.

## Current version

**Development build** · v1.3.3 (B416)

**Steam Workshop release** · v1.3.2 (B415) on both main and dev.

For the latest published changes, see the [main Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3749759934) or the [dev Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3800798331).

## Branches and release builds

- The version compiled from this GitHub branch is defined in [script_version.hpp](addons/main/script_version.hpp). On `main`, standard ACE dragging and carrying are available.
- `dev` retains the experimental drag handle for `hemtt dev` or `hemtt launch` testing. Its build/release packages exclude the handle too.

Run these commands in PowerShell from your repository folder:

```powershell
git switch main
if ($LASTEXITCODE -ne 0) { throw 'Could not switch to main.' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed.' }
hemtt release
if ($LASTEXITCODE -ne 0) { throw 'HEMTT release failed.' }
```

## Release builds and experimental actions

`hemtt release` and `hemtt build` exclude Attach Drag Handle and Release Drag Handle, including when run from `dev`. The build hook removes the patient interactions, self interaction, medical menu rows and startup call before packaging. A release build fails if one of those entry points escapes filtering.

The experimental implementation remains on `dev`. Use `hemtt dev` or `hemtt launch` on that branch to test it. Standard ACE dragging and carrying remain available in release builds.

After rebuilding, replace the installed mod with the new release output and restart Arma.

## Patch notes

- [Changelog for this source branch](CHANGELOG.md)
- [Discord posts and detailed patch records](docs/patch-notes/README.md)
