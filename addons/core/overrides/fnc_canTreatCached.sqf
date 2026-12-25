// an override of ace_medical_treatment_fnc_cantreatcached.
// when a casualty is fully wrapped in an HPMK, only head-part treatments stay available. the pupil check, the
// response, the airway adjuncts, the BVM and BVM with o2, the non-rebreather and managing head injuries are all
// head-selection, plus "Unwrap HPMK" and the responsiveness check. everything on the body and limbs is gated off,
// so the menu grays or hides it. once unwrapped, the gate clears and everything returns.
// Menu visibility, immediate clicks and delayed treatment starts share this live policy. Living patients use
// native canTreat after the HPMK/procedure gates; corpses retain the same config and native access checks.
// The historical ACE function name is retained, but no answer lives longer than the frame it was given in.
params [["_caller", objNull], ["_target", objNull], ["_bodyPart", ""], ["_className", ""]];
if (_className == "") exitWith {false};

// A menu asks for every body part in one frame. What does not depend on the part is looked at once
// (fnc_treatmentMemo.sqf): a treatment that is refused for one part goes no further for the others.
// (The first line is what treatmentMemo looks at too; without the call the refused parts cost half.)
private _memo = missionNamespace getVariable ["ACM_core_treatmentMemo", [-1]];
if ((_memo select 0) != diag_frameNo || {(_memo select 1) isNotEqualTo _caller} || {(_memo select 2) isNotEqualTo _target}) then {
    _memo = [_caller, _target] call ACM_core_fnc_treatmentMemo;
};
private _admitted = (_memo select 3) getOrDefault [_className, 0];
if (_admitted isEqualTo 0) then {
    _admitted = call {
        if !([_caller, _className] call ACME_fnc_procedureActionAllowed) exitWith {false};

        // An HPMK is a down-casualty treatment. Manual prone is still fully mobile, so Prep/Wrap are unavailable unless
        // the casualty is medically unconscious or explicitly in ACM's lying state. The callbacks repeat this guard to
        // close the progress-bar race where a casualty becomes mobile after the menu was built.
        if (
            _className in ["ACME_PrepHPMK", "ACME_WrapHPMK"]
            && {!isNull _target}
            && {alive _target}
            && {!(_target getVariable ["ACE_isUnconscious", false])}
            && {
                private _hpmkLyingState = _target getVariable ["ACM_core_Lying_State", false];
                if (_hpmkLyingState isEqualType true) then {!_hpmkLyingState} else {_hpmkLyingState <= 0}
            }
        ) exitWith {false};

        // A live CPR lease (even while compressions are paused) owns the exposed
        // chest. No new HPMK prep/wrap can cover that workspace, including if the
        // menu was opened before CPR began.
        if (_className in ["ACME_PrepHPMK", "ACME_WrapHPMK"]
            && {!isNull _target} && {_target isEqualType objNull}
            && {!isNull (_target getVariable ["ACM_circulation_CPR_Medic", objNull])
                || {!isNull (_target getVariable ["ace_medical_CPR_provider", objNull])}}) exitWith {false};

        true
    };
    (_memo select 3) set [_className, _admitted];
};
if (!_admitted) exitWith {false};

private _state = _target getVariable ["ACME_hpmk_state", ""];
private _part = toLower _bodyPart;
private _hpmkActions = ["CheckResponse", "ACME_UnwrapHPMK", "ACME_ExposeChestHPMK", "ACME_CoverChestHPMK"];

// B190: partially exposed HPMK is genuine chest access. CPR is a Body action even if the exposed overlay/menu
// leaves a stale selection context behind. Re-evaluate the exact ACE CPR treatment against the canonical Body
// selection. Fully wrapped HPMK never enters this branch and remains blocked below.
if (_state == "exposed" && {!isNull _target} && {(toLowerANSI _className) == "cpr"}) then {
    _bodyPart = "body";
    _part = "body";
};

// fully wrapped: only head-part care, plus the HPMK actions, stays available.
// B409 ("recovery position and semi fowler's cannot be done if the patient is in an HPMK ... a small short and
// concise dialog of why", 2026-11-28): the recovery position row stays in the list as well. Choosing it starts
// nothing and says why (fnc_treatment.sqf), as Elevate Head, a head row, does.
if (
    _state == "wrapped"
    && {!isNull _target}
    && {_part != "head"}
    && {!(_className in _hpmkActions)}
    && {(toLowerANSI _className) != "recoveryposition"}
) exitWith { false };

// partially exposed: the head, the chest, meaning body, and the left arm are open, plus the HPMK actions. the right
// arm and both legs stay locked, because they are still wrapped. the ACE selection names are head, body, leftarm,
// rightarm, leftleg and rightleg.
if (
    _state == "exposed"
    && {!isNull _target}
    && {!(_part in ["head", "body", "leftarm"])}
    && {!(_className in _hpmkActions)}
) exitWith { false };

// A corpse is a valid treatment target. Keep provider/context checks here, then use ACE's actual config
// conditions and generic skill, item, location, self-treatment and underwater rules for both life states.
// Historical corpse exception tables duplicated those rules and could show actions their callbacks refused.
if ((_memo select 11) isEqualTo 0 && {!isNull _target} && {!alive _target}) then {
    private _sameVehicle = !isNull objectParent _caller && {objectParent _caller isEqualTo objectParent _target};
    private _exceptions = [["isNotInside", "isNotSwimming", "isNotInZeus"], ["isNotSwimming", "isNotInZeus"]] select _sameVehicle;
    private _zeus = _caller isEqualTo player && {!isNull findDisplay 312};
    private _allowed = !isNull _caller && {alive _caller}
        && {!(_caller getVariable ["ACE_isUnconscious", false])}
        && {[_caller, _target, _exceptions] call ace_common_fnc_canInteractWith}
        && {_zeus || {_sameVehicle || {([_caller, _target] call ACME_fnc_patientInteractionDistance) <= ace_medical_gui_maxDistance}}};
    _memo set [11, _allowed];
};
if ((_memo select 11) isEqualTo false) exitWith {false};

[_caller, _target, toLowerANSI _bodyPart, _className] call ace_medical_treatment_fnc_canTreat
