// ACME eFAST (dev only): may this medic scan this casualty's chest with the handheld ultrasound now?
// [_medic, _patient] call ACME_fnc_efastCanScan -> bool. The condition of the treatment action
// ACME_ScanChestUltrasound: ACE asks it every frame the medical menu is open, so it reads variables only (no rays,
// no bones). The item and the training are ACE's own checks (items[], medicRequired).
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]]];

if !(missionNamespace getVariable ["ACME_allowUltrasound", true]) exitWith {false};
if (isNull _medic || {isNull _patient} || {_medic isEqualTo _patient}) exitWith {false};
// one scan at a time on this machine: none running, none being set up, none between the action and its start
if ((missionNamespace getVariable ["ACME_EFAST_on", false]) || {missionNamespace getVariable ["ACME_EFAST_live", false]}
    || {missionNamespace getVariable ["ACME_EFAST_pending", false]}) exitWith {false};
if (isNil "ACME_EFAST_lying") exitWith {false};         // the library did not load: the scan cannot work
if (!alive _medic || {!alive _patient} || {!(_patient isKindOf "CAManBase")}) exitWith {false};
// both on foot; the medic free to be placed at the chest (he is fixed to the casualty for the scan)
if (!isNull objectParent _medic || {!isNull attachedTo _medic}) exitWith {false};
// both arms are the scan's: not while he holds an IV bag up (the bag's own tick, fn_hangBagTick.sqf, puts its arm
// gesture back every 1.5 s and would fight the reach poses for the whole scan), nor while he holds direct pressure
if ([_medic] call ACME_EFAST_handsBusy) exitWith {false};
// the casualty on the ground by himself: in no vehicle, not on a litter, not carried or dragged. (A unit fixed to
// something that is itself fixed plays its animations at twice the speed, and the reach poses are built for a
// casualty on the ground.)
if !([_patient] call ACME_EFAST_casFree) exitWith {false};
// lying: ACE unconscious, or ACM's lying state
if !([_patient] call ACME_EFAST_lying) exitWith {false};
// nobody else scans him (a mark left by a medic who died or left does not count)
private _by = _patient getVariable ["ACME_EFAST_scannedBy", objNull];
isNull _by || {!alive _by} || {_by isEqualTo _medic}
