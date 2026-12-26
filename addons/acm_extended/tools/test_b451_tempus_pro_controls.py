"""Tempus Pro, v1.4.1.2 B451: every key and row leads somewhere, and what the screen shows is what the game has.

The SQF runs in SQF-VM (engine clocks, browser and network calls are the boundary). The page logic runs in node, out of the
page that the game loads: the whole program, only its last line (drawing into the document) is left out.
"""
from pathlib import Path
import json
import re
import shutil
import subprocess

import pytest
from test_menu_death_lifecycle import ROOT, adapt, execute

T = ROOT / 'addons/acme_tempus'
PAGE = T / 'ui/tempus.html'


def raw(name, addon='acme_tempus'):
    return (ROOT / 'addons' / addon / 'functions' / f'fn_{name}.sqf').read_text(encoding='utf-8')


def sqf(name):
    s = raw(name)
    s = s.replace('CBA_missionTime', '_time').replace('serverTime', '_clock')
    # VM has no linearConversion; the perfusion index is a straight line of the live systolic pressure.
    s = s.replace('linearConversion [60, 120, _sys, 4, 60, true]', '((4 + (_sys - 60) * 56 / 60) max 4) min 60')
    s = s.replace('_c ctrlWebBrowserAction [', '_messages pushBack [')
    # adapt() renames the display variable; the name of the screen mode is a text.
    return adapt(s).replace('"_dialog"', '"dialog"')


def ran(code, *names):
    execute('''
      private _time=1000;private _clock=5000;private _messages=[];
      private _o=missionNamespace;private _c=uiNamespace;
      private _st={params ["_mode",["_min",3]];_o setVariable ["acme_tempus_st",format ["{""nibpMode"":""%1"",""nibpInterval"":%2,""gain"":10}",_mode,_min]];};
    ''' + ''.join('ACME_fnc_%s={%s};' % (n, sqf(n)) for n in names) + code)


# ------------------------------------------------------------------ automatic pressures, taken by the game

NIBP = '''
  _o setVariable ["acme_tempus_sensors",[true,true,true,true,true]];
  _o setVariable ["acme_tempus_pw",[true,100,true]];
  _o setVariable ["acme_tempus_nibp",-1];_o setVariable ["acme_tempus_nibpStop",-1];_o setVariable ["acme_tempus_bp",[]];
  _o setVariable ["acme_tempus_nibpPlan",[-1,-1,true]];
  _o setVariable ["ACME_eq_nibpRequest",-1];
  private _asked={[_o] call ACME_fnc_tempusNibpAuto;(_o getVariable ["ACME_eq_nibpRequest",-1]) == _time};
'''


def test_automatic_pressure_starts_and_keeps_its_interval():
    ran(NIBP + '''
      ["Auto",5] call _st;
      [call _asked,"first automatic pressure did not start"] call _check;
      _o setVariable ["acme_tempus_nibpPlan",[1000,1030,true]];
      _time=1299;[!(call _asked),"started before the 5 minutes were over"] call _check;
      _time=1300;[call _asked,"did not start after 5 minutes"] call _check;
      // one that a medic took by hand moves the next one on
      _o setVariable ["acme_tempus_nibp",1500];_time=1700;[!(call _asked),"ignored the pressure taken by hand"] call _check;
      _time=1800;[call _asked,"did not go on after the pressure taken by hand"] call _check;
      // a stop is a pause of one interval
      _o setVariable ["acme_tempus_nibpStop",1810];_time=2100;[!(call _asked),"started again at once after a stop"] call _check;
      _time=2110;[call _asked,"did not go on after the stop"] call _check;
    ''', 'tempusNibpAuto')


def test_rapid_cuff_rests_the_arm_for_30_seconds():
    ran(NIBP + '''
      ["Rapid Cuff"] call _st;
      [call _asked,"rapid cuff did not start"] call _check;
      _o setVariable ["acme_tempus_bp",[120,80,1040,_patient]];_o setVariable ["acme_tempus_nibpPlan",[1000,1040,true]];
      _time=1069;[!(call _asked),"no rest between two cycles"] call _check;
      _time=1070;[call _asked,"rapid cuff did not go on"] call _check;
    ''', 'tempusNibpAuto')


@pytest.mark.parametrize('case', [
    '["Manual"] call _st;',
    '_o setVariable ["acme_tempus_st",""];',
    # a note on the card that a player typed: its quotes are escaped in the text
    r'''_o setVariable ["acme_tempus_st","{""tc3CardJSON"":""{\\""notes\\"":\\""\\\\\\""nibpMode\\\\\\"":\\\\\\""Auto\\\\\\""\\""}""}"];''',
    '["Auto"] call _st;_o setVariable ["acme_tempus_sensors",[true,true,false,true,true]];',
    '["Auto"] call _st;_o setVariable ["acme_tempus_pw",[false,100,true]];',
    '["Auto"] call _st;_o setVariable ["acme_tempus_pw",[true,940,false]];',
    '["Auto"] call _st;_o setVariable ["acme_tempus_nibpPlan",[990,1020,false]];',
], ids=['manual', 'no-state', 'typed-text', 'no-cuff', 'off', 'still-starting', 'cycle-running'])
def test_no_automatic_pressure(case):
    ran(NIBP + case + '[!(call _asked),"a pressure started"] call _check;', 'tempusNibpAuto')


def test_the_feed_starts_automatic_pressures_with_no_screen_open():
    ran(FEED + '''
      ["Auto",3] call _st;
      private _calls=0;
      [0] call _tickFeed;
      [(_o getVariable ["ACME_eq_nibpRequest",-1]) == 1000,"no request"] call _check;
      [!((_o getVariable "acme_tempus_nibpPlan") select 2),"the cycle did not start in the same tick"] call _check;
      _time=1060;[0] call _tickFeed;
      private _bp=_o getVariable ["acme_tempus_bp",[]];
      [count _bp == 4 && {(_bp select 0) == 118} && {(_bp select 3) isEqualTo _patient},"no reading at the end of the cycle"] call _check;
    ''', 'tempusNibpAuto', 'tempusTrend', 'tempusHemoglobin')


# ------------------------------------------------------------------ the feed: one casualty, his trend

def feed_source():
    s = raw('tempusFeed').replace('local _u', '_patientLocal').replace('_u distance _o', '1').replace('clientOwner', '7')
    s = s.replace('[_o, _u] remoteExecCall ["ACME_fnc_tempusFeed", _u]', '_routes pushBack [_o,_u]').replace('CBA_missionTime', '_time')
    return adapt(s)


FEED = '''
  private _patientLocal=true;private _callbacks=[];private _routes=[];
  _o setVariable ["acme_tempus_pat",_patient];_o setVariable ["acme_tempus_pw",[true,100,true]];
  _o setVariable ["acme_tempus_sensors",[true,true,true,true,true]];
  CBA_fnc_addPerFrameHandler={_callbacks pushBack _this;count _callbacks-1};
  CBA_fnc_removePerFrameHandler={};
  ACME_fnc_tempusVitals={[90,92,0,118,76,97,16,38,36.6]};
  ACME_fnc_tempusFeed={''' + feed_source() + '''};
  private _tickFeed={params ["_index"];[(_callbacks select _index) select 2,_index] call ((_callbacks select _index) select 0);};
  [_o,_patient] call ACME_fnc_tempusFeed;
'''


