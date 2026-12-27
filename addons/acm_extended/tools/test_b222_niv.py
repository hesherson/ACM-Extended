"""B222 NIV route, custody, delivery and stop regressions against real SQF.

Engine objects, inventory transactions and transport are modeled explicitly.
Normal settings/delivery/mask gates/ACK/clear code run, not a second Python model.
These tests are not an Arma client/server session or clinical validation.
"""
import hashlib
import json
import re
import pytest
from test_menu_death_lifecycle import ROOT, execute, read
from test_historical_cardiac_execution import code as clinical_code, setup as clinical_setup
from test_b156_procedure_supplies import primitives
from test_b156_shared_action_gates import setup as gate_setup, ACTIONS
from test_b208_dead_device_interventions import breath_setup, breath_call
from test_historical_procedure_trays import ui_code
from b281_flight_fixture import ground_exposure_setup


def production(name):
    s=read(name)
    s=re.sub(r'objNull,\s*\[objNull\]', 'objNull, [profileNamespace]', s)
    s=re.sub(r'_\w+ isKindOf "CAManBase"','true',s)
    s=s.replace('getPlayerUID _medic','"provider"').replace('getPlayerUID (_origin select 0)','"donor"')
    s=s.replace('getPosASL _patient','[0,0,0]').replace('serverTime','_serverTime')
    # Test strings are ASCII item/interface identifiers.
    s=s.replace('toUpperANSI ', 'toUpper ')
    return primitives(clinical_code(s))


def func(name): return 'ACME_fnc_'+name+'={'+production(name)+'};\n'


def setup():
    return clinical_setup()+'''
        private _serverTime=100;
        ace_common_fnc_isAwake={!((_this select 0) getVariable ["ACE_isUnconscious",false])};
        ACME_fnc_setVarNet={params ["_p","_key","_value"];_p setVariable [_key,_value];};
        ACME_fnc_setVarNetApprox=ACME_fnc_setVarNet;
        private _mapDefault={params ["_map","_args"];_args params ["_key","_default"];
            if (_key in _map) then {_map get _key} else {_default}};
        _patient setVariable ["ACME_resp_neuralRR",18];
        _patient setVariable ["ACM_breathing_RespirationRate",18];
        _patient setVariable ["ACE_isUnconscious",false];
        uiNamespace setVariable ["ACME_vent_target",_patient];
    '''+func('ventPanelOptions')+func('ventCanAttach')+func('ventNivEligible')+func('ventMaskSelected')+func('ventSyncMask')+func('ventEffectiveSettings')+''.join(func(name) for name in (
        # Existing NIV scenarios have no cylinder; resolve genuine room-air
        # delivery without replacing the newly required supply helpers.
        'oxygenTankTypes', 'ventOxygenState', 'ventOxygenFiO2', 'ventOxygenClear',
        'ventOxygenTick', 'ventOxygenUse',
    ))


BLOCKERS={
    'dead':'_patientAlive=false;',
    'unconscious':'_patient setVariable ["ACE_isUnconscious",true];',
    'arrest':'_patient setVariable ["ace_medical_inCardiacArrest",true];',
    'paralyzed':'_patient setVariable ["ACME_roc_paralyzed",true];',
    'no-effort':'_patient setVariable ["ACME_resp_neuralRR",0];',
    'bad-effort':'_patient setVariable ["ACME_resp_neuralRR","unknown"];',
    'recovery':'_patient setVariable ["ACM_airway_RecoveryPosition_State",true];',
    'ett':'_patient setVariable ["ACME_ETT_Inserted",true];',
    'igel':'_patient setVariable ["ACM_airway_AirwayItem_Oral","SGA"];',
    'cric':'_patient setVariable ["ACM_airway_SurgicalAirway_TubeInserted",true];',
    'nrb':'_patient setVariable ["ACME_nrb_on",true];',
}


@pytest.mark.parametrize('blocker',BLOCKERS)
def test_actual_niv_eligibility_rejects_unsuitable_patient(blocker):
    execute(setup()+BLOCKERS[blocker]+'''[!([_patient] call ACME_fnc_ventNivEligible),"ineligible NIV accepted"] call _check;''')


