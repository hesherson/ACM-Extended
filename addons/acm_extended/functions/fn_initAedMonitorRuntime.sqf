// AED beat clock. this is one authoritative hr-beep cadence, used both inside and outside the LifePak monitor.
ACME_aedBeatClockEnabled = false;
ACME_aedBeatClockTickSec = 0.25;

if (missionNamespace getVariable ["ACME_aedBeatClockEnabled", false]) then { [{call ACME_fnc_aedBeatClockTick}, ACME_aedBeatClockTickSec, []] call CBA_fnc_addPerFrameHandler; };