def test_a_new_casualty_does_not_inherit_trend_and_shocks():
    ran(FEED + '''
      _o setVariable ["acme_tempus_lsShocks",[[4000,150,true]]];
      [0] call _tickFeed;
      private _t=_o getVariable "acme_tempus_trend";
      [(_t select 0) isEqualTo _patient && {count (_t select 1) == 1},"no first row"] call _check;
      [(_o getVariable ["acme_tempus_hb",-1]) > 14,"no hemoglobin"] call _check;
      // the same casualty again (another machine owns him now): everything stays
      _o setVariable ["acme_tempus_feeding",[]];[_o,_patient] call ACME_fnc_tempusFeed;
      [count ((_o getVariable "acme_tempus_trend") select 1) == 1,"the trend was lost"] call _check;
      [count (_o getVariable ["acme_tempus_lsShocks",[]]) == 1,"the shocks were lost"] call _check;
      _o setVariable ["acme_tempus_pat",_medic];[_o,_medic] call ACME_fnc_tempusFeed;
      [(_o getVariable "acme_tempus_trend") isEqualTo [_medic,[]],"kept the trend of the last casualty"] call _check;
      [isNil {_o getVariable "acme_tempus_lsShocks"},"kept the shocks of the last casualty"] call _check;
    ''', 'tempusNibpAuto', 'tempusTrend', 'tempusHemoglobin')


def test_a_new_casualty_does_not_inherit_a_running_cuff_cycle():
    ran(FEED + '''
      _o setVariable ["acme_tempus_nibp",999];[0] call _tickFeed;
      [!((_o getVariable "acme_tempus_nibpPlan") select 2),"no cycle"] call _check;
      _o setVariable ["acme_tempus_pat",_medic];[_o,_medic] call ACME_fnc_tempusFeed;
      // (SQF-VM keeps a removed variable as nil)
      _o setVariable ["acme_tempus_hb",-1];
      _time=1003;[1] call _tickFeed;_time=1060;[1] call _tickFeed;
      [(_o getVariable ["acme_tempus_bp",[]]) isEqualTo [],"a pressure that nobody started"] call _check;
      _o setVariable ["acme_tempus_nibp",1060];[1] call _tickFeed;_time=1120;[1] call _tickFeed;
      [((_o getVariable ["acme_tempus_bp",[0,0,0,0]]) select 3) isEqualTo _medic,"his own cycle"] call _check;
    ''', 'tempusTrend', 'tempusHemoglobin', 'tempusNibpAuto')


def test_trend_rows():
    ran('''
      private _v=[90,92,0,118,76,97,16,38,36.64];
      private _row={params ["_s"];_o setVariable ["acme_tempus_sensors",_s];[_o,_patient,_v] call ACME_fnc_tempusTrend;
        private _r=(_o getVariable ["acme_tempus_trend",[_patient,[]]]) select 1;if (_r isEqualTo []) then {[]} else {_r select (count _r - 1)}};
      _o setVariable ["acme_tempus_trend",[_patient,[]]];_o setVariable ["acme_tempus_bp",[]];
      [([[false,false,false,false,false]] call _row) isEqualTo [],"a row without a sensor"] call _check;
      [([[true,true,true,true,true]] call _row) isEqualTo [1000,92,-1,-1,97,16,38,36.6],"first row"] call _check;
      _time=1059;_o setVariable ["acme_tempus_bp",[121,79,1050,_patient]];
      [([[true,true,true,true,true]] call _row) select 0 == 1000,"more than one row a minute"] call _check;
      _time=1060;[([[false,true,true,false,false]] call _row) isEqualTo [1060,90,121,79,97,-1,-1,-1],"pulse and cuff only"] call _check;
      _time=1120;[([[false,false,true,true,true]] call _row) isEqualTo [1120,-1,-1,-1,-1,16,38,36.6],"an old pressure was repeated"] call _check;
      // a cycle that failed, and one of another casualty, are no pressure
      _time=1180;_o setVariable ["acme_tempus_bp",[-1,-1,1170,_patient]];[([[true,false,true,false,false]] call _row) select 2 == -1,"failed cycle"] call _check;
      _time=1240;_o setVariable ["acme_tempus_bp",[121,79,1230,_medic]];[([[true,false,true,false,false]] call _row) select 2 == -1,"pressure of another casualty"] call _check;
      for "_i" from 1 to 70 do {_time=1240+_i*60;[[true,false,false,false,false]] call _row;};
      private _r=(_o getVariable "acme_tempus_trend") select 1;
      [count _r == 60 && {((_r select 59) select 0) == 5440} && {((_r select 0) select 0) == 1900},"more than an hour is kept"] call _check;
    ''', 'tempusTrend')


def test_hemoglobin_follows_the_dilution_and_writes_nothing():
    ran('''
      private _u=_patient;private _hb={[_u] call ACME_fnc_tempusHemoglobin};
      _u setVariable ["ACM_circulation_Blood_Volume",6];_u setVariable ["ACM_circulation_Saline_Volume",0];_u setVariable ["ACM_circulation_Plasma_Volume",0];
      [call _hb == 14.5,"normal"] call _check;
      _u setVariable ["ACM_circulation_Blood_Volume",3.5];[call _hb == 14.5,"bleeding alone changed it"] call _check;
      _u setVariable ["ACM_circulation_Saline_Volume",1];[call _hb == 11.3,"saline did not thin it"] call _check;
      _u setVariable ["ACME_do2_dilution",[1,1,1000]];_time=2200;[call _hb == 12.7,"saline did not leave the vessels"] call _check;
      [(_u getVariable "ACME_do2_dilution") isEqualTo [1,1,1000],"it wrote the dilution"] call _check;
      // a cleared one is no dilution yet, not an error in every tick
      _u setVariable ["ACME_do2_dilution",[]];[call _hb == 11.3,"a cleared dilution"] call _check;
    ''', 'tempusHemoglobin')


# ------------------------------------------------------------------ what a screen is told

PUSH = '''
  _c setVariable ["acme_tempus_ready",true];_c setVariable ["acme_tempus_mode","dialog"];
  _o setVariable ["acme_tempus_pat",_patient];_o setVariable ["acme_tempus_pw",[true,900,false]];
  _o setVariable ["acme_tempus_v",[90,92,0,120,80,97,16,38,37]];_o setVariable ["acme_tempus_sensors",[true,true,true,true,true]];
  _o setVariable ["acme_tempus_st","{""gain"":10}"];_o setVariable ["acme_tempus_hist","[1]"];
  _o setVariable ["acme_tempus_hb",12.4];_o setVariable ["acme_tempus_bp",[118,76,950,_patient]];
  _o setVariable ["acme_tempus_trend",[_patient,[[940,90,-1,-1,97,16,38,37]]]];
  _o setVariable ["acme_tempus_lsShocks",[[4920,150,true]]];
  ACME_fnc_tempusWaveforms={};ACME_fnc_tempusClock={if (_this param [1,false]) then {_messages pushBack ["ExecJS","tp.clock()"]}};BIS_fnc_netId={["2:99","2:14"] select ((_this select 0) isEqualTo _patient)};
  private _said={params ["_text"];(_messages apply {_x select 1}) findIf {(_x find _text) == 0}};
  private _push={params ["_force"];_messages=[];[_c,_o,_force] call ACME_fnc_tempusPush;};
'''