def test_mask_action_is_explicit_and_uses_mask_connector():
    action = ACTIONS['ACME_ConnectNIVVent']['props']
    assert action['displayName'] == 'Connect CPAP Mask'
    assert "'MASK'] call ACME_fnc_ventCanAttach" in action['condition']
    assert "'MASK'] call ACME_fnc_ventConnectPatient" in action['callbackSuccess']
    assert ACTIONS['ACME_VentMaskCPAP']['props']['condition'] == 'false'


def test_mask_route_has_no_stance_or_ai_gate_and_no_added_disposable():
    assert not re.search(r'\b(?:stance|isPlayer|animationState)\b',read('ventNivEligible'))
    a=ACTIONS['ACME_ConnectNIVVent']; assert a['parent']=='ACME_ConnectETVent'
    assert ACTIONS['ACME_ConnectETVent']['props']['items']==[]
    assert ACTIONS['ACME_ConnectETVent']['props']['treatmentTime']==0
    s=(ROOT/'addons/core/overrides/fnc_treatment.sqf').read_text()
    assert 'if !(_classname in ["ACME_ConnectETVent", "ACME_ConnectNIVVent"]) exitWith' in s
    assert '["INVASIVE", "MASK"] select (_classname == "ACME_ConnectNIVVent")' in s
    # (B451: the table is made once; what it answers is checked in test_menu_speed_20261224.py)
    assert '"ACME_ConnectNIVVent", "ACME_ConnectETVent"], ["ventilator", false]]' in read('procedureActionAllowed')


def custody_setup():
    return setup()+'''
        private _near=true;private _allowed=true;private _ticks=0;
        ACME_fnc_ventRecoveryNear={_near};ACME_fnc_procedureAllowed={_allowed};
        ACME_fnc_ventCustodyTick={_ticks=_ticks+1;};
        ACME_fnc_ventDeviceFields={[]};
        missionNamespace setVariable ["ACME_vent_custody",createHashMap];
        missionNamespace setVariable ["ACME_vent_custodyPFH",0];
    '''+func('ventCustodyRequest')+func('ventCustodyAck')+func('ventPatientClear')


CUFFED = '_patient setVariable ["ACE_isUnconscious",true];_patient setVariable ["ACME_ETT_Inserted",true];_patient setVariable ["ACME_ETT_CuffInflated",true];'


@pytest.mark.parametrize('awake', [False, True])
@pytest.mark.parametrize('airway,states,can_attach', [
    ('none', {}, False),
    ('i-gel', {'ACM_airway_AirwayItem_Oral': 'SGA'}, True),
    ('uncuffed ETT', {'ACME_ETT_Inserted': True}, False),
    ('cuff only', {'ACME_ETT_CuffInflated': True}, False),
    ('cuffed ETT', {'ACME_ETT_Inserted': True, 'ACME_ETT_CuffInflated': True}, True),
    ('incomplete surgical', {'ACM_airway_SurgicalAirway_TubeInserted': True}, False),
    ('completed surgical', {'ACM_airway_SurgicalAirway_TubeInserted': True,
                            'ACM_airway_SurgicalAirway_CuffInflated': True,
                            'ACM_airway_SurgicalAirway_State': True}, True),
])
def test_attachment_rule_for_each_airway(awake, airway, states, can_attach):
    values = {'ACE_isUnconscious': not awake, **states}
    patient = ''.join(f'_patient setVariable ["{key}",{json.dumps(value)}];' for key, value in values.items())
    expected = json.dumps(can_attach)
    mask_expected = json.dumps(awake and airway in ('none', 'cuff only'))
    execute(custody_setup() + patient + f'''
        [([_patient,"MASK"] call ACME_fnc_ventCanAttach) isEqualTo {mask_expected},
            "incorrect mask eligibility: {airway}"] call _check;
        ["attach",_medic,_patient,"INVASIVE"] call ACME_fnc_ventCustodyRequest;
        [((_patient getVariable ["ACME_vent_custodyId",""]) != "") isEqualTo {expected},
            "server accepted wrong consciousness/airway combination: {airway}"] call _check;
    ''')


