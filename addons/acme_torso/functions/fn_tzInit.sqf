// ACME torso zones (dev only): event wiring. Runs once per machine.
if (!isNil "ACME_tz_initDone") exitWith {};
ACME_tz_initDone = true;
if (isNil "ACME_tz_enabled") then {ACME_tz_enabled = true;};

// The shooter's machine sends the exact point of impact to the machine that owns the casualty.
["ACME_tz_hitPart", {_this call ACME_fnc_tzHitPartRecv}] call CBA_fnc_addEventHandler;

if (hasInterface) then {
    // Medical menu: split the torso into its zones and name the wound sites under "Body".
    ["ace_medical_gui_updateBodyImage", {_this call ACME_fnc_tzBodyImage}] call CBA_fnc_addEventHandler;
    ["ace_medical_gui_updateInjuryListWounds", {_this call ACME_fnc_tzInjuryList}] call CBA_fnc_addEventHandler;
};
