"""B452: "Update from patient" on the TC3 card of the Tempus Pro.

A press asks the game what it knows of the casualty on this monitor: the name, the tourniquets that are on, what was
done and which drugs and fluids were given (the log that BATDOK keeps). The page adds only what its card lacks.
The SQF runs in SQF-VM, the page in node, as in test_b451_tempus_pro_controls.py.
"""
import shutil
import subprocess

import pytest

from test_b451_tempus_pro_controls import HARNESS, PAGE, ran, raw

EXPORT = 'globalThis.X={GAME,'
assert HARNESS.count(EXPORT) == 1
MINE = HARNESS.replace(EXPORT, 'globalThis.X={fillCard,askFill,fillText,fillTime,tqLimb,GAME,')

SETUP = '''
  private _u=missionNamespace;
  ace_common_fnc_getName={"Mil""ler \\ J"};
  _u setVariable ["ace_medical_tourniquets",[0,700,900,0,0,400]];
  private _at=[2035,7,6,14,30,0];
  _u setVariable ["acme_batdok_log",[
    ["r1","treatment","Chest seal",["name","Chest seal","site","Chest","note",""],_at],
    ["r2","treatment","Airway adjunct",["name","Airway adjunct","site","Head","note","Insert NPA"],_at],
    ["r3","treatment","Tourniquet",["name","Tourniquet","site","Left arm","note",""],_at],
    ["r4","treatment","Field dressing",["name","Field dressing","site","Left arm","note",""],[2035,7,6,14,31,0]],
    ["r5","treatment","Pressure dressing",["name","Pressure dressing","site","Chest","note",""],[2035,7,6,14,32,0]],
    ["r6","medication","Morphine 10 mg IM",["name","Morphine","dose","10","unit","mg","route","IM"],_at],
    ["r7","fluid","Whole blood 500 mL IV",["name","Whole blood","volume","500","route","IV"],_at],
    ["r8","event","CPR",["name","CPR","note","","site",""],_at],
    ["r9","treatment","Airway adjunct",["name","Airway adjunct","site","Head","note","Insert i-gel"],_at]
  ]];
  private _text={toString _this};
'''


def fill(code):
    # (the casualty is a namespace here)
    ran(SETUP + code, 'tempusFill', 'tempusUiMessage')


def test_the_game_reads_name_tourniquets_treatments_and_what_was_given():
    assert 'isNull _u' in raw('tempusFill')
    fill('''
      ACME_fnc_tempusFill={''' + raw('tempusFill').replace('isNull _u', 'false').replace('CBA_missionTime', '_time') + '''};
      private _r=[_u] call ACME_fnc_tempusFill;
      _r params ["_name","_tq","_done","_given"];
      [(_name call _text) == "Mil""ler \\ J",_name call _text] call _check;
      // limbs only (a value on the head or the chest is no limb tourniquet), with the seconds they have been on
      [_tq isEqualTo [[2,100],[5,600]],str _tq] call _check;
      // each button once, at the time of the first; a tourniquet has no button, the limbs say it
      [(_done apply {(_x select 0) call _text}) isEqualTo ["seal","npa","dressing","sga"],str (_done apply {(_x select 0) call _text})] call _check;
      [((_done select 2) select 1) isEqualTo [2035,7,6,14,31,0],"time of the first dressing"] call _check;
      [count _given == 2,str count _given] call _check;
      private _m=_given select 0;private _f=_given select 1;
      [((_m select 0) call _text) == "r6" && {(_m select 1) == 0} && {((_m select 2) call _text) == "Morphine"} && {((_m select 3) call _text) == "10"} && {((_m select 4) call _text) == "mg"} && {((_m select 5) call _text) == "IM"} && {(_m select 6) isEqualTo _at},str _m] call _check;
      [(_f select 1) == 1 && {((_f select 2) call _text) == "Whole blood"} && {((_f select 3) call _text) == "500"} && {((_f select 4) call _text) == "mL"} && {((_f select 5) call _text) == "IV"},str _f] call _check;
      // the answer is a list of numbers: a name can hold any sign
      private _s=str _r;
      [(_s find "Mil") < 0 && {(_s find """") < 0},"a text went to the page as text"] call _check;
    ''')


