"""The reviewed edits to the bundled Tempus LS page (minified React, no source), v1.4.1.2 B451.

Each old text occurs exactly once in the page as the theme migration left it. tools/test_b363_ui_theme_scope.py holds every
other byte of the page to that baseline; test_b451_tempus_ls_controls.py runs the result.
"""
E = []


def r(old, new):
    E.append((old, new))


# ---- the rules of the device (reducer)
# C8: the game paces up to 180
r('Array.from({length:19},(i,c)=>60+c*10)])', 'Array.from({length:13},(i,c)=>60+c*10)])')
# C3: full is not ready; the game says when the shock is really armed (armed===undefined: outside the game)
r('return{...jn(i,"CHARGING","charging"),chargeStarted:c,', 'return{...jn(i,"CHARGING","charging"),armed:i.armed===void 0?void 0:!1,chargeStarted:c,')
r('charge:1,chargedAt:b,message:"READY TO SHOCK"}:{...s,charge:M}}', 'charge:1,chargedAt:b,message:s.armed===!1?"CHARGING":"READY TO SHOCK"}:{...s,charge:M}}')
r('function Bd(i){return i.powered&&i.pads&&', 'function Bd(i){return i.powered&&i.pads&&i.armed!==!1&&')
# C4: a shock that was refused is taken back
r('sync:!1,shocks:i.shocks+1,lastShockAt:c,cprStarted:c,', 'sync:!1,shocks:i.shocks+1,before:[i.lastShockAt,i.cprStarted],lastShockAt:c,cprStarted:c,')
# C2: whatever else drops a charge drops it in the game as well ("drop" makes no sound there, "disarm" does)
r('function lr(i,c){if(!c||typeof c.type!="string")return i;',
  'function lr(i,c){let h=acmeStep(i,c);return h===i||["LOAD","POWER"].includes(c?.type)||!["charging","charged"].includes(i.phase)||["charging","charged"].includes(h.phase)||h.events.some(f=>!i.events.includes(f)&&["shock","disarm","auto-disarm","drop"].includes(f.type))?h:{...h,events:Vn(h,"drop",h.clock)}}'
  'function acmeIdle(i){return i.mode==="AED"?"PRESS ANALYSE":i.mode==="Pacer"?"STOPPED":"SELECT THE ENERGY"}'
  'function acmeStep(i,c){if(!c||typeof c.type!="string")return i;')
r('return c.state&&typeof c.state=="object"?{...i,...c.state}:i;if(c.type==="POWER")',
  '{if(!c.state||typeof c.state!="object")return i;let s={...i,...c.state};return s.rate>180?{...s,rate:180}:s}if(c.type==="POWER")')
# Cm4: compressions spoil an analysis (text only)
# (B452: the words about a shock key that was let go too early go away after 4 s as well; see the end of this file)
r('let s={...i,clock:h};if(s.phase==="analysing"&&h>=s.analysisStarted+3)',
  'let s={...i,clock:h};if(s.phase==="analysing"&&s.cpr&&(s=jn(s,"MOTION DETECTED, STOP CPR")),s.phase==="idle"&&s.message==="NO SHOCK GIVEN"&&h>=(s.refusedAt??0)+4&&(s={...s,message:acmeIdle(s)}),'
  's.message==="HOLD SHOCK UNTIL R WAVE"&&h>=(s.releasedAt??0)+4&&(s={...s,message:s.phase==="charged"&&s.armed!==!1?"READY TO SHOCK":acmeIdle(s)}),s.phase==="analysing"&&h>=s.analysisStarted+3)')
r('["charging","charged","analysing"].includes(f.phase)?f:{...jn(f,"ANALYSING","analysing"),',
  '["charging","charged","analysing"].includes(f.phase)?f:i.cpr?jn(f,"MOTION DETECTED, STOP CPR"):{...jn(f,"ANALYSING","analysing"),')
