// ACME torso zones (dev only): forget all torso places and the side ledger (full heal / clinical reset).
params [["_p", objNull, [objNull]]];
if (isNull _p) exitWith {};
_p setVariable ["ACME_tz_hits", nil, true];
_p setVariable ["ACME_tz_pleura", nil, true];
_p setVariable ["ACME_tz_cur", []];
_p setVariable ["ACME_tz_part", []];
