"""A theme migration must preserve native geometry and embedded-device wiring."""

from pathlib import Path
import re
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
BASELINE = "120ad64ee4eaf299ffce9c6f1dad150dc8763d9d"
NATIVE = (
    "acm_extended/config.cpp",
    "acm_extended/TransfusionMenu_Styles.hpp",
    "airway/RscHeadTilt.hpp",
    "airway/SurgicalAirway_Dialog.hpp",
    "breathing/RscUseBVM.hpp",
    "breathing/Stethoscope_Dialog.hpp",
    "card/ui/DD1380_dlg.hpp",
    "cbrn/RscAttributes.hpp",
    "circulation/Defibrillator_Monitor_Dialog.hpp",
    "circulation/MeasureBP_Dialog.hpp",
    "circulation/RscFeelPulse.hpp",
    "circulation/SyringeDraw_Dialog.hpp",
    "core/RscTitles.hpp",
    "zeus/RscAttributes.hpp",
)
DEVICES = ("acme_atak/ui/batdok.html", "acme_tempus/ui/tempus.html", "acme_tempusls/ui/tempusls.html")
GEOMETRY = re.compile(
    r'\b(x|y|w|h|left|top|offset(?:Pressed)?[XY]|rowHeight|idd|idc|size|sizeEx|'
    r'onLoad|onUnload|onButtonClick|action|onKeyDown)\s*=\s*("(?:[^"]|"")*"|[^;]+);'
)


# v1.4.1.2 (df9a5fa8) made the Tempus Pro NIBP cycle oscillometric: stepped cuff deflation, a stop from the screen,
# "NIBP failed" without a pulse, and the last result on a reopened screen. These are all of its edits to the bundled
# page script. Every other byte of the page is still held to the baseline.
TEMPUS_NIBP_EDITS = (
    ('nibp(',
     'nibp(e'),
    ('nibp")),',
     'nibp")),Number.isFinite(e)?e:'),
    ('nibp")}',
     'nibp")},nibpStopped(){B0==="dialog"&&Ot("nibpstop")},nibpStop(){window.dispatchEvent(new CustomEvent("tempus:nibpstop"))},lastBp(s,d,ago){window.dispatchEvent(new CustomEvent("tempus:bp",{detail:{sys:Number(s),dia:Number(d),ago:Math.max(0,Number(ago)||0)}}))},nibpPlan(s,d){s=Number.isFinite(s)?s:120,d=Number.isFinite(d)?d:80;let top=Math.min(280,Math.max(160,Math.ceil((s+40)/5)*5)),stop=Math.max(20,d-10),steps=Math.max(1,Math.ceil((top-stop)/5)),inf=1+top/80;return{top,steps,inf,hold:.6,step:.8,dump:1.2,total:inf+.6+steps*.8+1.2}},nibpCuff(G,t,v){let p,r=0;if(t<G.inf)p=G.top*(1-Math.pow(1-t/G.inf,1.6));else if(t<G.inf+G.hold)p=G.top;else{let u=t-G.inf-G.hold,k=Math.floor(u/G.step);if(k<G.steps){let f=u-k*G.step,a=G.top-5*k;p=f<.15?a-5*f/.15:a-5;let hr=Number.isFinite(v.hr)?v.hr:0,s=v.sys,d=v.dia;if(hr>=20&&s>=40&&Number.isFinite(d)){let m=d+(s-d)/3,w=.45*Math.max(10,s-d)+5,A=4*Math.exp(-Math.pow((p-m)/w,2)),ph=t*hr/60%1;r=A*Math.pow(Math.max(0,Math.sin(Math.PI*2*ph)),3)}}else p=(G.top-5*G.steps)*Math.exp(-(u-G.steps*G.step)*4)}return Math.max(0,Math.round(p+r))}'),
    ('cuffPressure:o',
     'cuffPressure:o,nibpMsg:nm'),
    ('a==="Auto"?`Auto - ${c} min`:a',
     'nm||(a==="Auto"?`Auto - ${c} min`:a)'),
    ('L8,bpTime:',
     'L8,bpTime:Hn?"--:--":'),
    ('f2]=(0,I.useState)(0),',
     'f2]=(0,I.useState)(0),[nbMsg,nbSetMsg]=(0,I.useState)(""),'),
    ('(){clearInterval(x1.current),ve.current=!1,d2(!1),f2(0)',
     '(){clearInterval(x1.current),ve.current=!1,d2(!1),f2(0),nbSetMsg("")'),
    (';return}ve.current=!0,d2(!0),f2(0);let _=performance.now(',
     ',window.tp?.nibpStopped?.();return}ve.current=!0,d2(!0),f2(0),nbSetMsg("");let _=performance.now(),G=window.tp.nibpPlan(te.current.sys,te.current.dia'),
    ('performance.now()-_;if(A>=6e3',
     '(performance.now()-_)/1e3;if(A>=G.total'),
    (',L($=>({...$,sys:te.current.sys,dia:te.current.dia,mean:te.current.mean,bpTime:De(Date.now())}));return}f2(Math.round(A<2500?A/2500*180:Math.max(0,180-(A-2500)/3500*180)',
     ';let c=te.current;if(c.sys>=40&&Number.isFinite(c.dia))L($=>({...$,sys:c.sys,dia:c.dia,mean:c.mean,bpTime:De(Date.now())}));else L($=>({...$,sys:null,dia:null,mean:null,bpTime:De(Date.now())})),nbSetMsg("NIBP failed");return}f2(window.tp.nibpCuff(G,A,te.current'),
    ('P4.current()}',
     'P4.current()},A=()=>{ve.current&&(clearInterval(x1.current),ve.current=!1,d2(!1),f2(0))},$=r1=>{let m2=r1.detail||{},ok=m2.sys>=40&&m2.dia>=1;ve.current||(L(Fe=>({...Fe,sys:ok?m2.sys:null,dia:ok?m2.dia:null,mean:ok?Math.round(m2.dia+(m2.sys-m2.dia)/3):null,bpTime:De(Date.now()-m2.ago)})),nbSetMsg(ok?"":"NIBP failed"))}'),
    ('()=>window.removeEventListener("tempus:nibp",_)',
     'window.addEventListener("tempus:nibpstop",A),window.addEventListener("tempus:bp",$),()=>{window.removeEventListener("tempus:nibp",_),window.removeEventListener("tempus:nibpstop",A),window.removeEventListener("tempus:bp",$)}'),
    ('cuffPressure:Un',
     'cuffPressure:Un,nibpMsg:nbMsg'),
)


