"""The reviewed edits to the bundled Tempus Pro page (minified React, no source), v1.4.1.2 B451.

apply() takes the page as the theme migration left it (LF). Every old text and every region marker must occur exactly once.
tools/test_b363_ui_theme_scope.py holds every other byte of the page to that baseline; test_b451_tempus_pro_controls.py runs
the result. The new readable part of the page is tempus_page_block_b451.py beside this file.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = {}
exec(compile((HERE / 'tempus_page_block_b451.py').read_text(encoding='utf-8'), 'tempus_page_block_b451.py', 'exec'), NEW)
E = []


def r(old, new):
    E.append((old, None, new))


def region(start, end, new):
    """From start up to, not including, end."""
    E.append((start, end, new))


# ---- the shared state: at once, follows the other medics, own press kept
r('G4(()=>{!q4||B0!=="dialog"||$0||(clearTimeout(X4),X4=setTimeout(z8,300))});', 'G4(()=>stateChanged());')
r('load(e){let t=null;try{t=JSON.parse(e)}catch{return}$0=!0;try{K4(t)}finally{$0=!1}W0=eL()}', 'load(e){loadState(e)}')

# ---- alarm limits: in the shared state, only for what the game has
region('temperature2Limits:{title:"T2 limits', 'spo2Limits:{title:"SpO2 limits', '')
region('spcoLimits:{title:"SpCO limits', 'sphbLimits:{title:"SpHb limits', '')
region(',st1Limits:{title:"ST1 limits', 'function $l(e,t)', '};')
region('try{let e=JSON.parse(localStorage.getItem(Bl)', 'function p4(e,t,n,r)', 'var U=e=>limitMap()[e]||a2[e]?.values;')
region('function p4(e,t,n,r)', 'function l2({kind:e})',
       'function p4(e,t,n,r){let i=e==="temperatureLimits",L=e==="co2Limits",o=i?n:r,l=i&&n==="\\xB0C"||L&&r==="kPa",'
       'a=c=>c==="OFF"?c:l?Number((i?Z2(Number(c),o):Ae(Number(c),o)).toFixed(1)):c;return{...t,'
       'title:t.title.replace("\\xB0F",n).replace("mmHg",L?r:"mmHg"),values:U(e).map(a),ranges:t.ranges.map(c=>c.map(a)),'
       'decimals:l?1:t.decimals,toCanonical:c=>c.map((m,g)=>m==="OFF"?m:Math.max(t.ranges[g][0],Math.min(t.ranges[g][1],'
       'l?i?Number(m)*9/5+32:Number(m)*7.50062:Number(m))))}}')
r('function Ql({config:e,limitKey:t,onBack:n,onSave:r})', 'function Ql({config:e,limitKey:t,onBack:n})')
r('_2[t]=e.toCanonical?e.toCanonical(i):i.map(s=>s==="OFF"?s:Number(s)),Wl(),r?.(_2[t]),n()}',
  'saveLimit(t,e.toCanonical?e.toCanonical(i):i.map(s=>s==="OFF"?s:Number(s))),n()}')

# ---- one footer; alarms, trends and the reading come from the block at the end
region('function _n({v:e})', 'function S0({value:e,onChange:t,label:n})', '')
region('function Qa({v:e,back:t,onLimitsChange:n})', 'var jl=["I","II",', '')

# ---- 12 lead
r('[m]=z("diagnosticFilter","Diagnostic"),[g]=z("cardiacSpeed","25"),h=(0,Q.useRef)(null)',
  'm="Diagnostic",[g]=z("cardiacSpeed","25"),h=(0,Q.useRef)(null)')
r('h.current={start:performance.now()/1e3,timestamp:Date.now(),v:{...y.current},',
  'if(!Number.isFinite(y.current.electricalHR)){gflash("Check ECG leads");return}'
  'h.current={start:performance.now()/1e3,timestamp:mNow(),v:{...y.current,hr:y.current.electricalHR},')
r('[new Date(o?.timestamp||Date.now()).toLocaleDateString(', '[new Date(o?.timestamp||mNow()).toLocaleDateString(')
r('De(o?.timestamp||Date.now())', 'De(o?.timestamp||mNow())')
r('(0,d.jsxs)("button",{className:"d-diagnostic-unavailable",disabled:!0,children:["Interpretation",(0,d.jsx)("br",{}),"and Review"]})',
  'elem("div",{className:"d-diagnostic-reading"},elem("b",null,ecgReading(o?.v)),ecgRate(o?.v))')
r('className:"d-diagnostic-unavailable d-output-button",disabled:!0,children:[(0,d.jsx)("span",{children:"Send"})',
  'className:"d-diagnostic-unavailable d-output-button",onClick:()=>sendEcg(o),children:[(0,d.jsx)("span",{children:"Send"})')
region(',(0,d.jsxs)("button",{className:"d-diagnostic-unavailable d-output-button",disabled:!0,children:[(0,d.jsx)("span",{children:"Print"})',
       ']}):(0,d.jsxs)(d.Fragment,{children:[(0,d.jsxs)("button",{className:`d-record-button', '')
r('children:[n?"Stop":"Start",(0,d.jsx)("br",{}),"Record",',
  'children:[n?"Stop":"Start",(0,d.jsx)("br",{}),n?(0,d.jsx)(RecordLeft,{start:h.current?.start||0}):"Record",')
region('(0,d.jsx)(_n,{v:e})]})}function d4(', 'var T1=H(z1(),1);var Gl=',
       '(0,d.jsx)(b4,{v:e})]})}function d4({screen:e,v:t,back:n,open:r}){let[i]=z("temperatureUnit","\\xB0F"),'
       '[L]=z("co2Unit","mmHg");if(e==="main")return(0,d.jsx)(MainMenu,{v:t,back:n,open:r});'
       'if(e==="display")return(0,d.jsx)(DisplayMenu,{v:t,back:n});if(e==="alarms")return(0,d.jsx)(AllAlarms,{v:t,back:n});'
       'if(e==="trends"||e==="events")return(0,d.jsx)(Trends,{v:t,back:n,tab:e==="events"?"Events":"Graph"});'
       'if(e==="diagnostic")return(0,d.jsx)(Ya,{v:t,back:n});let o=a2[e]&&p4(e,a2[e],i,L);'
       'return o?(0,d.jsxs)(d.Fragment,{children:[(0,d.jsx)(Ql,{config:o,limitKey:e,onBack:n},e),(0,d.jsx)(b4,{v:t})]}):null}')

# ---- the card: snapshots, the clock of the mission, one tourniquet a limb with its time, a word for each mechanism
r('interventions:[],records:[],medics:"",notes:""}}', 'interventions:[],records:[],snapshots:[],medics:"",notes:""}}')
r('function m4(e={},t="",n="",r=Date.now())', 'function m4(e={},t="",n="",r=mNow())')
r('time:Nt(o.time)?o.time:Date.now()})),', 'time:Nt(o.time)?o.time:mNow()})),snapshots:i(e.snapshots,o=>Nt(o.time)).slice(-30).map(snapIn),')
r('h=S.x,y=S.y}i({id:ge(),side:e,kind:n,mechanism:n==="tq"?"TQ":r,x:h,y,time:Date.now()})}',
  'if(h=S.x,y=S.y,t.some(P=>P.kind==="tq"&&tqLimb(P)===tqLimb({x:h,y,side:e}))){gflash("Tourniquet already marked");return}}'
  'i({id:ge(),side:e,kind:n,mechanism:n==="tq"?"TQ":r,x:h,y,time:mNow()})}')
r('(0,C.jsx)("path",{d:"M-10-9v18M10-9v18",stroke:"#000",strokeWidth:"3"})]}):',
  '(0,C.jsx)("path",{d:"M-10-9v18M10-9v18",stroke:"#000",strokeWidth:"3"}),'
  'elem("text",{className:"tc3-mark",...a.y>50?{x:a.x<50?-30:30,y:-2,textAnchor:a.x<50?"end":"start"}:{x:0,y:30,textAnchor:"middle"}},'
  'elem("tspan",null,"TQ"),elem("tspan",{x:a.y>50?a.x<50?-30:30:0,dy:22},On(a.time)))]}):')
r('fill:a.mechanism==="Burn"?"#b28bd3":a.mechanism==="GSW"?"#b6d52e":"#f7ab35",fillOpacity:".8"})',
  'fill:a.mechanism==="Burn"?"#b28bd3":a.mechanism==="GSW"?"#b6d52e":"#f7ab35",fillOpacity:".8"}),'
  'a.kind!=="tq"&&!["GSW","Burn"].includes(a.mechanism)&&elem("text",{className:"tc3-mark",y:7,textAnchor:"middle"},a.mechanism)')
r('function h4({v:e,back:t,initialDialog:n=null})', 'function h4({v:e,back:t,initialDialog:n=null,onNew:onNew})')
r('records:[...f.records,{...s,id:ge(),time:Date.now(),kind:a}]', 'records:[...f.records,{...s,id:ge(),time:mNow(),kind:a}]')
r('[...f.interventions,{id:ge(),label:s,time:Date.now()}]', '[...f.interventions,{id:ge(),label:s,time:mNow()}]')
r('(0,C.jsx)("button",{className:"tc3-back",onClick:t,children:"Back \\u21A9"})',
  '(0,C.jsx)("button",{className:"tc3-new tc3-fill",onClick:askFill,children:"Update from patient"}),'
  '(0,C.jsx)("button",{className:"tc3-new",onClick:onNew,children:"New patient"}),(0,C.jsx)("button",{className:"tc3-back",onClick:t,children:"Back \\u21A9"})')

# ---- start-up: the clock of the mission, a battery without a number, five kept records whatever their age
r('(0,M.jsx)("time",{children:De(e)})', '(0,M.jsx)("time",{children:De(mNow())})')
r('className:"startup-battery","aria-label":"Battery 49 percent"', 'className:"startup-battery","aria-label":"Battery"')
r('var e8=20,cs=72*60*60*1e3,ps=', 'var e8=5,ps=')
r('["injuries","observations","interventions","records"].some(n=>t[n].length>0)',
  '["injuries","observations","interventions","records","snapshots"].some(n=>t[n].length>0)')
r('card:In(i.card),ecgRecord:n8(i.ecgRecord)}))', 'cas:$1(i.cas),card:In(i.card),ecgRecord:n8(i.ecgRecord)}))')
r('now:i,ecgRecord:L=null}={}){', 'now:i,ecgRecord:L=null,cas:k=""}={}){')
r('return c>i?o:[{id:n,startedAt:c,updatedAt:i,card:In(t),', 'return[{id:n,startedAt:Math.min(c,i),updatedAt:i,cas:$1(k),card:In(t),')
region('function i8(e,t)', 'var u=H(n1(),1),z0=', '')

# ---- the home screen
r('z0=e=>Number.isFinite(e.electricalHR)?e.electricalHR:e.hr,Hn=', 'z0=e=>isPulse(e)||!Number.isFinite(e.electricalHR)?e.hr:e.electricalHR,Hn=')
region('function hs({v:e,openCard:t})', 'function Oe({color:e,', '')
region('function Oe({color:e,', 'function gs()',
       'function Oe({color:e,top:t,bottom:n,className:r="",keys:i=[]}){return useGame(),(0,u.jsxs)("div",{className:"limits "+r,style:{color:e},'
       'children:[(0,u.jsx)("span",{className:sideAlarm(i,"+"),children:t}),(0,u.jsx)("span",{className:sideAlarm(i,"-"),children:n})]})}')
r('top:U("bpLimits")[1],bottom:U("bpLimits")[0],className:"sys-limits"', 'top:U("bpLimits")[1],bottom:U("bpLimits")[0],className:"sys-limits",keys:["sys"]')
r('top:U("bpDiaLimits")[1],bottom:U("bpDiaLimits")[0],className:"dia-limits"',
  'top:U("bpDiaLimits")[1],bottom:U("bpDiaLimits")[0],className:"dia-limits",keys:["dia"]')
r('children:[["SpHb","g/dL","sphb","sphbLimits",1],["SpCO","%","spco","spcoLimits",0],["SpMet","%","spmet","spmetLimits",1]].map(',
  'children:[["SpHb","g/dL","sphb","sphbLimits",1]].map(')
r('let a=U(o),c=Number.isFinite(e[L])', 'useGame();let a=U(o),c=Number.isFinite(e[L])')
r('children:[(0,u.jsx)("span",{children:m(a[1])}),(0,u.jsx)("span",{children:m(a[0])})]',
  'children:[(0,u.jsx)("span",{className:sideAlarm([L],"+"),children:m(a[1])}),(0,u.jsx)("span",{className:sideAlarm([L],"-"),children:m(a[0])})]')
r('[o]=z("analysis",!0),[l]=z("st",!0),[a]=z("co2Unit","mmHg")', '[o]=z("analysis",!0),[a]=z("co2Unit","mmHg")')
r('className:"number-label",children:"HR bpm"', 'className:"number-label",children:rateName(n)+" bpm"')
region('l&&(0,u.jsxs)("div",{className:"st-values"', '(0,u.jsxs)("svg",{className:"calibration"', '')
r('top:U("hrLimits")[1],bottom:U("hrLimits")[0]})', 'top:U("hrLimits")[1],bottom:U("hrLimits")[0],keys:["hr","pr"]})')
r('className:h<5?"lit":""', 'className:h<Math.round((n.pi||0)/6*7)?"lit":""')
r('top:U("spo2Limits")[1],bottom:U("spo2Limits")[0],className:"spo2-limits"', 'top:U("spo2Limits")[1],bottom:U("spo2Limits")[0],className:"spo2-limits",keys:["spo2"]')
r('top:U("respLimits")[1],bottom:U("respLimits")[0],className:"resp-limits"', 'top:U("respLimits")[1],bottom:U("respLimits")[0],className:"resp-limits",keys:["rr"]')
r('bottom:Vn(U("co2Limits")[0],a),className:"co2-limits"', 'bottom:Vn(U("co2Limits")[0],a),className:"co2-limits",keys:["co2"]')
r('(0,u.jsx)("div",{className:"unused-panel",children:(0,u.jsx)("div",{})})', '(0,u.jsx)(LsPanel,{})')
region('(0,u.jsx)("span",{className:"t-label t1",children:"T1"})', 'function ws()',
       '(0,u.jsx)("span",{className:"t-label t1 only",children:"T1"}),(0,u.jsx)("strong",{className:"t-value t1 only",children:v4(e.t1,l)}),'
       '(0,u.jsxs)("span",{className:"temperature-unit only",children:["Temp",l]}),(0,u.jsx)(Oe,{color:_e.temp,'
       'top:Mt(U("temperatureLimits")[1],l),bottom:Mt(U("temperatureLimits")[0],l),className:"only",keys:["t1"]})]})]})}')

# ---- the footer marks a value that is in alarm
region('function b4({v:e})', 'function w4({title:e,',
       'function b4({v:e}){useGame();let[t]=z("co2Unit","mmHg"),n=(...r)=>inAlarm(...r)?" on":"";return(0,u.jsxs)("div",{className:"vitals-footer",children:['
       '(0,u.jsxs)("span",{className:"footer-heart",children:[(0,u.jsxs)("b",{className:"ecg"+n("hr","pr","asys","vf","vt"),children:[rateName(e),"\\u3000",S1(z0(e))," ",(0,u.jsx)("small",{children:"bpm"})]}),'
       '(0,u.jsxs)("b",{className:"pleth"+n("spo2"),children:["SpO\\u2082 ",S1(e.spo2),"%"]})]}),'
       '(0,u.jsxs)("span",{className:"capno",children:[(0,u.jsxs)("i",{className:n("rr","apn"),children:["Resp\\u3000",S1(e.resp)," ",(0,u.jsx)("small",{children:"rpm"})]}),'
       '(0,u.jsxs)("i",{className:n("co2"),children:["ETCO\\u2082\\u3000",y4(e.etco2,t)," ",(0,u.jsx)("small",{children:t})]})]}),'
       '(0,u.jsxs)("span",{children:[(0,u.jsxs)("i",{className:n("sys","dia","mean"),children:["NIBP ",S1(e.sys),"/",S1(e.dia),"\\u3000",(0,u.jsx)("small",{children:"mmHg"})]})," \\u25F7\\u3000",e.bpTime]})]})}')

# ---- menus: no dead rows, no arrows without a second page
region('(0,u.jsxs)("div",{className:"page-rail",', '(0,u.jsxs)("aside",{className:"menu-side"',
       '(l||a)&&(0,u.jsxs)("div",{className:"page-rail",children:[(0,u.jsx)("button",{"aria-label":"Previous menu page",disabled:!l,onClick:l,children:(0,u.jsx)(P1,{direction:"up",solid:!0})}),'
       '(0,u.jsx)("i",{}),(0,u.jsx)("button",{"aria-label":"Next menu page",disabled:!a,onClick:a,children:(0,u.jsx)(P1,{direction:"down",solid:!0})})]}),')
r('children:e==="ecg"?"HR bpm":', 'children:e==="ecg"?rateName(t)+" bpm":')
r('bottom:e==="temp"?Mt(L[0],n):e==="co2"?Vn(L[0],r):L[0]})', 'bottom:e==="temp"?Mt(L[0],n):e==="co2"?Vn(L[0],r):L[0],keys:{ecg:["hr","pr"],spo2:["spo2"],temp:["t1"]}[e]||["co2"]})')
region('function Ss({v:e,back:t,open:n,', 'function Ns({leads:e,', '')
r('children:"CAPNO"}),["AA","CO2","O2","N2O"].map(m=>(0,u.jsx)("button",{disabled:!0,children:m},m))]}),(0,u.jsx)("div",{className:"pressure-leads",children:["P1","P3","P2","P4"].map(m=>(0,u.jsx)("button",{disabled:!0,children:m},m))})',
  'children:"CAPNO"})]})')
r('function Cs({v:e,back:t,open:n,busy:r,measure:i})', 'function Cs({v:e,back:t,open:n,busy:r,measure:i,pressure:p,msg:m2})')
r('title:"NIBP Settings",page:"1 of 1"', 'title:"NIBP Settings",page:""')
r('(0,u.jsx)(g1,{onClick:i,children:r?"Stop":"Start"})', '(0,u.jsx)(StartRow,{busy:r,pressure:p,msg:m2,onClick:i})')
r('(0,u.jsx)(Ms,{screen:e,back:n,v:t})', '(0,u.jsx)(Ms,{screen:e,back:n,v:t,open:r})')
r('color:s?"#68baff":f?"#99ffdf":"#ffff35",page:"1 of 1"', 'color:s?"#68baff":f?"#99ffdf":"#ffff35",page:""')
region('(0,u.jsxs)(g1,{onClick:()=>r("spcoLimits")', '(0,u.jsxs)("div",{className:"setting-row",children:["HR/PR source",(0,u.jsx)(Et,',
       '(0,u.jsxs)(g1,{onClick:()=>r("sphbLimits"),children:["SpHb limits (g/dl)",(0,u.jsx)("span",{className:"row-reading",children:c2("sphbLimits")})]}),')
region('["T1","T2","Delta"].map(k=>', '(0,u.jsx)("div",{className:"menu-spacer"})]}):(0,u.jsxs)(u.Fragment,{children:[(0,u.jsxs)(g1,{onClick:()=>r("respLimits")',
       '(0,u.jsxs)(g1,{onClick:()=>r("temperatureLimits"),children:["T1 limits (",P,")",(0,u.jsx)("span",{className:"row-reading",'
       'children:U("temperatureLimits").map(k=>Mt(k,P)).join(" ... ")})]}),')
r('function Ms({screen:e,back:t,v:n}){return(0,u.jsx)(d4,{screen:e,v:n,back:t})}', 'function Ms({screen:e,back:t,v:n,open:r}){return(0,u.jsx)(d4,{screen:e,v:n,back:t,open:r})}')

# ---- the program around the screens
r('[V]=z("lastECGRecord",null),p1=',
  '[V]=z("lastECGRecord",null),[hiC]=z("highContrast",!1),[cardP]=z("cardPatient",""),[limT]=z("alarmLimits","{}"),gm=useGame(),pastS=(0,I.useRef)([]),p1=')
r('()=>i8(L1,a).filter(_=>_.id!==R),[L1,Math.floor(a/1e3),R])', '()=>L1.filter(_=>_.id!==R),[L1,R])')
r('{id:R||ge(),startedAt:O||_,now:_,ecgRecord:V})}', '{id:R||recordId(cardP,k),startedAt:O||_,now:_,ecgRecord:V,cas:cardP})}')
r('let A=Date.now();if(!er({patientHistoryJSON:JSON.stringify(N4(A)),tc3CardJSON:JSON.stringify(u2()),lastECGRecord:null,patientEncounterId:ge(),patientEncounterStartedAt:A}))',
  'let A=mNow();if(!er({patientHistoryJSON:JSON.stringify(N4(A)),tc3CardJSON:JSON.stringify(u2()),lastECGRecord:null,patientEncounterId:ge(),patientEncounterStartedAt:A,cardPatient:gm.cas}))')
r('patientEncounterStartedAt:O||Date.now()}))', 'patientEncounterStartedAt:O||mNow(),cardPatient:gm.cas||cardP}))')
r('let A=Date.now();if(!er({patientHistoryJSON:JSON.stringify(N4(A)),tc3CardJSON:JSON.stringify(_.card),', 'let A=mNow();if(!er({cardPatient:gm.cas||_.cas,patientHistoryJSON:JSON.stringify(N4(A)),tc3CardJSON:JSON.stringify(_.card),')
r('function C4(){b.current=null,', 'function C4(){pastS.current=[],b.current=null,')
r('let U2=_=>{r(A=>[...A,e]),t(_)}', 'let U2=_=>{_!==e&&(r(A=>[...A,e]),t(_))}')
region('function Zn(){', '(0,I.useEffect)(()=>{let _=()=>{if(Hn){$n(',
       'function Zn(q){if(!Wn.current)return;if(ve.current){clearInterval(x1.current),ve.current=!1,d2(!1),f2(0),window.tp?.nibpStopped?.();return}'
       'if(!Number.isFinite(te.current.sys)||!Number.isFinite(te.current.dia)){nbSetMsg("No cuff"),setTimeout(()=>nbSetMsg(_=>_==="No cuff"?"":_),4e3);return}'
       've.current=!0,d2(!0),f2(0),nbSetMsg("");let _=performance.now(),G=window.tp.nibpPlan(te.current.sys,te.current.dia);ve.at=_,q===!0||window.tp?.nibpStarted?.(),'
       'x1.current=setInterval(()=>{let A=(performance.now()-_)/1e3;if(A>=G.total){clearInterval(x1.current),ve.current=!1,d2(!1),f2(0);let c=te.current;'
       'if(c.sys>=40&&Number.isFinite(c.dia))L($=>({...$,sys:c.sys,dia:c.dia,mean:c.mean,bpTime:De(mNow())}));'
       'else L($=>({...$,sys:null,dia:null,mean:null,bpTime:De(mNow())})),nbSetMsg("NIBP failed");return}f2(window.tp.nibpCuff(G,A,te.current))},100)}')
r('A=()=>{o1&&(r($=>[...$,e]),t("alarms"))};', 'A=()=>{o1&&U2("alarms")};')
r('T4.current={open:U2,monitoring:o1,screen:e}', 'T4.current={open:U2,monitoring:o1,screen:e,v:i}')
r('if(r1==="nibp"){P4.current();return}', 'if(r1==="nibp"){P4.current();return}if(r1==="snapshot"){takeSnapshot($.v);return}if(r1==="send"){sendCard();return}'
  'if(r1==="previous"){let m2=pastS.current.find(Fe=>Fe!==$.screen);m2?$.open(m2):$.screen!=="home"?(t("home"),r([])):gflash("No previous screen");return}')
r('bpTime:De(Date.now()-m2.ago)}))', 'bpTime:De(clockAt(Date.now()-m2.ago))}))')
# The result of the game ends the cycle on a screen that joined it late; without that it would show a pressure of its own.
r('let _=()=>{ve.current||P4.current()},A=()=>{', 'let _=q=>{ve.current||P4.current(q.detail===!0)},A=()=>{')
r('ve.current||(L(Fe=>({...Fe,sys:ok?m2.sys:null', 'if(ve.current){if(m2.ago>performance.now()-ve.at)return;A()}(L(Fe=>({...Fe,sys:ok?m2.sys:null')
# A new casualty: no reading of the last one stays. Then his own record, in the screen that a medic works with.
r('(0,I.useEffect)(()=>{window.tp?.monitoring?.(o1)},[o1]),',
  '(0,I.useEffect)(()=>{let _=()=>{clearInterval(x1.current),ve.current=!1,d2(!1),f2(0),nbSetMsg(""),L(A=>({...A,sys:null,dia:null,mean:null,bpTime:"--:--"}))};'
  'return window.addEventListener("tempus:casualty",_),()=>window.removeEventListener("tempus:casualty",_)},[]),'
  '(0,I.useEffect)(()=>{e!=="home"&&(pastS.current=[e,...pastS.current.filter(_=>_!==e)].slice(0,3))},[e]),'
  '(0,I.useEffect)(()=>{if(!o1||B0!=="dialog"||!gm.cas||cardP===gm.cas)return;let k=L1.find(r1=>r1.cas===gm.cas&&r1.id!==R),q=P0(p1)||V;if(q?!cardP:!k){er({cardPatient:gm.cas});return}'
  'let _=mNow(),A=N4(_);er({patientHistoryJSON:JSON.stringify(A),tc3CardJSON:JSON.stringify(k?k.card:u2()),lastECGRecord:k?.ecgRecord??null,'
  'patientEncounterId:k?k.id:recordId(gm.cas,R,cardP),patientEncounterStartedAt:k?k.startedAt:_,cardPatient:gm.cas})&&(f(null),gflash(k?"Record of this casualty":"New casualty, new record",5e3))},[o1,gm.cas,cardP]),'
  '(0,I.useEffect)(()=>{window.tp?.monitoring?.(o1)},[o1]),')
# Automatic pressures are taken by the game, also with every screen closed (fn_tempusFeed.sqf).
region('(0,I.useEffect)(()=>{if(!o1||p2||A1==="Manual")return;', '(0,I.useEffect)(()=>{let _=A=>{if(A.source!==window', '')
r('typeof r1.widePEA=="boolean"&&($.widePEA=r1.widePEA),', 'Number.isInteger(r1.code)&&($.code=r1.code),typeof r1.widePEA=="boolean"&&($.widePEA=r1.widePEA),')
r('className:`startup-page ${x?.presented?"is-settling":""}`', 'className:`startup-page ${x?.presented?"is-settling":""} ${hiC?"hi-contrast":""}`')
r('(0,u.jsx)(hs,{v:i,openCard:()=>U2("tc3")})', '(0,u.jsx)(StatusBar,{v:i,openCard:()=>U2("tc3")})')
r('(0,u.jsx)(h4,{v:i,back:zt,initialDialog:s})', '(0,u.jsx)(h4,{v:i,back:zt,initialDialog:s,onNew:()=>{g(!1),_0("select")}})')
r('(0,u.jsx)(Ss,{v:i,back:zt,', '(0,u.jsx)(EcgSettings,{v:i,back:zt,')
r('(0,u.jsx)(Cs,{v:i,back:zt,open:U2,busy:p2,measure:Zn})', '(0,u.jsx)(Cs,{v:i,back:zt,open:U2,busy:p2,measure:Zn,pressure:Un,msg:nbMsg})')

# ---- the new part, readable
r('(0,o8.createRoot)(document.getElementById("root"))',
  '\n' + NEW['BLOCK'] + '(0,o8.createRoot)(document.getElementById("root"))')
r('.device-power.is-starting svg,.device-power.is-holding:after{animation:none}}\n',
  '.device-power.is-starting svg,.device-power.is-holding:after{animation:none}}\n'
  + NEW['STYLE'])

PRO_EDITS = tuple(E)


def apply(page):
    for start, end, new in PRO_EDITS:
        assert page.count(start) == 1, (page.count(start), start[:200])
        if end is None:
            page = page.replace(start, new)
            continue
        at = page.index(start)
        stop = page.find(end, at + 1)
        assert stop > at and page.count(end) == 1, (page.count(end), end[:200])
        page = page[:at] + new + page[stop:]
    return page