def test_only_the_newest_sixty_given_and_nothing_without_a_casualty():
    fill('''
      ACME_fnc_tempusFill={''' + raw('tempusFill').replace('isNull _u', 'false').replace('CBA_missionTime', '_time') + '''};
      private _log=[];
      for "_i" from 1 to 75 do {_log pushBack [format ["r%1",_i],"medication","x",["name","Ketamine","dose","50","unit","mg","route","IV"],_at];};
      _u setVariable ["acme_batdok_log",_log];
      private _given=([_u] call ACME_fnc_tempusFill) select 3;
      [count _given == 60 && {(((_given select 0) select 0) call _text) == "r16"} && {(((_given select 59) select 0) call _text) == "r75"},str count _given] call _check;
      _u setVariable ["acme_batdok_log",nil];_u setVariable ["ace_medical_tourniquets",nil];
    ''')
    assert 'if (isNull _u) exitWith {[[], [], [], []]};' in raw('tempusFill')


def test_a_press_is_answered_on_the_screen_in_use_only():
    fill('''
      ACME_fnc_tempusFill={[[65],[[3,5]],[],[]]};
      _o setVariable ["acme_tempus_pat",_u];
      _c setVariable ["acme_tempus_mode","dialog"];_c setVariable ["acme_tempus_obj",_o];
      [_c,false,"TP|fill"] call ACME_fnc_tempusUiMessage;
      [_messages isEqualTo [["ExecJS","tp.fill([[65],[[3,5]],[],[]])"]],str _messages] call _check;
      _c setVariable ["acme_tempus_mode","mirror"];
      [_c,false,"TP|fill"] call ACME_fnc_tempusUiMessage;
      [count _messages == 1,"a screen in the world asked"] call _check;
    ''')
    assert 'isNull _o' in raw('tempusUiMessage')


def node(script):
    exe = shutil.which('node')
    if not exe:
        pytest.skip('node required')
    result = subprocess.run([exe, '-', str(PAGE)], input=MINE + script, capture_output=True, text=True, encoding='utf-8', timeout=60)
    assert result.returncode == 0, (result.stdout + result.stderr)[-3000:]


DATA = r'''
const codes=s=>[...s].map(c=>c.codePointAt(0));
const data=()=>[codes('Miller "J" \\ <b>'),[[2,100],[5,600],[1,5],[9,5]],
 [[codes('seal'),[2035,7,6,14,30,0]],[codes('npa'),[2035,7,6,14,31,0]],[codes('o2'),[2035,7,6,14,31,0]],[codes('nothing'),[2035,7,6,14,31,0]]],
 [[codes('r6'),0,codes('Morphine'),codes('10'),codes('mg'),codes('IM'),[2035,7,6,14,30,0]],[codes('r7'),1,codes('Whole blood'),codes('500'),codes('mL'),codes('IV'),[2035,7,6,14,40,0]]]];
const start=()=>{const m=open();m.tp.mode('dialog');m.tp.clock(2035,7,6,14,32,5,1);return m};
'''


def test_page_adds_what_the_card_lacks():
    node(DATA + r'''
const m=start();const t0=m.mNow();
const[c,n]=m.fillCard(JSON.stringify(m.u2()),data());
assert.equal(n,8);
assert.equal(c.patient.name,'Miller "J" \\ <b>');
same(c.injuries.map(i=>[i.kind,i.side,m.tqLimb(i),i.mechanism]),[['tq','front','left arm','TQ'],['tq','front','right leg','TQ']]);
// on for 100 s and 600 s
same(c.injuries.map(i=>Math.round((t0-i.time)/1000)),[100,600]);
same(c.interventions.map(i=>i.label),['Chest Seal','NPA','O\u2082']);
assert.equal(m.De(c.interventions[0].time),'14:30');
same(c.records.map(r=>[r.id,r.kind,r.name,r.dose,r.unit,r.route]),[['gr6','drug','Morphine','10','mg','IM'],['gr7','fluid','Whole blood','500','mL','IV']]);
// a time after now is now (the clock of the log can not be ahead of the monitor)
assert.equal(c.records[1].time,t0);assert.equal(m.De(c.records[0].time),'14:30');
// the card is still a card
same(m.O2(JSON.stringify(c)).records.length,2);same(m.O2(JSON.stringify(c)).injuries.length,2);
''')