def test_an_opening_screen_gets_the_card_before_it_can_pick_a_patient():
    ran(PUSH + '''
      [true] call _push;
      private _order=["tp.clock(","tp.load(","tp.hist(","tp.casualty('2:14')","tp.power(","tp.sensors([true","tp.trend([[940","tp.ls([[80,150,true]]","tp.batdok(","tp.lastBp(118,76,50000)","tp.vitals("] apply {[_x] call _said};
      private _sorted=+_order;_sorted sort true;
      [!(-1 in _order),format ["missing: %1",_order]] call _check;
      [_order isEqualTo _sorted,format ["wrong order: %1",_order]] call _check;
      [false] call _push;
      [count _messages == 0 || {count _messages == 1 && {["tp.vitals("] call _said == 0}},format ["repeated: %1",_messages]] call _check;
    ''', 'tempusPush')


def test_every_open_screen_follows_and_a_casualty_change_is_told_first():
    ran(PUSH + '''
      [true] call _push;
      _o setVariable ["acme_tempus_st","{""gain"":20}"];[false] call _push;
      [["tp.load(JSON.stringify({""gain"":20}"] call _said >= 0,"the open screen did not follow the other medic"] call _check;
      [false] call _push;[["tp.load("] call _said == -1,"the state was sent twice"] call _check;
      _o setVariable ["acme_tempus_pat",_medic];_o setVariable ["acme_tempus_bp",[100,60,960,_medic]];[false] call _push;
      private _who=["tp.casualty('2:99')"] call _said;private _bp=["tp.lastBp(100,60"] call _said;
      [_who >= 0 && {_bp > _who},"the pressure came before the casualty"] call _check;
      [["tp.trend([],"] call _said >= 0,"the trend of the last casualty stayed"] call _check;
      // the page forgets what was on the last one, so it hears it again, also when it is the same
      [["tp.sensors([true,true,true,true,true])"] call _said > _who,"a lead that comes off the second casualty gives no warning"] call _check;
    ''', 'tempusPush')


def test_a_cuff_started_or_stopped_by_one_medic_runs_on_every_screen():
    ran(PUSH + '''
      [true] call _push;
      _o setVariable ["acme_tempus_nibp",999];[false] call _push;
      [["tp.nibp(0,1)"] call _said >= 0,"the open screen of the other medic did not follow"] call _check;
      [false] call _push;[["tp.nibp("] call _said == -1,"told twice"] call _check;
      _o setVariable ["acme_tempus_nibpStop",1000];[false] call _push;
      [["tp.nibpStop()"] call _said >= 0,"the open screen went on after the stop"] call _check;
      // a screen in the world starts it 1.5 s later, as before
      _c setVariable ["acme_tempus_mode","mirror"];_time=1001;_o setVariable ["acme_tempus_nibp",1001];[false] call _push;
      [["tp.nibp()"] call _said >= 0,"the screen in the world"] call _check;
      // his own start and stop do not come back to him, and an old one starts nothing
      _c setVariable ["acme_tempus_mode","dialog"];_c setVariable ["acme_tempus_obj",_o];_time=1010;
      [_c,false,"TP|nibp"] call ACME_fnc_tempusUiMessage;[false] call _push;
      [(_o getVariable "acme_tempus_nibp") == 1010 && {["tp.nibp("] call _said == -1},"the own start came back"] call _check;
      [_c,false,"TP|nibpstop"] call ACME_fnc_tempusUiMessage;[false] call _push;
      [(_o getVariable "acme_tempus_nibpStop") == 1010 && {["tp.nibpStop("] call _said == -1},"the own stop came back"] call _check;
      _o setVariable ["acme_tempus_nibp",1011];_time=1030;[false] call _push;[["tp.nibp("] call _said == -1,"an old start"] call _check;
    ''', 'tempusPush', 'tempusUiMessage')


def test_readings_behind_missing_sensors_stay_hidden():
    ran(PUSH + '''
      private _vit={[true] call _push;(_messages select (["tp.vitals("] call _said)) select 1};
      private _t=call _vit;
      [(_t find "sys:120") > 0 && {(_t find "sphb:12.4") > 0} && {(_t find "code:0") > 0} && {(_t find "pi:6") > 0},_t] call _check;
      _o setVariable ["acme_tempus_sensors",[true,false,false,true,true]];_t=call _vit;
      [(_t find "sys:null") > 0 && {(_t find "sphb:null") > 0} && {(_t find "pi:null") > 0} && {(_t find "spo2:null") > 0},_t] call _check;
      // the perfusion index comes from the finger: no cuff needed, and it must not give the pressure away
      _o setVariable ["acme_tempus_sensors",[true,true,false,true,true]];_t=call _vit;
      [(_t find "sys:null") > 0 && {(_t find "pi:6") > 0},_t] call _check;
      _patient setVariable ["ace_medical_CPR_provider",_medic];
      _o setVariable ["acme_tempus_v",[0,170,2,0,0,0,0,10,37]];_t=call _vit;
      [(_t find "code:2") > 0,_t] call _check;
      ACM_circulation_fnc_recentAEDShock={true};_t=call _vit;
      [(_t find "code:-1") > 0,"a rhythm was named right after a shock"] call _check;
      _o setVariable ["acme_tempus_v",[]];_o setVariable ["acme_tempus_pat",objNull];_t=call _vit;
      [(_t find "code:0") > 0 && {(_t find "sphb:null") > 0},_t] call _check;
    '''.replace('_patient setVariable ["ace_medical_CPR_provider",_medic];\n', ''), 'tempusPush')
    assert 'if (alive (_pat getVariable ["ace_medical_CPR_provider", objNull])' in raw('tempusPush')


def test_a_flat_line_is_named_asystole_only_with_the_leads_on():
    ran(PUSH + '''
      private _vit={[true] call _push;(_messages select (["tp.vitals("] call _said)) select 1};
      _o setVariable ["acme_tempus_v",[0,0,0,0,0,-1,0,0,37]];private _t=call _vit;
      [(_t find "code:1})") > 0,_t] call _check;
      _o setVariable ["acme_tempus_sensors",[false,true,true,true,true]];_t=call _vit;
      [(_t find "electricalHR:null") > 0 && {(_t find "code:0") > 0},"no leads, and still a rhythm: " + _t] call _check;
      _o setVariable ["acme_tempus_sensors",[true,true,true,true,true]];
      _o setVariable ["acme_tempus_v",[60,60,0,100,60,97,16,38,37]];_t=call _vit;
      [(_t find "code:0") > 0,"a beating heart was called asystole"] call _check;
      ACM_circulation_fnc_recentAEDShock={true};_o setVariable ["acme_tempus_v",[0,0,0,0,0,-1,0,0,37]];_t=call _vit;
      [(_t find "code:-1") > 0,"a rhythm was named right after a shock"] call _check;
    ''', 'tempusPush')