@pytest.mark.parametrize('interface',['MASK','INVASIVE'])
def test_server_ack_installs_exactly_one_stopped_device_with_explicit_physical_interface(interface):
    airway=CUFFED if interface=='INVASIVE' else ''
    execute(custody_setup()+airway+f'["attach",_medic,_patient,"{interface}"] call ACME_fnc_ventCustodyRequest;'+'''
        private _id=_patient getVariable ["ACME_vent_custodyId",""];
        private _records=missionNamespace getVariable ["ACME_vent_custody",createHashMap];
        [count _records==1,"attachment not allocated once"] call _check;
        [!(_patient getVariable ["ACME_vent_onPatient",false]),"attached before inventory ACK"] call _check;
    '''+f'["attach",_medic,_patient,"{interface}"] call ACME_fnc_ventCustodyRequest;'+'''
        [count _records==1,"double click allocated another ventilator"] call _check;
        _patient setVariable ["ACE_isUnconscious",false];
        ["take",_id,_medic,true,[]] call ACME_fnc_ventCustodyAck;
        private _eventCount=count _events;
        ["take",_id,_medic,true,[]] call ACME_fnc_ventCustodyAck;
        [count _events==_eventCount,"duplicate inventory ACK replayed attachment"] call _check;
        [_patient getVariable ["ACME_vent_onPatient",false],"no deployed device after ACK"] call _check;
        [!(_patient getVariable ["ACME_vent_connected",true]),"ACK auto-started ventilation"] call _check;
        [!(_patient getVariable ["ACME_vent_powerOn",true]),"ACK auto-powered ventilation"] call _check;
    '''+f'[(_patient getVariable ["ACME_vent_nivMask",false]) isEqualTo {str(interface=="MASK").lower()},"wrong physical interface"] call _check;'+('''
        [(_patient getVariable ["ACME_vent_iface",""])=="NON INVASIVE","mask marked invasive"] call _check;
        [(_patient getVariable ["ACME_vent_mode",""])=="CPAP PS HF","mask did not select CPAP"] call _check;
        [(_patient getVariable ["ACME_vent_psup",-1])==0,"mask did not start at CPAP without pressure support"] call _check;
        [!(_patient getVariable ["ACME_ETT_Inserted",false]),"mask faked intubation"] call _check;
    ''' if interface=='MASK' else ''))


@pytest.mark.parametrize('blocker',list(BLOCKERS)+['no-permission','out-of-range','disabled','recovering','bad-interface'])
def test_server_revalidates_niv_before_any_inventory_request(blocker):
    b=BLOCKERS.get(blocker,{'no-permission':'_allowed=false;','out-of-range':'_near=false;',
        'disabled':'missionNamespace setVariable ["ACME_sys_vent",false];','recovering':'_patient setVariable ["ACME_vent_recovering",true];','bad-interface':''}.get(blocker,''))
    interface='BAD' if blocker=='bad-interface' else 'MASK'
    execute(custody_setup()+b+f'["attach",_medic,_patient,"{interface}"] call ACME_fnc_ventCustodyRequest;'+'''
        [count (missionNamespace getVariable ["ACME_vent_custody",createHashMap])==0,"invalid attachment reserved device"] call _check;
        [_ticks==0,"invalid attachment requested inventory"] call _check;
    ''')


def test_mask_reservation_refunded_when_spontaneous_breathing_stops():
    execute(custody_setup()+'''
        ["attach",_medic,_patient,"MASK"] call ACME_fnc_ventCustodyRequest;
        private _id=_patient getVariable ["ACME_vent_custodyId",""];
        _patient setVariable ["ACME_resp_neuralRR",0];
        ["take",_id,_medic,true,[]] call ACME_fnc_ventCustodyAck;
        private _record=(missionNamespace getVariable "ACME_vent_custody") get _id;
        [(_record get "phase")=="refund","invalid mask connected after delayed acknowledgement"] call _check;
    ''')


def test_mask_panel_only_offers_cpap_and_noninvasive_interface():
    execute(nav_setup()+'''
        [([_patient,"mode"] call ACME_fnc_ventPanelOptions) isEqualTo ["CPAP PS HF"],"invasive modes offered on mask"] call _check;
        [([_patient,"interface"] call ACME_fnc_ventPanelOptions) isEqualTo ["NON INVASIVE"],"tube offered on mask"] call _check;
    ''')


