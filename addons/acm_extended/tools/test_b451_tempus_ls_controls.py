"""The Tempus LS after the B451 audit of its keys: every key does what the screen says, in the page and in the game.

The page runs in node (its own reducer, bridge and therapy script, on a clock of the test), the functions in SQF-VM.
"""
import json
import re
import shutil
import subprocess

import pytest
from test_b307_tempus_lifetimes import charge_setup
from test_b306_tempus_clinical import shock_setup
from test_b317_equipment_workflow import fixture_source
from test_menu_death_lifecycle import ROOT, adapt, execute

LS = ROOT / 'addons/acme_tempusls'
PAGE = LS / 'ui/tempusls.html'


def source(name):
    return (LS / 'functions' / f'fn_{name}.sqf').read_text(encoding='utf-8')


# ------------------------------------------------------------------------------------------------ the page

HARNESS = r'''
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8').replace(/\r\n/g,'\n');
const cut=(a,b)=>{const i=html.indexOf(a);assert(i>=0,a);const j=html.indexOf(b,i);assert(j>i,b);return html.slice(i,j)};
const rules=cut('var Hd=Object.freeze([1,2,3','var oi={viewBox'),bridge=cut('(()=>{const M=globalThis.TLS_GAME===1','</script>'),
      therapy=cut('// Native patient/power lifetimes','</script>');
// One opened screen: the reducer behind the real bridge. The view follows a frame later, as React draws it.
function open(clock){
 let id=0;const timers=new Map(),listeners={},log=[],shown=[];
 const c={TLS_GAME:1,performance:{now:()=>clock.t*1000},document:{querySelectorAll:()=>[],querySelector:()=>null},location:{origin:'x'},
  setTimeout:(fn,ms)=>{timers.set(++id,{fn,due:clock.t+(ms||0)/1000});return id},clearTimeout:k=>timers.delete(k),
  setInterval:(fn,ms)=>{timers.set(++id,{fn,due:clock.t+ms/1000,every:ms/1000});return id},
  CustomEvent:class{constructor(type,o){this.type=type;this.detail=o.detail}},MessageEvent:class{constructor(type,o){this.type=type;Object.assign(this,o)}},
  KeyboardEvent:class{},String,Number,Math,JSON,Array,Object,Set,WeakSet,Map};
 c.window=c;c.globalThis=c;c.parent=c;c.innerWidth=640;c.innerHeight=480;c.alert=m=>log.push(m);
 c.addEventListener=(t,f)=>(listeners[t]??=[]).push(f);c.dispatchEvent=e=>{for(const f of listeners[e.type]||[])f(e)};
 vm.createContext(c);vm.runInContext(rules+';globalThis.lr=lr;globalThis._o=_o;',c);
 let s={...c._o(clock.t),powered:false,message:'',hr:0,pads:false,ecg:false,shockable:false};
 const ui={screen:'home',sel:0,src:'PADS',gain:10,speed:'25',vol:'Mid',bright:'High',metro:false,ratio:'30:2',tactical:false,note:''};
 const act=a=>{s=c.lr(s,{...a,now:clock.t})};
 c.addEventListener('tempusLS:host',e=>{const d=e.detail;if(d.act)act(d.act);if(d.raw)act(d.raw);if(d.ui)Object.assign(ui,d.ui)});
 c.addEventListener('message',e=>{if(e.data.type==='tempusLS:vitals')act({type:'HOST',vitals:e.data.vitals})});
 c.TLS_VIEW={s,ui};
 vm.runInContext(bridge,c);vm.runInContext(therapy,c);
 const page={c,log,act,get s(){return s},ui,state:()=>{let b='',last='';for(const m of log){const p=m.split('|');if(p[1]==='st'){if(+p[2]===0)b='';b+=p[4].split('.').map(x=>String.fromCharCode(+x)).join('');if(+p[2]===+p[3]-1)last=b}}return last},
  sent:()=>log.filter(m=>!m.startsWith('TLS|st|')&&!m.startsWith('TLS|hello')).map(m=>m.slice(4)),clear:()=>{log.length=0},
  frame(){act({type:'TICK'});c.TLS_VIEW={s,ui:{...ui}};for(const [k,t] of [...timers])if(t.due<=clock.t){if(t.every)t.due=clock.t+t.every;else timers.delete(k);t.fn()}}};
 return page}
// The game beside it, as fn_tempusLsPush/Sound/Charge do it: armed only some time after "ready".
function game(clock,o={}){
 const g={v:{hr:73,rhythm:'sinus',pads:true,ecg:true,leads:false,shockable:false,cpr:false,capture:false},session:'2:5:1',lag:.3,charging:-1,charge:-1,armAt:-1,seen:0,...o};
 g.armed=()=>clock.t<=g.charge;
 g.push=p=>{p.c.tls.vitals({...g.v});p.c.tls.therapy(g.session,g.armed()||(g.charging>=0&&clock.t-g.charging<=15),g.armed())};
 g.open=(p,st,age,paced)=>{p.c.tls.mode('dialog');p.c.tls.power(true);p.c.tls.vitals({...g.v});if(st)p.c.tls.load(JSON.parse(st),age,paced);g.push(p)};
 g.listen=p=>{for(;g.seen<p.log.length;g.seen++){const m=p.log[g.seen].split('|');
  if(m[1]==='ev'){if(m[2]==='charge'){g.charge=-1;g.charging=clock.t}if(m[2]==='ready')g.armAt=clock.t+g.lag;if(m[2]==='disarm'||m[2]==='drop')g.charge=g.charging=g.armAt=-1}
  if(m[1]==='shock')g.charge=-1}
  if(g.armAt>=0&&clock.t>=g.armAt){g.armAt=-1;g.charging=-1;g.charge=clock.t+20}};
 return g}
const run=(clock,p,g,seconds,each)=>{const end=clock.t+seconds;let push=0;while(clock.t<end-1e-9){clock.t=Math.round((clock.t+.02)*1000)/1000;p.frame();g.listen(p);if((push+=.02)>=.25){push=0;g.push(p)}if(each)each()}};
const start=o=>{const clock={t:100},p=open(clock),g=game(clock,o);g.open(p,'',0);run(clock,p,g,1);p.clear();g.seen=0;return{clock,p,g,go:(n,e)=>run(clock,p,g,n,e)}};
const charged=o=>{const x=start(o);x.p.act({type:'CHARGE'});x.go(4);assert.equal(x.p.s.phase,'charged');assert.equal(x.p.s.message,'READY TO SHOCK');x.p.clear();x.g.seen=0;return x};
'''


