/*
 * Phase 22 subsystem initialization: Vehicle-motion minigame shake and flight-chill tunables.
 *
 * Behavior-preserving extraction from ACME_fnc_postInit. Runtime event/PFH ownership
 * remains outside this helper and the call stays at the original initialization point.
 */

// flight physiology. how a moving vehicle shakes the minigames is all settings (ACME_motion_*, XEH_settings.hpp).
ACME_motion_force = 0;  // TEST: 1 = cruise hum, 2 = hard bank. works on foot.
ACME_flightChill_enable = true;  // airflow and altitude cool the casualty, straight into the lethal triad.
ACME_flightChill_rotorC = 4;  // deg c from rotor downwash alone, sitting on the deck
ACME_flightChill_windMaxC = 14;  // deg c from forward airspeed at the top of the curve
ACME_flightChill_hpmkFactor = 0.15;  // an HPMK cuts the chill to 15% of what it would be