def test_a_finger_without_a_pulse_gives_no_reading_instead_of_zero():
    # (the VM knows no `alive` for the stand-ins)
    vitals = 'ACME_fnc_tempusVitals={%s};' % sqf('tempusVitals').replace('!alive _u', 'false')
    ran(vitals + '''
      private _sat=94;ACM_breathing_fnc_getSpO2={_sat};ACM_breathing_fnc_getEtCO2={30};ACM_circulation_fnc_getEKGHeartRate={112};
      ACME_fnc_rhythmGet={0};ace_medical_status_fnc_getBloodPressure={[50,74]};
      _patient setVariable ["ace_medical_heartRate",110];_patient setVariable ["ACM_breathing_RespirationRate",20];
      _patient setVariable ["ace_medical_tourniquets",[0,0,0,0,0,0]];_patient setVariable ["ACME_hypo_temp",36];
      private _spo2={([_patient] call ACME_fnc_tempusVitals) select 5};
      [(call _spo2) == 94,"a good reading"] call _check;
      _sat=0;[(call _spo2) == -1,"0 is no reading"] call _check;_sat=94;
      _patient setVariable ["ace_medical_tourniquets",[0,0,1,0,0,0]];[(call _spo2) == 94,"the other arm"] call _check;
      _patient setVariable ["ace_medical_tourniquets",[0,0,0,1,0,0]];[(call _spo2) == -1,"a tourniquet on the arm of the probe"] call _check;
      _patient setVariable ["ace_medical_tourniquets",[0,0,0,0,0,0]];
    ''')
    # nor a pulse rate from that probe: the screen, the trend and the row in the medical menu
    ran(PUSH + '''
      private _vit={[true] call _push;(_messages select (["tp.vitals("] call _said)) select 1};
      _o setVariable ["acme_tempus_v",[110,112,0,74,50,-1,20,30,36]];
      _o setVariable ["acme_tempus_sensors",[false,true,true,true,true]];private _t=call _vit;
      [(_t find "hr:null") > 0 && {(_t find "spo2:null") > 0} && {(_t find "pi:null") > 0},_t] call _check;
      _o setVariable ["acme_tempus_sensors",[true,true,true,true,true]];_t=call _vit;
      [(_t find "electricalHR:112") > 0 && {(_t find "spo2:null") > 0},_t] call _check;
    ''', 'tempusPush')
    ran('''
      _o setVariable ["acme_tempus_trend",[_patient,[]]];_o setVariable ["acme_tempus_bp",[]];_o setVariable ["acme_tempus_sensors",[false,true,false,false,false]];
      [_o,_patient,[110,112,0,74,50,-1,20,30,36]] call ACME_fnc_tempusTrend;
      private _r=(_o getVariable "acme_tempus_trend") select 1;
      [(_r select 0) isEqualTo [1000,-1,-1,-1,-1,-1,-1,-1],str _r] call _check;
    ''', 'tempusTrend')
    assert 'select (_ox && {_spo2 >= 0})' in raw('tempusMenuEntry')


# ------------------------------------------------------------------ what the page says

def test_messages_are_stored_whole_and_only_from_the_screen_in_use():
    ran('''
      private _codes={(toArray _this) joinString "."};private _sent=[];
      ACME_fnc_tempusSend={_sent pushBack (_this select 2);};
      _c setVariable ["acme_tempus_mode","dialog"];_c setVariable ["acme_tempus_obj",_o];
      private _say={[_c,false,_this] call ACME_fnc_tempusUiMessage;};
      ("TP|state|0|2|"+("{""gain"":" call _codes)) call _say;
      [(_o getVariable ["acme_tempus_st",""]) == "","half a state was stored"] call _check;
      // the cards come in between and do not mix with it
      ("TP|hist|0|1|"+("[{""id"":""a""}]" call _codes)) call _say;
      ("TP|state|1|2|"+("20}" call _codes)) call _say;
      [(_o getVariable "acme_tempus_st") == "{""gain"":20}","state"] call _check;
      [(_o getVariable "acme_tempus_hist") == "[{""id"":""a""}]","cards"] call _check;
      [(_c getVariable "acme_tempus_sSt") == "{""gain"":20}" && {(_c getVariable "acme_tempus_sHist") == "[{""id"":""a""}]"},"the own press would come back"] call _check;
      ("TP|send|0|1|"+("card" call _codes)) call _say;[_sent isEqualTo ["card"],"send"] call _check;
      _c setVariable ["acme_tempus_mode","mirror"];
      ("TP|state|0|1|"+("{}" call _codes)) call _say;("TP|hist|0|1|"+("[]" call _codes)) call _say;("TP|send|0|1|"+("x" call _codes)) call _say;
      [(_o getVariable "acme_tempus_st") == "{""gain"":20}" && {count _sent == 1} && {(_o getVariable "acme_tempus_hist") != "[]"},"a screen in the world wrote"] call _check;
    ''', 'tempusUiMessage')


def test_the_last_press_is_stored_before_the_screen_can_close():
    text = raw('tempusUiOnLoad')
    direct = text[text.index('_jsDialogEvent, {'):text.index('OpenDataAsURL')]
    assert 'in ["TP|state", "TP|hist|"]) then {\n\t\t_this call ACME_fnc_tempusUiMessage;' in direct.replace('\r\n', '\n')
    message = raw('tempusUiMessage')
    for case in ('state', 'hist'):
        part = message.split(f'case "{case}": {{', 1)[1].split('\n\tcase ', 1)[0]
        assert 'ExecJS' not in part


def test_send_goes_to_the_server_for_this_casualty_only():
    s = sqf('tempusSend')
    s = s.replace('remoteExecCall ["ACME_fnc_batdokOp", 2]', 'call _server')
    run = '''
      private _ops=[];private _server={_ops pushBack +_this;};ACME_batdok_roster=[];
      ACME_fnc_tempusSend={''' + s + '''};
      _o setVariable ["acme_tempus_pat",_patient];_c setVariable ["acme_tempus_sV",[90,92,0,120,80,97,16,38,37]];
      _o setVariable ["acme_tempus_bp",[118,76,950,_patient]];
      private _tab=toString [9];private _nl=toString [10];
      [_c,_o,"card"+_nl+"Tempus TC3 card"+_tab+"Name Miller"] call ACME_fnc_tempusSend;
      [count _ops == 0,"sent without BATDOK"] call _check;
      ACME_fnc_batdokOp={};
      [_c,_o,"card"+_nl+"Tempus TC3 card"+_tab+"Name Miller"] call ACME_fnc_tempusSend;
      [count _ops == 2,"card and readings"] call _check;
      [((_ops select 0) select 2) isEqualTo ["event","Tempus TC3 card",["note","Name Miller"]],str _ops] call _check;
      [((_ops select 1) select 2) isEqualTo [92,97,16,118,76,37,38,""],str _ops] call _check;
      [ACME_batdok_roster isEqualTo [_patient],"not on the device of the medic"] call _check;
      _ops=[];[_c,_o,"ecg"+_nl+"12 lead ECG"+_tab+"Sinus rhythm"] call ACME_fnc_tempusSend;
      [count _ops == 1,"a 12 lead sends no readings"] call _check;
      _ops=[];_o setVariable ["acme_tempus_pat",objNull];[_c,_o,"card"+_nl+"a"+_tab+"b"] call ACME_fnc_tempusSend;
      [count _ops == 0,"sent without a casualty"] call _check;
    '''
    execute('private _messages=[];private _o=missionNamespace;private _c=uiNamespace;private _time=1000;' + run)


