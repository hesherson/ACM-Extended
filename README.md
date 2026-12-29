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

**Development build** · v1.5.0.2 (B457)

**Steam Workshop release** · v1.5.0.2 (B457) on both main and dev.

For the latest published changes, see the [main Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3749759934) or the [dev Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3800798331).

## For players

* The game has a manual: main menu or Esc, **Field Manual**, **ACM Extended**. It has the keys and the steps of the main procedures.
* What you carry is in your ACE self-interaction menu under **ACME Functions**. What you do to a casualty is in the ACE medical menu.
* The keys can be changed in **Options → Controls → Configure Addons**, under *ACM Extended*, *ACME Transport* and *ACME: Eye Injuries*.
* A line in a procedure window says what to do next. To hide it: **Addon Options → ACME: Interface → Show step hints in procedure windows**.

## For server admins

* Load CBA_A3, ACE3 and ACM:E. Do not load the original ACM as well: ACM:E contains it, under the same addon names.
* The server, its headless clients and every player need the same version of ACM:E. Update them together.
* All options are in **Addon Options → Server**, under the headings that begin with *ACME*. Each one says what it does.
* Blood ages in real time by default: a cooler stays cold for a day or two and warm blood spoils after hours. For short missions turn off *Real-time blood storage* (*ACME: Systems → Persistence*), and blood spoils after 30 minutes out of the cold.
* The `[HARDCORE]` options are off by default. Each one can be turned on by itself in *ACME: Systems → Hardcore*.
* How blood loss leads to cardiac arrest, and how to change it: [docs/blood-loss-arrest.md](docs/blood-loss-arrest.md).
* [Configure CPR fatigue, provider rotation and medical qualification](docs/cpr-fatigue.md).
* Players normally get a blood type from their Steam ID. To set them yourself, turn on *Use Custom List* (*ACME: IV & Blood → Blood types*) and put this in the mission's `description.ext`:

  ```cpp
  class Extended_PreInit_EventHandlers {
      class MyMission_BloodTypes {
          init = "[[""76561190000000001"",1],[""76561190000000002"",2]] call ACM_mission_fnc_createCustomBloodTypeList;";
      };
  };
  ```

  Each entry is a Steam ID and a number: 0 O+, 1 O-, 2 A+, 3 A-, 4 B+, 5 B-, 6 AB+, 7 AB-. A player who is not in the list gets O+.

## Working on the mod

| Folder | What is in it |
|---|---|
| `addons` | The mod. `acm_extended` holds most of the medicine and menus, `acme_*` the equipment (SKED, Talon, Tempus, gloves), the rest is the ACM base |
| `tools` | Tests, the scripts that build models and animations, and the release tools |
| `tools/qa` | Test missions, the unattended Arma test runs and the installer ([guide](tools/qa/README.md)) |
| `docs` | Design notes, maintenance notes and patch notes |
| `missions` | The multiplayer acceptance mission |

Build with `python tools/qa/build.py` (add `--test` for a quick unsigned build). It builds in a folder outside the repository, because the Arma launcher loads the mod from `.hemttout` here. `python tools/qa/install.py` puts a finished release there. Run the tests with `python -m pytest tools addons/acm_extended/tools`; tests that run game code need [SQF-VM](https://github.com/SQFvm/runtime).