def page(code):
    if not shutil.which('node'):
        pytest.skip('node required')
    result = subprocess.run(['node', '-', str(PAGE)], input=HARNESS + code, capture_output=True, text=True, timeout=60,
                            encoding='utf-8')
    assert result.returncode == 0, result.stderr[-3000:]


def test_a_shock_pressed_right_after_the_charge_waits_for_the_game():
    page(r'''
    const x=start({lag:.9});x.p.act({type:'CHARGE'});let at=null,armed=null;
    x.go(5,()=>{if(armed===null&&x.g.armed())armed=x.clock.t;x.p.c.tls.key('shock');if(at===null&&x.p.s.shocks)at=x.clock.t});
    assert(armed!==null&&at>=armed,'the page shocked before the game was armed');
    assert.equal(x.p.s.shocks,1);assert.equal(x.p.sent().filter(m=>m.startsWith('shock')).length,1);
    ''')


def test_a_charge_that_the_game_never_took_goes_away():
    page(r'''
    const x=start({lag:1e9});x.p.act({type:'CHARGE'});x.go(4);assert.equal(x.p.s.message,'CHARGING');
    x.p.c.tls.key('shock');x.go(.3);assert.equal(x.p.s.shocks,0);
    x.g.charging=-1;x.go(1);assert.equal(x.p.s.phase,'idle');assert.equal(x.p.s.message,'SELECT THE ENERGY');
    ''')


@pytest.mark.parametrize('action', [
    "x.p.act({type:'ENERGY',direction:1})", "x.p.act({type:'MODE',mode:'AED'})", "x.p.act({type:'MODE',mode:'Pacer'})",
    "x.p.act({type:'PATIENT',patient:'Child'})", "x.p.act({type:'NEW_PATIENT',patient:'Adult'})", "x.g.v.pads=x.g.v.ecg=false",
])
@pytest.mark.parametrize('before', ['charged()', "(()=>{const x=start();x.p.act({type:'CHARGE'});x.go(1.5);x.p.clear();x.g.seen=0;return x})()"])
def test_every_other_key_that_drops_the_charge_drops_it_in_the_game_without_a_sound(action, before):
    page(f'''
    const x={before};{action};x.go(.8);
    const ev=x.p.sent().filter(m=>m.startsWith('ev|'));
    assert.deepEqual(ev,['ev|drop']);assert(!x.g.armed());assert.equal(x.p.s.phase,'idle');
    x.go(3);x.p.c.tls.key('shock');x.go(.5);assert.equal(x.p.s.shocks,0);
    ''')


def test_disarm_shock_and_the_end_of_the_20_seconds_send_what_they_always_sent():
    page(r'''
    let x=charged();x.p.act({type:'DISARM'});x.go(.5);assert.deepEqual(x.p.sent(),['ev|disarm']);
    x=charged();x.p.c.tls.key('shock');x.go(.5);assert.deepEqual(x.p.sent(),['shock|150|0|Manual|Adult']);
    x=charged();x.go(21);assert.deepEqual(x.p.sent(),['ev|disarm']);assert.equal(x.p.s.message,'SHOCK CANCELLED');
    ''')


def test_a_refused_shock_is_taken_back():
    page(r'''
    const x=charged();x.p.c.tls.key('shock');x.go(.3);assert.equal(x.p.s.shocks,1);
    x.p.c.tls.noShock();x.go(.1);assert.equal(x.p.s.shocks,0);assert.equal(x.p.s.lastShockAt,null);assert.equal(x.p.s.message,'NO SHOCK GIVEN');
    x.p.c.tls.noShock();x.go(.1);assert.equal(x.p.s.shocks,0,'one refusal took two shocks back');
    x.go(5);assert.equal(x.p.s.message,'SELECT THE ENERGY');assert.deepEqual(x.p.sent().filter(m=>m.startsWith('ev|')),[]);
    ''')


def test_reopening_moves_the_timers_on_and_keeps_the_charge():
    page(r'''
    const x=charged();x.p.c.tls.key('shock');x.go(.5);x.p.act({type:'CHARGE'});x.go(4);
    const shock=x.p.s.lastShockAt,st=x.p.state(),saved=x.clock.t;assert.equal(x.p.s.phase,'charged');
    x.clock.t+=8;const q=open(x.clock);x.g.seen=0;x.g.open(q,st,8,false);x.go=n=>run(x.clock,q,x.g,n);x.go(1);
    assert.equal(q.s.phase,'charged','opening the screen again dropped the charge');assert.equal(q.s.shocks,1);
    assert(Math.abs(q.s.lastShockAt-shock)<.7,'the time since the shock jumped back');
    assert.deepEqual(q.sent().filter(m=>m.startsWith('ev|')),[]);
    q.c.tls.key('shock');x.go(.5);assert.equal(q.s.shocks,2);
    ''')


def test_a_charge_that_ran_out_behind_the_closed_screen_is_gone_without_a_sound():
    page(r'''
    for(const age of [10,17,25]){const x=charged(),st=x.p.state();x.clock.t+=age;const q=open(x.clock);x.g.seen=0;x.g.open(q,st,age,false);
     run(x.clock,q,x.g,22);assert.equal(q.s.phase,'idle');assert(!q.sent().includes('ev|disarm'),'a beep the closed charge never had');
     q.c.tls.key('shock');run(x.clock,q,x.g,.5);assert.equal(q.s.shocks,0);}
    ''')


def test_reopening_does_not_stop_the_pacer_and_does_not_start_a_stopped_one():
    page(r'''
    const x=start();x.p.act({type:'MODE',mode:'Pacer'});for(let k=0;k<11;k++)x.p.act({type:'CURRENT',direction:1});x.go(1);
    const st=x.p.state();assert.equal(x.p.sent().at(-1),'pace|1|70|60|0');
    let q=open(x.clock);x.g.seen=0;x.g.open(q,st,3,true);run(x.clock,q,x.g,1);
    assert(q.s.pacing);assert.deepEqual(q.sent().filter(m=>m.startsWith('pace')),['pace|1|70|60|0']);
    q.c.tls.paceOff();run(x.clock,q,x.g,.5);assert.equal(q.s.message,'STOPPED');assert.equal(q.sent().at(-1),'pace|0|70|60|0');
    q=open(x.clock);x.g.seen=0;x.g.open(q,st,3,false);run(x.clock,q,x.g,1);assert(!q.s.pacing);
    assert.deepEqual(q.sent().filter(m=>m.startsWith('pace')),['pace|0|70|60|0']);
    ''')


