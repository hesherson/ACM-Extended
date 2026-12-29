"""Run the LifePak sample, Tempus vitals and manual pulse code against one SQF-VM patient."""
import re

import pytest

from test_historical_cardiac_execution import C, ROOT, code, function, pulse_setup
from test_menu_death_lifecycle import execute


def monitors():
    # Exercise the production rate calculations, including the number sent to the medical menu.
    handle = (C / 'fnc_handleAED.sqf').read_text()
    sample = handle.split('if (_padsStatus) then {', 1)[1].split('if ([_patient] call FUNC(AED_IsSilent))', 1)[0]
    source = function('rhythmNative', extended=True) + function('rhythmGet', extended=True)
    source += function('ekgSampleState') + function('getEKGSample')
    source += function('getEKGHeartRate') + function('updateEKGHeartRate')
    plan = (ROOT / 'addons/acme_tempus/functions/fn_tempusBeatPlan.sqf').read_text()
    source += 'ACME_fnc_tempusBeatPlan = {' + code(plan) + '};'
    source = source.replace('serverTime', 'CBA_missionTime').replace('isMultiplayer', 'true').replace('clientOwner', '7')
    source += 'private _lifePak = {' + code(sample) + '_patient getVariable "ACM_circulation_AED_Pads_Display"};'
    for addon, name in [('acme_tempus', 'tempusVitals'), ('acme_tempusls', 'tempusLsVitals')]:
        text = (ROOT / 'addons' / addon / 'functions' / f'fn_{name}.sqf').read_text()
        source += f'ACME_fnc_{name} = {{' + code(text) + '};'

    # The VM uses namespace objects and a deterministic draw for Arma's triangular random.
    source = re.sub(r'alive \(_\w+ getVariable \["ace_medical_CPR_provider",\s*objNull\]\)', '_compressing', source)
    source = re.sub(r'alive _(?:unit|u)\b', '_patientAlive', source).replace('local _u', '_patientLocal')
    source = re.sub(r'random (\[[^]]+\])', r'(\1 select 1)', source)
    source = source.replace('random 120', '(120 * _draw)')
    source = source.replace('GET_HEART_RATE(_patient)', '(_patient getVariable ["ace_medical_heartRate",80])')
    source = source.replace('VAR_OXYGEN_DEMAND', '"ace_medical_oxygenDemand"')
    for macro, value in [('GET_PAIN_PERCEIVED', '0'), ('GET_WOUND_BLEEDING', '0'), ('IS_BLEEDING', 'false'),
                         ('ACM_TARGETVITALS_HR', '77'), ('ACM_TARGETVITALS_MAXHR', '200'), ('ACM_TARGETVITALS_OXYGEN', '99')]:
        source = source.replace(macro + '(_patient)', value)
    headers = (ROOT / 'addons/main/script_macros.hpp').read_text() + (ROOT / 'include/z/ace/addons/medical_engine/script_macros_medical.hpp').read_text()
    for name in set(re.findall(r'\b(?:ACM_Rhythm_\w+|ACM_ASYSTOLE_BLOODVOLUME|DEFAULT_BLOOD_VOLUME|BLOOD_VOLUME_CLASS_\d_HEMORRHAGE)\b', source)):
        source = source.replace(name, re.search(r'^#define\s+' + name + r'\s+([-\d.]+)', headers, re.M)[1])
    # The PEA driver also uses linearConversion's optional unclamped form.
    return pulse_setup().replace('"_b","_clamp"', '"_b",["_clamp",false]') + '''
        private _compressing=false;
        private _draw=0.25;
        ACME_fnc_setVarNet={_this params ["_obj","_name","_value"]; _obj setVariable [_name,_value];};
        ACM_breathing_fnc_getSpO2={98};
        ACM_breathing_fnc_getEtCO2={35};
    ''' + source + '''
        private _checkAll = {
            params ["_expected"];
            private _shown=call _lifePak;
            private _pro=[_patient,true] call ACME_fnc_tempusVitals;
            private _ls=[_patient,true] call ACME_fnc_tempusLsVitals;
            [_shown == _expected,"LifePak " + str _shown] call _check;
            [(_pro select 1) == _expected,"Tempus Pro " + str _pro] call _check;
            [(_ls select 0) == _expected,"Tempus LS " + str _ls] call _check;
            [(round ([_patient] call ACM_circulation_fnc_getEKGHeartRate)) == _expected,"ECG reader"] call _check;
            CBA_missionTime=CBA_missionTime+6;
        };
    '''


