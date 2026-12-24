# Test and install kit

Everything here runs Arma hidden: on its own window station, with no keyboard, mouse or cursor. It cannot take focus.
Output (logs, stills, network counters) goes to `M:\ACME-qa-runs`, or `%ACME_QA_RUNS%`. Never into the repository.

| What | Command (from this folder) |
| --- | --- |
| Every script test (no game) | `python ..\run_tests.py` (`-j 3` while something heavy runs beside it) |
| Single player | `.\run_sp.ps1 -Build <folder> -Part a -Mission missions\sp\equipment.VR -DonePattern 'MPS\|DONE'` |
| Testing Zone checks | `.\run_sp.ps1 -Build <folder> -Part tz -Mission ..\..\addons\mission\ACM_TestZone.VR -Overlay missions\sp\testzone` |
| Multiplayer | `.\run_mp.ps1 -Build <folder> -Part a -Mission missions\mp\sked.VR -Helper -LimitMin 12` |
| Late joiner | the same with `-Mission missions\mp\late_joiner.VR -Helper -Rejoin` |
| Read a multiplayer run | `python analyse\smoke.py <run folder>` |
| Build a signed release | `python build.py` (`--test` quick and unsigned, `--check` only checks) |
| Compare two PBOs | `python pbodiff.py old.pbo new.pbo` |
| Install a release | `python install.py --rel <release folder>` shows the changes, add `--install` to do it |

`<folder>` is `M:\ACME-build\.hemttout\release` after `python build.py`, or `...\build` after `python build.py --test`.
Never run `hemtt` in the repository itself: it writes to `.hemttout`, which is the mod the Arma launcher loads.

**Multiplayer missions:** `sked`, `talon`, `carrier`, `equipment`, `hoist` (needs `-ExtraMods` for the Hatchet H-60),
`multi_medic`, `release_clamps`, `late_joiner`, `seat_points`, `tubing` (`-NoWatch -JoinPattern 'TPM\| join'
-DonePattern 'TPM\| DONE'`).

**Single-player missions:** `settings` (moves every addon option: `-DonePattern 'SET\|DONE'`), `equipment`, `tubing`, `config_audit`, `runtime_check` (both end with `ACMEPASS\|DONE`),
`sked_surface.mehland` (needs the Mehland terrain), `testzone` (blocks laid over the Testing Zone).

## Rules learned the hard way

- One heavy program at a time: Arma, `hemtt` or Blender. Two `hemtt` runs in one folder pack raw models without errors.
- A copy of a build needs `addons`, `keys`, `mod.cpp` and both logo files, or Arma stops at a message box.
- A player unit cannot be walked by script. Use an AI unit created on the client, so it is local there, and `doMove` it.
- Measure client frame rate, server objects and network traffic for every feature that runs per frame.