def test_the_pacer_ends_at_the_180_that_the_game_paces():
    page(r'''
    const x=start();x.p.act({type:'MODE',mode:'Pacer'});for(let k=0;k<30;k++)x.p.act({type:'RATE',direction:1});assert.equal(x.p.s.rate,180);
    x.p.act({type:'LOAD',state:{rate:240}});assert.equal(x.p.s.rate,180);x.p.act({type:'RATE',direction:-1});assert.equal(x.p.s.rate,170);
    x.p.act({type:'PACING'});assert.equal(x.p.s.message,'SET PACER CURRENT');
    ''')


def test_hands_on_the_chest_cancel_a_waiting_synchronized_shock():
    page(r'''
    const x=charged();x.g.v.rhythm='vt';x.go(.3);x.p.act({type:'SYNC'});x.p.c.tls.key('shockdown');x.go(.1);assert(x.p.s.syncPending);
    x.g.v.cpr=true;x.go(.5);assert(!x.p.s.syncPending);assert.equal(x.p.s.message,'SYNC CANCELLED, CPR');
    x.p.act({type:'R_WAVE'});x.p.c.tls.key('shockdown');x.p.act({type:'R_WAVE'});x.go(.3);assert.equal(x.p.s.shocks,0);
    x.g.v.cpr=false;x.go(.5);x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,0,'the old press shocked after CPR');
    assert.equal(x.p.s.message,'READY TO SHOCK');x.p.c.tls.key('shockdown');x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,1);
    ''')


def test_a_rhythm_that_changes_under_a_waiting_shock_does_not_leave_the_medic_waiting():
    page(r'''
    const x=charged();x.g.v.rhythm='vt';x.go(.3);x.p.act({type:'SYNC'});x.p.c.tls.key('shockdown');x.go(.1);assert.equal(x.p.s.message,'WAITING FOR R WAVE');
    x.g.v.rhythm='sinus';x.go(.5);assert(!x.p.s.syncPending);assert.equal(x.p.s.message,'READY TO SHOCK');
    x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,0);
    x.p.c.tls.key('shockdown');x.p.act({type:'R_WAVE'});assert.equal(x.p.s.shocks,1);
    ''')


def test_the_sync_key_does_not_hide_a_charge_on_its_way():
    page(r'''
    const x=start({lag:1.5});x.p.act({type:'CHARGE'});x.go(1);x.p.act({type:'SYNC'});assert.equal(x.p.s.message,'CHARGING');
    x.go(2.5);assert.equal(x.p.s.phase,'charged');assert(!x.g.armed());x.p.act({type:'SYNC'});assert.equal(x.p.s.message,'CHARGING','ready before the game was');
    x.go(2);assert(x.g.armed());assert.equal(x.p.s.message,'READY TO SHOCK');
    ''')


@pytest.mark.parametrize('mode,text', [('AED', 'PRESS ANALYSE'), ('Pacer', 'STOPPED'), ('Manual', 'SELECT THE ENERGY')])
def test_pads_put_on_again_ask_for_the_next_step_of_this_mode(mode, text):
    page(f'''
    const x=start();x.p.act({{type:'MODE',mode:'{mode}'}});x.g.v.leads=true;x.g.v.pads=false;x.go(.5);assert.equal(x.p.s.message,'CHECK DEFIBRILLATOR ELECTRODES');
    x.g.v.pads=true;x.go(.5);assert.equal(x.p.s.message,'{text}');
    ''')


def test_no_soft_key_stands_there_grey():
    keys = PAGE.read_text(encoding='utf-8').replace('\r\n', '\n')
    keys = keys[keys.index('J=H?[{text:"Up"'):keys.index('V.defaultPrevented||V.repeat')]
    assert 'disabled' not in keys and 'i.mode==="Manual"?{text:"Sync"' in keys and keys.count('i.pads&&i.ecg?{text:') == 2


def test_an_idle_screen_sends_its_state_once():
    # a timer on the edge of a second made the page send everything five times a second
    page(r'''
    for(let k=0;k<200;k++){const x=start();x.p.act({type:'LOAD',state:{cprStarted:80+k/200}});x.go(1);x.p.clear();x.g.seen=0;
     let j=0;x.p.c.performance={now:()=>x.clock.t*1000+((j=(j*7+3)%11)*.13)};
     x.go(5);assert.equal(x.p.log.filter(m=>m.startsWith('TLS|st|')).length,0,'sent without a change at '+k)}
    const y=start();y.p.act({type:'SYNC'});y.go(1);assert.equal(y.p.log.filter(m=>m.startsWith('TLS|st|0|')).length,1);
    ''')


def test_motion_stops_the_analysis_with_words_only():
    page(r'''
    const x=start();x.p.act({type:'MODE',mode:'AED'});x.g.v.rhythm='vf';x.g.v.shockable=true;x.go(.5);x.p.clear();x.g.seen=0;
    x.p.act({type:'ANALYSE'});x.go(1);x.g.v.cpr=true;x.go(4);assert.equal(x.p.s.message,'MOTION DETECTED, STOP CPR');
    x.p.act({type:'ANALYSE'});x.go(4);assert.equal(x.p.s.message,'MOTION DETECTED, STOP CPR');assert.equal(x.p.s.phase,'idle');
    x.g.v.cpr=false;x.go(.5);assert.equal(x.p.s.message,'PRESS ANALYSE');assert.deepEqual(x.p.sent(),['ev|analyse']);
    x.p.clear();x.g.seen=0;x.p.act({type:'ANALYSE'});x.go(7);assert.deepEqual(x.p.sent(),['ev|analyse','ev|charge|150','ev|advice|1','ev|ready']);
    ''')


