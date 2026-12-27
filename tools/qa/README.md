# Test and install kit

Everything here runs Arma hidden: on its own window station, with no keyboard, mouse or cursor. It cannot take focus.
Output (logs, stills, network counters) goes to `M:\ACME-qa-runs`, or `%ACME_QA_RUNS%`. Never into the repository.

| What | Command (from this folder) |
| --- | --- |
| Every script test (no game) | `python ..\run_tests.py` (`-j 3` while something heavy runs beside it) |
| Single player | `.\run_sp.ps1 -Build <folder> -Part a -Mission missions\sp\equipment.VR -DonePattern 'MPS\|DONE'` |
| Testing Zone checks | `.\run_sp.ps1 -Build <folder> -Part tz -Mission ..\..\addons\mission\ACM_TestZone.VR -Overlay missions\sp\testzone` |
| Multiplayer | `.\run_mp.ps1 -Build <folder> -Part a -Mission missions\mp\sked.VR -Helper -LimitMin 12` |
| Many multiplayer missions | `.\run_chain.ps1 -Build <folder> -List chain.txt`: the same players stay for all of them, so each start asks Steam once. Lines: `syna#missions/mp/sync.VR#SYN#12` (part, mission, letters of its log, minutes). Put several blocks in one part (`misbcdef`, `synbce`, `lftabcd`, `lodbc`): at a mission change Arma often loses a player's connection (also without our mod), then his game is started again, and the mission waits for him before it begins |
| Late joiner | the same with `-Mission missions\mp\late_joiner.VR -Helper -Rejoin` |
| Read a multiplayer run | `python analyse\smoke.py <run folder>` |
| Build a signed release | `python build.py` (`--test` quick and unsigned, `--check` only checks) |
| Compare two PBOs | `python pbodiff.py old.pbo new.pbo` |
| Install a release | `python install.py --rel <release folder>` shows the changes, add `--install` to do it |

`<folder>` is `M:\ACME-build\.hemttout\release` after `python build.py`, or `...\build` after `python build.py --test`.
Never run `hemtt` in the repository itself: it writes to `.hemttout`, which is the mod the Arma launcher loads.

**Multiplayer missions:** `sked`, `talon`, `carrier`, `equipment`, `hoist` (needs `-ExtraMods` for the Hatchet H-60),
`multi_medic`, `release_clamps`, `late_joiner`, `seat_points`, `tubing` (`-NoWatch -JoinPattern 'TPM\| join'
-DonePattern 'TPM\| DONE'`), `server_alone` (AI on the dedicated server, no player: `-ServerOnly -LimitMin 3 -DonePattern 'ALO\|DONE'`).

`-ServerOnly` starts no client, so it also works while Steam refuses the test players ("Invalid Steam ticket"). Whatever AI can
prove belongs there. A game that crashed leaves a CrashReporter window behind, and Steam counts it as still playing: the scripts
close those of their own games.

**Single-player missions:** `settings` (moves every addon option: `-DonePattern 'SET\|DONE'`), `equipment`, `monitors` (presses every key of the Tempus Pro and the Tempus LS and reads their screens: `-DonePattern 'MON\|DONE' -FpsCap 240`), `blast` (on Stratis, a grenade on a hill: `-DonePattern 'BLA\|DONE'`), `tubing`, `config_audit`, `runtime_check` (both end with `ACMEPASS\|DONE`),
`small_proofs` (infection pain and the light menu, 20 s: `-DonePattern 'SMA\|DONE'`),
`b452` (what B452 changed and only a game can show: gas zone height, a vehicle airing out, casualties out of the seats, a prepared syringe without its record, the admin line, the Tempus card, a bag hung on an IV pole at rest: `-DonePattern 'B52\|DONE'`),
`quantum` (the LifeWarmer Quantum on a pole, on a 550 cord and held up: which models are drawn, the lead's ends, green lamps lit only on a patient's line, stills by day, at dusk and at night: `-DonePattern 'QTW\|DONE' -LimitMin 10`),
`sked_surface.mehland` (needs the Mehland terrain), `testzone` (blocks laid over the Testing Zone).

**Everything, in blocks of about six minutes.** Each prints PASS, FAIL or SKIP lines and ends with its DONE line. The letter
in `-Part` picks the block of a multiplayer mission, a small overlay folder that of a single-player one.

| Mission | Tests | Blocks | How |
| --- | --- | --- | --- |
| `sp\medications` | every drug by every way in, fluids, blood, infusions, mistakes, antidotes, the player's own view, breath sounds, training casualties, every push from the Narc Box | A-M | `-Part meda -Overlay missions\sp\medications.VR\run_a -DonePattern 'MED\|DONE' -LimitMin 12` |
| `sp\menus` | every window, every menu entry in every state, every option, care inside a cabin | A-J | `-Part mnua -Overlay missions\sp\menus.VR\only\A -DonePattern 'MNU\|DONE' -LimitMin 14` |
| `mp\sked_lift` | every way to load, lift, carry, tow, hoist and unload; H a player as casualty and his kit after death, K blood coolers and mixing on a dedicated server | A-H, K, L, V | `-Part lfta -Helper -DonePattern 'LFT\|DONE' -LimitMin 13` (G also `-Rejoin`) |
| `mp\misuse` | what players break: vehicles, cuffs, death, disconnects, two at once, hands and stance | A-T | `-Part misa -Helper -JoinPattern 'MIS\|join' -DonePattern 'MIS\|DONE' -LimitMin 15` (N, O, Q, R also `-Rejoin`) |
| `mp\sync` | the same casualty on every machine, two medics at once, owner changes | A-D | `-Part syna -Helper -JoinPattern 'SYN\|join' -DonePattern 'SYN\|DONE' -LimitMin 12` (D also `-Rejoin`) |
| `mp\bvm_walk` | breaths while walking beside a litter: wheeled carrier, Talon with one and two bearers, SKED side lift; his place and hands on each machine, stills by the third player | - | `-Part bvmw -Helper -JoinPattern 'BWK\|join' -DonePattern 'BWK\|DONE' -LimitMin 14`, then `python missions\mp\bvm_walk.VR\walk.py <run folder>` |
| `mp\gas` | gas on a server: crews of vehicles, a sealed vehicle's doors, washing the eyes, what stays behind afterwards, detectors when somebody joins, forty people in gas | - | `-Part gas -Helper -Rejoin -NoWatch -JoinPattern 'GAS\|join' -DonePattern 'GAS\|DONE'` |
| `mp\load` | frame rate, traffic and leftovers with 0 to 30 casualties | A-C | `-Part loda -Helper -JoinPattern 'LOD\|join' -DonePattern 'LOD\|DONE' -LimitMin 13`, then `python missions\mp\load.VR\analyse_load.py <run folder>` |

## Rules learned the hard way

- One heavy program at a time: Arma, `hemtt` or Blender. Two `hemtt` runs in one folder pack raw models without errors.
- A copy of a build needs `addons`, `keys`, `mod.cpp` and both logo files, or Arma stops at a message box.
- A player unit cannot be walked by script. Use an AI unit created on the client, so it is local there, and `doMove` it.
- Measure client frame rate, server objects and network traffic for every feature that runs per frame.