def test_missing_inventory_ack_releases_reservation():
    execute(custody_setup()+CUFFED+'''
        ["attach",_medic,_patient,"INVASIVE"] call ACME_fnc_ventCustodyRequest;
        private _id=_patient getVariable ["ACME_vent_custodyId",""];
        ["take",_id,_medic,false,[]] call ACME_fnc_ventCustodyAck;
        [count (missionNamespace getVariable ["ACME_vent_custody",createHashMap])==0,"failed stock left custody locked"] call _check;
        [(_patient getVariable ["ACME_vent_custodyId",""])=="","failed stock left patient reservation"] call _check;
        [!(_patient getVariable ["ACME_vent_onPatient",false]),"failed debit granted free ventilator"] call _check;
    ''')


def drive_setup():
    return setup()+ground_exposure_setup()+'''
        private _runtime=[];
        ACME_fnc_clinicalTickDelta={0.25};
        ACME_fnc_ventShuntCommit={};
        ACM_core_fnc_setTargetVitalsState={};ACM_core_fnc_setAceMedicalState={};
        ACM_circulation_fnc_setRuntimeState={};
        ACM_breathing_fnc_setRuntimeState={params ["_p","_changes"];
            _runtime pushBack _this;
            {if ((_x select 0)=="bvmProvider") then {_p setVariable ["ACM_breathing_BVM_provider",_x select 1];};} forEach _changes;
        };
        _patient setVariable ["ACME_vent_onPatient",true];
        _patient setVariable ["ACME_vent_custodyId","device:1"];
        _patient setVariable ["ACME_vent_nivMask",true];
        _patient setVariable ["ACME_vent_mode","CPAP PS HF"];
        _patient setVariable ["ACME_vent_iface","NON INVASIVE"];
        _patient setVariable ["ACME_vent_circuit",true];
        _patient setVariable ["ACME_vent_powerOn",true];
        _patient setVariable ["ACME_vent_configured",true];
        _patient setVariable ["ACME_vent_connected",true];
        _patient setVariable ["ACME_vent_psup",0];
    '''+func('ventOxygenation')+func('ventDriveTick')+func('ventMinuteVolume')+func('ventMVLimits')+func('ventAlarmTick')


@pytest.mark.parametrize('simple',[False,True])
@pytest.mark.parametrize('rr',[4,18,32])
def test_mask_uses_spontaneous_delivery_even_when_global_simple_mode_is_on(simple,rr):
    execute(drive_setup()+f'missionNamespace setVariable ["ACME_vent_simpleMode",{str(simple).lower()}];_patient setVariable ["ACME_resp_neuralRR",{rr}];'+'''
        private _effective=[_patient] call ACME_fnc_ventEffectiveSettings;
        [!(_effective select 0) && {(_effective select 1)=="CPAP PS HF"},"mask became SIMPLE mandatory ventilation"] call _check;
        [_patient] call ACME_fnc_ventDriveTick;
        [_patient getVariable ["ACME_vent_driving",false],"awake mask did not drive"] call _check;
        [(_patient getVariable ["ACME_vent_rrDrive",-2])==-1,"mask pinned a mandatory rate"] call _check;
        [(_patient getVariable ["ACME_vent_mvDelivered",0])>0,"mask produced no exhaled volume"] call _check;
    '''+f'[(_patient getVariable ["ACME_vent_spontRR",-1])=={rr},"delivered rate is not patient effort"] call _check;')


@pytest.mark.parametrize('blocker',['unconscious','arrest','paralyzed','no-effort','recovery','ett','igel','cric','nrb','power-off','circuit-off','no-battery','wrong-mode','wrong-interface'])
def test_active_mask_stops_support_on_unsuitability_or_equipment_loss(blocker):
    b=BLOCKERS.get(blocker,{'power-off':'_patient setVariable ["ACME_vent_powerOn",false];',
        'circuit-off':'_patient setVariable ["ACME_vent_circuit",false];','no-battery':'_patient setVariable ["ACME_vent_battery",0];',
        'wrong-mode':'_patient setVariable ["ACME_vent_mode","SIMV VC PS"];','wrong-interface':'_patient setVariable ["ACME_vent_iface","INVASIVE"];'}.get(blocker,''))
    execute(drive_setup()+'''
        [_patient] call ACME_fnc_ventDriveTick;
        [_patient getVariable ["ACME_vent_driving",false],"fixture never started mask"] call _check;
    '''+b+'''
        [_patient] call ACME_fnc_ventDriveTick;
        [!(_patient getVariable ["ACME_vent_driving",true]),"mask kept supporting invalid patient/circuit"] call _check;
        [(_patient getVariable ["ACME_vent_effectiveRR",-1])==0,"invalid mask retained artificial breaths"] call _check;
        [(_patient getVariable ["ACM_breathing_BVM_provider",objNull]) isEqualTo objNull,"invalid mask kept gas-exchange provider"] call _check;
    ''')