def test_no_shock_advised_is_spoken_only_after_an_analysis():
    page(r'''
    const x=start();x.p.act({type:'MODE',mode:'AED'});x.go(.5);x.p.clear();x.g.seen=0;
    x.p.act({type:'ANALYSE'});x.go(4);assert.deepEqual(x.p.sent(),['ev|analyse','ev|advice|0']);
    x.g.v.rhythm='vf';x.g.v.shockable=true;x.go(.5);x.p.act({type:'ANALYSE'});x.go(7);assert.equal(x.p.s.phase,'charged');
    x.p.clear();x.g.seen=0;x.g.v.rhythm='sinus';x.g.v.shockable=false;x.go(1);
    assert.equal(x.p.s.message,'NO SHOCK ADVISED');assert.deepEqual(x.p.sent(),['ev|drop']);
    // two minutes after a shock the device stays silent and its text as it was
    x.g.v.rhythm='vf';x.g.v.shockable=true;x.go(.5);x.p.act({type:'ANALYSE'});x.go(7);x.p.c.tls.key('shock');x.go(.3);x.p.clear();x.g.seen=0;
    x.go(130);assert.deepEqual(x.p.sent(),[]);assert.equal(x.p.s.message,'PERFORM CPR');
    ''')


def test_another_casualty_starts_at_zero_and_the_same_one_does_not():
    page(r'''
    const x=charged();x.p.c.tls.key('shock');x.go(.5);x.g.session='0:0:-1';x.go(.5);x.g.session='2:5:1';x.go(.5);assert.equal(x.p.s.shocks,1);
    x.p.act({type:'CHARGE'});x.go(4);assert.equal(x.p.s.phase,'charged');x.g.session='2:9:1';x.g.charge=-1;x.go(.5);
    assert.equal(x.p.s.phase,'idle');assert.equal(x.p.s.shocks,0);assert.equal(x.p.s.lastShockAt,null);
    const st=x.p.state();assert.equal(JSON.parse(st).pt,'2:9:1');
    ''')


def test_a_state_saved_before_these_keys_still_loads():
    page(r'''
    const x=start(),old=JSON.stringify({s:{mode:'Pacer',patient:'Child',energy:50,phase:'idle',charge:0,shocks:3,sync:false,syncPending:false,rate:220,current:40,
     pacing:true,pacerMode:'On Demand',message:'PACING',sessionStarted:-60,cprStarted:-60,chargedAt:null,chargeStarted:null,analysisStarted:null,lastShockAt:-30},
     ui:{screen:'menu',sel:12,vol:'Low',tactical:true}});
    const q=open(x.clock);x.g.open(q,old,undefined,undefined);run(x.clock,q,x.g,1);
    assert.equal(q.s.shocks,3);assert.equal(q.s.rate,180);assert(q.s.pacing);assert.equal(q.ui.vol,'Low');assert(Math.abs(x.clock.t-q.s.lastShockAt-31)<.2);
    ''')


def test_the_screen_shows_no_number_or_row_without_a_meaning():
    text = PAGE.read_text(encoding='utf-8')
    assert '99%' not in text and 'Clear Messages' not in text and '"Main screen"' in text
    assert 'children:globalThis.TLS_GAME===1?globalThis.TLS_CLOCK||"--:--"' in text
    assert '"CAPTURE"' in text and '"NO CAPTURE"' in text
    push = source('tempusLsPush')
    # vitals first: the first "pads on" of a new page would undo the state it has just loaded
    assert push.index('tls.vitals(') < push.index('tls.load(') < push.index('tls.therapy(')
    # netId is one and the same for every casualty in singleplayer, so the page could not tell them apart
    assert '[_pat] call BIS_fnc_netId' in push and 'netId _pat' not in push


# ------------------------------------------------------------------------------------------------ the sounds

COMMITTED_SOUNDS = {'aed_charging', 'aed_standclear_pushtoshock', 'aed_alarm', 'aed_3beep', 'aed_analyzingnow', 'aed_shockadvised',
                    'aed_noshockadvised', 'aed_startcpr', 'aed_cprtick', 'shock_jolt1'}


def test_the_device_knows_no_sound_that_it_did_not_have():
    used = set()
    for path in (LS / 'functions').glob('*.sqf'):
        used |= set(re.findall(r'\b(aed_\w+|shock_jolt\d)\b', path.read_text(encoding='utf-8')))
    assert used == COMMITTED_SOUNDS


SAY = '''
      private _said=[];ACME_fnc_tempusLsSay={_said pushBack (_this select 1)};
      ACME_fnc_tempusLsArmed={(_this select 0) getVariable ["acme_tempusls_armed",false]};
'''


@pytest.mark.parametrize('event,arg,aed,sounds,later', [
    ('charge', '150', False, '["aed_charging"]', 0), ('disarm', '', False, '["aed_3beep"]', 0), ('drop', '', False, '[]', 0),
    ('motion', '', True, '[]', 0), ('analyse', '', True, '["aed_analyzingnow"]', 0), ('advice', '1', True, '["aed_shockadvised"]', 0),
    ('advice', '0', True, '["aed_noshockadvised"]', 1), ('pushanalyse', '', True, '[]', 0),
])
def test_each_event_makes_the_sound_it_always_made(event, arg, aed, sounds, later):
    sound = adapt(source('tempusLsSound')).replace('serverTime', '_nowTime')
    execute(charge_setup() + SAY + f'''
      _o setVariable ["acme_tempusls_st",'{'{"mode":"AED"}' if aed else '{"mode":"Manual"}'}'];
      _o setVariable ["acme_tempusls_armed",true];
      ACME_fnc_tempusLsSound={{{sound}}};
      [_o,"{event}","{arg}"] call ACME_fnc_tempusLsSound;
      [_said isEqualTo {sounds},"wrong sounds: "+str _said] call _check;
      [count _waits=={later},"an extra delayed sound"] call _check;
      [(_o getVariable "acme_tempusls_armed") isEqualTo !("{event}" in ["charge","disarm","drop"]),"charge state is wrong"] call _check;
      if ({later}==1) then {{
        ((_waits select 0) select 1) call ((_waits select 0) select 0);
        [_said isEqualTo ["aed_noshockadvised","aed_startcpr"],"start CPR was lost"] call _check;
        _o setVariable ["acme_tempusls_pw",[false,2]];
        ((_waits select 0) select 1) call ((_waits select 0) select 0);
        [count _said==2,"a switched-off device spoke"] call _check;
      }};
    ''')


