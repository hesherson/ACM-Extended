// Network publication delta. Floating-point noise below this threshold is treated as unchanged.
ACME_net_epsilon = 0.005;

// B204: the full Extended circulation HashMap is large (~90 fields). Owner-local simulation remains 4 Hz,
// while remote/JIP snapshots are capped to this cadence unless a coarse critical-state signature changes.
// Ten seconds (B451: two before): only his owner counts with this map. The machine that loses him sends it once more
// (fn_ownerInit.sqf), so the next one goes on from where he was.
ACME_circ_stateNetInterval = 10.0;

// B204: TBI owner-local integration stays 4 Hz; remote full-state snapshots are capped here.
ACME_tbi_stateNetInterval = 1.0;

// B451: what of a running drip only the casualty's owner counts with (the drug still to act) goes out this often.
// A push, and the end of one, go out at once.
ACME_medicationDriveNetInterval = 10.0;

// B451: and the list of drugs in his blood while a drip runs (ACM_core_fnc_sendMedications). A push, the start and the end
// of a drip go out at once.
ACME_medicationListNetInterval = 10.0;
