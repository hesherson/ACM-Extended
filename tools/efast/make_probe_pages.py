"""Pass 6b: two diagnostic copies of the packed eFAST page, written into the test mission EF6.VR (not packed).

  efast_probe.html  the page as packed, with a small script at the top of <head> that, before anything else runs,
                    sends EFTPROBE|1 and efast:probe by alert, reports any script error as EFTERR|<message>|<line>|<col>,
                    and calls efast.stats() itself every 2 s (3 times), so the frame time arrives without ExecJS.
  efast_pipe.html   the same, and every message the page sends uses '|' instead of ':' (efast|loaded, efast|ready,
                    efast|stats|ms|beams|frames), the way the working BATDOK page never puts ':' in an alert.
Reads source/acme_efast/ui/efast_panel.html; writes only the two files in EF6.VR.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "source" / "acme_efast" / "ui" / "efast_panel.html").read_text(encoding="utf-8")

PROBE = ("<script>(function(){function s(m){try{alert(m);}catch(e){}}s('EFTPROBE|1');s('efast:probe');"
         "window.onerror=function(m,u,l,c){s('EFTERR|'+String(m).replace(/[^A-Za-z0-9 ._=()-]/g,'_').slice(0,120)+'|'+l+'|'+c);};"
         "var k=0,t=setInterval(function(){if(window.efast&&window.efast.stats){window.efast.stats();if(++k>=3)clearInterval(t);}},2000);"
         "})();</script>")

assert src.count("<head>") == 1
probe = src.replace("<head>", "<head>" + PROBE, 1)

pipe = probe
for a, b in [("alert('efast:loaded')", "alert('efast|loaded')"), ("alert('efast:ready')", "alert('efast|ready')"),
             ("alert('efast:stats:' + ema.toFixed(1) + ':' + (quality ? 192 : 128) + ':' + drawn)",
              "alert('efast|stats|' + ema.toFixed(1) + '|' + (quality ? 192 : 128) + '|' + drawn)")]:
    assert pipe.count(a) >= 1, a
    pipe = pipe.replace(a, b)
pipe = pipe.replace("s('efast:probe')", "s('efast|probe')", 1)
assert not [l for l in pipe.splitlines() if "alert('efast:" in l and not l.lstrip().startswith("//")]

out = ROOT / "EF6.VR"
for name, text in [("efast_probe.html", probe), ("efast_pipe.html", pipe)]:
    (out / name).write_text(text, encoding="utf-8", newline="\n")
    print(name, len(text.encode("utf-8")), "bytes, ascii", text.isascii(), "colons in alerts", len([l for l in text.splitlines() if "alert('efast:" in l and not l.lstrip().startswith("//")]))

# ---- after run ef6p6b (prepared for the next launch, NOT run yet) -----------------------------------------------------
# Run ef6p6b: no message at all from any eFAST page, even the probe's first alert, while BATDOK (sent from
# setTimeout(...,0)) answers. Two ideas, both about how the page reaches the browser:
#   1. the page's newlines are lost on the way (a URL drops raw tab, CR and LF): BATDOK's script survives that,
#      but the eFAST page's first script then has a syntax error and its second script becomes one '//' comment;
#   2. an alert raised while the page is still being parsed never reaches JSDialog (BATDOK's comes from a timer).
#   efast_late.html     the packed page + a probe whose alerts all come from timers (EFTLATE|0 at 0 ms, EFTLATE|1 at
#                       1 s, any script error, efast.stats() every 2 s): tests idea 2 alone.
#   efast_oneline.html  the packed page with no newline at all: every script is base64 text run by a global eval,
#                       every alert the page sends goes through setTimeout, plus the same late probe: tests 1 + 2.
#   pass6b/efast_panel_oneline.html  the same newline-free page without the probe: the candidate to pack if it works.
import base64
import re

LATE = ("<script>(function(){var A=window.alert.bind(window);window.alert=function(m){setTimeout(function(){try{A(m);}catch(e){}},0);};"
        "function s(m){window.alert(m);}s('EFTLATE|0');setTimeout(function(){s('EFTLATE|1');},1000);"
        "window.onerror=function(m,u,l,c){s('EFTERR|'+String(m).replace(/[^A-Za-z0-9 ._=()-]/g,'_').slice(0,120)+'|'+l+'|'+c);};"
        "var k=0,t=setInterval(function(){if(window.efast&&window.efast.stats){window.efast.stats();if(++k>=3)clearInterval(t);}},2000);"
        "})();</script>")
DEFER = ("<script>(function(){var A=window.alert.bind(window);window.alert=function(m){setTimeout(function(){try{A(m);}catch(e){}},0);};})();</script>")


def oneline(html):
    def wrap(m):
        b64 = base64.b64encode(m.group(2).encode("ascii")).decode("ascii")
        return m.group(1) + "(0,eval)(atob('" + b64 + "'));" + "</script>"
    out = re.sub(r"(<script[^>]*>)(.*?)</script>", wrap, html, flags=re.S)
    out = out.replace("\r", "").replace("\n", " ")
    assert "\n" not in out and "\t" not in out
    return out


late = src.replace("<head>", "<head>" + LATE, 1)
one_probe = oneline(src).replace("<head>", "<head>" + LATE, 1)
one_plain = oneline(src).replace("<head>", "<head>" + DEFER, 1)
(ROOT / "pass6b").mkdir(exist_ok=True)
for path, text in [(out / "efast_late.html", late), (out / "efast_oneline.html", one_probe),
                   (ROOT / "pass6b" / "efast_panel_oneline.html", one_plain)]:
    path.write_text(text, encoding="utf-8", newline="\n")
    print(path.name, len(text.encode("utf-8")), "bytes, ascii", text.isascii(), "newlines", text.count("\n"))