def hear_setup():
    hear = re.sub(r'playSound3D \[', '_played pushBack [', source('tempusLsHear')).replace('getPosASL _o', '[0,0,0]')
    return charge_setup() + '''
      private _played=[];
      _o setVariable ["acme_tempusls_said",[]];_o setVariable ["acme_tempusls_heard",0];_o setVariable ["acme_tempusls_alarmAt",0];
      _o setVariable ["acme_tempusls_st",""];_o setVariable ["acme_tempusls_armed",false];_o setVariable ["acme_tempusls_pads",true];
      _o setVariable ["acme_tempusls_operator",_medic];
      private _booked=[];CBA_fnc_waitAndExecute={_booked pushBack [_nowTime+(_this select 2),_this select 0,_this select 1,false]};
      private _due={{if (!(_x select 3) && {(_x select 0)<=_nowTime+0.001}) then {_x set [3,true];(_x select 2) call (_x select 1)}} forEach _booked};
      ACME_fnc_tempusLsLoud={''' + adapt(source('tempusLsLoud')) + '''};
      ACME_fnc_tempusLsArmed={''' + adapt(source('tempusLsArmed')).replace('serverTime', '_nowTime') + '''};
      ACME_fnc_tempusLsSay={''' + adapt(source('tempusLsSay')).replace('serverTime', '_nowTime') + '''};
      ACME_fnc_tempusLsHear={''' + adapt(hear).replace('serverTime', '_nowTime') + '''};
    '''


def test_every_player_hears_a_word_once_and_a_late_one_hears_nothing_old():
    execute(hear_setup() + '''
      [_o,"aed_charging"] call ACME_fnc_tempusLsSay;
      [_o] call ACME_fnc_tempusLsHear;[_o] call ACME_fnc_tempusLsHear;
      [count _played==1 && {((_played select 0) select 0)=="\\x\\ACM\\addons\\circulation\\sound\\aed_charging.wav"},"not heard once: "+str _played] call _check;
      [((_played select 0) select 4)==3 && {((_played select 0) select 6)==15} && {(_played select 0) select 8},"not as loud as before, or sent to all"] call _check;
      {[_o,_x] call ACME_fnc_tempusLsSay} forEach ["aed_3beep","aed_charging","aed_3beep","aed_3beep"];
      [count (_o getVariable "acme_tempusls_said")==3,"the list grows"] call _check;
      _nowTime=20;[_o] call ACME_fnc_tempusLsHear;[count _played==1,"old words were spoken"] call _check;
    ''')


def test_the_alarm_sounds_while_the_charge_lasts_and_not_longer():
    execute(hear_setup() + '''
      _o setVariable ["acme_tempusls_armed",true];_o setVariable ["acme_tempusls_charge",["c",_patient,4,[true,1],150,30]];
      private _tones=[];_o setVariable ["acme_tempusls_alarmAt",10.53];
      for "_t" from 1000 to 4000 do {
        _nowTime=_t/100;private _was=count _played;
        if (_t mod 12==0) then {[_o] call ACME_fnc_tempusLsHear;};
        call _due;if (count _played>_was) then {_tones pushBack _nowTime};
      };
      // the same number of tones, one after the other without a gap, as the committed 0.53 s handler gave
      [count _tones in [36,37,38],"alarm count "+str count _tones] call _check;
      private _uneven=0;for "_k" from 1 to (count _tones-1) do {if (abs ((_tones select _k)-(_tones select (_k-1))-0.53)>0.021) then {_uneven=_uneven+1}};
      [_uneven==0,"gaps in the alarm: "+str _tones] call _check;
      [(_tones select 0)>=10.4 && {(_tones select (count _tones-1))<=30.01},"too early or too late: "+str _tones] call _check;
      _nowTime=15;_o setVariable ["acme_tempusls_alarmAt",0];_o setVariable ["acme_tempusls_pads",false];_played=[];
      [_o] call ACME_fnc_tempusLsHear;call _due;[count _played==0,"alarm without pads"] call _check;
      _o setVariable ["acme_tempusls_pads",true];_o setVariable ["acme_tempusls_operator",objNull];_o setVariable ["acme_tempusls_alarmAt",0];
      [_o] call ACME_fnc_tempusLsHear;call _due;[count _played==0,"the alarm of a medic who left the game went on"] call _check;
      _o setVariable ["acme_tempusls_operator",_medic];_o setVariable ["acme_tempusls_alarmAt",_nowTime+0.1];
      [_o] call ACME_fnc_tempusLsHear;[count _booked>0,"no tone booked"] call _check;
      _o setVariable ["acme_tempusls_armed",false];_nowTime=16;call _due;[count _played==0,"a tone after the shock"] call _check;
    ''')


@pytest.mark.parametrize('state,factor,metres', [
    ('', 1, 15), ('"vol":"Mid"', 1, 15), ('"vol":"Low"', 0.4, 15), ('"vol":"High"', 1.6, 15), ('"vol":"Mid","tactical":true', 0.25, 3),
    ('"vol":"High","tactical":true', 0.4, 3), ('"vol":"Low","tactical":false', 0.4, 15),
])
def test_volume_and_tactical_govern_every_sound(state, factor, metres):
    execute(f'''
      private _o=missionNamespace;_o setVariable ["acme_tempusls_st",'{{{state}}}'];
      ([_o] call {{{adapt(source('tempusLsLoud'))}}}) params ["_factor","_metres"];
      [abs (_factor-{factor})<0.001 && {{_metres=={metres}}},"wrong loudness"] call _check;
    ''')
    assert 'ACME_fnc_tempusLsLoud' in source('tempusLsHear') and 'ACME_fnc_tempusLsLoud' in source('tempusLsMetro')
    for path in (LS / 'functions').glob('*.sqf'):
        if 'playSound3D' in path.read_text(encoding='utf-8'):
            assert path.stem in ('fn_tempusLsHear', 'fn_tempusLsMetro', 'fn_tempusLsShock'), path


def test_the_metronome_of_a_carried_device_is_not_played_to_the_others():
    # it never was: only the voice of a carried device reached them
    assert 'ACME_tempusls_worn' not in source('tempusLsMetro')
    assert 'ACME_tempusls_near + ACME_tempusls_worn' in source('tempusLsMirror')
    assert 'ACME_tempusls_near = _all;' in source('tempusLsMirror')


