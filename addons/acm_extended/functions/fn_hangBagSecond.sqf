/* B430: a second bag goes up in the provider's other hand ("hold two bags up, one per hand, with tubing drawn for
 * each", 2026-12-09). Only beside a bag that is already up with the arm hold (standing or crouching), and only for
 * the same casualty: the casualty's owner has given this provider the one elevated-bag claim for them, and its
 * gravity boost already covers every line of that casualty, so the second bag needs no claim of its own. What it
 * adds is the bag in the other hand, its drip set and its tube to its own site, on this machine and on the others.
 * The first bag keeps the ACME_hang_* state; this one keeps ACME_hang2_* and is taken down alone by
 * fn_hangBagSecondDrop.sqf (its line pulled out, its bag empty) or with the first by fn_hangBagStop.sqf.
 * _line: [access site, IV (true) or IO, bag id], as fn_hangBagStart.sqf takes it.
 * _checkOnly: change nothing, only say whether it can go up.
 * Returns "" when the bag went up (or could), otherwise the reason it cannot, as text for the provider. */
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_bodyPart", "", [""]], ["_line", [], [[]]], ["_checkOnly", false, [false]]];
_bodyPart = toLower _bodyPart;
if (isNull _medic || {isNull _patient} || {!local _medic}) exitWith {"No bag to raise."};
private _refusal = call {
    if !(_medic getVariable ["ACME_hang_Active", false] && {_medic getVariable ["ACME_hang_Claimed", false]}) exitWith {"Raise the first bag before a second."};
    if (_medic getVariable ["ACME_hang2_Active", false]) exitWith {"Both hands are full. Lower a bag first."};
    if !((_medic getVariable ["ACME_hang_Patient", objNull]) isEqualTo _patient) exitWith {"Your other hand holds a bag for another casualty."};
    if (!(_medic getVariable ["ACME_hang_GestureMode", false]) || {(_medic getVariable ["ACME_hang_Pose", ""]) != "gesture"}
        || {stance _medic == "PRONE"} || {!isNull objectParent _medic}) exitWith {"Stand or crouch to hold a second bag."};
    if (_bodyPart in (_patient getVariable ["ACME_hang_StandParts", []])) exitWith {"This bag is hanging on an IV stand."};
    ""
};
if (_refusal != "") exitWith {_refusal};
private _match = [_patient, _bodyPart, _line] call ACME_fnc_ivRunningBag;
if (_match isEqualTo []) exitWith {"No running bag on that line to raise."};
_match params ["_part", "_row"];
_line = [_row param [3, -1], _row param [4, true], _row param [8, ""]];
private _firstLine = _medic getVariable ["ACME_hang_Line", []];
if (((_line select 2) != "" && {(_line select 2) == (_firstLine param [2, ""])})
    || {_part == (_medic getVariable ["ACME_hang_Part", ""]) && {_line isEqualTo _firstLine}}) exitWith {"That bag is already up."};
if (_checkOnly) exitWith {""};

if (dialog) then {closeDialog 0;};
private _left = (_medic getVariable ["ACME_hang_Hand", 0]) == 0;
private _fluidType = [_patient, _part, _line select 0, _row] call ACME_fnc_hangBagFluidType;
([_fluidType, _row param [6, _row select 1]] call ACME_fnc_ivBagAppearance) params ["_bagModelClass", "_bagTexture", "_vol"];
private _override = missionNamespace getVariable ["ACME_hang_bagClass", "ACME_IVBagObject"];
if (_override != "" && {_override != "ACME_IVBagObject"}) then {_bagModelClass = _override;};
if (getText (configFile >> "CfgVehicles" >> _bagModelClass >> "model") == "") exitWith {"No bag to raise."};
private _bag = createSimpleObject [_bagModelClass, [0, 0, 0], true];
if (isNull _bag) exitWith {"No bag to raise."};
if (_bagTexture != "") then {_bag setObjectTexture [0, _bagTexture];};
private _handOffset = missionNamespace getVariable [format ["ACME_hang_handOffset_%1", _vol], [-0.186979, -0.0842273, -0.0190512]];
private _handSel = missionNamespace getVariable ["ACME_hang_handSel", "RightHand"];
private _bagEuler = missionNamespace getVariable ["ACME_hang_bagEuler", [-106.246, 70.3435, 179.392]];
[_bag, _medic, _handOffset, _handSel, _bagEuler, _bagModelClass, _left] call ACME_fnc_hangBagGrip;