# C5 (the least of it): no synchronized shock into a chest that somebody is pressing
r('f.mode==="Manual"&&f.sync?{...f,syncPending:!0,', 'f.mode==="Manual"&&f.sync?f.cpr?{...f,message:"SYNC CANCELLED, CPR"}:{...f,syncPending:!0,')
r('b.syncPending&&(b={...b,message:Co(b)?"WAITING FOR R WAVE":"SYNC SIGNAL UNAVAILABLE"}),b}default:return f}',
  'b.cpr&&b.syncPending?b={...b,syncPending:!1,message:"SYNC CANCELLED, CPR"}:!b.cpr&&b.message==="SYNC CANCELLED, CPR"?b={...b,message:b.phase==="charged"?"READY TO SHOCK":acmeIdle(b)}:!b.cpr&&b.message==="MOTION DETECTED, STOP CPR"&&(b={...b,message:acmeIdle(b)}),b.syncPending&&(b={...b,message:Co(b)?"WAITING FOR R WAVE":"SYNC SIGNAL UNAVAILABLE"}),b}'
  'case"ARMED":return typeof c.value!="boolean"||c.value===f.armed?f:{...f,armed:c.value,message:c.value&&f.phase==="charged"&&f.message==="CHARGING"?"READY TO SHOCK":f.message};'
  'case"NO_SHOCK":{if(!f.before)return f;let s={...f,shocks:Math.max(0,f.shocks-1),lastShockAt:f.before[0],cprStarted:f.before[1],before:null};return f.mode==="Pacer"||["charging","charged","analysing"].includes(f.phase)?s:{...jn(s,"NO SHOCK GIVEN"),refusedAt:h}}'
  'default:return f}')
# a rhythm that changes under a waiting shock cancels it: the screen went on saying WAITING FOR R WAVE
r('hr:{sinus:73,vt:173,vf:0,asystole:0}[c.rhythm],syncPending:!1};',
  'hr:{sinus:73,vt:173,vf:0,asystole:0}[c.rhythm],syncPending:!1,message:f.syncPending?"READY TO SHOCK":f.message};')
# pads put on in AED: it asked for the energy, which nobody selects there
r('jn(f,c.value?i.mode==="Pacer"?"STOPPED":"SELECT THE ENERGY":"CHECK DEFIBRILLATOR ELECTRODES")',
  'jn(f,c.value?acmeIdle(i):"CHECK DEFIBRILLATOR ELECTRODES")')
# the Sync key while the charge is on its way: it said SELECT THE ENERGY, or READY before the game was
r('syncPending:!1,message:f.phase==="charged"?"READY TO SHOCK":"SELECT THE ENERGY"}:f;case"PADS"',
  'syncPending:!1,message:f.phase==="charged"&&f.armed!==!1?"READY TO SHOCK":["charging","charged"].includes(f.phase)?"CHARGING":"SELECT THE ENERGY"}:f;case"PADS"')
r('(b={...b,cpr:s.cpr}),', '(b={...b,cpr:s.cpr}),typeof s.leads=="boolean"&&(b={...b,leads:s.leads}),')

# what the game last said is still true after the power key or NEW PATIENT
r('?{..._o(h),patient:i.patient,', '?{..._o(h),leads:i.leads,cpr:i.cpr,shockable:i.shockable,armed:i.armed,patient:i.patient,')
r('?{..._o(h),patient:c.patient,', '?{..._o(h),leads:i.leads,cpr:i.cpr,shockable:i.shockable,armed:i.armed,patient:c.patient,')

# ---- the screen
# C13: with the leads only, the trace comes from them; with the pads only, from the pads
r('(0,Z.useEffect)(()=>{i.powered||(Q("home"),Xe(""))},[i.powered]),',
  '(0,Z.useEffect)(()=>{i.powered||(Q("home"),Xe(""))},[i.powered]),(0,Z.useEffect)(()=>{typeof i.leads=="boolean"&&(i.leads&&!i.pads?x(R=>R==="PADS"?"II":R):!i.leads&&i.pads&&x("PADS"))},[i.pads,i.leads]),')
r('let be=i.mode==="Pacer"||O!=="PADS"?i.ecg:i.pads,ge=i.pads?i.mode==="Pacer"&&!i.ecg?"Connect ECG cable":be?Re:"ECG Leads Off":"Check Defibrillator Electrodes",',
  'let be=i.mode==="Pacer"?i.ecg:O==="PADS"?i.pads:i.leads??i.ecg,ge=i.pads||i.leads&&i.mode!=="Pacer"?i.mode==="Pacer"&&!i.ecg?"Connect ECG cable":be?Re||(i.mode==="Pacer"&&i.message==="SET PACER CURRENT"?"Set pacer current":""):O==="PADS"?"Check Defibrillator Electrodes":"ECG Leads Off":"Check Defibrillator Electrodes",')