def test_trigger_off_with_pressure_support_never_creates_mandatory_mask_backup():
    execute(drive_setup()+'''
        _patient setVariable ["ACME_vent_psup",10];_patient setVariable ["ACME_vent_trigSensCmH2O",0];
        [_patient] call ACME_fnc_ventDriveTick;
        [(_patient getVariable ["ACME_vent_effectiveRR",-1])==0,"mask backup manufactured breaths"] call _check;
        [(_patient getVariable ["ACME_vent_mvDelivered",-1])==0,"mask backup created ventilation"] call _check;
    ''')


def test_explicit_niv_cpap_selections_override_simple_invasive_delivery():
    execute(drive_setup()+'''
        _patient setVariable ["ACME_vent_nivMask",false];_patient setVariable ["ACME_ETT_Inserted",true];
        missionNamespace setVariable ["ACME_vent_simpleMode",true];
        [_patient] call ACME_fnc_ventDriveTick;
        [!(_patient getVariable ["ACME_vent_driving",false]),"explicit NIV incorrectly delivered invasive breaths"] call _check;
        [_patient getVariable ["ACME_vent_nivMask",false],"explicit NIV pair did not fit the mask"] call _check;
    ''')


@pytest.mark.parametrize('simple',[False,True])
def test_owner_rejects_manual_mask_breath_even_with_stale_ett_flag(simple):
    execute(breath_setup(simple)+'''_patientAlive=true;_patient setVariable ["ACME_vent_nivMask",true];'''+breath_call(simple)+'''
        [count _clinical==0 && {count _events==0},"mask accepted manual rescue breath"] call _check;
        [(_patient getVariable ["ACME_vent_manualRR",0])==0,"mask created manual breath ledger"] call _check;
    ''')


def test_mask_unsuitability_raises_existing_high_priority_circuit_alarm():
    execute(drive_setup()+'''
        _patient setVariable ["ACE_isUnconscious",true];
        [_patient] call ACME_fnc_ventAlarmTick;
        ["CIRCUIT DISCONNECT" in (_patient getVariable ["ACME_vent_alarms",[]]),"invalid mask has no alarm"] call _check;
        [(_patient getVariable ["ACME_vent_alarmPrio",0])==3,"invalid mask alarm not high priority"] call _check;
    ''')


def test_final_clear_removes_physical_mask_and_rejects_stale_other_device():
    execute(drive_setup()+func('ventPatientClear')+'''
        ACME_fnc_ventDeviceFields={[]};
        _patient setVariable ["ACME_vent_custodyId","mask-one"];
        [_patient,"old-device",true] call ACME_fnc_ventPatientClear;
        [_patient getVariable ["ACME_vent_nivMask",false],"old clear removed current mask"] call _check;
        [_patient,"mask-one",true] call ACME_fnc_ventPatientClear;
        [!(_patient getVariable ["ACME_vent_nivMask",true]),"final clear left mask behind"] call _check;
    ''')


def test_physical_mask_is_registered_patient_state_not_carried_device_settings():
    assert '"ACME_vent_nivMask"' in read('clinicalFields')
    assert '"ACME_vent_nivMask"' not in read('ventDeviceFields')
    execute(setup()+'private _fields={'+production('clinicalFields')+'};'+'''
        private _rows=call _fields;
        private _mask=_rows select {(_x select 0)=="ACME_vent_nivMask"};
        [count _mask==1 && {count (_mask select 0)==3},"malformed patient field registration"] call _check;
    ''')