def test_the_clock_is_sent_again_only_when_it_ran_away():
    s = raw('tempusClock').replace('timeMultiplier', '_mult').replace('accTime', '1').replace('dayTime', '_day').replace('diag_tickTime', '_tick')
    s = s.replace('date params', '[2035,7,6,14,33] params').replace('_c ctrlWebBrowserAction [', '_messages pushBack [')
    execute('''private _c=uiNamespace;private _messages=[];private _mult=1;private _day=14.535;private _tick=50;
      ACME_fnc_tempusClock={''' + adapt(s) + '''};
      [_c,true] call ACME_fnc_tempusClock;[count _messages==1,"not sent"] call _check;
      [((_messages select 0) select 1) == "tp.clock(2035,7,6,14,32,6,1)",str _messages] call _check;
      _tick=650;_day=14.535+600/3600;[_c] call ACME_fnc_tempusClock;[count _messages==1,"sent again for nothing"] call _check;
      _day=16;[_c] call ACME_fnc_tempusClock;[count _messages==2,"skipped time not sent"] call _check;
      _mult=10;[_c] call ACME_fnc_tempusClock;[count _messages==3,"faster days not sent"] call _check;
      // over midnight: the seconds of the day start again, the clock did not run away
      _mult=1;_day=23.999;_tick=1000;[_c,true] call ACME_fnc_tempusClock;_tick=1010;_day=0.0018;[_c] call ACME_fnc_tempusClock;[count _messages==4,"midnight"] call _check;
    ''')


def test_the_state_goes_with_the_device_and_away_with_it():
    keys = ('hist', 'trend', 'hb', 'lsShocks', 'bp', 'nibpStop')
    request = re.search(r'forEach (\["_pw".*?\]);', raw('equipmentRequest', 'acme_equipment'))[1]
    for key in keys:
        assert f'"_{key}"' in request
        assert f'"acme_tempus_{key}"' in raw('tempusMove')
        assert f'"acme_tempus_{key}"' in raw('tempusInit')
    assert '"acme_tempus_st"' in raw('tempusInit')


def test_a_lost_monitor_takes_its_card_along_but_a_failed_set_down_does_not():
    body = raw('tempusInit').replace('\r\n', '\n').split('["loadout", {\n', 1)[1].split('\n}] call CBA_fnc_addPlayerEventHandler', 1)[0]
    execute('''
      private _have=0;ACME_fnc_itemCount={_have};
      private _loadout={''' + adapt(body) + '''};
      private _u=_medic;
      private _full={_u setVariable ["acme_tempus_pw",[true,1,true]];_u setVariable ["acme_tempus_st","{}"];_u setVariable ["acme_tempus_hist","[1]"];};
      call _full;_have=1;[_u] call _loadout;
      [(_u getVariable ["acme_tempus_st",""]) == "{}","wiped with the monitor still there"] call _check;
      // taken out for a set down: the server gives it back when the spot does not work
      _have=0;_u setVariable ["ACME_equipmentWorldPending","equipment:1"];[_u] call _loadout;
      [(_u getVariable ["acme_tempus_st",""]) == "{}" && {(_u getVariable ["acme_tempus_hist",""]) == "[1]"},"card lost in a set down"] call _check;
      // his kit is kept aside while he lies on a litter, the monitor with it
      _u setVariable ["ACME_equipmentWorldPending",""];_u setVariable ["acme_sked_gear",[[]]];[_u] call _loadout;
      [(_u getVariable ["acme_tempus_st",""]) == "{}","card lost on a litter"] call _check;
      _u setVariable ["acme_sked_gear",[]];[_u] call _loadout;
      [isNil {_u getVariable "acme_tempus_st"} && {isNil {_u getVariable "acme_tempus_hist"}} && {!((_u getVariable "acme_tempus_pw") select 0)},"the next monitor has the old card"] call _check;
    ''')


def test_new_functions_are_registered_and_have_windows_line_ends():
    config = (T / 'config.cpp').read_text(encoding='utf-8')
    for path in sorted((T / 'functions').glob('fn_*.sqf')):
        name = path.stem[3:]
        assert re.search(rf'class {name}\s*\{{', config), name
    for name in ('tempusClock', 'tempusHemoglobin', 'tempusNibpAuto', 'tempusSend', 'tempusTrend', 'tempusFeed', 'tempusPush',
                 'tempusUiMessage', 'tempusUiOnLoad', 'tempusMove', 'tempusInit'):
        data = (T / f'functions/fn_{name}.sqf').read_bytes()
        assert data.count(b'\n') == data.count(b'\r\n') > 0, name


def test_the_monitor_makes_no_sound():
    # The owner decides about sounds. This device never had one.
    page = PAGE.read_text(encoding='utf-8')
    assert not re.search(r'AudioContext|new Audio\b|<audio|\.wav\b|\.ogg\b|\.wss\b|speechSynthesis', page)
    for path in (T / 'functions').glob('*.sqf'):
        assert not re.search(r'playSound|say2D|say3D|playMusic', path.read_text(encoding='utf-8'), re.I), path.name


# ------------------------------------------------------------------ the keys around the screen

def keys():
    rows = re.findall(r'\["(\w+)", "([^"]+)", \[([-\d., ]+)\]\]', raw('tempusUiOnLoad'))
    return [(k, tip, [float(v) for v in box.split(',')]) for k, tip, box in rows]


def test_every_key_opens_something_and_no_two_share_a_place():
    rows = keys()
    assert {k for k, _, _ in rows} == {'power', 'home', 'send', 'display', 'tc3', 'alarms', 'main', 'previous', 'events', 'snapshot'}
    boxes = [box for _, _, box in rows]
    for i, a in enumerate(boxes):
        assert a[0] < a[2] and a[1] < a[3]
        for b in boxes[i + 1:]:
            # (the two round alarm keys touch at their corners on the picture, as before)
            if rows[i][0] == 'alarms' and rows[boxes.index(b)][0] == 'alarms':
                continue
            assert min(a[2], b[2]) <= max(a[0], b[0]) or min(a[3], b[3]) <= max(a[1], b[1]), (a, b)


# ------------------------------------------------------------------ the page

