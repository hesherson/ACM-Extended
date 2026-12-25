# ACM Extended (ACM:E)

ACM Extended is an Arma 3 medical mod built on Blue’s Advanced Combat Medicine (ACM). ACM expands ACE Medical with airway management, breathing, circulation and casualty evacuation. ACM:E gives medics more to do at each stage of care, from drawing up a dose to keeping an IV running during a litter carry.

**Requirements** · CBA_A3 and ACE3. ACM:E includes the ACM base. [Original ACM project](https://github.com/BlueTheKing/ACM)

[Main Workshop download](https://steamcommunity.com/sharedfiles/filedetails/?id=3749759934) · [Dev Workshop download](https://steamcommunity.com/sharedfiles/filedetails/?id=3800798331)

## What ACM:E adds to ACM

* **CPR and breathing.** One medic can give compressions while a teammate delivers each rescue breath by hand, with a watch visible for timing. Airway devices show on the casualty, and D and M9 oxygen cylinders supply masks and breathing equipment.
* **IVs and blood.** Medics can start and dress a line, build Y-tubing with a saline flush, and hold a bag overhead or hang it from a pole. A blood bag pulled from the line keeps the patient’s name, blood type and remaining volume for reuse on that casualty.
* **Medication and clotting.** The Narc Box supports measured doses, slow IV pushes and infusions. Blood flow affects how medication reaches the patient. During cardiac arrest, compressions gradually circulate a new dose. TXA that has already reached a wound continues to act when compressions stop.
* **Monitoring and assessment.** The Tempus Pro monitor, Tempus LS defibrillator and stethoscope give medics several ways to assess a casualty. Breath sounds vary across the chest, and casualty cards track findings such as burns, infection and eye injuries.
* **Casualty transport.** The SKED and Talon II pack down into inventory items. A medic can drag a casualty in a SKED, two teammates can carry opposite ends of a Talon, and a raised CPR pose lets a medic work on a casualty who is still on the litter.
* **Training and persistent missions.** The Testing Zone lets instructors spawn casualties, watch their vitals change and review the treatment timeline afterward. Mission persistence can carry patient records and equipment state across sessions.

## Current version

**Development build** · v1.4.1.2 (B451)

**Steam Workshop release** · v1.4.1.1 (B442) on both main and dev.

For the latest published changes, see the [main Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3749759934) or the [dev Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3800798331).

## Working on the mod

| Folder | What is in it |
|---|---|
| `addons` | The mod. `acm_extended` holds most of the medicine and menus, `acme_*` the equipment (SKED, Talon, Tempus, gloves), the rest is the ACM base |
| `tools` | Tests, the scripts that build models and animations, and the release tools |
| `tools/qa` | Test missions, the unattended Arma test runs and the installer ([guide](tools/qa/README.md)) |
| `docs` | Design notes, maintenance notes and patch notes |
| `missions` | The multiplayer acceptance mission |

Build with `python tools/qa/build.py` (add `--test` for a quick unsigned build). It builds in a folder outside the repository, because the Arma launcher loads the mod from `.hemttout` here. `python tools/qa/install.py` puts a finished release there. Run the tests with `python -m pytest tools addons/acm_extended/tools`; tests that run game code need [SQF-VM](https://github.com/SQFvm/runtime).