r('"WAITING FOR R WAVE":ge&&!i.pads?', '"WAITING FOR R WAVE":!i.pads?')
r('wn=i.phase==="charged",jt=', 'wn=i.phase==="charged"&&i.armed!==!1,jt=')
# C11, C12
r('{label:"Clear Messages",value:"Start",run:()=>{Xe(""),Q("home")}},{label:"Monitor",value:"Start",run:()=>Q("home")}],X=',
  '{label:"Main screen",value:">>>",run:()=>Q("home")}],at=Math.min(s,q.length-1),X=')
r('run:()=>b(R=>(R-1+q.length)%q.length)', 'run:()=>b((at-1+q.length)%q.length)')
r('run:()=>b(R=>(R+1)%q.length)', 'run:()=>b((at+1)%q.length)')
r('run:()=>q[s]?.run()', 'run:()=>q[at]?.run()')
r('className:`ls-menu-row ${s===V?"selected":""}`', 'className:`ls-menu-row ${at===V?"selected":""}`')
# keys that cannot do anything now go away instead of standing there grey: Sync in AED, Start and Rate without pads
r('{text:"Sync",run:()=>$({type:"SYNC"}),disabled:i.mode!=="Manual"}', 'i.mode==="Manual"?{text:"Sync",run:()=>$({type:"SYNC"})}:null')
r('run:()=>Oe("Manual")},{text:`Rate &', 'run:()=>Oe("Manual")},i.pads&&i.ecg?{text:`Rate &')
r('run:()=>Q("rate"),disabled:!i.pads||!i.ecg},{text:i.pacing?"Pause":"Start",run:()=>$({type:"PACING"}),disabled:!i.pads||!i.ecg}',
  'run:()=>Q("rate")}:null,i.pads&&i.ecg?{text:i.pacing?"Pause":"Start",run:()=>$({type:"PACING"})}:null')
# C10: the chosen Volume was black on the theme's dark grey, and so was the title
r('.ls-menu>h2{color:#111;', '.ls-menu>h2{color:#f3f1ed;')
r('.ls-menu-options>button.active{color:#111;', '.ls-menu-options>button.active{color:#bdde00;')
# the game answers a pairing itself
r('{detail:{type:"PAIR_REQUEST",time:Date.now()}})),Xe(ee==="Connected"?"Tempus Pro connected":"Tempus Pro not connected")}',
  '{detail:{type:"PAIR_REQUEST",time:Date.now()}}))}')
# C17: the clock of the mission
r('children:[new Date().toLocaleTimeString("en-GB",{timeZone:"UTC",hour:"2-digit",minute:"2-digit"}),(0,y.jsx)("small",{children:"UTC"})]',
  'children:globalThis.TLS_GAME===1?globalThis.TLS_CLOCK||"--:--":[new Date().toLocaleTimeString("en-GB",{timeZone:"UTC",hour:"2-digit",minute:"2-digit"}),(0,y.jsx)("small",{children:"UTC"},"utc")]')
r('.ls-status>time{font-size:13px;font-weight:400;line-height:14px;position:absolute;top:3px;left:5px}', '.ls-status>time{font-size:13px;font-weight:400;line-height:14px;position:absolute;top:11px;left:5px}')
# C14: the link sign shows the pairing (the class was there, without a style)
r('.ls-tdl>b{', '.ls-tdl.connected,.ls-tdl.connected>b{color:#70d137!important}.ls-tdl>b{')
# C15: the game has no charge level, so there is no number
r('(0,y.jsxs)("span",{className:"ls-battery",children:[(0,y.jsx)("i",{}),"99%"]})', '(0,y.jsx)("span",{className:"ls-battery","aria-label":"Battery",children:(0,y.jsx)("i",{})})')
r(',(0,y.jsx)("dt",{children:"Battery"}),(0,y.jsx)("dd",{children:"99%"})]', ']')
# Cm1
r('(0,y.jsx)("span",{children:i.pacing?"Pacing":"Stopped"}),(0,y.jsx)(qd,{})]})',
  '(0,y.jsx)("span",{children:i.pacing?"Pacing":"Stopped"}),i.pacing&&!i.cpr&&(0,y.jsx)("small",{className:`ls-capture ${i.paced?"on":""}`,role:"status",children:i.paced?"CAPTURE":i.pacerMode==="On Demand"&&i.hr>=i.rate?"STANDBY":"NO CAPTURE"}),(0,y.jsx)(qd,{})]})')