def test_tactical_puts_the_lamps_out_for_everybody():
    lights = source('tempusLsLights').replace('_o setObjectMaterial [', '_lamps pushBack [')
    execute('''
      private _o=missionNamespace;private _lamps=[];
      _o setVariable ["acme_tempusls_lit",[]];_o setVariable ["acme_tempusls_pw",[true]];ACME_fnc_tempusLsArmed={true};
      ACME_fnc_tempusLsLights={''' + adapt(lights) + '''};
      _o setVariable ["acme_tempusls_st",'{"mode":"Manual","tactical":false}'];[_o] call ACME_fnc_tempusLsLights;
      [((_lamps select 1) select 1) find "led_on" >= 0,"the lamp is out"] call _check;
      _lamps=[];_o setVariable ["acme_tempusls_st",'{"mode":"Manual","tactical":true}'];[_o] call ACME_fnc_tempusLsLights;
      [count _lamps==3 && {({(((_x select 1) find "_on") >= 0)} count _lamps)==0},"a lamp stayed on in Tactical"] call _check;
    ''')


# ------------------------------------------------------------------------------------------------ the shock

def key_setup():
    key = source('tempusLsKey').replace('ctrlParent _k', 'objNull').replace('_d displayCtrl 100', 'objNull')
    key = key.replace('serverTime', '_nowTime').replace('_b ctrlWebBrowserAction [', '_js pushBack [').replace('_medic distance _o', '_reach').replace('_o distance _pat', '_cable')
    return '''
      private _o=missionNamespace;private _key=uiNamespace;private _js=[];private _texts=[];private _reach=1;private _cable=1;private _armed=true;
      ACME_tempusls_cObj=_o;_key setVariable ["acme_tempusls_key","shock"];
      _o setVariable ["acme_tempusls_pw",[true]];_o setVariable ["acme_tempusls_pat",_patient];_o setVariable ["acme_tempusls_pads",true];
      _o setVariable ["acme_tempusls_charging",[]];
      ACME_fnc_tempusLsArmed={_armed};ACME_fnc_patientInteractionDistance={_distance};
      ace_common_fnc_displayTextStructured={_texts pushBack (_this select 0)};
      ACME_fnc_tempusLsKey={''' + adapt(key) + '''};
    '''


@pytest.mark.parametrize('change,text', [
    ('', ''), ('_o setVariable ["acme_tempusls_pw",[false]];', 'The Tempus LS is switched off'),
    ('_o setVariable ["acme_tempusls_pat",objNull];', 'The pads are not on a patient'),
    ('_o setVariable ["acme_tempusls_pads",false];', 'The pads are not on a patient'), ('_armed=false;', 'Not charged'),
    ('_armed=false;_o setVariable ["acme_tempusls_charging",["c",_patient,4,[true],150,8]];', 'Still charging'),
    ('_armed=false;_o setVariable ["acme_tempusls_charging",["c",_patient,4,[true],150,-6]];', 'Not charged'), ('_reach=3.1;', 'Stand closer to the Tempus LS'),
    ('_cable=6.1;', 'The Tempus LS is too far from the patient'), ('_distance=3.1;', 'Too far from the patient to shock'),
])
def test_the_shock_key_says_why_it_refuses_before_the_page_counts(change, text):
    execute(key_setup() + change + f'''
      [_key] call ACME_fnc_tempusLsKey;
      [_texts isEqualTo {'[]' if not text else '["' + text + '"]'},"wrong reason: "+str _texts] call _check;
      [count _js=={0 if text else 1},"the page got the key all the same"] call _check;
    ''')


ANSWER = '''
      ACME_fnc_shockLocal={_calls pushBack _this;_patient setVariable ["ACME_shockCommitted",[_this select 2]];};
      _patient setVariable ["ACME_shockCommitted",[]];_o setVariable ["acme_tempusls_result",[]];
      private _logs=[];ace_medical_treatment_fnc_addToLog={_logs pushBack [_this select 2,_this select 3]};
      private _pro=uiNamespace;_pro setVariable ["acme_tempus_lsShocks",[]];_pro setVariable ["acme_tempus_pat",_patient];
      _o setVariable ["acme_tempusls_link",_pro];
'''


def test_an_accepted_shock_answers_logs_the_joules_and_reaches_the_paired_pro():
    execute(shock_setup() + ANSWER + '''
      private _full=[];for "_k" from 1 to 10 do {_full pushBack [_k,100,false]};_pro setVariable ["acme_tempus_lsShocks",_full];
      _request call ACME_fnc_tempusLsShock;
      [(_o getVariable "acme_tempusls_result") isEqualTo ["tx:7:1",true],"no answer"] call _check;
      [_logs isEqualTo [["Tempus LS: %1 J, unsynchronized",[150]]],"log: "+str _logs] call _check;
      private _shocks=_pro getVariable "acme_tempus_lsShocks";
      [count _shocks==10 && {(_shocks select 9) isEqualTo [_nowTime,150,false]} && {((_shocks select 0) select 0)==2},"the Pro got "+str _shocks] call _check;
      _request call ACME_fnc_tempusLsShock;
      [count _calls==1 && {count (_pro getVariable "acme_tempus_lsShocks")==10} && {((_pro getVariable "acme_tempus_lsShocks") select 0 select 0)==2},"one shock was told twice"] call _check;
    ''')


@pytest.mark.parametrize('change,refusals', [
    ('_deviceReach=3.1;', 1), ('_o setVariable ["acme_tempusls_charge",[]];', 1), ('_rh=2;_request set [4,true];', 1),
    ('_alive=false;', 1), ('ACME_fnc_shockLocal={_calls pushBack _this;};', 0),
])
def test_a_refused_shock_answers_and_leaves_no_trace(change, refusals):
    execute(shock_setup() + ANSWER + change + f'''
      _request call ACME_fnc_tempusLsShock;
      [(_o getVariable "acme_tempusls_result") isEqualTo ["tx:7:1",false],"no answer"] call _check;
      [_logs isEqualTo [] && {{(_pro getVariable "acme_tempus_lsShocks") isEqualTo []}},"a shock nobody gave was written down"] call _check;
      [count _notices=={refusals},"the medic was not told"] call _check;
    ''')


def test_a_pro_of_another_casualty_and_an_unpaired_one_get_nothing():
    execute(shock_setup() + ANSWER + '''
      _pro setVariable ["acme_tempus_pat",_medic];_request call ACME_fnc_tempusLsShock;
      [(_o getVariable "acme_tempusls_result") isEqualTo ["tx:7:1",true] && {(_pro getVariable "acme_tempus_lsShocks") isEqualTo []},"wrong casualty"] call _check;
    ''')
    execute(shock_setup() + ANSWER + '''
      _o setVariable ["acme_tempusls_link",objNull];_request call ACME_fnc_tempusLsShock;
      [(_o getVariable "acme_tempusls_result") isEqualTo ["tx:7:1",true],"an unpaired one gave no shock"] call _check;
    ''')