// the free arm rises beside the one that holds (the transfusion menu's own crouch is let go first, as the first
// bag does in fn_hangBagActivate.sqf)
[_medic, true] call ACME_fnc_menuPoseStop;
_medic setUnitPos "AUTO";
if ((toLowerANSI animationState _medic) in ["acm_genericcontinuous", "acm_pronecontinuous"]) then {
    ["ace_common_switchMove", [_medic, "AmovPknlMstpSnonWnonDnon"]] call CBA_fnc_globalEvent;
};
if (missionNamespace getVariable ["ACME_interventionAnimations", true]) then {
    private _inTime = missionNamespace getVariable ["ACME_hang_gestureInTime", 1.0];
    [_medic, [_medic, "raise"] call ACME_fnc_hangBagArms] call ACME_fnc_hangBagGesture;
    _medic setVariable ["ACME_hang_GestureAssertAt", CBA_missionTime + _inTime - 0.05];
    _medic setVariable ["ACME_hang_GestureShareAt", CBA_missionTime + _inTime + 0.3];
};
_medic setVariable ["ACME_hang2_Active", true];
_medic setVariable ["ACME_hang2_RaisedAt", CBA_missionTime];
_medic setVariable ["ACME_hang2_Bag", _bag];
_medic setVariable ["ACME_hang2_Part", _part];
_medic setVariable ["ACME_hang2_Line", _line];
_medic setVariable ["ACME_hang2_FluidType", _fluidType];

([_part, _line select 0, _line select 1] call ACME_fnc_ivPatientEndpoint) params ["_bone", "_lineEnd"];
_lineEnd = missionNamespace getVariable [format ["ACME_hang_siteOffset_%1_%2_%3", _part, _line select 0, _line select 1], _lineEnd];
private _anchor = if (_bone == "") then {objNull} else {[_patient, _lineEnd, _bone] call ACME_fnc_ivLineAnchor};
_medic setVariable ["ACME_hang2_LineAnchor", _anchor];
private _bagOut = [_bag, _bagModelClass, _fluidType, _patient, _line select 2, _part, _line] call ACME_fnc_ivDripChamber;
private _bagHelper = [_bag, _bagOut] call ACME_fnc_ivLineAnchor;
if (!isNull _bagHelper) then {
    _bagHelper disableCollisionWith _medic;
    if (!isNull _anchor) then {_bagHelper disableCollisionWith _anchor;};
};
_medic setVariable ["ACME_hang2_BagHelper", _bagHelper];
private _ropeClass = switch (_fluidType) do {
    case "propofol": {"ACME_IVLine_Rope_Propofol"};
    case "blood": {"ACME_IVLine_Rope_Blood"};
    case "plasma": {"ACME_IVLine_Rope_Plasma"};
    default {missionNamespace getVariable ["ACME_hang_ropeClass", "ACME_IVLine_Rope"]};
};
private _rope = objNull;
if ((missionNamespace getVariable ["ACME_hang_useRope", true]) && {!isNull _anchor} && {!isNull _bagHelper}) then {
    _rope = [_anchor, _bagHelper, _bag, _bagOut, missionNamespace getVariable ["ACME_hang_lineLength", 3],
        missionNamespace getVariable ["ACME_hang_lineSagSegs", 24], _ropeClass] call ACME_fnc_ivSetLine;
};
_medic setVariable ["ACME_hang2_Rope", _rope];
if (!isNull _rope) then {_rope setVariable ["ACME_ivLineBinding", [_medic, "ACME_hang2_Rope"]];};

// the other machines build their own copy (fn_hangBagVisualSync.sqf, slot 1), late joiners too. true: whether a
// line is drawn there is that player's own option.
private _deployed = ([_anchor, _bagHelper, _rope] call ACME_fnc_ivLineSpan) select 1;
private _visualData = [_patient, _bagModelClass, _bagTexture, _handOffset, _handSel, _bagEuler, _bone, _lineEnd, _bagOut, _ropeClass, _deployed,
    missionNamespace getVariable ["ACME_hang_lineSagSegs", 24], true, _part, _line, _left];
_medic setVariable ["ACME_hang2_VisualData", _visualData];
private _visualEpoch = (_medic getVariable ["ACME_hang2_VisualEpoch", 0]) + 1;
_medic setVariable ["ACME_hang2_VisualEpoch", _visualEpoch, true];
_medic setVariable ["ACME_hang2_VisualEpisode", [_visualEpoch, true], true];
private _visualJip = format ["ACME_hangVisual2_%1_%2", netId _medic, _visualEpoch];
_medic setVariable ["ACME_hang2_VisualJip", _visualJip];
["ACME_hangBagVisualSync", [_medic, _visualEpoch, "show", _visualData, clientOwner, 1], _visualJip] call CBA_fnc_globalEventJIP;
[_visualJip, _medic] call CBA_fnc_removeGlobalEventJIP;

[format ["Second bag up. IV line: %1 m.", _deployed toFixed 2], 3, _medic] call ace_common_fnc_displayTextStructured;
if (!isNil "ace_medical_treatment_fnc_addToLog") then {
    [_patient, "activity",
        "%1 raised the IV bag (gravity-assisted high flow)",
        "IV bag elevated, gravity high flow, %1",
        [[_medic, false, true] call ace_common_fnc_getName]] call ACME_fnc_medLog;
};
""
