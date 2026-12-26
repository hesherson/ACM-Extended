/* B452: how much of a new opioid dose the naloxone given shortly before holds back.
   [casualty, medication class] -> share of the dose that is lost, 0 to ACME_naloxone_blockShare (0.75)

   Naloxone only took away the opioid given before it: a dose given a moment later worked in full. The share is whole
   right after the naloxone and fades evenly to nothing over ACM's own time for naloxone, which its record carries (six
   minutes), or over ACME_naloxone_blockSeconds where a mission sets that. Not over the time the body needs to clear it:
   that is hours (a half-life of two), and kept every opioid weak for the rest of a mission.
   It is taken once, when the dose is given: nothing is kept and nothing is sent. */
params ["_patient", "_class"];
if (getText (configFile >> "ACM_Medication" >> "Medications" >> _class >> "medicationType") != "Opioid") exitWith {0};
private _now = [true] call ACME_fnc_clinicalClock;
private _window = missionNamespace getVariable ["ACME_naloxone_blockSeconds", -1];
private _left = 0;
{
    // a record: [class, given at, .., ACM's time in the body, .. (12) strength]
    if ((_x param [0, ""]) == "Naloxone") then {
        private _time = ([_window, _x param [3, 360]] select (_window <= 0)) max 1;
        _left = _left + ((_x param [12, 1]) * linearConversion [0, _time, _now - (_x param [1, _now]), 1, 0, true]);
    };
} forEach (_patient getVariable ["ace_medical_medications", []]);
if (_left <= 0) exitWith {0};
(_left min 1) * (((missionNamespace getVariable ["ACME_naloxone_blockShare", 0.75]) max 0) min 1)