def test_the_casualty_machine_spends_the_charge_but_not_the_next_one():
    execute(charge_setup() + '''
      private _next=[_o,"begin",200] call ACME_fnc_tempusLsCharge;
      [_o,false] call ACME_fnc_tempusLsChargeClear;
      [(_o getVariable "acme_tempusls_charging") isEqualTo _next,"a late shock killed the next charge"] call _check;
      [count ([_o,"ready",0,_next] call ACME_fnc_tempusLsCharge)==6,"the next charge did not get ready"] call _check;
      [_o] call ACME_fnc_tempusLsChargeClear;[!(_o getVariable "acme_tempusls_armed"),"clear did not disarm"] call _check;
    ''')
    assert '[_o, false] call ACME_fnc_tempusLsChargeClear' in source('tempusLsShock')


def discharge_setup():
    text = source('tempusLsDischarge')
    text, n = re.subn(r'(\[_o, _medic, _pat, _energy[^\n]*\])\s*remoteExecCall \["ACME_fnc_tempusLsShock", _pat\];', r'_sent pushBack \1;', text)
    assert n == 1
    text = text.replace('_page ctrlWebBrowserAction [', '_js pushBack [').replace('netId _o', '"9:1"').replace('controlNull', 'objNull')
    return charge_setup() + '''
      private _sent=[];private _js=[];private _texts=[];private _page=uiNamespace;
      ace_common_fnc_displayTextStructured={_texts pushBack (_this select 0)};
      ACME_tempusls_seq=0;_o setVariable ["acme_tempusls_result",[]];_o setVariable ["acme_tempusls_pads",true];
      ACME_fnc_tempusLsArmed={''' + adapt(source('tempusLsArmed')).replace('serverTime', '_nowTime') + '''};
      ACME_fnc_tempusLsDischarge={''' + adapt(text).replace('serverTime', '_nowTime') + '''};
      private _context=[_o,"begin",150] call ACME_fnc_tempusLsCharge;[_o,"ready",0,_context] call ACME_fnc_tempusLsCharge;
    '''


def test_the_page_takes_the_shock_back_when_the_charge_is_gone_or_nobody_answers():
    execute(discharge_setup() + '''
      [_o] call ACME_fnc_tempusLsChargeClear;[_o,150,false,"Adult",_page] call ACME_fnc_tempusLsDischarge;
      [_sent isEqualTo [] && {_js isEqualTo [["ExecJS","tls.noShock()"]]} && {count _texts==1},"an unarmed shock was not taken back"] call _check;
    ''')
    execute(discharge_setup() + '''
      [_o,150,false,"Adult",_page] call ACME_fnc_tempusLsDischarge;
      [count _sent==1 && {count _js==0},"the shock was not sent"] call _check;
      private _wait=_waits select 0;private _id=(_sent select 0) select 6;
      [!((_wait select 1) call (_wait select 2)),"went on without an answer"] call _check;
      _o setVariable ["acme_tempusls_result",[_id,true]];
      [(_wait select 1) call (_wait select 2),"did not see the answer"] call _check;
      (_wait select 1) call (_wait select 0);[count _js==0,"a given shock was taken back"] call _check;
      _o setVariable ["acme_tempusls_result",[_id,false]];(_wait select 1) call (_wait select 0);
      [_js isEqualTo [["ExecJS","tls.noShock()"]] && {!(_o getVariable "acme_tempusls_armed")},"a refused shock stayed counted or charged"] call _check;
      _js=[];(_wait select 1) call (_wait select 3);[count _js==1 && {count _texts==1},"silence for ever"] call _check;
    ''')


@pytest.mark.parametrize('on', [True, False])
def test_a_switched_off_device_keeps_nothing_of_its_screen(on):
    # (the harness turns the word dialog into its own variable, so the mode has another name here)
    text = adapt(source('tempusLsUiMessage').replace('serverTime', '_nowTime').replace('"dialog"', '"open"')).replace('ctrlWebBrowserAction', 'pushBack')
    execute(f'''
      private _o=missionNamespace;private _c=uiNamespace;_c setVariable ["acme_tempusls_mode","open"];_c setVariable ["acme_tempusls_obj",_o];
      _o setVariable ["acme_tempusls_pw",[{str(on).lower()},5]];_o setVariable ["acme_tempusls_st",""];
      [_c,"","TLS|st|0|2|123.34"] call {{{text}}};
      [_c,"","TLS|st|1|2|125"] call {{{text}}};
      [(_o getVariable "acme_tempusls_st") isEqualTo {"'{" + chr(34) + "}'" if on else '""'},"state: "+str (_o getVariable "acme_tempusls_st")] call _check;
    ''')


# ------------------------------------------------------------------------------------------------ one operator

@pytest.mark.parametrize('change,busy', [
    ('', True), ('_player=false;', False), ('_alive=false;', False), ('ace_common_fnc_isAwake={false};', False), ('_reach=4.1;', False),
    ('_o setVariable ["acme_tempusls_openBy",objNull];', False), ('_o setVariable ["acme_tempusls_openBy",_me];', False),
])
def test_a_screen_is_busy_only_while_its_medic_can_work(change, busy):
    user = re.sub(r'\bplayer\b', '_me', source('tempusLsUser')).replace('_by distance _o', '_reach').replace('isPlayer _by', '_player').replace('alive _by', '_alive')
    execute(f'''
      private _o=missionNamespace;private _me=profileNamespace;private _reach=1;private _player=true;ace_common_fnc_isAwake={{true}};
      _o setVariable ["acme_tempusls_openBy",_medic];{change}
      private _by=[_o] call {{{adapt(user)}}};
      [(_by isEqualTo _medic) isEqualTo {str(busy).lower()},"wrong operator"] call _check;
    ''')