HARNESS = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const page=fs.readFileSync(process.argv[2],'utf8').replace(/\r\n/g,'\n');
const app=[...page.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).find(s=>s.includes('function Y4('));
const end='(0,o8.createRoot)(document.getElementById("root")).render((0,u.jsx)(Ps,{}));';
assert.equal(app.split(end).length,2);
let now=1e6;const RealDate=Date;
class Clock extends RealDate{constructor(...a){a.length?super(...a):super(Clock.now())}static now(){return 1.9e12+now}}
function open(){
 const out=[],events=[],timers=[],win={innerWidth:640,innerHeight:480,addEventListener(){},removeEventListener(){},devicePixelRatio:1,location:{origin:''}};
 win.dispatchEvent=e=>{events.push(e.type);win.last=e};win.alert=t=>out.push(t);win.window=win.parent=win;
 Object.assign(win,{TP_GAME:1,console,Date:Clock,setTimeout:(f,t)=>timers.push([now+(t||0),f]),clearTimeout:i=>{if(timers[i-1])timers[i-1][1]=null},setInterval(){},clearInterval(){},
  performance:{now:()=>now},CustomEvent:class{constructor(t,o){this.type=t;this.detail=o?.detail}},Event:class{constructor(t){this.type=t}},MessageEvent:class{constructor(t,o){this.type=t;Object.assign(this,o)}},
  crypto:{randomUUID:()=>'id'+Math.random().toString(36).slice(2)}});
 vm.runInContext(app.replace(end,'globalThis.X={GAME,alarmsNow,watchAlarms,shownAlarm,alarmText,inAlarm,U,Q4,er,saveLimit,O2,u2,cardEvents,takeSnapshot,snapLine,De,mNow,clockAt,realAt,ecgReading,ecgRate,T0,r8,P0,z0,isPulse,rateName,cardLine,sendCard,sendEcg,trendValue,trendScale,tqLimb,ALARMAT,AllAlarms,Xn,$2,recordId,trendColumns};'),vm.createContext(win));
 // what React does while it draws: the defaults of the settings are registered
 const d={temperatureUnit:'\xB0F',co2Unit:'mmHg',gain:10,nibpInterval:3,nibpMode:'Manual',alarmDelay:4,tc3CardJSON:JSON.stringify(win.X.u2()),patientHistoryJSON:'[]',hrSource:'ECG',analysis:true};
 for(const k in d)win.X.$2.set(k,d[k]);
 const pass=t=>{now+=t;for(const x of timers)if(x[1]&&x[0]<=now){const f=x[1];x[1]=null;f()}};
 const said=k=>{const b=[],r=[];for(const l of out){const p=l.split('|');if(p[1]!==k)continue;if(p[2]==='0')b.length=0;b.push(p[4].split('.').map(c=>String.fromCharCode(+c)).join(''));if(+p[2]===+p[3]-1)r.push(b.join(''))}return r};
 return{...win.X,tp:win.tp,X:win.X,win,out,events,pass,said};
}
const ok={hr:80,electricalHR:80,rhythm:0,code:0,spo2:97,resp:16,etco2:38,sys:null,dia:null,mean:null,t1:98.4,pi:4,sphb:14};
const same=(a,b)=>assert.deepEqual(JSON.parse(JSON.stringify(a)),b);
'''


def node(script):
    exe = shutil.which('node')
    if not exe:
        pytest.skip('node required')
    result = subprocess.run([exe, '-', str(PAGE)], input=HARNESS + script, capture_output=True, text=True, encoding='utf-8', timeout=60)
    assert result.returncode == 0, (result.stdout + result.stderr)[-3000:]
    return result.stdout


def test_page_every_alarm_waits_for_itself():
    node(r'''
const m=open();m.tp.mode('dialog');m.tp.casualty('2:1');m.tp.sensors([true,true,true,true,true]);
const at=(v,s)=>{for(let i=0;i<s;i++){m.watchAlarms(v);m.pass(1000)}m.watchAlarms(v);return[...m.GAME.alarms]};
same(at(ok,10),[]);
same(at({...ok,spo2:84},3),[]);
// a second one does not start the first again, and both are kept
same(at({...ok,spo2:84,electricalHR:150},1),['spo2-']);
same(at({...ok,spo2:84,electricalHR:150},4),['hr+','spo2-']);
assert(m.inAlarm('hr','pr')&&!m.inAlarm('rr'));
same(at(ok,0),[]);
// a manual pressure below the limit
same(at({...ok,sys:70,dia:45,mean:53},4),['sys-','mean-']);
// no reading is no alarm
same(at({...ok,hr:null,electricalHR:null,spo2:null,resp:null,etco2:null,t1:null},9),[]);
// switched off
m.er({alarms:{ECG:false,'Pulse ox.':true,Capno:true,Resp:true,Temp:true,NIBP:true,P1:true,P2:true,P3:true,P4:true}});
same(at({...ok,electricalHR:150,code:3,spo2:84},6),['spo2-']);
''')


def test_page_names_a_rhythm_only_when_the_monitor_can_read_one():
    node(r'''
const m=open();m.tp.casualty('2:1');m.tp.sensors([true,true,true,true,true]);
for(const[code,want]of[[1,'asys'],[2,'vf'],[3,'vt'],[4,'vt'],[102,'vt']])same(m.alarmsNow({...ok,electricalHR:170,code}),[want]);
// organized rhythms, and compressions or a shock (-1), have only a rate
for(const code of[0,5,100,101,103,104,-1])same(m.alarmsNow({...ok,electricalHR:170,code}),['hr+']);
// leads off: nothing to read
same(m.alarmsNow({...ok,electricalHR:null,code:2}),[]);
m.er({analysis:false});same(m.alarmsNow({...ok,electricalHR:170,code:2}),['hr+']);
assert.equal(m.ecgReading({electricalHR:78,code:0}),'Sinus rhythm');assert.equal(m.ecgReading({electricalHR:50,code:0}),'Sinus bradycardia');
assert.equal(m.ecgReading({electricalHR:170,code:2}),'Ventricular fibrillation');assert.equal(m.ecgRate({electricalHR:170,code:2}),'');
assert.equal(m.ecgReading({electricalHR:110,code:-1}),'Movement, no reading');assert.equal(m.ecgReading({electricalHR:null,code:0}),'No reading');
// a recording from before this version
assert.equal(m.ecgReading({hr:70,rhythm:0}),'Sinus rhythm');
''')


def test_page_no_breaths_only_without_breaths():
    node(r'''
const m=open();m.tp.casualty('2:1');m.tp.sensors([true,true,true,true,true]);
const at=(v,s)=>{for(let i=0;i<s;i++){m.watchAlarms(v);m.pass(1000)}m.watchAlarms(v);return[...m.GAME.alarms]};
// bagged or on a ventilator the game counts those breaths, so there is a rate
same(at({...ok,resp:10},60),[]);
same(at({...ok,resp:0},29),['rr-']);
same(at({...ok,resp:0},1),['apn']);
assert.equal(m.alarmText('apn'),'No breaths');
same(at({...ok,resp:10},0),[]);
m.saveLimit('apnoea',[10]);same(at({...ok,resp:0},10),['apn']);
// it shows every second time, however many others there are
const seen=[0,1,2,3,4,5,6,7].map(t=>m.shownAlarm(['apn','spo2-','hr-'],t));
assert.equal(seen.filter(x=>x==='apn').length,4);assert(seen.includes('spo2-')&&seen.includes('hr-'));
''')


def test_the_game_counts_bagged_and_ventilated_breaths():
    # "No breaths" on the screen stands on this number: a bagged or ventilated casualty must not read 0.
    text = (ROOT / 'addons/acm_extended/functions/fn_respirationRate.sqf').read_text(encoding='utf-8')
    assert 'ACME_vent_effectiveRR' in text and 'bvm' in text.lower()
    assert '"ACM_breathing_RespirationRate"' in raw('tempusVitals')


def test_page_lead_off_only_after_it_was_on():
    node(r'''