r('.ls-pacer-state>svg{', '.ls-pacer-state>.ls-capture{color:#ffff9a;font-size:14px;font-weight:700;line-height:20px;position:absolute;top:68px;left:0;right:0}.ls-pacer-state>.ls-capture.on{color:#fff}.ls-pacer-state>svg{')

# ---- the bridge
# K waits after opening: before the saved state is in, the page would send its own defaults (and stop a running pacer).
r('let E="",u="",c=null,y="",m="";', 'let E="",u="",c=null,y="",m="",H=0,B=!1;')
r('return{s:o,ui:s}}', 'return{s:o,ui:s,pt:window.tls.patient||""}}')
r('return delete t.charge,JSON.stringify([t,e.ui])}', 'return delete t.charge,JSON.stringify([t,e.ui,e.pt])}')
r('if(!e||E!=="dialog"){c=e?e.s:null,w();return}', 'if(!e||E!=="dialog"){c=e?e.s:null,w();return}if(h()<H)return;')
# A charge that this page did not begin (the screen was closed meanwhile) runs out in silence, as it always did.
r('(f.add(n),n.type==="shock"?', '(f.add(n),n.type==="charge"&&(B=!0),n.type==="shock"?')
r('n.type==="disarm"||n.type==="auto-disarm"?i("ev","disarm"):', 'n.type==="drop"||n.type==="auto-disarm"&&!B?i("ev","drop"):n.type==="disarm"||n.type==="auto-disarm"?i("ev","disarm"):')
r('i("ev","advice",1):c.phase==="analysing"&&i("ev","advice",0),', 'i("ev","advice",1):c.phase==="analysing"&&t.message==="NO SHOCK ADVISED"&&i("ev","advice",0),')
# Is there anything new to save? Compared by the times themselves: rounded to seconds, a timer on the edge flipped to and fro
# and sent the whole state to everybody five times a second.
r('function b(e){const t={...e.s};for(const o of p)t[o]=t[o]===null?null:Math.round(t[o]+h());',
  'function b(e){const t={...e.s},x=d().s;for(const o of p)t[o]=Number.isFinite(x[o])?x[o]:null;')
# C16: every stored time is older by the age of the state; a half-done analysis, charge or synchronized shock does not go on,
# and a charge that ran out while the screen was closed is gone
r('function O(e){if(!e||typeof e!="object"||!e.s)return;const t=h(),o={};', 'function O(e,g=0,P){if(!e||typeof e!="object"||!e.s)return;const t=h()-(g>0?g:0),o={};let U=!1;B=!1;')
r('l({raw:{type:"LOAD",state:o}}),e.ui&&typeof e.ui=="object"&&l({ui:e.ui}),setTimeout(()=>{w();const s=T();s&&(u=b(s))},60)}',
  'o.syncPending&&(o.syncPending=!1,E==="dialog"&&(U=!0,o.message=o.phase==="charged"?"READY TO SHOCK":"SELECT THE ENERGY"));'
  'E==="dialog"&&(o.phase==="charging"||o.phase==="analysing"||o.phase==="charged"&&!(o.chargedAt+20>h()))&&(U=!0,o.phase="idle",o.charge=0,o.chargeStarted=o.analysisStarted=o.chargedAt=null,o.message=o.mode==="AED"?"PRESS ANALYSE":"SELECT THE ENERGY");'
  'P===!1&&o.pacing&&(U=!0,o.pacing=!1,o.message="STOPPED");'
  'window.tls.patient=typeof e.pt=="string"?e.pt:"";window.tls.loadedAt=h();'
  'l({raw:{type:"LOAD",state:o}}),e.ui&&typeof e.ui=="object"&&l({ui:e.ui}),setTimeout(()=>{w();const s=T();s&&(u=U?"":b(s))},60)}')