@pytest.mark.parametrize('rhythm,target,actual', [
    (0, 80, 93), (4, 180, 162), (100, 165, 149), (101, 185, 155),
    (102, 210, 188), (103, 80, 94), (104, 190, 145),
])
def test_electrical_rate_follows_live_changes_without_losing_pulse_deficits(rhythm, target, actual):
    execute(monitors() + f'''
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",{rhythm if rhythm < 100 else 0}];
        _patient setVariable ["ACME_rhythm_active",{rhythm if rhythm >= 100 else 0}];
        _patient setVariable ["ACME_rhythm_targetHR",{target}];
        _patient setVariable ["ace_medical_heartRate",{actual}];
        [{actual}] call _checkAll;
        private _pulse=[_patient,"LeftArm"] call ACME_fnc_pulsePerfusionProfile;
        [(_pulse select 1)=={actual} && {{_pulse select 0}},"electrical base"] call _check;
        [((_pulse select 2)<{actual}) isEqualTo {str(rhythm >= 100).lower()},"pulse deficit"] call _check;
        _patient setVariable ["ace_medical_heartRate",{actual - 12.4}];
        _tourniquet=true;
        [{actual - 12}] call _checkAll;
        [(([_patient,"LeftArm"] call ACME_fnc_pulsePerfusionProfile) select 2)==0,"occluded pulse"] call _check;
        [(_patient getVariable "ACME_rhythm_targetHR")=={target},"monitor changed target"] call _check;
    ''')


@pytest.mark.parametrize('device,index', [('tempusVitals', 1), ('tempusLsVitals', 0)])
def test_tempus_alone_samples_arrest_and_shares_one_clock_with_lifepak(device, index):
    execute(monitors() + '''
        _patient setVariable ["ace_medical_inCardiacArrest",true];
        _patient setVariable ["ace_medical_heartRate",0];
        _patient setVariable ["ACME_rhythm_active",104];
        _patient setVariable ["ACME_rhythm_targetHR",190];
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",2];
    ''' + f'''
        private _first=([_patient,true] call ACME_fnc_{device}) select {index};
        [_first==130,"Tempus alone did not sample VF"] call _check;
    ''' + '''
        _draw=0.75;
        [130] call _checkAll;
        CBA_missionTime=CBA_missionTime-4;
        _patientLocal=false;
        [(([_patient,true] call ACME_fnc_tempusVitals) select 1)==130,"viewer sampled VF"] call _check;
        _patientLocal=true;
        CBA_missionTime=CBA_missionTime+4;
        [(([_patient] call ACME_fnc_tempusLsVitals) select 0)==130,"display sampled VF"] call _check;
        [190] call _checkAll;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",3];
        [220] call _checkAll;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",5];
        _patient setVariable ["ACME_peaElectricalHR",81];
        [([_patient] call ACM_circulation_fnc_getEKGHeartRate)==81,"stale PVT carried into PEA"] call _check;
        private _pea=round ([_patient] call ACM_circulation_fnc_updateEKGHeartRate);
        [_pea>=60 && {_pea<=100},"PEA electrical range"] call _check;
        [_pea] call _checkAll;
        [(([_patient,"Head"] call ACME_fnc_pulsePerfusionProfile) select 2)==0,"PEA generated a pulse"] call _check;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",1];
        [0] call _checkAll;
    ''')


def test_torsades_loss_of_pulse_compressions_shock_capture_and_death():
    execute(monitors() + '''
        _patient setVariable ["ACME_rhythm_active",102];
        _patient setVariable ["ACME_rhythm_targetHR",210];
        _patient setVariable ["ace_medical_heartRate",180];
        _patient setVariable ["ACME_rhythm_torsadesPerfusion",0.5];
        [180] call _checkAll;
        private _pulse=[_patient,"Head"] call ACME_fnc_pulsePerfusionProfile;
        [round (_pulse select 2)==88,"torsades deficit"] call _check;
        _patient setVariable ["ACME_rhythm_torsadesNonPerfusing",true];
        _patient setVariable ["ace_medical_inCardiacArrest",true];
        _patient setVariable ["ace_medical_heartRate",0];
        [210] call _checkAll;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",3];
        [210] call _checkAll;
        [(([_patient,"Head"] call ACME_fnc_pulsePerfusionProfile) select 2)==0,"pulseless torsades"] call _check;
        _compressing=true;
        _patient setVariable ["ace_medical_heartRate",107];
        [107] call _checkAll;
        _compressing=false;
        _recentShock=true;
        [0] call _checkAll;
        _recentShock=false;
        _patient setVariable ["acme_tempusls_capture",true];
        _patient setVariable ["ace_medical_heartRate",72];
        [72] call _checkAll;
        _patientAlive=false;
        [0] call _checkAll;
    ''')


