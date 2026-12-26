// A worn armored torso carrier supplies its own handle. Loose webbing can come from either inventory.
params ["_rescuer","_patient"];
if (([_rescuer, "ACME_DragStraps", false] call ACME_fnc_itemCount) > 0
    || {([_patient, "ACME_DragStraps", false] call ACME_fnc_itemCount) > 0}) exitWith {true};
private _vest = vest _patient;
if (_vest == "") exitWith {false};
private _cfg = configFile >> "CfgWeapons" >> _vest;
private _label = toLowerANSI ((_vest + getText (_cfg >> "displayName")) splitString " _-" joinString "");
if ("platecarrier" in _label) exitWith {true};
private _info = _cfg >> "ItemInfo";
if (getNumber (_cfg >> "acmeIntegralDragStraps") > 0 || {getNumber (_info >> "armor") > 0}) exitWith {true};
// Include inherited protection entries for third-party vest variants.
private _zones = configProperties [_info >> "HitpointsProtectionInfo","isClass _x",true];
(_zones findIf {
    getNumber (_x >> "armor") > 0 && {
        toLowerANSI (getText (_x >> "hitpointName")) in ["hitchest","hitdiaphragm","hitabdomen","hitbody"]
        || {toLowerANSI configName _x in ["chest","diaphragm","abdomen","body"]}
    }
}) >= 0