r('window.tls={mode(e){E=String(e),w()},', 'window.tls={mode(e){E=String(e),H=h()+.4,w()},clock(e){globalThis.TLS_CLOCK=String(e)},noShock(){l({raw:{type:"NO_SHOCK"}})},paceOff(){const e=d();e&&e.s.pacing&&l({raw:{type:"LOAD",state:{pacing:!1,message:"STOPPED"}}})},')

# ---- whose therapy it is
r(''' let previous=null;
 window.tls.therapy=(session,authorized)=>{
  const view=window.TLS_VIEW;
  if(!view)return;
  const changed=previous!==null&&previous!==session;
  previous=session;
  const staleCharge=!authorized&&view.s.phase==="charged";
  if(!changed&&!staleCharge)return;
  const state={...view.s,phase:"idle",charge:0,chargedAt:null,chargeStarted:null,analysisStarted:null,syncPending:false,message:"SELECT THE ENERGY"};
  if(changed){state.pacing=false;state.current=0;}
  window.dispatchEvent(new CustomEvent("tempusLS:host",{detail:{raw:{type:"LOAD",state}}}));
 };
''', ''' let previous=null;
 const raw=detail=>window.dispatchEvent(new CustomEvent("tempusLS:host",{detail:{raw:detail}}));
 // armed: the game took this charge. Until then the shock key is dead and the screen says CHARGING.
 window.tls.therapy=(session,authorized,armed)=>{
  const view=window.TLS_VIEW;
  if(!view)return;
  const s=view.s;
  const now=performance.now()/1000;
  if(now-(window.tls.loadedAt??-1)<0.1)return; // the view does not show the state just loaded yet; asked again in 0.25 s
  const changed=previous!==null&&previous!==session;
  previous=session;
  // The shocks and the timers are those of one casualty. Pads off and on again keeps them, another casualty does not.
  const known=window.tls.patient||"";
  const real=!session.endsWith(":-1");
  const other=real&&known!==""&&known!==session;
  if(real)window.tls.patient=session;
  const staleCharge=!authorized&&(s.phase==="charged"||(s.phase==="charging"&&now-s.chargeStarted>1.2));
  if(changed||other||staleCharge){
   const state={phase:"idle",charge:0,chargedAt:null,chargeStarted:null,analysisStarted:null,syncPending:false,
    message:s.mode==="AED"?"PRESS ANALYSE":s.mode==="Pacer"?(changed||other||!s.pacing?"STOPPED":"PACING"):"SELECT THE ENERGY"};
   if(changed||other){state.pacing=false;state.current=0;}
   if(other)Object.assign(state,{shocks:0,lastShockAt:null,before:null,sync:false,sessionStarted:now,cprStarted:now});
   if(!s.pads)state.message="CHECK DEFIBRILLATOR ELECTRODES";
   raw({type:"LOAD",state});
  }
  if(typeof armed==="boolean"&&armed!==s.armed)raw({type:"ARMED",value:armed});
 };
''')

# ---- B452: a synchronized shock is given only while the shock key is held, as on the real device and as the page's own
# shock button always did it. The game's key sends shockdown and shockup around its click (fn_tempusLsKey.sqf): held
# starts the wait only with SYNC on, the click gives a shock only with SYNC off, and letting go ends the wait.
r('case"SHOCK":return!Bd(f)||f.syncPending?f:',
  'case"SHOCK":return!Bd(f)||f.syncPending||(c.held?!(f.mode==="Manual"&&f.sync):c.click&&f.mode==="Manual"&&f.sync)?f:')
r('case"CANCEL_SYNC":return f.syncPending?{...f,syncPending:!1,message:"READY TO SHOCK"}:f;',
  'case"CANCEL_SYNC":return f.syncPending?{...f,syncPending:!1,message:c.released?"HOLD SHOCK UNTIL R WAVE":"READY TO SHOCK",releasedAt:h}:f;')
r('if(e==="shock")return l({act:{type:"SHOCK"}})}};',
  'if(e==="shock")return l({act:{type:"SHOCK",click:!0}});if(e==="shockdown")return l({act:{type:"SHOCK",held:!0}});'
  'if(e==="shockup")return l({act:{type:"CANCEL_SYNC",released:!0}})}};')

LS_EDITS = tuple(E)