const m=open();m.tp.casualty('2:1');m.tp.sensors([true,false,false,false,false]);
same(m.alarmsNow(ok),[]);
m.tp.sensors([false,true,false,false,false]);same(m.alarmsNow({...ok,electricalHR:null}),['ecgoff']);
m.tp.casualty('2:2');same(m.alarmsNow({...ok,electricalHR:null}),[]);
m.tp.casualty('');same(m.alarmsNow({...ok,electricalHR:null}),[]);
''')


def test_page_limits_are_shared_and_kept():
    node(r'''
const a=open(),b=open();a.tp.mode('dialog');b.tp.mode('dialog');
same(a.U('hrLimits'),[50,120]);
a.saveLimit('hrLimits',[60,130]);
const st=a.said('state').pop();b.tp.load(st);
same(b.U('hrLimits'),[60,130]);same(b.U('spo2Limits'),[90,100]);
assert.equal(b.said('state').length,0,'the other medic sent it back');
// a broken or old text changes nothing else
b.tp.load('{"alarmLimits":"{\\"hrLimits\\":[500,1],\\"spcoLimits\\":[1,2]}","beatVolume":40}');same(b.U('hrLimits'),[50,120]);
b.tp.load('not json');b.tp.load('{"temperatureUnit":"\xB0C"}');assert.equal(b.Q4().temperatureUnit,'\xB0C');
''')


def test_page_the_state_leaves_at_once_and_an_unsent_press_survives():
    node(r'''
const m=open();m.tp.mode('dialog');
m.er({temperatureUnit:'\xB0C'});assert.equal(m.said('state').length,1,'the press waited');
m.er({nibpMode:'Auto'});assert.equal(m.said('state').length,2);
// a held stepper: the first at once, the rest together
m.er({gain:20});m.er({gain:40});assert(m.said('state').length<=3);
m.tp.load(JSON.stringify({...JSON.parse(m.said('state')[1]),co2Unit:'kPa',gain:5}));
assert.equal(m.Q4().co2Unit,'kPa');assert.equal(m.Q4().gain,40,'my press was lost');
m.pass(400);const last=JSON.parse(m.said('state').pop());assert.equal(last.gain,40);assert.equal(last.co2Unit,'kPa');assert.equal(last.nibpMode,'Auto');
const n=m.said('state').length;m.pass(2000);assert.equal(m.said('state').length,n);
const w=open();w.tp.mode('mirror');w.er({gain:20});w.pass(1000);assert.equal(w.said('state').length,0,'a screen in the world wrote');
''')


def test_page_earlier_cards_travel_on_their_own():
    node(r'''
const m=open();m.tp.mode('dialog');
const card=n=>{const c=m.u2();c.patient.name=n;return c};
let h='[]';for(let i=0;i<8;i++)h=JSON.stringify(m.r8(h,card('P'+i),{id:'c'+i,startedAt:1000+i,now:2000+i,cas:'2:'+i,ecgRecord:null}));
m.er({patientHistoryJSON:h});
const sent=JSON.parse(m.said('hist').pop());
same(sent.map(x=>x.card.patient.name),['P7','P6','P5','P4','P3']);assert.equal(sent[0].cas,'2:7');
assert(!('patientHistoryJSON' in JSON.parse(m.said('state').pop()||'{}')),'the cards are in the state as well');
const o=open();o.tp.mode('dialog');o.tp.hist(sent);same(JSON.parse(o.Q4().patientHistoryJSON).map(x=>x.id),['c7','c6','c5','c4','c3']);
assert.equal(o.said('hist').length,0,'sent back');
// an empty card is not kept; the clock of the mission may be behind the start of a card
same(m.r8('[]',m.u2(),{id:'e',startedAt:1,now:2}),[]);assert.equal(m.r8('[]',card('x'),{id:'e',startedAt:9000,now:5000}).length,1);
// a very long list stays below what the game stores
const big=card('big');big.notes='n'.repeat(1e3);big.records=Array.from({length:200},(_,i)=>({id:'r'+i,kind:'drug',name:'x'.repeat(90),dose:'1',unit:'mg',route:'IV',time:5}));
let g='[]';for(let i=0;i<4;i++)g=JSON.stringify(m.r8(g,big,{id:'b'+i,startedAt:10+i,now:20+i}));m.er({patientHistoryJSON:g});assert(m.said('hist').pop().length<=4e4);
''')


def test_page_two_open_screens_keep_a_card_once():
    node(r'''
const a=open(),b=open();a.tp.mode('dialog');b.tp.mode('dialog');
const card=a.u2();card.patient.name='Miller';const text=JSON.stringify(card);
// both screens put the card away at the same moment, each by itself
const put=m=>m.r8('[]',m.O2(text),{id:m.recordId('2:1',text),startedAt:5,now:9,cas:'2:1'});
const x=put(a),y=put(b);assert.equal(x.length,1);assert.equal(x[0].id,y[0].id);
same(a.r8(JSON.stringify(y),a.O2(text),{id:x[0].id,startedAt:5,now:12,cas:'2:1'}).map(r=>r.card.patient.name),['Miller']);
assert.notEqual(a.recordId('2:1',text),a.recordId('2:2',text));assert.notEqual(a.recordId('2:1','2:2',''),a.recordId('2:2','2:1',''));
// the page uses it where it does that
assert(app.includes('{id:R||recordId(cardP,k),startedAt:'));assert(app.includes('patientEncounterId:k?k.id:recordId(gm.cas,R,cardP)'));
// with nobody connected, the card stays with the casualty it was written for
assert(app.includes('cardPatient:gm.cas||cardP}))'));assert(app.includes('er({cardPatient:gm.cas||_.cas,'));
''')


def test_page_a_cuff_of_another_medic_is_not_answered():
    node(r'''
const m=open();m.tp.mode('dialog');
m.tp.nibp(0,1);m.pass(1);assert.equal(m.events.pop(),'tempus:nibp');assert.equal(m.win.last.detail,true);
m.tp.nibp(0);m.pass(1);assert.equal(m.win.last.detail,false);
const n=m.events.length;m.tp.nibp();m.pass(1400);assert.equal(m.events.length,n);m.pass(200);assert.equal(m.events.length,n+1);
assert(app.includes('P4.current(q.detail===!0)')&&app.includes('q===!0||window.tp?.nibpStarted?.()'));
// a reading that is newer than the start ends the cycle, an older one does not
assert(app.includes('if(ve.current){if(m2.ago>performance.now()-ve.at)return;A()}'));
''')


def test_page_table_keeps_the_pressures_between_its_columns():
    node(r'''