def nav_setup():
    """Real navigation; native sound, display, distance and vehicle reads are fixtures."""
    nav=production('ventPanelNavClick').replace('playSound "ACME_VentClick";', '')
    # Native engine reads follow the captured panel clinician. Keep reach and
    # vehicle state independent so both setup and START enforce the real guard.
    nav=nav.replace('([_viewer,_vTgt] call ACME_fnc_patientInteractionDistance)','_navDistance')
    nav=nav.replace('([_viewer,_vTgt] call ACME_fnc_sameCabin)','(_navViewerVehicle isEqualTo _navPatientVehicle)')
    return drive_setup()+'''
        private _screens=[]; private _hints=[]; private _allowed=true;
        private _navDistance=0;private _navViewerVehicle=objNull;private _navPatientVehicle=objNull;
        private _navPanel=parsingNamespace;
        _navPanel setVariable ["ACME_vent_viewer",_medic];
        uiNamespace setVariable ["ACME_vent_dlg",_navPanel];
        ACME_fnc_procedureAllowed={_allowed};
        ACME_fnc_ventPanelShowScreen={_screens pushBack (_this select 0);};
        ace_common_fnc_displayTextStructured={_hints pushBack _this;};
        uiNamespace setVariable ["ACME_vent_flipped",false];
        uiNamespace setVariable ["ACME_vent_powered",true];
        uiNamespace setVariable ["ACME_vent_screen","connect"];
        uiNamespace setVariable ["ACME_vent_listCount",4];
        uiNamespace setVariable ["ACME_vent_selIdx",0];
        uiNamespace setVariable ["ACME_vent_presetMode",false];
        _patient setVariable ["ACME_vent_onPatient",true];
        _patient setVariable ["ACME_vent_connected",false];
        _patient setVariable ["ACME_vent_configured",false];
    '''+'ACME_fnc_ventPanelNavClick={'+nav+'};'


@pytest.mark.parametrize('simple',[False,True])
def test_real_mask_setup_start_and_stop_with_simple_setting(simple):
    execute(nav_setup()+f'missionNamespace setVariable ["ACME_vent_simpleMode",{str(simple).lower()}];'+'''
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [_patient getVariable ["ACME_vent_configured",false],"mask setup did not configure"] call _check;
        [_patient getVariable ["ACME_vent_connected",false],"mask setup did not start"] call _check;
        [_screens isEqualTo ["live"],"mask setup routed back through invasive wizard"] call _check;
        uiNamespace setVariable ["ACME_vent_screen","menu"];
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [!(_patient getVariable ["ACME_vent_connected",true]),"STOP mask failed"] call _check;
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [_patient getVariable ["ACME_vent_connected",false],"START mask failed"] call _check;
    ''')


@pytest.mark.parametrize('blocker',['unconscious','arrest','paralyzed','no-effort','recovery','ett','nrb'])
def test_real_mask_start_rechecks_patient_after_setup(blocker):
    execute(nav_setup()+BLOCKERS[blocker]+'''
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [!(_patient getVariable ["ACME_vent_connected",false]),"setup bypassed mask eligibility"] call _check;
        _patient setVariable ["ACME_vent_configured",true];
        uiNamespace setVariable ["ACME_vent_screen","menu"];
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [!(_patient getVariable ["ACME_vent_connected",false]),"START bypassed mask eligibility"] call _check;
        [count _hints==2,"rejected START gave no feedback"] call _check;
        _patient setVariable ["ACME_vent_connected",true];
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [!(_patient getVariable ["ACME_vent_connected",true]),"ineligible patient blocked STOP"] call _check;
    ''')


@pytest.mark.parametrize('simple',[False,True])
@pytest.mark.parametrize('screen',['connect','menu'])
@pytest.mark.parametrize('boundary',['provider','range','vehicle'])
def test_real_mask_navigation_rejects_lost_clinician_or_circuit_reach(simple,screen,boundary):
    changed={
        'provider':'ACE_player=_patient;',
        'range':'_navDistance=10;',
        'vehicle':'_navViewerVehicle=missionNamespace;',
    }[boundary]
    execute(nav_setup()+f'''
        missionNamespace setVariable ["ACME_vent_simpleMode",{str(simple).lower()}];
        uiNamespace setVariable ["ACME_vent_screen","{screen}"];
    '''+changed+'''
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        [!(_patient getVariable ["ACME_vent_connected",true]),"invalid clinician/circuit started mask ventilation"] call _check;
        [(_patient getVariable ["ACME_vent_operator",objNull]) isEqualTo objNull,"rejected navigation rebound circuit operator"] call _check;
    '''+('''
        [_screens isEqualTo [] && {_hints isEqualTo []},"stale panel interacted after clinician control changed"] call _check;
    ''' if boundary=='provider' else '''
        [count _hints==1,"circuit reach rejection gave no feedback"] call _check;
    '''))


