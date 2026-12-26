// Which blocks run. All of them in one run take about 16 minutes, so run one block at a time:
// start run_mp.ps1 with -Part loda, lodb or lodc and the server takes the block from that name (init.sqf).
// With any other -Part this list is used.
//   "A"  wounded only: 0, 5, 15, 30 casualties, then heal, kill, delete (about 5 min)
//   "B"  full treatment: 0, 5, 15, 30 casualties, then heal, kill, delete (about 7 min)
//   "C"  wounded only: 15 casualties owned by the server, then the same 15 owned by a player (about 4 min)
["A", "B", "C"]
