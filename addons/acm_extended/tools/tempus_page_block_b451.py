"""The script and the style that B451 adds to the Tempus Pro page. tempus_page_edits_b451.py puts them in.

They are kept in a .py file because .hemtt/project.toml leaves only .py files of the tools out of the released mod.
"""

BLOCK = r'''/* B451 begin. What the game owns (casualty, sensors, trend, clock, LS shocks) comes in here, and every control leads somewhere. */
var GAME={cas:"",last:"",sensors:null,seen:[!1,!1],alarms:[],rows:[],ls:[],batdok:!1,flash:"",flashEnd:0},GAMEL=new Set,GAMEV=0;
var CLOCK={at:Date.now(),base:Date.now(),rate:1},LASTSEND=-1e9,SENDAT=-1e9,HISTSENT="[]";
$2.set("alarmLimits","{}");$2.set("cardPatient","");$2.set("highContrast",!1);
// Shown and stored times follow the clock of the mission, also when it runs faster. The start-up timers stay on Date.now.
function mNow(){return CLOCK.base+(Date.now()-CLOCK.at)*CLOCK.rate}
function clockAt(e){return mNow()-(Date.now()-e)*CLOCK.rate}
function realAt(e){return Date.now()-(mNow()-e)/CLOCK.rate}
function pNow(){return performance.now()}
function gset(e){Object.assign(GAME,e),GAMEV++,GAMEL.forEach(t=>t())}
function useGame(){return(0,Z4.useSyncExternalStore)(e=>(GAMEL.add(e),()=>GAMEL.delete(e)),()=>GAMEV,()=>GAMEV),GAME}
function gflash(e,t=2600){gset({flash:String(e),flashEnd:pNow()+t}),setTimeout(()=>gset({}),t+20)}
function elem(e,t,...n){let{key:r,...i}=t||{};return n.length&&(i.children=n.length===1?n[0]:n),n.length>1?u.jsxs(e,i,r):u.jsx(e,i,r)}
function chunks(e,t){let n=Math.max(1,Math.ceil(e.length/500));for(let r=0;r<n;r++){let i=e.slice(r*500,r*500+500);t(r,n,Array.from({length:i.length},(L,o)=>i.charCodeAt(o)).join("."))}}

// The state goes out at once, so the last press before the screen closes counts. Only a held stepper waits a moment.
var STEPS=["gain","nibpInterval","alarmDelay"];
function ownKeys(){let e={};try{e=JSON.parse(W0||"{}")}catch{}let t=Q4();return Object.keys(t).filter(n=>!T8.includes(n)&&JSON.stringify(t[n])!==JSON.stringify(e[n]))}
function stateChanged(){
if(!q4||B0!=="dialog"||$0)return;
clearTimeout(X4),sendHist();
let e=ownKeys();
if(!e.length)return;
let t=()=>{LASTSEND=pNow(),z8()};
e.every(n=>STEPS.includes(n))&&pNow()-LASTSEND<300?X4=setTimeout(t,300):t()}
// Another medic's state comes in. A press of mine that has not gone out yet stays.
function loadState(e){
let t=null;
try{t=JSON.parse(e)}catch{return}
let n=B0==="dialog"&&W0?Object.fromEntries(ownKeys().map(r=>[r,Q4()[r]])):{};
$0=!0;
try{K4(t),W0=eL(),Object.keys(n).length&&K4(n)}finally{$0=!1}
Object.keys(n).length&&(clearTimeout(X4),X4=setTimeout(z8,300))}

// Cards of earlier patients travel with the device on their own, without the ECG recordings.
function slimHist(e){let t=T0(e).filter(r=>P0(r.card)).map(r=>({...r,ecgRecord:null})),n=JSON.stringify(t);for(;n.length>4e4&&t.length;)t.pop(),n=JSON.stringify(t);return n}
function sendHist(){let e=Q4().patientHistoryJSON;if(typeof e!="string")return;let t=slimHist(e);t!==HISTSENT&&(HISTSENT=t,chunks(t,(n,r,i)=>Ot("hist",n,r,i)))}
function loadHist(e){let t=T0(Q4().patientHistoryJSON||"[]"),n=T0(e).map(r=>({...r,ecgRecord:t.find(i=>i.id===r.id)?.ecgRecord??null}));HISTSENT=slimHist(n),$0=!0;try{K4({patientHistoryJSON:JSON.stringify(n)})}finally{$0=!1}}

// Two open screens start the record of a new casualty at the same moment. The same number on both, or a card is kept twice.
function recordId(...e){let t=5381,n=52711;for(let r of JSON.stringify(e)){let i=r.codePointAt(0);t=t*33^i,n=n*31^i}return`r${(t>>>0).toString(36)}${(n>>>0).toString(36)}`}

// Alarm limits are part of the shared state, as one text, so they stay and every medic has the same.
var LIMITS={text:"",map:{}};
function limitMap(){let e=Q4().alarmLimits||"{}";if(e!==LIMITS.text){let t=null;try{t=JSON.parse(e)}catch{}LIMITS={text:e,map:{}};for(let n of Object.keys(a2))$l(t?.[n],a2[n])&&(LIMITS.map[n]=t[n])}return LIMITS.map}
function saveLimit(e,t){er({alarmLimits:JSON.stringify({...limitMap(),[e]:t})})}

Object.assign(window.tp,{
clock(e,t,n,r,i,L,o=1){let l=e;for(;l<1980;)l+=28;let a=Date.UTC(l,t-1,n,r,i,L);Number.isFinite(a)&&(CLOCK={at:Date.now(),base:a,rate:o>0?o:1},gset({}))},
casualty(e){let t=String(e||""),n=GAME.last;if(t===GAME.cas)return;gset({cas:t,last:t||n,seen:[!1,!1]}),t&&n&&t!==n&&window.dispatchEvent(new CustomEvent("tempus:casualty"))},
sensors(e){let t=Array.isArray(e)?e.map(Boolean):null;gset({sensors:t,seen:t?[GAME.seen[0]||t[0],GAME.seen[1]||t[1]]:[!1,!1]})},
trend(e,t){let n=Date.now();gset({rows:(Array.isArray(e)?e:[]).map(([r,...i])=>({t:n-(t-r)*1e3,v:i}))})},
ls(e){let t=Date.now();gset({ls:(Array.isArray(e)?e:[]).map(([n,r,i])=>({t:t-n*1e3,j:r,s:!!i}))})},
batdok(e){gset({batdok:!!e})},
fill(e){let[t,n]=fillCard(Q4().tc3CardJSON||"",e);n?(er({tc3CardJSON:JSON.stringify(t)}),gflash(`Patient record updated (${n} new)`)):gflash("Nothing new from patient")},
hist(e){loadHist(e)},
flash(e){gflash(e)},
// (t: another medic started it, so this screen only shows it and does not report a start of its own)
nibp(e,t){setTimeout(()=>window.dispatchEvent(new CustomEvent("tempus:nibp",{detail:!!t})),Number.isFinite(e)?e:1500)}});

// Alarms. Each one waits for the trigger delay by itself, so one never hides or restarts another.
var ALARMTEXT={asys:"Asystole",vf:"VF",vt:"VT",apn:"No breaths",hr:"Heart rate",pr:"Pulse rate",spo2:"SpO\u2082",sphb:"SpHb",rr:"Resp",co2:"ETCO\u2082",sys:"NIBP Sys",dia:"NIBP Dia",mean:"NIBP Mean",t1:"T1",ecgoff:"ECG leads off",oxoff:"SpO\u2082 sensor off"},ALARMRED=["asys","vf","vt","apn"],ALARMAT={};
var SWITCHES=[["ECG","HR"],["Pulse ox.","SpO\u2082"],["Capno","ETCO\u2082"],["Resp","Resp"],["Temp","Temp"],["NIBP","NIBP"]];
function alarmText(e){let t=String(e),n=t.slice(-1);if(n!=="-"&&n!=="+")return ALARMTEXT[t]||"";let r=ALARMTEXT[t.slice(0,-1)];return r?r+(n==="-"?" low":" high"):""}
function overLimit(e,t){let[n,r]=U(t);return!Number.isFinite(e)?"":n!=="OFF"&&e<Number(n)?"-":r!=="OFF"&&e>Number(r)?"+":""}
// What is wrong at this moment, the worst first. The rhythm has a name only when the monitor can read one (not during CPR).
function alarmsNow(e){
let t=Xn("alarms",Q4().alarms,W2)?Q4().alarms:W2,n=[],r=(L,o,l,a)=>{let c=t[L]===!1?"":overLimit(l,a);c&&n.push(o+c)};
let i=t.ECG&&Q4().analysis!==!1&&Number.isFinite(e.electricalHR)?{1:"asys",2:"vf",3:"vt",4:"vt",102:"vt"}[e.code]:"";
i&&n.push(i),t.Resp&&e.resp===0&&n.push("apn");
i||r("ECG",isPulse(e)?"pr":"hr",z0(e),"hrLimits");
r("Pulse ox.","spo2",e.spo2,"spo2Limits"),r("Resp","rr",e.resp,"respLimits"),r("Capno","co2",e.etco2,"co2Limits"),r("NIBP","sys",e.sys,"bpLimits"),r("NIBP","dia",e.dia,"bpDiaLimits"),r("NIBP","mean",e.mean,"bpMeanLimits"),r("Pulse ox.","sphb",e.sphb,"sphbLimits"),r("Temp","t1",e.t1,"temperatureLimits");
GAME.cas&&GAME.sensors&&(t.ECG&&GAME.seen[0]&&!GAME.sensors[0]&&n.push("ecgoff"),t["Pulse ox."]&&GAME.seen[1]&&!GAME.sensors[1]&&n.push("oxoff"));
return n}
function watchAlarms(e){
let t=pNow(),n=alarmsNow(e),r=Q4().alarmDelay,i=(Xn("alarmDelay",r,4)?r:4)*1e3;
for(let o of Object.keys(ALARMAT))n.includes(o)||delete ALARMAT[o];
let L=n.filter(o=>(ALARMAT[o]??=t,t-ALARMAT[o]>=(o==="apn"?Number(U("apnoea")[0])*1e3:i)));
L.includes("apn")&&(L=L.filter(o=>o!=="rr-"));
L.join()!==GAME.alarms.join()&&gset({alarms:L})}
function stopAlarms(){ALARMAT={},gset({alarms:[],seen:[GAME.sensors?.[0]||!1,GAME.sensors?.[1]||!1]})}
// Is one of these values in alarm, for the mark on its limits and in the footer.
function inAlarm(...e){return e.some(t=>GAME.alarms.includes(t)||GAME.alarms.includes(t+"-")||GAME.alarms.includes(t+"+"))}
function sideAlarm(e,t){return e.some(n=>GAME.alarms.includes(n+t)||n+t==="rr-"&&GAME.alarms.includes("apn"))?"on":void 0}
function isPulse(e){return Number.isFinite(e.spo2)&&(!Number.isFinite(e.electricalHR)||Q4().hrSource==="Pulse")}
function rateName(e){return isPulse(e)?"PR":"HR"}
// Each alarm shows for 2 s in turn. One that kills in minutes takes every second place, however many others there are.
function shownAlarm(e,t){let n=e.filter(i=>ALARMRED.includes(i)),r=e.filter(i=>!ALARMRED.includes(i));return n.length?t%2===0||!r.length?n[Math.floor(t/2)%n.length]:r[Math.floor(t/2)%r.length]:r[t%r.length]}
function BellOff(){return elem("svg",{viewBox:"0 0 26 26","aria-hidden":"true"},elem("path",{d:"M8 14c3-2 1-7 5-8 4 1 2 6 5 8zM11 16h4",fill:"currentColor",stroke:"currentColor"}),elem("path",{d:"M5 21L21 5",stroke:"currentColor",strokeWidth:"2.4"}))}
function Battery({className:e}){return elem("span",{className:e,"aria-label":"Battery"},elem("i",null))}
function StatusBar({v:e,openCard:t}){
let n=useGame(),[r]=z("tc3CardJSON",JSON.stringify(u2())),i=O2(r).patient,[L]=z("alarms",W2),[o]=z("cardPatient",""),[,l]=(0,I.useState)(0),a=(0,I.useRef)(e);
a.current=e;
(0,I.useEffect)(()=>{let S=setInterval(()=>{watchAlarms(a.current),l(P=>P+1)},1e3);return()=>{clearInterval(S),stopAlarms()}},[]);
(0,I.useEffect)(()=>{watchAlarms(e)},[e]);
// A screen in the world waits for the card of the new casualty. Until then it shows no name, never the old one.
let c=B0==="mirror"&&!!o&&!!n.cas&&o!==n.cas,m=SWITCHES.filter(([S])=>L[S]===!1).map(([,S])=>S),g="",h="bell",y="";
if(n.flash&&n.flashEnd>pNow())g=n.flash;
else if(n.alarms.length){let S=shownAlarm(n.alarms,Math.floor(pNow()/2e3));g=alarmText(S),h="warning",y=ALARMRED.includes(S)?"has-alarm is-red":"has-alarm"}
else if(!n.cas||n.sensors&&!n.sensors.some(Boolean))g="No sensors connected";
else if(m.length)g=m.length===SWITCHES.length?"All alarms off":`Alarms off: ${m.length===SWITCHES.length-1?`all but ${SWITCHES.find(([S])=>L[S]!==!1)[1]}`:m.join(", ")}`,h="off";
else g="No Alarms Active";
return elem("header",{className:"status-bar"},
elem("div",{className:"clock-battery"},elem("time",{className:"clock"},De(mNow())),elem(Battery,{className:"battery"})),
elem("button",{className:"patient-name","aria-label":"Patient record and TC3 card",title:"TC3 Card",onClick:t},elem("span",null,!c&&i.name||"(Patient name not set)"),elem("span",null,"Adult")),
elem("div",{className:`status-message ${y} ${g.length>24?"is-long":""}`},elem("button",{className:"status-bell","aria-label":"All alarms",onClick:()=>window.dispatchEvent(new Event("tempus:alarms"))},h==="off"?elem(BellOff):elem(Tt,{type:h})),elem("span",{role:"status"},g)))}

function lsAge(e){let t=Math.max(0,Math.floor((Date.now()-e)/1e3)),n=Math.floor(t/60);return n<60?`${String(n).padStart(2,"0")}:${String(t%60).padStart(2,"0")} ago`:`${Math.floor(n/60)} h ${n%60} min ago`}
function LsPanel(){
let e=useGame().ls,[,t]=(0,I.useState)(0);
(0,I.useEffect)(()=>{if(!e.length)return;let r=setInterval(()=>t(i=>i+1),1e3);return()=>clearInterval(r)},[e.length>0]);
if(!e.length)return elem("div",{className:"unused-panel"},elem("div"));
let n=e[e.length-1];
return elem("div",{className:"unused-panel ls-panel"},elem("b",null,e.length>=10?"LS: 10+ shocks":`LS: ${e.length} shock${e.length===1?"":"s"}`),elem("span",null,`last ${n.j} J${n.s?" sync":""}`),elem("span",null,lsAge(n.t)))}

function StartRow({busy:e,pressure:t,msg:n,onClick:r}){return elem("button",{className:"menu-row",onClick:r},elem("span",null,e?"Stop":"Start"),(e||n)&&elem("span",{className:"row-reading"},e?`Cuff ${t} mmHg`:n),elem(ws))}

// All Alarms: only what is checked. The switches of a page belong to the rows beside them.
function AllAlarms({v:e,back:t}){
let[n,r]=(0,Q.useState)(0),[i,L]=(0,Q.useState)(null),[o,l]=z("alarms",W2),[a,c]=z("alarmDelay",4),[m]=z("temperatureUnit","\xB0F"),[g]=z("co2Unit","mmHg"),h=()=>l(p=>Object.fromEntries(Object.keys(p).map(s=>[s,!0])));
let y=(p,s)=>elem(R2,{key:p,value:p4(p,a2[p],m,g).values.join(" ... "),onClick:()=>L({key:p,config:p4(p,{...a2[p],parent:"All Alarms Menu",...s?{title:s}:{}},m,g)})},(s||a2[p].title).replace("\xB0F",m).replace("mmHg",p==="co2Limits"?g:"mmHg"));
let v=[
[["ECG"],elem(R2,{key:"delay",value:a,onClick:()=>c(p=>(p+1)%9)},"Alarm trigger delay (secs)"),y("hrLimits")],
[["Pulse ox."],y("spo2Limits"),y("sphbLimits")],
[["Capno","Resp","Temp"],y("co2Limits"),y("apnoea","No breaths (sec)"),y("respLimits"),y("temperatureLimits")],
[["NIBP"],y("bpLimits","NIBP systolic limits (mmHg)"),y("bpMeanLimits","NIBP mean limits (mmHg)"),y("bpDiaLimits","NIBP diastolic limits (mmHg)")]],S=v.length-1,P=v[n];
if(i)return elem(d.Fragment,null,elem(Ql,{config:i.config,limitKey:i.key,onBack:()=>L(null)}),elem(b4,{v:e}));
return elem(d.Fragment,null,
elem("section",{className:"d-alarm-panel"},
elem(Zl,{title:"All Alarms Menu",page:`${n+1} of ${S+1}`}),
elem("div",{className:"d-alarm-rows"},...P.slice(1)),
elem("div",{className:"d-alarm-rail"},elem(Hl,{direction:"up",label:"Previous alarm page",disabled:n===0,onClick:()=>r(p=>p-1)}),elem("i",{style:{"--position":`${n/S*100}%`}}),elem(Hl,{direction:"down",label:"Next alarm page",disabled:n===S,onClick:()=>r(p=>p+1)})),
elem("aside",{className:"d-alarm-side"},
elem("button",{className:"d-plain-action",onClick:h},"All alarms on"),
n===0&&elem("button",{className:"d-plain-action",onClick:()=>{h(),c(4),er({alarmLimits:"{}"})}},"Reset to",elem("br"),"defaults"),
elem("div",{className:"d-alarm-switches"},...P[0].map(p=>elem("div",{key:p,className:"d-alarm-switch"},p," Alarms",elem(S0,{label:`${p} alarms`,value:o[p],onChange:s=>l(f=>({...f,[p]:s}))})))),
elem(St,{onClick:t},"Back"))),
elem(b4,{v:e}))}

function EcgSettings({v:e,back:t,open:n,gain:r,setGain:i,hrLead:L,setHrLead:o}){
let l=[1,2,5,10,20,40],[a,c]=(0,I.useState)(1),[m,g]=z("analysis",!0),[h,y]=z("cardiacSpeed","25"),[v,S]=z("hrSource","ECG");
return elem(w4,{title:"ECG Settings",page:`${a} of 2`,color:"#a1ff29",v:e,onBack:t,up:a>1?()=>c(1):null,down:a<2?()=>c(2):null,side:elem(k4,{kind:"ecg",v:e,open:n})},...a===1?[
elem(g1,{key:"limits",onClick:()=>n("hrLimits")},"Heart rate limits (bpm)",elem("span",{className:"row-reading"},c2("hrLimits"))),
elem("div",{key:"lead",className:"setting-row"},"Heart rate lead",elem("div",{className:"choice-group"},...["I","II"].map(P=>elem("button",{key:P,className:L===P?"active":"",onClick:()=>{o(P),window.dispatchEvent(new CustomEvent("tempus:hr-lead",{detail:P}))}},"Lead ",P)))),
elem(g1,{key:"leads",onClick:()=>n("leads")},"Waveform / Lead selection"),
elem("div",{key:"source",className:"setting-row"},"HR/PR source",elem(Et,{options:["ECG","Pulse"],value:v,onChange:S})),
elem("div",{key:"gain",className:"setting-row"},"ECG gain (mm/mV)",elem(Dn,{value:r,label:"ECG gain",down:()=>i(l[Math.max(0,l.indexOf(r)-1)]),up:()=>i(l[Math.min(l.length-1,l.indexOf(r)+1)])})),
elem(g1,{key:"twelve",onClick:()=>n("diagnostic")},"View 12 lead ECG")]:[
elem("div",{key:"analysis",className:"setting-row"},"Arrhythmia analysis",elem(Pt,{label:"Arrhythmia analysis",value:m,onChange:g})),
elem("div",{key:"speed",className:"setting-row"},"Cardiac",elem("br"),"wave speed (mm/s)",elem(Et,{options:["12.5","25","50"],value:h,onChange:y})),
elem("div",{key:"rest",className:"menu-spacer"})])}

// Snapshots and the event list. The list is what the card holds: nothing on it was made up by the screen.
function snapIn(e){return{id:$1(e.id)||ge(),time:e.time,hr:s2(e.hr,0,300),pulse:e.pulse===!0,resp:s2(e.resp,0,100),spo2:s2(e.spo2,0,100),sys:s2(e.sys,0,300),dia:s2(e.dia,0,250),etco2:s2(e.etco2,0,150),t1:s2(e.t1,32,122)}}
function snapLine(e){let t=[];e.hr!==null&&t.push(`${e.pulse?"PR":"HR"} ${e.hr}`),e.sys!==null&&e.dia!==null&&t.push(`BP ${e.sys}/${e.dia}`),e.spo2!==null&&t.push(`SpO\u2082 ${e.spo2}%`),e.resp!==null&&t.push(`Resp ${e.resp}`);if(e.etco2!==null){let n=Q4().co2Unit==="kPa"?"kPa":"mmHg";t.push(`ETCO\u2082 ${n==="kPa"?Ae(e.etco2,n).toFixed(1):e.etco2}`)}if(e.t1!==null){let n=Q4().temperatureUnit==="\xB0C"?"\xB0C":"\xB0F";t.push(`T1 ${Z2(e.t1,n).toFixed(1)}${n}`)}return t.join("  ")}
function takeSnapshot(e){let t=snapIn({...e,id:ge(),time:mNow(),hr:z0(e),pulse:isPulse(e)});if(!snapLine(t)){gflash("No readings to save");return}let n=O2(Q4().tc3CardJSON||"");er({tc3CardJSON:JSON.stringify({...n,snapshots:[...n.snapshots,t].slice(-30)})})&&gflash("Snapshot saved")}
function tqLimb(e){return`${e.x<50===(e.side!=="back")?"right":"left"} ${e.y<50?"arm":"leg"}`}
function cardEvents(e,t){return[
...e.interventions.map(n=>({id:n.id,time:n.time,name:n.label,note:""})),
...e.records.map(n=>({id:n.id,time:n.time,name:n.name,note:`${n.dose} ${n.unit} ${n.route}`.trim()})),
...e.injuries.map(n=>n.kind==="tq"?{id:n.id,time:n.time,name:"Tourniquet",note:tqLimb(n)}:{id:n.id,time:n.time,name:"Injury",note:n.mechanism}),
...e.observations.map(n=>({id:n.id,time:n.time,name:`AVPU ${n.avpu}`,note:n.pain===null?"":`Pain ${n.pain}`})),
...e.snapshots.map(n=>({id:n.id,time:n.time,name:"Snapshot",note:snapLine(n)})),
...t.map((n,r)=>({id:`ls${r}`,time:clockAt(n.t),name:"LS shock",note:`${n.j} J${n.s?" sync":""}`}))].filter(n=>Number.isFinite(n.time)).sort((n,r)=>r.time-n.time)}

// Trends: the rows of the game, one a minute, at most an hour. [hr, sys, dia, spo2, rr, co2, temp C], -1 = no sensor then.
var TREND={HR:{at:0,top:200,step:20,color:"#00ed00"},NIBP:{at:1,top:220,step:20,color:"#fff"},RESP:{at:4,top:50,step:5,color:"#ffff00"},SpO2:{at:3,top:100,step:5,color:"#00b9f0"},ETCO2:{at:5,top:100,step:10,color:"#ffa500"},TEMP:{at:6,top:42,step:1,color:"#00ddc8"}};
function trendScale(e,t,n){let r=TREND[e];return e==="ETCO2"&&n==="kPa"?{...r,top:13.5,step:1.5}:e==="TEMP"&&t==="\xB0F"?{...r,top:108,step:2}:r}
function trendValue(e,t,n,r,i=TREND[e].at){let L=t.v[i];return!Number.isFinite(L)||L<0?null:e==="ETCO2"&&r==="kPa"?Ae(L,r):e==="TEMP"&&n==="\xB0F"?L*9/5+32:L}
function TrendGraph({rows:e,events:t,picks:n,shown:r,minutes:i,end:L,tempUnit:o,co2Unit:l}){
let a=L-i*6e4,c=S=>55+(S-a)/(i*6e4)*530,m=e.filter(S=>S.t>=a&&S.t<=L),g=[],h=[],y=-1e9;
n.forEach(S=>{
let p=trendScale(S,o,l),s=N=>Math.max(2,Math.min(239,20+(p.top-N)/p.step*22)),f=[],x=null;
m.forEach((N,b)=>{
let k=trendValue(S,N,o,l),w=c(N.t);
if(k===null){S!=="NIBP"&&(x=null);return}
if(S==="NIBP"){let R=trendValue(S,N,o,l,2);R!==null&&f.push(elem("path",{key:`b${b}`,d:`M${w.toFixed(1)} ${s(k).toFixed(1)}V${s(R).toFixed(1)}m-4 0h8M${(w-4).toFixed(1)} ${s(k).toFixed(1)}h8`,stroke:p.color,strokeWidth:"1.7",fill:"none"}));return}
x!==null&&N.t-x.t<=15e4&&f.push(elem("path",{key:`l${b}`,d:`M${x.x.toFixed(1)} ${x.y.toFixed(1)}L${w.toFixed(1)} ${s(k).toFixed(1)}`,stroke:p.color,strokeWidth:"1.7"})),f.push(elem("circle",{key:`c${b}`,cx:w.toFixed(1),cy:s(k).toFixed(1),r:"1.9",fill:p.color})),x={t:N.t,x:w,y:s(k)}});
g.push(elem("g",{key:S},...f))});
r&&[...t].reverse().forEach(S=>{let P=realAt(S.time);if(P<a||P>L)return;let p=c(P),s=p-y>74;s&&(y=p),h.push(elem("g",{key:S.id},elem("path",{d:`M${p.toFixed(1)} 8V241`,stroke:"#8a8a8a",strokeWidth:"1"}),elem("path",{d:`M${p.toFixed(1)} 2l5 6-5 6-5-6z`,fill:"#b8e500"}),s&&elem("text",{x:p>470?p-8:p+8,y:"13",textAnchor:p>470?"end":"start",fill:"#d9ef8a",fontSize:"11"},S.name.slice(0,14))))});
let v=(S,P)=>{let p=trendScale(S,o,l),s=S==="ETCO2"&&l==="kPa"?1:0;return Array.from({length:10},(f,x)=>elem("text",{key:`${S}${x}`,x:P?"589":"50",y:25+x*22,textAnchor:P?"start":"end",fill:p.color},(p.top-x*p.step).toFixed(s)))};
return elem("div",{className:"d-graph"},
elem("svg",{viewBox:"0 0 640 258","aria-label":"Trend graph"},
elem("defs",null,elem("pattern",{id:"d-grid",width:"21.2",height:"22",patternUnits:"userSpaceOnUse",x:"55",y:"20"},elem("path",{d:"M21.2 0H0V22",fill:"none",stroke:"#2a2a2a",strokeWidth:".7"}))),
elem("rect",{x:"55",width:"530",height:"241",fill:"url(#d-grid)"}),...h,...g,...v(n[0],!1),...n[1]?v(n[1],!0):[],
!m.length&&elem("text",{x:"320",y:"128",textAnchor:"middle",fill:"#ccc",fontSize:"17"},e.length?"No readings in this time":"No readings yet")),
elem("div",{className:"d-timeline real"},...Array.from({length:6},(S,P)=>elem("span",{key:P,style:{left:`${(55+P*106)/6.4}%`}},De(clockAt(a+P*i*12e3))))))}
// One column per step, the newest first. A pressure between two columns belongs to the later one: left out, it looks as if none was taken.
function trendColumns(e,t){
let L=[],o=null;
for(let c of[...e].reverse()){if(o===null||o-c.t>=t*6e4-2e4){L.push({t:c.t,v:[...c.v]}),o=c.t;continue}let m=L[L.length-1].v;m[1]<0&&c.v[1]>=0&&(m[1]=c.v[1],m[2]=c.v[2])}
return L}
function TrendTable({rows:e,step:t,skip:n,tempUnit:r,co2Unit:i}){
let L=trendColumns(e,t).slice(n,n+7).reverse();
let l=(c,m,g=0)=>{let h=trendValue(c,m,r,i);return h===null?"--":h.toFixed(g)},a=[["HR (bpm)","#00ed00",c=>l("HR",c)],["NIBP (mmHg)","#fff",c=>trendValue("NIBP",c,r,i)===null?"--":`${c.v[1]}/${c.v[2]}`],["Resp. (rpm)","#ffff00",c=>l("RESP",c)],[`ETCO\u2082 (${i})`,"#ffa500",c=>l("ETCO2",c,i==="kPa"?1:0)],["SpO\u2082 (%)","#00bff2",c=>l("SpO2",c)],[`T1 (${r})`,"#00ddc8",c=>l("TEMP",c,1)]];
return elem(d.Fragment,null,
elem("div",{className:"d-table-labels"},elem("span",null,"Date"),elem("span",null,"Time"),...a.map(([c,m])=>elem("span",{key:c,style:{color:m}},c))),
L.length?null:elem("div",{className:"trend-empty"},"No readings yet"),
...L.map((c,m)=>elem("div",{key:c.t,className:"d-table-column"},elem("span",null,m===L.length-1?new Date(clockAt(c.t)).toLocaleDateString("en-GB",{day:"2-digit",month:"short",timeZone:"UTC"}):""),elem("span",null,De(clockAt(c.t))),...a.map(([g,h,y])=>elem("span",{key:g,style:{color:h}},y(c))))))}
function Trends({v:e,back:t,tab:n="Graph"}){
let r=useGame(),[i,L]=(0,Q.useState)(n),[o,l]=(0,Q.useState)(["HR","SpO2"]),[a,c]=(0,Q.useState)(!0),[m,g]=(0,Q.useState)(20),[h,y]=(0,Q.useState)(0),[v,S]=(0,Q.useState)(1),[P,p]=(0,Q.useState)(0),[s]=z("tc3CardJSON",JSON.stringify(u2())),[f]=z("temperatureUnit","\xB0F"),[x]=z("co2Unit","mmHg"),N=cardEvents(O2(s),r.ls),b=Date.now(),k=r.rows,w=k.length?k[0].t:b,R=Math.max(0,Math.ceil((b-w)/6e4)-m/2),O=k.length?Math.ceil(((k[k.length-1].t-w)/6e4+1)/v):0,V=Math.max(0,O-7),A=Math.min(h,R),B=Math.min(P,V);
let W=q=>l(j=>j.includes(q)?j.length>1?j.filter(X=>X!==q):j:[j[j.length-1],q]),E=elem(St,{onClick:t},"Back");
return elem(d.Fragment,null,
elem("section",{className:`d-trends ${i==="Graph"?"":"table"}`},
elem("nav",{className:"d-tabs"},...["Graph","Table","Events"].map(q=>elem("button",{key:q,className:i===q?"selected":"",onClick:()=>L(q)},q))),
i==="Graph"?elem(d.Fragment,null,
elem(TrendGraph,{rows:k,events:N,picks:o,shown:a,minutes:m,end:b-A*6e4,tempUnit:f,co2Unit:x}),
elem("div",{className:"d-trend-controls"},
elem("button",{className:"d-vital-page","aria-label":"Earlier",disabled:A>=R,onClick:()=>y(Math.min(R,A+m/2))},elem(P1,{direction:"left"})),
elem("div",{className:"d-vital-choices trend-choices"},...Object.keys(TREND).map(q=>elem("button",{key:q,className:o.includes(q)?"selected":"",style:{color:TREND[q].color},onClick:()=>W(q)},q))),
elem("button",{className:"d-vital-page","aria-label":"Later",disabled:A<=0,onClick:()=>y(Math.max(0,A-m/2))},elem(P1,{direction:"right"})),
elem("div",{className:"d-centre-zoom"},elem("button",{onClick:()=>y(0)},"Now"),elem("button",{onClick:()=>g(q=>q===60?20:q===20?10:60)},"Zoom",elem("small",null,`${m} min`))),
elem("div",{className:"d-trend-right"},elem("label",null,"Events",elem(S0,{label:"Trend events",value:a,onChange:c})),E))):
i==="Table"?elem(d.Fragment,null,
elem("div",{className:"d-trend-table real"},elem(TrendTable,{rows:k,step:v,skip:B,tempUnit:f,co2Unit:x}),
elem("div",{className:"d-table-scroll"},elem("button",{"aria-label":"Later readings",disabled:B<=0,onClick:()=>p(Math.max(0,B-1))},elem(l2,{kind:"up"})),elem("button",{"aria-label":"Earlier readings",disabled:B>=V,onClick:()=>p(Math.min(V,B+1))},elem(l2,{kind:"down"})))),
elem("div",{className:"d-table-controls"},elem("div",{className:"d-time-choices"},...[[1,"1 min"],[5,"5 mins"]].map(([q,j])=>elem("button",{key:q,className:v===q?"selected":"",onClick:()=>{S(q),p(0)}},j))),E)):
elem(d.Fragment,null,
elem("div",{className:"trend-events"},...N.length?N.map(q=>elem("div",{key:q.id},elem("time",null,De(q.time)),elem("b",null,q.name),elem("span",null,q.note))):[elem("p",{key:"none"},"No events yet")]),
elem("div",{className:"d-table-controls"},elem("div",{className:"d-time-choices"}),E))),
elem(b4,{v:e}))}

// The menu behind the Main Menu key and the page behind the Display key.
function sideAlarms(e){return[elem("button",{key:"alarms",className:"side-action",onClick:()=>e("alarms")},"All",elem("br"),"Alarms",elem("span",{className:"action-icon alarm"},elem(Tt,{type:"bell"}))),elem("button",{key:"trends",className:"side-action",onClick:()=>e("trends")},"Trends",elem("span",{className:"action-icon trend"},elem(Tt,{type:"trend"})))]}
function MainMenu({v:e,back:t,open:n}){return elem(w4,{title:"Main Menu",page:"",v:e,onBack:t,side:elem(u.Fragment,null,...sideAlarms(n),elem("button",{className:"side-action plain",onClick:()=>n("tc3")},"Patient",elem("br"),"record"),elem("button",{className:"side-action plain",onClick:()=>n("display")},"Display"))},...[["ecg","ECG"],["nibp","NIBP"],["spo2","Pulse oximeter"],["co2","Capnometer"],["temp","Temperature"],["diagnostic","12 lead ECG"]].map(([r,i])=>elem(g1,{key:r,onClick:()=>n(r)},i)))}
function DisplayMenu({v:e,back:t}){
let[n,r]=z("largePleth",!1),[i,L]=z("cardiacSpeed","25"),[o,l]=z("respSpeed","6.25"),[a,c]=z("highContrast",!1);
return elem(w4,{title:"Display",page:"",v:e,onBack:t},
elem("div",{className:"setting-row"},"High contrast",elem(Pt,{label:"High contrast",value:a,onChange:c})),
elem("div",{className:"setting-row"},"Large pleth waveform",elem(Pt,{label:"Large pleth waveform",value:n,onChange:r})),
elem("div",{className:"setting-row"},"Cardiac",elem("br"),"wave speed (mm/s)",elem(Et,{options:["12.5","25","50"],value:i,onChange:L})),
elem("div",{className:"setting-row"},"Respiration wave",elem("br"),"speed (mm/s)",elem(Et,{options:["3.1","6.25","12.5"],value:o,onChange:l})),
elem("div",{className:"menu-spacer"}))}

// 12 lead: what the recording shows, in words. The rhythm code of the game, not a guess of the page. -1: compressions hide it.
function ecgReading(e){let t=Number.isFinite(e?.electricalHR)?e.electricalHR:e?.hr,n=Number.isInteger(e?.code)?e.code:e?.rhythm,r={[-1]:"Movement, no reading",1:"Asystole",2:"Ventricular fibrillation",3:"Ventricular tachycardia",4:"Ventricular tachycardia",5:"Organized rhythm",100:"Atrial fibrillation, fast",101:"Atrial tachycardia",102:"Torsades de pointes",103:"Atrial fibrillation",104:"Supraventricular tachycardia"}[n];return r||(n===0&&Number.isFinite(t)?t<60?"Sinus bradycardia":t>100?"Sinus tachycardia":"Sinus rhythm":"No reading")}
function ecgRate(e){let t=Number.isFinite(e?.electricalHR)?e.electricalHR:e?.hr;return Number.isFinite(t)&&t>0&&![-1,2].includes(e.code)?`Rate ${t}`:""}
function RecordLeft({start:e}){let[,t]=(0,Q.useState)(0);return(0,Q.useEffect)(()=>{let n=setInterval(()=>t(r=>r+1),250);return()=>clearInterval(n)},[]),`${Math.max(0,Math.ceil(10-(pNow()/1e3-e)))} s`}

// Send to the medic's device (BATDOK). Without it, or without a casualty, the key says so.
function gameSend(e){
if(!GAME.batdok){gflash("No receiving device");return}
if(!GAME.cas){gflash("No casualty connected");return}
if(pNow()<SENDAT)return;
SENDAT=pNow()+3e3,chunks(e.map(t=>t.map(n=>String(n).replace(/[\t\n]/g," ")).join("\t")).join("\n"),(t,n,r)=>Ot("send",t,n,r)),gflash("Sent to BATDOK")}
function cardLine(e){
let t=e.patient,n=[["Name",t.name],["Age",t.age],["ID",t.id],["Allergy",t.allergy],["Unit",[t.service,t.unit].filter(Boolean).join(" ")],["Evac",e.urgency]].filter(([,i])=>i).map(([i,L])=>`${i} ${L}`),r=i=>`${i.name}${i.note?` ${i.note}`:""} ${De(i.time)}`;
return[...n,...cardEvents({...e,snapshots:[],observations:[]},[]).reverse().map(r),e.notes&&`Notes: ${e.notes}`].filter(Boolean).join("; ").slice(0,600)||"No entries"}
function sendCard(){gameSend([["card"],["Tempus TC3 card",cardLine(O2(Q4().tc3CardJSON||""))]])}
function sendEcg(e){gameSend([["ecg"],["12 lead ECG",[`Recorded ${De(e.timestamp)}`,ecgReading(e.v),ecgRate(e.v)].filter(Boolean).join(", ")]])}
// B452, "Update from patient" on the TC3 card: a press asks the game what it knows of the casualty on this monitor
// (fn_tempusFill.sqf). Only what the card does not have yet is added; nothing on the card is changed or taken away.
var FILLKEYS={npa:"NPA",ett:"ET-Tube",sga:"SGA",cric:"Cric",o2:"O\u2082",tube:"Chest Tube",ncd:"Needle-D",seal:"Chest Seal",dressing:"Dressing",splint:"Splint",hpmk:"Hypothermia"};
var FILLTQ={2:[70,34],3:[30,34],4:[57,66],5:[43,66]};
function fillText(e,t=60){return Array.isArray(e)?String.fromCodePoint(...e.filter(n=>Number.isInteger(n)&&n>31&&n<1114112&&(n<55296||n>57343))).trim().slice(0,t):""}
function fillTime(e){if(!Array.isArray(e)||e.length<6||!e.every(Number.isFinite))return mNow();let t=e[0];for(;t<1980;)t+=28;let n=Date.UTC(t,e[1]-1,e[2],e[3],e[4],e[5]);return Number.isFinite(n)&&n<=mNow()?n:mNow()}
function askFill(){if(!GAME.cas){gflash("No casualty connected");return}Ot("fill")}
function fillCard(e,t){
let n=O2(e),r=0,[i,L,o,l]=Array.isArray(t)?t:[],a=fillText(i);
!n.patient.name.trim()&&a&&(n.patient={...n.patient,name:a},r++);
for(let c of Array.isArray(L)?L:[]){
let m=FILLTQ[c?.[0]];
if(!m)continue;
let g={id:ge(),side:"front",kind:"tq",mechanism:"TQ",x:m[0],y:m[1],time:clockAt(Date.now()-(Number.isFinite(c[1])&&c[1]>0?c[1]:0)*1e3)};
n.injuries.some(h=>h.kind==="tq"&&tqLimb(h)===tqLimb(g))||(n.injuries=[...n.injuries,g].slice(-200),r++)}
for(let c of Array.isArray(o)?o:[]){
let m=FILLKEYS[fillText(c?.[0])];
!m||n.interventions.some(g=>g.label===m)||(n.interventions=[...n.interventions,{id:ge(),label:m,time:fillTime(c[1])}],r++)}
for(let c of Array.isArray(l)?l:[]){
if(!Array.isArray(c))continue;
let m=fillText(c[0]),g=fillText(c[2]);
!m||!g||n.records.some(h=>h.id==="g"+m)||(n.records=[...n.records,{id:"g"+m,time:fillTime(c[6]),kind:c[1]?"fluid":"drug",name:g,dose:fillText(c[3],12),unit:fillText(c[4],12),route:fillText(c[5],12)}].slice(-200),r++)}
return[n,r]}
/* B451 end */
'''