const m=open(),rows=[];
for(let i=0;i<=20;i++)rows.push({t:i*6e4,v:[80+i,i%7===3?100+i:-1,i%7===3?60+i:-1,97,16,38,37]});
const before=JSON.stringify(rows),five=m.trendColumns(rows,5);
same(five.map(c=>c.t/6e4),[20,15,10,5,0]);
same(five.map(c=>[c.v[1],c.v[2]]),[[117,77],[-1,-1],[110,70],[103,63],[-1,-1]]);
same(five.map(c=>c.v[0]),[100,95,90,85,80]);
assert.equal(JSON.stringify(rows),before,'the readings were changed');assert.equal(m.trendColumns(rows,1).length,21);
''')


def test_page_time_is_the_time_of_the_mission():
    node(r'''
const m=open();m.tp.clock(2035,7,6,14,32,5,1);assert.equal(m.De(m.mNow()),'14:32');
m.pass(60e3);assert.equal(m.De(m.mNow()),'14:33');
m.tp.clock(2035,7,6,20,0,0,10);m.pass(60e3);assert.equal(m.De(m.mNow()),'20:10');
const t=Date.now();const e=m.clockAt(1.9e12+now-30e3);assert.equal(m.De(e),'20:05');assert(Math.abs(m.realAt(e)-(1.9e12+now-30e3))<2);
// 1944 has no time stamp that the page accepts, the same calendar 56 years later has
m.tp.clock(1944,6,6,6,30,0,1);assert.equal(m.De(m.mNow()),'06:30');assert(m.mNow()>0);
''')


def test_page_snapshots_events_and_trend_values():
    node(r'''
const m=open();m.tp.mode('dialog');m.tp.clock(2035,7,6,14,32,5,1);m.tp.casualty('2:1');
m.takeSnapshot({...ok,sys:120,dia:80});
let c=m.O2(m.Q4().tc3CardJSON);assert.equal(c.snapshots.length,1);assert.equal(m.snapLine(c.snapshots[0]),'HR 80  BP 120/80  SpO\u2082 97%  Resp 16  ETCO\u2082 38  T1 98.4\xB0F');
m.takeSnapshot({hr:null,electricalHR:null,spo2:null,resp:null,etco2:null,sys:null,dia:null,t1:null});assert.equal(m.O2(m.Q4().tc3CardJSON).snapshots.length,1);assert.equal(m.GAME.flash,'No readings to save');
for(let i=0;i<40;i++)m.takeSnapshot(ok);assert.equal(m.O2(m.Q4().tc3CardJSON).snapshots.length,30);
m.tp.ls([[90,150,true]]);const e=m.cardEvents(m.u2(),m.GAME.ls);same(e.map(x=>[x.name,x.note,m.De(x.time)]),[['LS shock','150 J sync','14:30']]);
m.tp.trend([[1000,90,120,80,97,16,38,37],[1060,-1,-1,-1,-1,-1,-1,-1]],1060);
const r=m.GAME.rows;assert.equal(r.length,2);assert.equal(Math.round((r[1].t-r[0].t)/1e3),60);
assert.equal(m.trendValue('TEMP',r[0],'\xB0F','mmHg'),98.6);assert.equal(m.trendValue('NIBP',r[0],'\xB0F','mmHg',2),80);assert.equal(m.trendValue('HR',r[1],'\xB0F','mmHg'),null);
assert.equal(m.tqLimb({x:43,y:66,side:'front'}),'right leg');assert.equal(m.tqLimb({x:30,y:34,side:'back'}),'left arm');
// an old card without snapshots, and a broken one
same(m.O2('{"patient":{"name":"A"}}').snapshots,[]);same(m.O2('x').injuries,[]);
''')


def test_page_send_says_what_happened():
    node(r'''
const m=open();m.tp.mode('dialog');m.tp.clock(2035,7,6,14,32,5,1);
m.sendCard();assert.equal(m.GAME.flash,'No receiving device');
m.tp.batdok(true);m.sendCard();assert.equal(m.GAME.flash,'No casualty connected');assert.equal(m.said('send').length,0);
m.tp.casualty('2:1');const c=m.u2();c.patient.name='Mil\tler\nJ';c.urgency='Urgent';c.interventions=[{id:'a',label:'NPA',time:m.mNow()}];c.notes='x\ny';m.er({tc3CardJSON:JSON.stringify(c)});
m.sendCard();assert.equal(m.GAME.flash,'Sent to BATDOK');
assert.equal(m.said('send')[0],'card\nTempus TC3 card\tName Mil ler J; Evac Urgent; NPA 14:32; Notes: x y');
m.sendCard();assert.equal(m.said('send').length,1,'a double press sent twice');m.pass(4000);
m.sendEcg({timestamp:m.mNow(),v:{electricalHR:78,code:0}});assert.equal(m.said('send')[1],'ecg\n12 lead ECG\tRecorded 14:32, Sinus rhythm, Rate 78');
''')


def test_page_pulse_source():
    node(r'''
const m=open();
assert.equal(m.z0({hr:0,electricalHR:80,spo2:0}),80);assert.equal(m.rateName({hr:0,electricalHR:80,spo2:0}),'HR');
m.er({hrSource:'Pulse'});assert.equal(m.z0({hr:0,electricalHR:80,spo2:0}),0);assert.equal(m.rateName({hr:0,electricalHR:80,spo2:0}),'PR');
// without the SpO2 sensor there is no pulse to count
assert.equal(m.z0({hr:80,electricalHR:80,spo2:null}),80);assert.equal(m.rateName({hr:80,electricalHR:80,spo2:null}),'HR');
m.er({hrSource:'ECG'});assert.equal(m.rateName({hr:70,electricalHR:null,spo2:97}),'PR');
''')


def test_page_nothing_that_was_only_for_show():
    page = PAGE.read_text(encoding='utf-8')
    app = page[page.index('function Y4('):]
    for gone in ('Demo Medical Readings', '49%', '49 percent', 'spcoLimits', 'spmetLimits', 'temperature2Limits', 'deltaLimits',
                 'st1Limits', 'qtLimits', 'SpOC', 'PVI', 'ST-II', 'Alarm volume', 'Alarm silence', 'beat volume', 'Pacemaker',
                 'power filter', 'Monitoring filter', 'Waveform snapshot on alarm', '"Print"', '"N2O"', 'Interpretation',
                 '"Summary"', '"08 Dec"', 'Airway Adjunct', '"Centre"'):
        assert gone not in app, gone
    # the 24 h clock of the PC is not shown anywhere: every time on the screen comes from the mission
    # (the one that is left is the page without the game)
    assert not re.search(r'\bDe\(Date\.now\(\)', app.replace('bpTime:Hn?"--:--":De(Date.now())', ''))
    # the page does not time automatic pressures any more, the game does
    assert '"Rapid Cuff"?3e4' not in app


def test_page_is_the_committed_page_with_the_reviewed_edits():
    import importlib.util
    path = Path(__file__).with_name('tempus_page_edits_b451.py')
    spec = importlib.util.spec_from_file_location('tempus_page_edits_b451', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    page = PAGE.read_text(encoding='utf-8')
    assert module.NEW['BLOCK'] in page
    assert module.NEW['STYLE'] in page
    # the released mod leaves out only the .py files of the tools
    assert not [p.name for p in path.parent.glob('tempus_page_*') if p.suffix != '.py']
    assert len(module.PRO_EDITS) == len({start for start, _, _ in module.PRO_EDITS})