# B451 made the Tempus LS keys and timers do what they show. Its reviewed edits have a file of their own.
def tempusls_page_edits():
    path = ROOT / "addons" / "acm_extended" / "tools" / "tempusls_page_edits_b451.py"
    names = {}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), names)
    return names["LS_EDITS"]


# B451 did the same for the Tempus Pro: these change regions as well, so the file applies them itself.
def tempus_pro_page(page):
    path = ROOT / "addons" / "acm_extended" / "tools" / "tempus_page_edits_b451.py"
    names = {"__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), names)
    return names["apply"](page)


def source(path):
    return (ROOT / "addons" / path).read_text(encoding="utf-8")


def baseline(path, revision=BASELINE):
    return subprocess.check_output(
        ["git", "show", f"{revision}:addons/{path}"], cwd=ROOT, text=True, encoding="utf-8"
    )


# The Megacode Kelly instructor panel was redesigned on purpose after B363: its whole layout is built at runtime
# (fn_megacodePanelLoad / fn_megacodeMenu) and its dialog class is now empty, so its static geometry is left out of
# this comparison. Everything else in config.cpp is still held to the baseline.
MEGACODE_PANEL = re.compile(r"(?s)// megacode kelly, the instructor control panel\..*?(?=// megacode laptop cable tuner\.)")


def geometry(text):
    return GEOMETRY.findall(MEGACODE_PANEL.sub("", text, count=1))


@pytest.mark.parametrize("path", NATIVE)
def test_native_geometry_and_handlers_keep_their_original_definitions(path):
    expected = baseline(path)
    if path == "acm_extended/config.cpp":
        # B415 assigned the IV-kit count a control ID. The B411 held-line change
        # removed obsolete tuner controls. Preserve exact geometry elsewhere.
        for expression, revision in (
            (r"(?ms)^        class IV_SlotHdr: IV_Title \{.*?^        \};", "e5a0b649"),
            (r"(?ms)^class ACME_HangBag_Tuner \{.*?^\};", "e5a0b649"),
        ):
            pattern = re.compile(expression)
            reviewed, = pattern.findall(baseline(path, revision))
            assert len(pattern.findall(expected)) == 1
            expected = pattern.sub(lambda _: reviewed, expected, count=1)
        # Reviewed change: the button passes no arguments of its own to a function that takes a medic.
        old, new = 'action = "call ACME_fnc_givePreparedBag";', 'action = "[] call ACME_fnc_givePreparedBag";'
        assert expected.count(old) == 1
        expected = expected.replace(old, new)
        # Reviewed removal (B452): the old syringe window, which nothing opened any more, is gone with its controls.
        pattern = re.compile(r"(?ms)^class ACME_SyringeKit_Dialog \{.*?^\};")
        assert len(pattern.findall(expected)) == 1
        expected = pattern.sub("", expected, count=1)
    actual = source(path)
    if path == "acm_extended/TransfusionMenu_Styles.hpp":
        # Reviewed addition: each transfusion card gained a pause/play and a menu button. Both start
        # with no area (the card renderer places them) and carry no config action of their own.
        pattern = re.compile(r"(?ms)^        class LineFlow: ACME_TransfusionActionButton \{.*?^        class CardMenu: LineFlow \{[^{}]*\};\s*?$")
        added, = pattern.findall(actual)
        assert geometry(added) == [("idc", "42"), ("x", "0"), ("y", "0"), ("w", "0"), ("h", "0"), ("idc", "43")]
        actual = pattern.sub("", actual, count=1)
    if path == "acm_extended/config.cpp":
        # Reviewed addition: the B442 outdated-server watermark, a title resource without any control of its own.
        pattern = re.compile(r"(?ms)^    class ACME_VersionWatermark \{.*?^    \};$")
        added, = pattern.findall(actual)
        assert geometry(added) == [
            ("idd", "-1"),
            ("onLoad", "\"uiNamespace setVariable ['ACME_versionWatermark', (_this select 0)];\""),
            ("onUnload", "\"uiNamespace setVariable ['ACME_versionWatermark', displayNull];\""),
        ]
        assert re.findall(r"\bclass\s+(\w+)[^{]*\{([^{}]*)\}", added) == [("Controls", "")]
        actual = pattern.sub("", actual, count=1)
    assert geometry(actual) == geometry(expected)


@pytest.mark.parametrize("path", DEVICES)
def test_device_theme_only_overrides_visual_properties(path):
    pattern = re.compile(r'<style id="acme-interface-theme">\n(.*?)</style>\n', re.S)
    theme = pattern.search(source(path))
    assert theme is not None
    expected = baseline(path)
    if path == "acme_tempus/ui/tempus.html":
        for old, new in TEMPUS_NIBP_EDITS:
            assert expected.count(old) == 1, old
            expected = expected.replace(old, new)
        expected = tempus_pro_page(expected)
    if path == "acme_tempusls/ui/tempusls.html":
        for old, new in tempusls_page_edits():
            assert expected.count(old) == 1, old
            expected = expected.replace(old, new)
    assert pattern.sub("", source(path), count=1) == expected
    rules = re.sub(r"@font-face\{[^}]*\}", "", theme[1])
    declarations = re.findall(r"(?:^|[;{])\s*([-\w]+)\s*:", rules)
    assert declarations
    assert all(prop.startswith("--acme-") or prop in {
        "background-color", "background-image", "border-color", "color", "font-family", "outline-color",
    } for prop in declarations)


def test_every_tempus_screen_message_has_a_game_handler():
    sent = set(re.findall(r'\bOt\("(\w+)"', source("acme_tempus/ui/tempus.html")))
    assert sent == {"hello", "size", "mon", "nibp", "nibpstop", "state", "hist", "send", "fill"}
    handler = source("acme_tempus/functions/fn_tempusUiMessage.sqf")
    assert sorted(re.findall(r'(?m)^\tcase "(\w+)": \{', handler)) == sorted(sent)


def test_ace_medical_menu_controls_keep_their_original_definitions():
    path = "acm_extended/config.cpp"
    pattern = re.compile(
        r"(?ms)^class (?:ace_medical_gui_\w+|ACME_MedicalMenu_LeftText|"
        r"ACME_AEDSyncButton|ACME_EJTransfusionHotspot|ACME_CoolerHotspot).*?^\};"
    )
    original = [item[0] for item in pattern.finditer(baseline(path))]
    assert original
    assert [item[0] for item in pattern.finditer(source(path))] == original