STYLE = r'''/* B451 begin */
.status-message.is-red{background:#d40000}
.limits .on,.vitals-footer .on{color:#000!important;background:#ff8a1f}
.limits .on{display:block;margin:0 -1px;border-radius:2px}
.vitals-footer b.on,.vitals-footer i.on{padding:1px 4px;border-radius:2px;font-style:normal}
.vitals-footer i{font-style:normal}
.ls-panel{display:flex;flex-direction:column;justify-content:center;gap:7px;padding:0 9px;font-size:15px;line-height:17px}
.ls-panel b{font-size:16px}
.temperature-panel .t-value.only{right:36px;top:24px;font-size:38px;line-height:42px;letter-spacing:-2px}
.temperature-panel .t-label.only{top:8px}
.temperature-panel .temperature-unit.only{top:72px}
.temperature-panel .limits.only{height:108px;justify-content:space-between;padding-top:7px;padding-bottom:6px}
.side-action.plain{padding:0 8px}
.d-tabs>button{color:#c8c8c8}
.d-tabs>button.selected{color:#fff}
.d-timeline.real>span{position:absolute;transform:translateX(-50%)}
.trend-choices{grid-template-columns:repeat(3,1fr)}
.d-vital-page:disabled,.d-table-scroll>button:disabled{opacity:.35}
.d-centre-zoom small{font-size:11px;line-height:11px;display:block}
.d-trend-table.real .d-table-labels>span:nth-child(n+3),.d-trend-table.real .d-table-column>span:nth-child(n+3){height:38px;line-height:38px;margin:0;font-size:16px}
.d-trend-table.real .d-table-column>span:nth-child(n+3){font-size:17px;letter-spacing:-.4px}
.d-trend-table.real .d-table-column{max-width:86px}
.d-trend-table.real .d-table-scroll{margin-left:auto}
.trend-empty{flex:1;display:grid;place-items:center;color:#ccc;font-size:17px}
.trend-events{position:absolute;inset:41px 4px 59px;overflow:auto;background:#000;scrollbar-width:thin;font-size:16px;line-height:20px}
.trend-events>div{display:grid;grid-template-columns:52px 178px 1fr;gap:8px;padding:6px 8px;border-bottom:1px solid #333}
.trend-events time{color:#95cfca;font-variant-numeric:tabular-nums}
.trend-events b{font-weight:700}
.trend-events p{margin:100px 0 0;text-align:center;color:#ccc}
.d-diagnostic-reading{flex:none;min-height:53px;border:1px solid #666;border-radius:6px;background:#111;padding:5px 6px;font-size:13px;line-height:15px;overflow-wrap:anywhere}
.d-diagnostic-reading b{display:block;font-weight:700;margin-bottom:3px}
.d-diagnostic-reading small{display:block;font-size:10px;line-height:12px;color:#bbb;margin-top:4px}
.tc3-tabs>.tc3-new{margin-left:auto;font-size:14px;background:#4e5559}
.tc3-tabs>.tc3-new+.tc3-back{margin-left:0}
.tc3-tabs>.tc3-fill+.tc3-new{margin-left:0}
.tc3-mark{font:700 24px Arial,sans-serif;fill:#fff;stroke:#000;stroke-width:5px;paint-order:stroke;pointer-events:none}
.hi-contrast .wave-row,.hi-contrast .metric,.hi-contrast .nibp-panel,.hi-contrast .unused-panel,.hi-contrast .temperature-panel,.hi-contrast .trace-label{background:#000}
.hi-contrast .limits,.hi-contrast .empty-limits,.hi-contrast .wave-row{border-color:#fff}
.hi-contrast .arrhythmia{color:#fff}
.hi-contrast .menu-panel,.hi-contrast .d-alarm-panel,.hi-contrast .d-limit-shell{background:#1c1c1c}
.hi-contrast .menu-row,.hi-contrast .setting-row,.hi-contrast .d-row,.hi-contrast .d-setting{background:#000;border-color:#aaa}
.battery:before{width:100%;background:#4fae4a}
.startup-battery>i{width:100%}
.status-message.is-long{font-size:13px}
.status-message>span{overflow:hidden;text-overflow:ellipsis}
.tc3-mark tspan{font-size:20px}
/* B451 end */
'''
