// the hang bag availability. it needs a patient with at least one hung iv bag, in ACM_circulation_IV_Bags, and a
// medic who is on foot and not already holding a bag up, because you raise an existing bag for gravity flow.
// the ACE condition args are [_medic, _patient, _bodyPart].
params ["_medic", "_patient"];
if (isNull _patient || {isNull _medic}) exitWith { false };
if !(missionNamespace getVariable ["ACME_sys_hang", true]) exitWith { false };
if (_medic getVariable ["ACME_hang_Active", false]) exitWith { false };
// The in-progress native launcher rechecks availability while Raising; its
// own saved weapons are valid. A leftover record outside that episode is not.
if (!(_medic getVariable ["ACME_hang_Raising", false])
    && {(_medic getVariable ["ACME_hang_savedWeaponSlots", []]) isNotEqualTo []
        || {(_medic getVariable ["ACME_hang_weaponRestoreCargo", [[], []]]) isNotEqualTo [[], []]}
        || {(_medic getVariable ["ACME_hang_weaponRestoreCargoAnomaly", false]) isNotEqualTo false}}) exitWith {false};
if (!isNull objectParent _medic) exitWith { false };
// (nor with a litter, a casualty or anything else he moves in his hands)
if (!isNil "acme_sked_fnc_holding" && {[_medic, "moves"] call acme_sked_fnc_holding}) exitWith { false };
// (nor during care that needs both: it would come down again at once, fn_hangBagTick.sqf)
if ([_medic] call ACME_fnc_bothHandsCare) exitWith { false };

// The patient has one elevated bag workspace. Do not let a second provider enter the prep sequence while a live
// active holder owns it. Stale reservations from an ended/dead holder are ignored and replaced at commit time.
private _holder = _patient getVariable ["ACME_hang_Medic", objNull];
if (!isNull _holder && {!(_holder isEqualTo _medic)}
    && {alive _holder} && {_holder getVariable ["ACME_hang_Active", false]}) exitWith { false };

// B395: a bag hung on an IV stand is already up (fn_ivStandServer.sqf). B433: only that limb's; a bag on another
// limb can still be raised, which is how it gets to "Hang IV Bag" on the stand (fn_ivStandHangHeld.sqf).
private _onStand = _patient getVariable ["ACME_hang_StandParts", []];

private _ivBags = _patient getVariable ["ACM_circulation_IV_Bags", createHashMap];
if !(_ivBags isEqualType createHashMap) exitWith { false };
((keys _ivBags) findIf {
    private _rows = _ivBags get _x;
    !((toLowerANSI _x) in _onStand) && {_rows isEqualType []} && {count _rows > 0}
}) > -1