def test_page_a_second_press_adds_nothing_and_what_the_medic_wrote_stays():
    node(DATA + r'''
const m=start();
const[c]=m.fillCard(JSON.stringify(m.u2()),data());
const[d,n]=m.fillCard(JSON.stringify(c),data());
assert.equal(n,0);same(d,c);
// the medic's own name, his mark on the back of the same arm and his pressed button stay, and are not doubled
const own=m.u2();own.patient.name='Doe';own.injuries=[{id:'a',side:'back',kind:'tq',mechanism:'TQ',x:30,y:34,time:m.mNow()}];
own.interventions=[{id:'b',label:'Chest Seal',time:m.mNow()-5000}];own.notes='keep';
const[e,k]=m.fillCard(JSON.stringify(own),data());
assert.equal(e.patient.name,'Doe');assert.equal(e.notes,'keep');
same(e.injuries.map(i=>[i.side,m.tqLimb(i)]),[['back','left arm'],['front','right leg']]);
same(e.interventions.map(i=>[i.id.length>0,i.label]),[[true,'Chest Seal'],[true,'NPA'],[true,'O\u2082']]);
assert.equal(e.interventions[0].id,'b');assert.equal(k,5);
''')


def test_page_the_button_asks_the_game_and_says_what_came():
    node(DATA + r'''
const m=start();
m.askFill();assert.equal(m.GAME.flash,'No casualty connected');assert(!m.out.includes('TP|fill'));
m.tp.casualty('2:1');m.askFill();assert(m.out.includes('TP|fill'));
m.tp.fill(data());assert.equal(m.GAME.flash,'Patient record updated (8 new)');
const card=m.O2(m.Q4().tc3CardJSON);assert.equal(card.patient.name,'Miller "J" \\ <b>');assert.equal(card.records.length,2);
m.tp.fill(data());assert.equal(m.GAME.flash,'Nothing new from patient');
same(m.O2(m.Q4().tc3CardJSON),card);
''')
    page = PAGE.read_text(encoding='utf-8')
    assert page.count('className:"tc3-new tc3-fill",onClick:askFill,children:"Update from patient"') == 1


def test_page_whatever_comes_in_does_no_harm():
    node(DATA + r'''
const m=start();const empty=JSON.stringify(m.u2());
for(const bad of[null,undefined,'x',7,{},[],[null,null,null,null],['name',[['a']],[[1]],[[1,2,3]]],[[1e9,-5,0.5],[[2,'x'],[2,-9]],[[[110,112,97]]],[[[114],0,[],[],[],[],[]]]]]){
 const[c,n]=m.fillCard(empty,bad);assert(Number.isInteger(n));same(m.O2(JSON.stringify(c)),c)}
// control signs and half signs are dropped, a long text is cut
assert.equal(m.fillText([65,10,9,66,0,55357,67]),'ABC');assert.equal(m.fillText(Array(500).fill(65)).length,60);
// a tourniquet without a time is on since now; the same limb twice is one mark
const[c,n]=m.fillCard(empty,[[],[[2,'x'],[2,-9]],[],[]]);assert.equal(n,1);assert.equal(c.injuries[0].time,m.mNow());
// a card that is no card becomes an empty one, as everywhere on the page
same(m.fillCard('x',[[],[],[],[]]),[m.u2(),0]);
''')


def test_a_long_record_is_not_cut_on_its_way_to_the_page():
    part = raw('tempusUiMessage').split('case "fill": {', 1)[1].split('case "send"', 1)[0]
    # format cuts what it returns at about 8 kB; the larger pushes to the page are joined with + as well (fn_tempusPush.sqf)
    assert '"tp.fill(" + str (' in part and "format [" not in part
    # sixty records with long names pass that size, and all of them arrive
    fill('''
      private _long=[];for "_i" from 1 to 60 do {_long pushBack [[72,121,112,101,114,116,111,110,105,99,32,115,97,108,105,110,101,32,50,51,46,52,37,32,105,110,32,119,97,116,101,114],[1,2,3,4,5,6],[49,48,48],[109,76],[73,86]];};
      ACME_fnc_tempusFill={[[65],[],[],_long]};
      _o setVariable ["acme_tempus_pat",_u];
      _c setVariable ["acme_tempus_mode","dialog"];_c setVariable ["acme_tempus_obj",_o];
      [_c,false,"TP|fill"] call ACME_fnc_tempusUiMessage;
      private _js=(_messages select 0) select 1;
      [count _js > 8191 && {(_js select [0,8]) == "tp.fill("} && {(_js select [(count _js)-3]) == "]])"},str (count _js)] call _check;
    ''')
