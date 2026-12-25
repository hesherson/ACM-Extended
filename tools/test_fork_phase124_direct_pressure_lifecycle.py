#!/usr/bin/env python3
"""Phase 124: direct pressure coexists with menu/treatment actions and teardown is idempotent."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'addons/acm_extended/functions'
torso=(F/'fn_directPressureTorso.sqf').read_text()
tick=(F/'fn_directPressureTick.sqf').read_text()
pose=(F/'fn_directPressurePose.sqf').read_text()
busy=(F/'fn_directPressurePoseBusy.sqf').read_text()
stop=(F/'fn_directPressureStop.sqf').read_text()
start=(F/'fn_directPressureStart.sqf').read_text()
cfg=(ROOT/'addons/acm_extended/config.cpp').read_text()
assert 'call ACM_core_fnc_setContinuousActionActive' not in torso
assert 'call ACM_core_fnc_setContinuousActionActive' not in stop
assert '[true, _medic, false] call ACME_fnc_directPressureStop' in tick
assert '[false, _medic, false] call ACME_fnc_directPressureStop' in tick
assert 'if ([_medic, _patient] call ACME_fnc_directPressurePoseBusy) exitWith {' in pose
assert '[_medic] call ACME_fnc_directPressurePoseRetire;' in pose
assert pose.index('call ACME_fnc_directPressurePoseBusy') < pose.index('call ACME_fnc_directPressurePoseEnter')
assert 'ACME_treatmentPreflightActive' in busy and 'ace_medical_treatment_endInAnim' in busy
# (the medic's own maneuver: one shared question since v1.4.1.2)
assert 'call ACME_fnc_providerManeuver' in busy
assert 'ACM_core_ContinuousAction_Active' in (F/'fn_providerManeuver.sqf').read_text()
from current_source_contracts import _has
# Explicit delayed cleanup retains its provider; only an omitted actor resolves
# the currently controlled unit. Never silently replace an explicit old actor.
assert _has(stop, 'params [["_silent", false, [false]], ["_medic", objNull, [objNull]]];')
assert _has(stop, 'if (isNull _medic) then {_medic = call ACME_fnc_controlledProvider;};')
assert _has(stop, 'if (isNull _medic || {!local _medic}) exitWith {};')
assert stop.index('call ACME_fnc_controlledProvider;') < stop.index('if (isNull _medic || {!local _medic})') < stop.index('private _wasActive')
assert 'if !(_medic getVariable ["ACME_DP_Active", false]) exitWith' not in stop
for token in ['ACME_DP_Patient','ACME_DP_Part','ACME_DP_PFH','ACME_DP_KeyIDs',
              'ACME_DP_ClaimPending','ACME_DP_ClaimToken','ACME_DP_ClaimEpoch']:
    assert token in stop
# Patient-side TorsoMedic/LimbMedic markers are no longer provider-local teardown state.
# Atomic owner-side claim release clears those only when this exact token still owns the site.
assert '"directPressureClaim"' in stop and '"release"' in stop
assert 'ACME_DP_TorsoMedic' not in stop and 'ACME_DP_LimbMedic' not in stop
assert '[true, _medic] call ACME_fnc_directPressureStop' in start
assert '"directPressureClaim"' in start and 'ACME_DP_ClaimPending' in start
assert 'class ACME_StopDirectPressure: CheckPulse' in cfg
stop_action=cfg[cfg.index('class ACME_StopDirectPressure'):cfg.index('class ACME_AssessPupils')]
assert "ACME_DP_Active" in stop_action and "ACME_DP_Patient" in stop_action
assert '[false, _medic] call ACME_fnc_directPressureStop' in stop_action
print('PASS phase124: direct pressure has explicit stop/coexistence and idempotent medic-scoped cleanup')
