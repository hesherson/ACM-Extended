# Builds efast_panel.html: the page the game's browser control shows as the ultrasound picture.
# One self-contained file (the control loads it with OpenDataAsURL, so it cannot fetch other files).
#   python3 build_panel.py   ->  efast_panel.html beside this script
import os
here = os.path.dirname(os.path.abspath(__file__))
js = open(os.path.join(here, '..', 'usrender.js'), encoding='utf-8').read()
assert '</script' not in js
page = r'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>eFAST</title>
<style>html,body{margin:0;height:100%;background:#000;overflow:hidden}canvas{display:block;width:100vw;height:100vh;background:#000}</style>
</head><body><canvas id="c"></canvas>
<script>__USRENDER__</script>
<script>
// API for the game (ctrlWebBrowserAction ExecJS):
//   efast.set(th, v, psi, rr, hr, ptxSide, ptxFraction, fluidSide, fluidL, still, blines, breathPhase, pulsePhase)
//       sides are 'right', 'left' or ''. still = side of a lung that is not ventilated (mainstem tube). Phases 0..1 or -1.
//   efast.mode('auto' | 'linear' | 'curved')     probe setting
//   efast.freeze(true | false)
//   efast.stats()                                 answers through alert('efast:stats:<ms per frame>:<beams>:<frames drawn>')
// The page says alert('efast:loaded') when its script has started and alert('efast:ready') once it has drawn its first frame.
(function () {
  var U = window.USRender, c = document.getElementById('c'), ctx = c.getContext('2d');
  var S = Math.max(256, Math.min(512, Math.round(Math.min(window.innerWidth || 384, window.innerHeight || 384))));
  c.width = S; c.height = S;
  var img = ctx.createImageData(S, S), gray = new Uint8Array(S * S), px = new Uint32Array(img.data.buffer);
  var pose = { th: 35, v: 0.045, psi: 0 }, st = { rr: 16, hr: 80, ptxSide: '', ptxFraction: 0, fluidSide: '', fluidL: 0, still: '', blines: 0 };
  var mode = 'auto', frozen = false, quality = 1, rend = {}, ema = 0, n = 0, drawn = 0, lastT = 0, ready = false, syncB = -1, syncP = -1;
  function kind() {
    if (mode !== 'auto') return mode;
    var u = U.under(pose.th, pose.v), d = (0.11 - pose.v) * 100;
    return (u.view === 'sub' || (Math.abs(pose.th) >= 60 && d >= 17)) ? 'curved' : 'linear';
  }
  function get(k) { var key = k + quality; if (!rend[key]) rend[key] = new U({ probe: k, lines: quality ? 192 : 128, samples: quality ? 448 : 320 }); return rend[key]; }
  function num(x, d) { x = +x; return isFinite(x) ? x : d; }
  function side(x) { return x === 'right' || x === 'left' ? x : ''; }
  window.efast = {
    set: function (th, v, psi, rr, hr, ptxSide, ptxFraction, fluidSide, fluidL, still, blines, bph, pph) {
      pose.th = num(th, pose.th); pose.v = num(v, pose.v); pose.psi = num(psi, pose.psi);
      st.rr = Math.max(0, num(rr, st.rr)); st.hr = Math.max(0, num(hr, st.hr));
      st.ptxSide = side(ptxSide); st.ptxFraction = Math.min(1, Math.max(0, num(ptxFraction, 0)));
      st.fluidSide = side(fluidSide); st.fluidL = Math.max(0, num(fluidL, 0));
      st.still = side(still); st.blines = Math.min(1, Math.max(0, num(blines, 0)));
      syncB = num(bph, -1); syncP = num(pph, -1);
    },
    mode: function (m) { if (m === 'auto' || m === 'linear' || m === 'curved') mode = m; },
    freeze: function (f) { frozen = !!f; },
    stats: function () { try { alert('efast:stats:' + ema.toFixed(1) + ':' + (quality ? 192 : 128) + ':' + drawn); } catch (e) { } }
  };
  function near(a, b) { var d = Math.abs(a - b); return d < 0.12 || d > 0.88; }
  function frame(now) {
    if (!lastT) { lastT = now; return; }
    var dt = (now - lastT) / 1000; if (dt < 0.045) return;
    lastT = now; if (dt > 0.2) dt = 0.2;
    if (frozen) return;
    var k = kind(), r = get(k);
    r.setPose(pose); r.setState(st);
    // keep the game's rhythm: jump only when the page has drifted from the phases the game sent
    if (syncB >= 0 && !near(r.breathPhase - Math.floor(r.breathPhase), syncB)) r.breathPhase = syncB;
    if (syncP >= 0 && !near(r.heartPhase - Math.floor(r.heartPhase), syncP)) r.heartPhase = syncP;
    syncB = -1; syncP = -1;
    var t0 = performance.now();
    r.tick(dt); r.render(); var g = r.raster(S, S, gray);
    var ms = performance.now() - t0; ema = n ? ema * 0.9 + ms * 0.1 : ms; n++; drawn++;
    if (quality && n > 12 && ema > 45) { quality = 0; n = 0; }
    for (var i = 0, m = S * S; i < m; i++) { var q = gray[i]; px[i] = 0xff000000 | (q << 16) | (((q * 250) >> 8) << 8) | ((q * 244) >> 8); }
    ctx.putImageData(img, 0, 0);
    var f = S / 384; ctx.font = Math.round(11 * f) + 'px Consolas, monospace'; ctx.textBaseline = 'middle'; ctx.textAlign = 'right';
    var step = k === 'linear' ? 10 : 20;
    for (var d = 0; d <= r.depth + 0.1; d += 10) {
      var y = g.y0 + d * g.scale; if (y > S - 2) break; var major = d % step === 0;
      ctx.fillStyle = major ? '#b9c3c8' : '#5d696f'; ctx.fillRect(S - Math.round((major ? 9 : 5) * f), Math.round(y), Math.round((major ? 9 : 5) * f), 1);
      if (major && d > 0 && y < S - 8) ctx.fillText(String(d / 10), S - Math.round(12 * f), y);
    }
    ctx.fillStyle = '#e2a23a'; ctx.fillRect(Math.round(6 * f), Math.round(6 * f), Math.round(7 * f), Math.round(7 * f));
    if (!ready) { ready = true; try { alert('efast:ready'); } catch (e) { } }
  }
  // The game's browser control may not give animation frames (a window that is not visible gets few or none),
  // so a timer draws whenever no animation frame came for 200 ms.
  function raf(now) { lastRaf = performance.now(); frame(now); requestAnimationFrame(raf); }
  var lastRaf = 0;
  requestAnimationFrame(raf);
  setInterval(function () { var t = performance.now(); if (t - lastRaf > 200) frame(t); }, 60);
  try { alert('efast:loaded'); } catch (e) { }
})();
</script></body></html>
'''
out = os.path.join(here, 'efast_panel.html')
open(out, 'w', encoding='utf-8').write(page.replace('__USRENDER__', js))
print(out, os.path.getsize(out))