def test_the_open_screen_names_its_medic_and_frees_itself():
    assert '["acme_tempusls_openBy", player, true]' in source('tempusLsUiOnLoad')
    unload = source('tempusLsUiOnUnload')
    assert '["acme_tempusls_openBy", objNull, true]' in unload and 'isEqualTo player' in unload
    mirror = source('tempusLsMirror')
    assert mirror.index('["acme_tempusls_openBy", player, true]') < mirror.index('[_o] call ACME_fnc_tempusLsUser')
    use = source('tempusLsUse')
    assert use.index('ACME_fnc_tempusLsUser') < use.index('createDialog') and 'In use by %1' in use


def test_the_new_functions_are_registered_and_have_windows_line_ends():
    config = (LS / 'config.cpp').read_text(encoding='utf-8')
    names = {path.stem[3:] for path in (LS / 'functions').glob('fn_*.sqf')}
    assert names == set(re.findall(r'class (tempusLs\w+)', config))
    for path in (LS / 'functions').glob('*.sqf'):
        data = path.read_bytes()
        assert data.count(b'\n') == data.count(b'\r\n'), path


# ------------------------------------------------------------------------------------------------ the pacer on the trace

def trace(ls, rate, pace, capture, blocks=4, extra=''):
    tempus = 'addons/acme_tempus/functions'
    prefix = 'acme_tempusls' if ls else 'acme_tempus'
    stream = fixture_source(tempus + '/fn_tempusWaveforms.sqf').replace('_pacer distance _patient', '_pacerReach')
    return f'''
      private _control=missionNamespace;private _device=parsingNamespace;private _pacerDevice={'_device' if ls else 'uiNamespace'};
      private _browser=[];private _nowTime=25;private _rate={rate};private _rhythm=0;CBA_missionTime=50;private _pacerReach=1;private _linear={{0}};
      ACME_fnc_clinicalEpoch={{1}};ACME_fnc_rhythmGet={{_rhythm}};ACME_fnc_ecgArtifactStrength={{0}};
      ACME_fnc_ecgArtifactApply={{[_this select 1,_this select 2]}};ACM_circulation_fnc_recentAEDShock={{false}};
      ACM_circulation_fnc_getEKGHeartRate={{_rate}};ACM_circulation_fnc_hasPulse={{_rate>0}};ACME_fnc_tempusVitals={{[]}};
      _device setVariable ["{prefix}_pat",_patient];_device setVariable ["{prefix}_pw",[true,25,true]];
      _device setVariable ["acme_tempus_sensors",[true,false,false,false,false]];_patient setVariable ["ACME_eq_ls",_pacerDevice];
      _pacerDevice setVariable ["acme_tempusls_pat",_patient];_pacerDevice setVariable ["acme_tempusls_pw",[true,25]];
      _pacerDevice setVariable ["acme_tempusls_pads",true];_pacerDevice setVariable ["acme_tempusls_pace",{pace}];
      _patient setVariable ["acme_tempusls_capture",{capture}];
      ACME_fnc_tempusBeatPlan={{{fixture_source(tempus + '/fn_tempusBeatPlan.sqf')}}};
      ACME_fnc_tempusProjectLead={{{fixture_source(tempus + '/fn_tempusProjectLead.sqf')}}};
      ACM_circulation_fnc_displayAEDMonitor_generateEKG={{{fixture_source('addons/circulation/functions/fnc_displayAEDMonitor_generateEKG.sqf')}}};
      private _stream={{{stream}}};{extra}
      [_control,_device,{str(ls).lower()},true] call _stream;
      for "_b" from 1 to {blocks} do {{_nowTime=25+_b*1.2;[_control,_device,{str(ls).lower()}] call _stream;}};
      private _two=[];
      {{private _s=_x select 1;private _a=_s find '"lead":"II"';
        if (_a>=0) then {{private _t=_s select [_a];_t=_t select [(_t find '"samples":')+10];_two append (call compile (_t select [0,(_t find "]")+1]));}};
      }} forEach _browser;
      private _n=40*({blocks}+1);private _spikes=[];{{if (_x<=-65) then {{_spikes pushBack _forEachIndex}}}} forEach _two;
      [count _two==_n,"samples: "+str count _two] call _check;
    '''


@pytest.mark.parametrize('ls', [True, False])
def test_spikes_come_at_the_set_rate_on_both_monitors(ls):
    execute(trace(ls, 45, '[true,60,30,false]', 'false') + '''
      [count _spikes in [5,6,7],"spikes in 6 s at 60/min: "+str _spikes] call _check;
      for "_k" from 1 to (count _spikes-1) do {[abs ((_spikes select _k)-(_spikes select (_k-1))-33.33)<=1,"uneven spikes "+str _spikes] call _check};
    ''')


@pytest.mark.parametrize('ls', [True, False])
def test_a_captured_beat_is_a_spike_with_a_wide_beat_behind_it(ls):
    execute(trace(ls, 80, '[true,80,80,false]', 'true') + '''
      [count _spikes in [7,8,9],"spikes in 6 s at 80/min: "+str _spikes] call _check;
      {if (_x+17<_n) then {
        [({(_two select (_x+_y))<-30} count [2,3,4,5,6])>=4,"no wide beat"] call _check;
        [(_two select (_x+12))>10,"no turned T wave"] call _check;
      }} forEach [];
      {private _at=_x;if (_at+17<_n) then {
        private _wide=0;for "_k" from 2 to 6 do {if ((_two select (_at+_k))<-30) then {_wide=_wide+1}};
        [_wide>=4 && {(_two select (_at+12))>10},"no wide beat behind the spike at "+str _at] call _check;
      }} forEach _spikes;
    ''')


@pytest.mark.parametrize('pace,extra', [
    ('[false,80,80,false]', ''), ('[true,80,0,false]', ''), ('[true,60,30,true]', ''), ('[]', ''),
    ('[true,80,80,false]', '_pacerDevice setVariable ["acme_tempusls_pads",false];_pacerDevice setVariable ["acme_tempusls_ecg",true];'),
    ('[true,80,80,false]', '_pacerReach=6.1;'),
])
def test_no_spike_without_current_pads_reach_or_need(pace, extra):
    execute(trace(True, 73, pace, 'false', extra=extra) + '[_spikes isEqualTo [],"spikes: "+str _spikes] call _check;')


def test_the_list_of_page_edits_gives_the_page():
    names = {}
    exec((ROOT / 'addons/acm_extended/tools/tempusls_page_edits_b451.py').read_text(encoding='utf-8'), names)
    text = PAGE.read_text(encoding='utf-8')
    for _, new in names['LS_EDITS']:
        assert new in text, json.dumps(new)[:160]