@pytest.mark.parametrize('change', ['_patient setVariable ["ACME_ETT_Inserted",false];', '_patient setVariable ["ACME_ETT_CuffInflated",false];'])
def test_change_before_inventory_ack_refunds_device_once(change):
    execute(custody_setup()+CUFFED+'''
        ["attach",_medic,_patient,"INVASIVE"] call ACME_fnc_ventCustodyRequest;
        private _id=_patient getVariable ["ACME_vent_custodyId",""];
    '''+change+'''
        ["take",_id,_medic,true,[]] call ACME_fnc_ventCustodyAck;
        private _record=(missionNamespace getVariable ["ACME_vent_custody",createHashMap]) get _id;
        [(_record get "phase")=="refund","device not marked for return"] call _check;
        [!(_patient getVariable ["ACME_vent_onPatient",false]),"attached despite changed airway"] call _check;
        private _count=count _events;
        ["take",_id,_medic,true,[]] call ACME_fnc_ventCustodyAck;
        [count _events==_count,"replayed take triggered another refund"] call _check;
    ''')


def test_nrb_and_physical_cp_ap_mask_cannot_be_stacked():
    execute(setup()+func('nrbAirwayCompatible')+'''
        [[_patient] call ACME_fnc_nrbAirwayCompatible,"fixture should accept NRB without mask"] call _check;
        _patient setVariable ["ACME_vent_nivMask",true];
        [!([_patient] call ACME_fnc_nrbAirwayCompatible),"NRB stacked over physical CPAP mask"] call _check;
    ''')


@pytest.mark.parametrize('mask',[False,True])
def test_real_live_edit_simple_guard_applies_to_invasive_but_not_mask(mask):
    s=production('ventPanelLiveEdit')
    execute(setup()+'ACME_fnc_ventPanelLiveEdit={'+s+'};'+'''
        ACME_fnc_procedureAllowed={true};ACME_fnc_ventPanelRefresh={};
        missionNamespace setVariable ["ACME_vent_simpleMode",true];
        uiNamespace setVariable ["ACME_vent_selIdx",1];
        uiNamespace setVariable ["ACME_vent_editing",true];
        uiNamespace setVariable ["ACME_vent_vt",500];
        _patient setVariable ["ACME_vent_vt",500];
    '''+f'_patient setVariable ["ACME_vent_nivMask",{str(mask).lower()}];'+'''
        [1] call ACME_fnc_ventPanelLiveEdit;
    '''+f'[(_patient getVariable ["ACME_vent_vt",0])=={510 if mask else 500},"wrong Simple editing guard"] call _check;')


def test_debug_renderer_and_geometry_are_byte_identical_to_b221():
    from test_debug_single_overlay import unchanged_since  # EOL-neutral, allows only the B363 theme backing
    assert unchanged_since('addons/acm_extended/functions/fn_debugMenuClinical.sqf','7e6a66401e66e881a009b2bf3f56e33ae9084abf')