@pytest.mark.parametrize('rhythm', [0, 1, 2, 3, 4, 5, 100, 101, 102, 103, 104])
def test_remote_wave_and_debug_read_owner_sample_without_writing_physiology(rhythm):
    debug = (ROOT / 'addons/acm_extended/functions/fn_debugMenuClinical.sqf').read_text()
    line = next(s for s in debug.splitlines() if s.startswith('private _hr = '))
    execute(monitors() + f'''
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",{rhythm if rhythm < 100 else 0}];
        _patient setVariable ["ACME_rhythm_active",{rhythm if rhythm >= 100 else 0}];
        _patient setVariable ["ace_medical_inCardiacArrest",{str(rhythm in [1, 2, 3, 5]).lower()}];
        _patient setVariable ["ace_medical_heartRate",124];
        private _owner=[_patient] call ACM_circulation_fnc_updateEKGHeartRate;
        private _first=+(_patient getVariable "ACME_ECG_sample");
        _patientLocal=false;
        _patient setVariable ["ace_medical_heartRate",55];
        _patient setVariable ["ACM_circulation_CardiacArrest_EKG_HR",-1];
        CBA_missionTime=CBA_missionTime+1;
        {line}
        [_hr==round _owner,"remote debug rate"] call _check;
        [([_patient] call ACM_circulation_fnc_updateEKGHeartRate)==_owner,"remote writer advanced sample"] call _check;
        [(_patient getVariable "ACME_ECG_sample") isEqualTo _first,"packet was mutated"] call _check;
        [(_patient getVariable "ace_medical_heartRate")==55,"vital overwritten"] call _check;
        _patient setVariable ["ACME_clinicalEpoch",23];
        _patient setVariable ["ACME_rhythm_active",0];
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",0];
        [([_patient] call ACM_circulation_fnc_getEKGHeartRate)==55,"packet survived reset"] call _check;
    ''')


def test_throttle_and_expiry_and_transitions():
    execute(monitors() + '''
        private _tick={[_patient] call ACM_circulation_fnc_updateEKGHeartRate};
        private _read={[_patient] call ACM_circulation_fnc_getEKGHeartRate};
        call _tick;
        private _sent=+(_patient getVariable "ACME_ECG_sample");
        CBA_missionTime=CBA_missionTime+0.05;
        _patient setVariable ["ace_medical_heartRate",81];
        call _tick;
        [(_patient getVariable "ACME_ECG_sample") isEqualTo _sent,"flooded a frame"] call _check;
        CBA_missionTime=CBA_missionTime+0.25;
        call _tick;
        _patientLocal=false;
        _patient setVariable ["ace_medical_heartRate",55];
        [(call _read)==81,"small change"] call _check;
        _compressing=true; [(call _read)==55,"CPR"] call _check;
        _compressing=false;
        _patient setVariable ["acme_tempusls_capture",true];
        [(call _read)==55,"capture"] call _check;
        _patient setVariable ["acme_tempusls_capture",false];
        _recentShock=true; [(call _read)==0,"shock"] call _check;
        _recentShock=false;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",1];
        [(call _read)==0,"stale rhythm"] call _check;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",3];
        [([_patient,-999,true] call ACM_circulation_fnc_getEKGHeartRate)==-1,"debug showed a guessed PVT rate"] call _check;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",0];
        CBA_missionTime=CBA_missionTime+6;
        [(call _read)==55,"stale sample"] call _check;
    ''')


def test_tempus_preserves_the_cursor_until_the_owner_sample_arrives():
    path = ROOT / 'addons/acme_tempus/functions/fn_tempusWaveforms.sqf'
    wave = path.read_text()
    gate = code(wave[wave.index('private _cpr ='):wave.index('private _plan =')])
    gate = re.sub(r'alive \(_patient getVariable \["ace_medical_CPR_provider",\s*objNull\]\)', '_compressing', gate)
    execute(monitors() + '''
        private _control=uiNamespace;
        private _now=10; private _column=40; private _count=40; private _ecgOn=true;
        _control setVariable ["ACME_wave_cursor",40];
        private _render={''' + gate + '''
            _control setVariable ["rendered",[_hr,_clock]];
        };
        call {[_patient] call ACM_circulation_fnc_updateEKGHeartRate};
        _patientLocal=false;
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState",2];
        call _render;
        [(_control getVariable "ACME_wave_cursor")==40,"queued fallback VF strip"] call _check;
        _patientLocal=true;
        CBA_missionTime=CBA_missionTime+0.1;
        [_patient] call ACM_circulation_fnc_updateEKGHeartRate;
        _patientLocal=false; _now=10.1;
        call _render;
        private _strip=_control getVariable "rendered";
        [(_control getVariable "ACME_wave_cursor")==80,"failed to resume strip"] call _check;
        [(_strip select 0)==130 && {count (_strip select 1)==4},"wrong rate or clock"] call _check;
    ''')