def test_build_helper_packages_only_and_never_installs_or_publishes(tmp_path,monkeypatch):
    # The PowerShell helper of each build is gone. A release is `hemtt release --no-archive`, which leaves the PBOs
    # unsigned, then tools/sign_release.py. Installing is a separate tool (tools/qa/install.py).
    import importlib.util
    import subprocess
    import tomllib
    from pathlib import Path
    from historical_source import assert_release_identity
    spec=importlib.util.spec_from_file_location('sign_release',ROOT/'tools/sign_release.py')
    signer=importlib.util.module_from_spec(spec); spec.loader.exec_module(signer)
    release=tmp_path/'repo/.hemttout/release'; name=signer.pinned()['name']
    def put(path,data):
        path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
    for path,data in {
        'addons/ACM_core.pbo':b'core','addons/ACM_acm_extended.pbo':b'extended','mod.cpp':b'mod',
        'addons/ACM_core.pbo.other_key.bisign':b'old signature','keys/other_key.bikey':b'other key',
    }.items(): put(release/path,data)
    put(tmp_path/f'signing/{name}.biprivatekey',b'private'); put(tmp_path/f'signing/{name}.bikey',b'public')
    for tool in ('DSSignFile.exe','DSCheckSignatures.exe'): put(tmp_path/'arma_tools/DSSignFile'/tool,b'')
    put(tmp_path/'game/@mod/addons/ACM_core.pbo',b'installed')
    monkeypatch.setenv('ACME_SIGNING_DIR',str(tmp_path/'signing')); monkeypatch.setenv('ARMA3TOOLS',str(tmp_path/'arma_tools'))
    monkeypatch.delenv('HEMTT',raising=False); monkeypatch.setattr(signer.shutil,'which',lambda tool: None)
    monkeypatch.setattr(signer,'pinned',lambda: {'name':name,'bikey_sha256':hashlib.sha256(b'public').hexdigest()})
    unsigned=[]; programs=[]
    def run(command,**_):  # the two Arma tools; anything else (git, a publisher, a copy) is a failure
        program=Path(command[0]).name; programs.append(program)
        assert program in ('DSSignFile.exe','DSCheckSignatures.exe'), command
        if program=='DSSignFile.exe' and Path(command[2]).name not in unsigned:
            Path(command[2]+f'.{name}.bisign').write_bytes(b'signature')
        return subprocess.CompletedProcess(command,0,'')
    monkeypatch.setattr(signer.subprocess,'run',run)
    tree=lambda: {p.relative_to(tmp_path).as_posix():p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    prefix=release.relative_to(tmp_path).as_posix()+'/'
    outside=lambda files: {p:data for p,data in files.items() if not p.startswith(prefix)}
    before=tree()
    assert signer.sign(release)=={'key':name,'pbos':2,'release':str(release)}
    after=tree()
    assert outside(after)==outside(before)
    assert {p[len(prefix):]:data for p,data in after.items() if p.startswith(prefix)}=={
        'addons/ACM_core.pbo':b'core','addons/ACM_acm_extended.pbo':b'extended','mod.cpp':b'mod',
        f'addons/ACM_core.pbo.{name}.bisign':b'signature',f'addons/ACM_acm_extended.pbo.{name}.bisign':b'signature',
        f'keys/{name}.bikey':b'public'}
    assert programs==['DSSignFile.exe','DSSignFile.exe','DSCheckSignatures.exe']
    unsigned.append('ACM_core.pbo')
    with pytest.raises(signer.SignError,match='Signing failed: ACM_core.pbo'): signer.sign(release)
    (tmp_path/f'signing/{name}.biprivatekey').unlink()
    with pytest.raises(signer.SignError,match='never signed with a new key'): signer.sign(release)
    script=(ROOT/'tools/sign_release.py').read_text()
    for forbidden in ['hemtt publish','git push','PublisherCmd','gmpublish','copytree','install.py']:
        assert forbidden not in script
    # HEMTT itself neither signs nor runs anything after packaging.
    assert tomllib.loads((ROOT/'.hemtt/project.toml').read_text())['hemtt']['release']['sign'] is False
    assert {p.parent.name for p in (ROOT/'.hemtt/hooks').rglob('*') if p.is_file()}=={'pre_build'}
    readme=(ROOT/'README.md').read_text(encoding='utf-8')
    assert 'python tools/qa/build.py' in readme
    # The build helper: a release without an archive, then the permanent key, all in its own folder outside the source.
    helper=(ROOT/'tools/qa/build.py').read_text(encoding='utf-8')
    assert "['release', '--no-archive']" in helper and "subprocess.run(['hemtt', *step, '-t', a.threads], cwd=BUILD)" in helper
    assert "subprocess.run([sys.executable, 'tools/sign_release.py'], cwd=BUILD, check=True)" in helper
    assert helper.count('subprocess.run(')==5 and helper.count('cwd=ROOT')==1  # the only one in the source lists its files
    assert "raise SystemExit(f'the build folder must be outside {ROOT}')" in helper
    for forbidden in ['hemtt publish','git push','PublisherCmd','gmpublish',"'tools/qa/install.py'"]:
        assert forbidden not in helper
    # GitHub runs the strict HEMTT check inside the suite, where the reports about ACE's own files are allowed
    # (test_release_diagnostics.py; tools/test_run_tests.py holds the workflow to it).
    assert '"check", "--error-on-all"' in (ROOT/'addons/acm_extended/tools/test_release_diagnostics.py').read_text(encoding='utf-8')
    assert 'python tools/run_tests.py' in (ROOT/'.github/workflows/checks.yml').read_text(encoding='utf-8')
    assert_release_identity()
