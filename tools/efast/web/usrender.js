/* ACME eFAST ultrasound renderer (custom, real time).
 *
 * Not a picture player: every frame is computed from a 3D model of the trunk under the skin and a simulated beam.
 *   1. For each scan line the beam is marched through the model (chest wall layers, ribs, cartilage, sternum,
 *      pleura, lung, diaphragm, liver, spleen, kidneys, spine, vessels, pleural fluid) and each sample gets
 *      an acoustic impedance, a scatter strength and an attenuation.
 *   2. Echoes: diffuse scatter (random scatterers fixed in the tissue, so the grain moves with the tissue) plus
 *      specular echoes where the impedance changes, weaker when the beam hits the interface at a slant.
 *   3. Bone stops the beam (shadow). Air returns everything: under lung or free air the picture is filled with
 *      reverberations of the chest wall (A-lines), which shimmer and slide only when lung touches the wall.
 *      A smooth air-backed diaphragm acts as a mirror (the beam is followed along its reflected path).
 *   4. Point spread function, envelope, receiver noise, gain, log compression, persistence, scan conversion.
 * Coordinates are the in-game chest map: th = degrees round the trunk (0 = midline, + = the casualty's right),
 * v = meters along the trunk from spine3 toward the head (sternal notch at v = 0.11). The rib map is the same
 * provisional map as ACME_fnc_efastUnder, so the picture and the game's "what is under the probe" agree.
 * Nothing here is a real patient image.
 */
(function (root) {
'use strict';

// ------------------------------------------------------------------ small helpers
function mulberry(seed) { let a = seed >>> 0; return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function clamp(x, a, b) { return x < a ? a : (x > b ? b : x); }
function sstep(a, b, x) { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
function hash3(ix, iy, iz) {
  let h = Math.imul(ix, 0x8da6b343) ^ Math.imul(iy, 0xd8163841) ^ Math.imul(iz, 0xcb1ab31f);
  h = Math.imul(h ^ (h >>> 13), 0x5bd1e995); h ^= h >>> 15; h = Math.imul(h, 0x27d4eb2d); h ^= h >>> 15;
  return h >>> 0;
}
const GN = 2048, GAUSS = new Float32Array(GN);
(function () { const r = mulberry(12345); for (let i = 0; i < GN; i++) { let u = 0, v = 0; while (u === 0) u = r(); v = r(); GAUSS[i] = Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); } })();

// periodic smooth 3D value noise, -1..1
const NV = 32, NVM = NV - 1, NOISE = new Float32Array(NV * NV * NV);
(function () { const r = mulberry(777); for (let i = 0; i < NOISE.length; i++) NOISE[i] = r() * 2 - 1; })();
function N3(x, y, z) {
  const xf = Math.floor(x), yf = Math.floor(y), zf = Math.floor(z);
  let tx = x - xf, ty = y - yf, tz = z - zf;
  tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty); tz = tz * tz * (3 - 2 * tz);
  const x0 = xf & NVM, x1 = (xf + 1) & NVM, y0 = (yf & NVM) * NV, y1 = ((yf + 1) & NVM) * NV, z0 = (zf & NVM) * NV * NV, z1 = ((zf + 1) & NVM) * NV * NV;
  const a = NOISE[x0 + y0 + z0], b = NOISE[x1 + y0 + z0], c = NOISE[x0 + y1 + z0], d = NOISE[x1 + y1 + z0];
  const e = NOISE[x0 + y0 + z1], f = NOISE[x1 + y0 + z1], g = NOISE[x0 + y1 + z1], h = NOISE[x1 + y1 + z1];
  const ab = a + (b - a) * tx, cd = c + (d - c) * tx, ef = e + (f - e) * tx, gh = g + (h - g) * tx;
  const lo = ab + (cd - ab) * ty, hi = ef + (gh - ef) * ty;
  return lo + (hi - lo) * tz;
}
function N2(x, y) { return N3(x, y, 7.31); }

// ------------------------------------------------------------------ the chest map (same numbers as the game)
const RS = 147;                       // trunk radius, mm (54 cm round the front 210 degrees)
const MMDEG = RS * Math.PI / 180;     // mm of skin per degree
const VN = 110;                       // sternal notch, mm along the trunk
const RIB_S = [0, 0, 5.0, 7.7, 10.4, 13.0, 15.3, 17.0, 0, 0, 0];
const RIB_M = [0, 0, 3.8, 6.5, 9.3, 12.3, 15.4, 18.6, 21.9, 25.2, 28.5];
// Rib cage from a scanned adult skeleton (BodyParts3D, (c) Database Center for Life Science, CC BY-SA 2.1 JP):
// for every 2 degrees round the trunk, the bands of bone the skin lies over, outermost first seen from the trunk axis:
// [top, bottom] in mm under the sternal notch, code = 16*type + rib (type 1 rib, 2 costal cartilage, 3 sternum).
// MARGIN = the lowest edge of the cage (costal margin) in cm, every 5 degrees.
const CAGE_BANDS = [[[1,158,48]],[[1,157,48]],[[0,140,48],[141,151,39]],[[0,138,48],[139,161,39]],[[-1,133,48],[134,141,38],[148,168,39]],[[-2,36,48],[37,45,34],[46,52,48],[64,78,35],[79,87,48],[88,102,36],[103,111,48],[112,123,37],[124,126,48],[127,148,38],[155,174,39]],[[-2,36,48],[37,51,34],[65,79,35],[90,105,36],[111,128,37],[132,154,38],[161,180,39]],[[-1,34,48],[38,52,34],[64,80,35],[92,106,36],[115,133,37],[138,159,38],[166,186,39]],[[4,32,48],[38,52,34],[64,80,35],[93,107,36],[118,137,37],[144,164,38],[170,192,39]],[[6,31,48],[38,52,34],[64,80,35],[94,108,36],[122,140,37],[149,166,38],[167,198,39]],[[8,29,48],[37,52,34],[64,80,35],[95,109,36],[125,143,37],[154,170,38],[171,203,39]],[[13,25,33],[37,52,34],[64,79,35],[96,110,36],[128,145,37],[158,175,38],[176,208,39]],[[12,25,33],[37,51,34],[64,79,35],[97,110,36],[130,147,37],[162,179,38],[189,212,39]],[[12,24,33],[36,50,34],[63,79,35],[97,111,36],[132,149,37],[164,181,38],[194,214,39]],[[11,24,33],[35,50,34],[63,79,19],[97,108,20],[109,111,36],[133,150,37],[165,182,38],[197,216,39]],[[10,23,33],[35,49,18],[62,78,19],[96,111,20],[133,150,37],[166,183,38],[198,217,39]],[[9,22,33],[34,48,18],[62,77,19],[95,110,20],[133,151,37],[166,184,38],[199,218,39]],[[8,21,33],[34,48,18],[61,76,19],[94,110,20],[133,140,21],[141,151,37],[166,184,38],[200,218,39]],[[7,20,33],[33,47,18],[61,76,19],[93,109,20],[132,150,21],[166,185,38],[201,219,39]],[[6,19,33],[32,46,18],[60,75,19],[92,108,20],[132,149,21],[165,168,22],[169,185,38],[201,219,39]],[[5,18,33],[32,45,18],[59,74,19],[91,107,20],[131,147,21],[164,184,22],[201,220,39]],[[4,17,33],[31,45,18],[58,72,19],[90,106,20],[130,146,21],[163,184,22],[201,220,39]],[[3,16,33],[30,44,18],[57,71,19],[88,105,20],[129,145,21],[162,183,22],[200,219,39]],[[1,5,17],[6,14,33],[29,43,18],[56,69,19],[87,104,20],[128,144,21],[161,181,22],[199,218,39]],[[0,10,17],[11,13,33],[27,41,18],[54,68,19],[85,103,20],[126,143,21],[161,179,22],[197,208,23],[209,218,39]],[[-1,11,17],[26,40,18],[53,67,19],[84,101,20],[124,142,21],[160,178,22],[195,216,23]],[[-3,10,17],[24,39,18],[51,66,19],[82,99,20],[123,140,21],[159,176,22],[192,214,23]],[[-4,8,17],[23,38,18],[49,64,19],[80,98,20],[121,138,21],[158,174,22],[190,212,23]],[[-5,7,17],[22,36,18],[48,63,19],[78,96,20],[119,136,21],[157,173,22],[189,209,23],[230,245,24]],[[-7,5,17],[20,34,18],[46,61,19],[77,95,20],[117,134,21],[156,171,22],[187,206,23],[228,246,24]],[[-9,4,17],[18,32,18],[44,60,19],[75,93,20],[115,133,21],[154,170,22],[186,204,23],[226,244,24]],[[-11,2,17],[16,30,18],[42,58,19],[74,92,20],[113,131,21],[152,168,22],[184,202,23],[223,241,24]],[[-12,1,17],[14,28,18],[41,57,19],[72,89,20],[111,129,21],[150,166,22],[182,200,23],[221,238,24]],[[-14,0,17],[13,26,18],[39,55,19],[70,87,20],[109,126,21],[148,164,22],[180,198,23],[219,235,24],[259,265,25]],[[-15,-2,17],[11,24,18],[38,53,19],[69,85,20],[107,124,21],[147,163,22],[178,196,23],[217,232,24],[257,272,25]],[[-16,-3,17],[8,22,18],[37,52,19],[67,83,20],[105,122,21],[145,161,22],[176,194,23],[215,229,24],[254,270,25]],[[-16,-5,17],[6,20,18],[34,50,19],[65,82,20],[103,119,21],[142,159,22],[174,192,23],[213,227,24],[252,268,25]],[[-17,-7,17],[3,18,18],[33,48,19],[64,81,20],[101,117,21],[139,156,22],[172,190,23],[211,225,24],[250,265,25],[284,297,26]],[[-19,-9,17],[1,17,18],[30,45,19],[63,79,20],[99,115,21],[137,154,22],[169,188,23],[208,223,24],[247,263,25],[282,298,26]],[[-21,-11,17],[-1,15,18],[28,43,19],[61,77,20],[96,113,21],[134,151,22],[167,186,23],[205,220,24],[244,260,25],[280,296,26]],[[-24,-13,17],[-3,13,18],[27,41,19],[59,74,20],[94,110,21],[131,148,22],[165,183,23],[202,218,24],[241,257,25],[277,293,26]],[[-26,-16,17],[-4,11,18],[25,40,19],[57,72,20],[91,108,21],[128,145,22],[163,180,23],[200,216,24],[238,255,25],[275,291,26],[309,313,27]],[[-28,-18,17],[-6,8,18],[23,38,19],[55,70,20],[89,106,21],[125,142,22],[160,178,23],[198,214,24],[235,253,25],[272,288,26],[306,314,27]],[[-30,-20,17],[-8,5,18],[21,36,19],[53,68,20],[87,103,21],[123,140,22],[158,175,23],[196,213,24],[233,250,25],[269,286,26],[303,314,27]],[[-31,-22,17],[-10,2,18],[19,34,19],[51,66,20],[84,101,21],[120,137,22],[156,173,23],[193,210,24],[230,248,25],[267,284,26],[300,312,27]],[[-33,-23,17],[-11,-1,18],[17,32,19],[49,64,20],[82,99,21],[118,134,22],[154,170,23],[190,207,24],[228,245,25],[265,281,26],[297,310,27]],[[-34,-26,17],[-13,-4,18],[15,29,19],[47,61,20],[80,96,21],[115,132,22],[152,168,23],[188,203,24],[225,243,25],[263,279,26],[295,308,27]],[[-39,-28,17],[-16,-6,18],[13,27,19],[45,59,20],[77,93,21],[113,129,22],[149,166,23],[185,201,24],[222,241,25],[260,276,26],[292,306,27]],[[-40,-30,17],[-18,-8,18],[11,25,19],[43,57,20],[75,91,21],[111,127,22],[147,164,23],[183,199,24],[219,239,25],[258,274,26],[289,304,27]],[[-40,-31,17],[-20,-10,18],[9,22,19],[41,55,20],[73,88,21],[108,124,22],[145,162,23],[180,196,24],[217,236,25],[255,272,26],[286,301,27]],[[-41,-33,17],[-21,-13,18],[7,20,19],[38,53,20],[72,86,21],[106,122,22],[143,160,23],[178,194,24],[214,233,25],[253,270,26],[282,299,27]],[[-41,-34,17],[-23,-15,18],[5,17,19],[36,51,20],[70,84,21],[104,120,22],[140,157,23],[175,192,24],[212,230,25],[250,268,26],[280,296,27],[307,310,28]],[[-42,-35,17],[-29,-17,18],[3,15,19],[34,49,20],[68,82,21],[102,118,22],[138,155,23],[172,190,24],[209,227,25],[247,265,26],[277,293,27],[302,311,28]],[[-44,-35,17],[-30,-18,18],[1,13,19],[32,46,20],[66,80,21],[99,116,22],[135,153,23],[169,187,24],[206,224,25],[244,263,26],[274,291,27],[299,311,28]],[[-46,-35,17],[-30,-19,18],[-1,11,19],[30,44,20],[64,79,21],[97,113,22],[133,151,23],[167,184,24],[203,222,25],[242,260,26],[271,288,27],[297,309,28]],[[-47,-36,17],[-30,-20,18],[-2,9,19],[28,42,20],[63,77,21],[96,111,22],[130,149,23],[165,182,24],[201,220,25],[239,257,26],[268,285,27],[294,307,28]],[[-47,-36,17],[-30,-21,18],[-3,8,19],[26,40,20],[61,76,21],[94,109,22],[128,147,23],[163,179,24],[198,217,25],[237,254,26],[265,282,27],[292,305,28]],[[-46,-37,17],[-31,-22,18],[-5,6,19],[25,37,20],[59,75,21],[92,107,22],[125,145,23],[161,177,24],[196,215,25],[234,251,26],[262,280,27],[289,303,28]],[[-41,-38,17],[-32,-21,18],[-6,4,19],[23,35,20],[57,73,21],[90,105,22],[123,143,23],[159,176,24],[194,212,25],[232,249,26],[260,277,27],[285,301,28]],[[-34,-21,18],[-7,3,19],[22,33,20],[55,72,21],[89,103,22],[121,141,23],[157,174,24],[192,211,25],[229,246,26],[257,275,27],[282,298,28]],[[-35,-21,18],[-7,1,19],[21,31,20],[53,70,21],[87,102,22],[119,139,23],[155,172,24],[190,209,25],[226,243,26],[253,272,27],[279,296,28]],[[-36,-21,18],[-8,0,19],[19,30,20],[51,69,21],[85,100,22],[117,137,23],[153,170,24],[188,206,25],[223,240,26],[241,245,28],[250,269,27],[275,293,28]],[[-35,-22,18],[-8,0,19],[18,28,20],[49,67,21],[84,98,22],[115,135,23],[152,168,24],[186,203,25],[220,238,26],[239,245,28],[246,266,27],[272,290,28]],[[-34,-22,18],[-8,-1,19],[17,27,20],[46,65,21],[82,97,22],[114,133,23],[150,166,24],[184,201,25],[217,234,26],[236,242,28],[243,263,27],[268,286,28]],[[-34,-22,18],[-9,-1,19],[16,26,20],[44,63,21],[81,96,22],[112,131,23],[148,164,24],[182,199,25],[214,231,26],[235,238,28],[239,259,27],[264,282,28]],[[-32,-23,18],[-10,-2,19],[15,26,20],[42,61,21],[80,95,22],[110,130,23],[146,162,24],[179,198,25],[210,228,26],[234,235,28],[236,255,27],[259,278,28]],[[-11,-2,19],[14,25,20],[41,59,21],[78,94,22],[108,128,23],[143,162,24],[176,195,25],[207,225,26],[233,251,27],[252,274,28]],[[-12,-2,19],[12,23,20],[40,56,21],[76,94,22],[106,126,23],[140,160,24],[173,192,25],[203,222,26],[231,247,27],[248,269,28]],[[-12,-2,19],[11,21,20],[39,53,21],[74,92,22],[104,122,23],[137,157,24],[169,189,25],[199,220,26],[229,244,27],[245,266,28]],[[-12,-2,19],[10,20,20],[38,50,21],[72,90,22],[102,119,23],[134,153,24],[166,185,25],[193,216,26],[226,242,27],[243,261,28]],[[-12,-2,19],[9,19,20],[37,49,21],[69,86,22],[100,116,23],[131,147,24],[162,180,25],[187,212,26],[213,215,27],[222,239,27],[240,243,28]]];
const MARGIN = [[0,16.7],[5,17.9],[10,19.4],[15,20.7],[20,21.5],[25,21.9],[30,22.1],[35,22.2],[40,22.2],[45,22.4],[50,23.8],[55,24.9],[60,26.2],[65,28.2],[70,29.7],[75,30.8],[80,31.6],[85,31.6],[90,31.6],[95,31.4],[100,31.3],[105,31.3],[110,31.3],[115,31],[120,30.5],[125,29.9],[130,29.1],[135,28.2],[140,27.2],[145,27.2],[150,27.2],[155,27.2],[160,27.2],[165,27.2],[170,27.2],[175,27.2],[180,27.2]];
const BAND_CACHE = new Map();
function cageBands(a) {                          // bands at |th| = a degrees, edges interpolated between the 2-degree rows
  a = Math.min(140, Math.max(0, a)); const key = Math.round(a * 20); let out = BAND_CACHE.get(key); if (out) return out;
  const f = a / 2, i = Math.min(CAGE_BANDS.length - 2, Math.floor(f)), t = f - i, A = CAGE_BANDS[i], B = CAGE_BANDS[i + 1]; out = [];
  const twin = (r, b) => r.find(c => c[2] === b[2] && Math.abs(c[0] - b[0]) < 15 && Math.abs(c[1] - b[1]) < 15);
  for (const b of A) { const m = twin(B, b); if (m) out.push([b[0] + (m[0] - b[0]) * t, b[1] + (m[1] - b[1]) * t, b[2]]); else if (t < 0.5) out.push(b); }
  if (t >= 0.5) for (const c of B) if (!twin(A, c)) out.push(c);
  if (BAND_CACHE.size > 4000) BAND_CACHE.clear(); BAND_CACHE.set(key, out); return out;
}
function interp(tab, a) { for (let i = 1; i < tab.length; i++) if (a <= tab[i][0]) { const p = tab[i - 1], q = tab[i]; return p[1] + (q[1] - p[1]) * (a - p[0]) / (q[0] - p[0]); } return tab[tab.length - 1][1]; }
function marginCm(a) { return interp(MARGIN, a); }
function ribLineCm(k, a) {
  const low = RIB_M[k] + 2;
  if (a <= 40) { if (k <= 7) { const s = RIB_S[k], t = clamp((a - 6) / 34, 0, 1); return s + (low - s) * t * t * (3 - 2 * t); } return low; }
  // beyond the costochondral junction the bony rib climbs toward the armpit (about 4.5 cm by the midaxillary line),
  // gently at first and steeper round the side, as the rib curves back toward its angle
  const u = (a - 40) / 50;
  return low - 4.5 * (0.35 * u + 0.65 * u * u);
}
const LUNG_EDGE = [[0, 15.5], [40, 17.4], [90, 21.9], [150, 27], [180, 27.5]];   // lower lung border at rest, cm under the notch

// ------------------------------------------------------------------ tissues
const GEL = 0, DERM = 1, FAT = 2, FASC = 3, MUSC = 4, BONE = 5, CART = 6, AIR = 7, LIVER = 8, SPLEEN = 9, KCORT = 10, KSIN = 11,
  BLOOD = 12, DIA = 13, BOWEL = 14, HEART = 15, ATEL = 16, GAS = 17, DISC = 18, FLUID = 19, VWALL = 20, KFAT = 21, KPYR = 22, ICM = 23;
//            gel  derm  fat   fasc  musc  bone cart  air  liver spleen kcort ksin  blood dia   bowel heart atel  gas  disc  fluid vwall kfat  kpyr  icm
const Z_T = [1.55, 1.74, 1.40, 1.98, 1.68, 7.0, 1.86, 0.0, 1.65, 1.66, 1.63, 1.74, 1.61, 1.76, 1.52, 1.70, 1.58, 0.0, 1.72, 1.61, 1.92, 1.42, 1.60, 1.66];
const S_T = [0.00, 0.42, 0.11, 0.55, 0.125, 0.0, 0.035, 0.0, 0.26, 0.31, 0.205, 0.46, 0.010, 0.80, 0.34, 0.20, 0.33, 0.0, 0.12, 0.005, 0.5, 0.70, 0.09, 0.15];
// attenuation relative to average soft tissue, dB per mm at 3.5 MHz (scaled up for the linear probe)
const A_T = [0, 0, 0, 0, 0.012, 0, 0.3, 0, 0, 0, 0, 0.01, -0.3, 0, 0.06, 0.01, 0.04, 0, 0.02, -0.33, 0, 0.02, 0, 0.012];

// ------------------------------------------------------------------ renderer
function USRender(opt) {
  opt = opt || {};
  this.probe = opt.probe || 'linear';
  const lin = this.probe === 'linear';
  this.NL = opt.lines || 192;
  this.NS = opt.samples || 448;
  this.depth = opt.depth || (lin ? 60 : 160);          // mm
  this.width = 38.4;                                    // linear footprint, mm
  this.Rc = 45; this.half = 35 * Math.PI / 180;         // curved array radius, half sector
  this.ds = this.depth / this.NS;
  this.lattice = lin ? 0.13 : 0.3;                      // scatterer spacing, mm
  this.attScale = lin ? 2.4 : 1.0;
  this.gain = 1.0;
  const n = this.NL * this.NS;
  this.Zm = new Float32Array(n); this.Sm = new Float32Array(n); this.Tm = new Float32Array(n);
  this.re = new Float32Array(n); this.im = new Float32Array(n); this.t1 = new Float32Array(n); this.t2 = new Float32Array(n);
  this.env = new Float32Array(n); this.out = new Float32Array(n); this.prev = null;
  this.boneS = new Int32Array(this.NL); this.shade = new Float32Array(n);
  this.stopS = new Int32Array(this.NL); this.stopK = new Uint8Array(this.NL);   // 0 none, 1 bone, 2 air (reverberation), 3 gas
  this.contact = new Float32Array(this.NL); this.lfB = new Float32Array(this.NL); this.lfC = new Float32Array(this.NL); this.lfI = new Float32Array(this.NL); this.surfA = new Float32Array(this.NL); this.surfY = new Float32Array(this.NL); this.surfU = new Float32Array(this.NL);
  this.lineGain = new Float32Array(this.NL);
  const r = mulberry(99); for (let l = 0; l < this.NL; l++) { const e = Math.sin(Math.PI * (l + 0.5) / this.NL); this.lineGain[l] = (0.80 + 0.20 * Math.pow(e, 0.6)) * (1 + 0.025 * (r() - 0.5)); }
  this.rnd = mulberry(4242);
  this.pose = { th: 30, v: 0.04, psi: 0, fan: 0 };
  this.state = { rr: 16, hr: 80, ptxSide: '', ptxFraction: 0, fluidSide: '', fluidL: 0, blines: 0, still: '', breathing: true };
  this.breathPhase = 0; this.heartPhase = 0; this.time = 0; this.frame = 0; this.jitA = 0; this.jitE = 0;
}

USRender.prototype.setPose = function (p) { for (const k in p) this.pose[k] = p[k]; };
USRender.prototype.setState = function (s) { for (const k in s) this.state[k] = s[k]; };

const LT = [0, 0];
// the lung surface texture is not a rigid sheet: it slowly renews while the lung moves (evo grows with the motion)
function lungTexE(u, s, k, evo) {
  const n = Math.floor(evo), f = evo - n, w0 = 1 - f, nr = 1 / Math.sqrt(w0 * w0 + f * f);
  lungTex(u, s, k + 7 * n); const a0 = LT[0], b0 = LT[1];
  lungTex(u, s, k + 7 * n + 7); LT[0] = (a0 * w0 + LT[0] * f) * nr; LT[1] = (b0 * w0 + LT[1] * f) * nr; return LT;
}
function lungTex(u, s, k) {
  const x = u / 0.24, i = Math.floor(x), f = x - i, j = s >> 1, g = (s & 1) * 0.5;
  const h00 = hash3(i, j, k), h10 = hash3(i + 1, j, k), h01 = hash3(i, j + 1, k), h11 = hash3(i + 1, j + 1, k);
  const a0 = GAUSS[h00 & 2047] * (1 - f) + GAUSS[h10 & 2047] * f, a1 = GAUSS[h01 & 2047] * (1 - f) + GAUSS[h11 & 2047] * f;
  const b0 = GAUSS[(h00 >>> 11) & 2047] * (1 - f) + GAUSS[(h10 >>> 11) & 2047] * f, b1 = GAUSS[(h01 >>> 11) & 2047] * (1 - f) + GAUSS[(h11 >>> 11) & 2047] * f;
  LT[0] = (a0 * (1 - g) + a1 * g) * 1.35; LT[1] = (b0 * (1 - g) + b1 * g) * 1.35; return LT;
}
function hasSide(v, right) { return v === 'both' || (right ? v === 'right' : v === 'left'); }
// Injuries per side. New form: st.ptx = [right, left] air fractions 0..1, st.hemo = [right, left] liters,
// st.contusion = number (both sides) or [right, left]. Old form (one side string plus one amount) still works.
function ptxOf(st, right) { if (Array.isArray(st.ptx)) return clamp(+st.ptx[right ? 0 : 1] || 0, 0, 1); return st.ptxFraction > 0 && hasSide(st.ptxSide, right) ? st.ptxFraction : 0; }
function fluidOf(st, right) { if (Array.isArray(st.hemo)) return clamp(+st.hemo[right ? 0 : 1] || 0, 0, 1.5); return st.fluidL > 0 && hasSide(st.fluidSide, right) ? st.fluidL : 0; }
function sideVal(x, right) { return Array.isArray(x) ? (+x[right ? 0 : 1] || 0) : (+x || 0); }
// What the lung under the pleura looks like at one place (th degrees, dcm cm under the notch), from the injuries
// ACM:E keeps: fluid overload (edema, liters), blast lung (contusion 0..1, ards), aspiration (0..1), plus a plain
// B-line density. Returns into LF: b = chance of a B-line per 5 mm cell (0..1), cons = depth of a subpleural
// consolidation in mm (0 = none), irr = pleural line irregularity 0..1, slide = how much the lung slides (0..1).
const LF = { b: 0, cons: 0, irr: 0, slide: 1 };
function lungFindings(st, th, dcm) {
  const a = Math.abs(th), right = th > 0, lat = sstep(15, 100, a);
  let keep = 1 - Math.min(1, (st.blines || 0) * 0.9), cons = 0, irr = 0, slide = 1;
  // hydrostatic edema: bilateral, even, more at the sides and the base; smooth pleural line
  const ed = st.edema || 0;
  if (ed > 0.3) keep *= 1 - clamp((ed - 0.3) / 2.5, 0, 1) * (0.55 + 0.45 * lat) * (0.8 + 0.2 * sstep(4, 18, dcm));
  // blast lung = pulmonary contusion: patchy, both sides, focal B-lines, small consolidations, rough pleural line.
  // ARDS on top: B-lines nearly everywhere but with spared islands, thick rough pleura, less sliding, bigger
  // consolidations at the back
  let co = sideVal(st.contusion, right);
  // injuries with a place: st.spots = [[kind, th, dcm, radius cm, severity 0..1], ...]; kind 'contusion' or 'wound'
  if (Array.isArray(st.spots)) for (let i = 0; i < st.spots.length; i++) {
    const sp = st.spots[i]; if (!sp || (sp[0] !== 'contusion' && sp[0] !== 'wound')) continue;   // a wound bruises the lung under it
    const dx = (th - sp[1]) * MMDEG / 10, dy = dcm - sp[2], r = Math.max(1, +sp[3] || 6);
    co = Math.max(co, clamp(+sp[4] || 0, 0, 1) * (sp[0] === 'wound' ? 0.7 : 1) * Math.exp(-(dx * dx + dy * dy) / (r * r)));
  }
  if (co > 0.02 || st.ards) {
    const n = N2(th / 22 + (right ? 3.1 : 8.4), dcm / 5 + 1.7) + 0.5 * N2(th / 8 + 5.5, dcm / 2.2 + 9.2);
    const sev = st.ards ? Math.max(co, 0.85) : co;
    const patch = clamp(0.45 + 1.2 * n + 0.6 * sev, 0, 1);
    let bc = sev * patch * 1.1;
    if (st.ards) bc = n < -0.42 ? 0.06 : Math.max(bc, 0.8);
    keep *= 1 - clamp(bc, 0, 1);
    irr = Math.max(irr, clamp(sev * (0.4 + 0.8 * patch), 0, 1));
    if (sev > 0.35 && n > 0.15) cons = Math.max(cons, 4 + 22 * (sev - 0.35) * clamp(n * 2, 0, 1));
    if (st.ards) { cons = Math.max(cons, 30 * sstep(60, 100, a) * sstep(6, 14, dcm)); slide *= 0.45; }
  }
  // aspiration: the right side and the lower lung near the back (a man on his back); B-lines, then consolidation
  const as = st.aspiration || 0;
  if (as > 0.02) {
    const wgt = (right ? 1 : 0.45) * sstep(45, 95, a) * sstep(8, 16, dcm);
    keep *= 1 - clamp(as * wgt * 1.3, 0, 1);
    if (as > 0.3) cons = Math.max(cons, 38 * clamp((as - 0.3) / 0.6, 0, 1) * clamp(wgt * 1.4 - 0.3, 0, 1));
    irr = Math.max(irr, as * wgt * 0.5);
  }
  LF.b = 1 - keep; LF.cons = cons; LF.irr = irr; LF.slide = slide; return LF;
}
function breathCurve(ph) { ph -= Math.floor(ph); if (ph < 0.38) return 0.5 - 0.5 * Math.cos(Math.PI * ph / 0.38); if (ph < 0.85) return 0.5 + 0.5 * Math.cos(Math.PI * (ph - 0.38) / 0.47); return 0; }

// advance the clocks; dt in seconds
USRender.prototype.tick = function (dt) {
  const st = this.state;
  this.time += dt; this.frame++;
  if (st.rr > 0) this.breathPhase += dt * st.rr / 60;
  if (st.hr > 0) this.heartPhase += dt * st.hr / 60;
  const inspPrev = this.insp || 0;
  this.insp = st.rr > 0 ? breathCurve(this.breathPhase) : 0;
  this.evo = (this.evo || 0) + (st.rr > 0 ? 0.9 * dt + 9 * Math.abs(this.insp - inspPrev) : 0.15 * dt);
  const tt = this.time;
  // a hand never holds still: slow drift of a few tenths of a millimeter, a little rocking, plus fine tremor.
  // Moving across the scan plane brings other scatterers into the beam, so the grain keeps changing.
  const hd = st.hand == null ? 1 : st.hand;
  this.jitA = hd * (0.45 * N3(tt * 0.17, 1.7, 3.1) + 0.12 * N3(tt * 0.6, 4.4, 9.9)) + 0.035 * N3(tt * 0.9, 1.7, 3.1) + 0.012 * N3(tt * 3.1, 7.7, 0.4);   // mm along the probe
  this.jitE = hd * (0.7 * N3(tt * 0.13, 5.3, 8.2) + 0.2 * N3(tt * 0.5, 9.1, 2.8)) + 0.09 * N3(tt * 0.7, 5.3, 8.2) + 0.03 * N3(tt * 2.6, 2.2, 6.6);    // mm across the plane
  this.jitF = hd * (1.1 * N3(tt * 0.11, 3.7, 1.9) + 0.3 * N3(tt * 0.45, 6.1, 4.2));     // degrees of rocking across the plane
  this.jitP = hd * 0.25 * N3(tt * 0.21, 8.8, 5.5);                                      // mm of pressure: the wall squeezes a little
  const hp = this.heartPhase - Math.floor(this.heartPhase);
  this.beat = st.hr > 0 ? Math.exp(-Math.pow((hp - 0.12) / 0.09, 2)) - 0.4 * Math.exp(-Math.pow((hp - 0.32) / 0.12, 2)) : 0;   // short systolic kick
};

// ---- wall layers at a place on the chest map. Returns depths (mm under the skin) in this.L
USRender.prototype.wallAt = function (th, Y) {
  const a = Math.abs(th), am = th * MMDEG, L = this.L || (this.L = {});
  const d = (VN - Y) / 10, mg = marginCm(a);
  const n1 = N2(am / 47 + 3.1, Y / 47 + 1.7) + 0.16 * N2(am / 9 + 1.1, Y / 9 + 4.2), n2 = N2(am / 31 + 9.4, Y / 39 + 5.2) + 0.2 * N2(am / 7 + 6.1, Y / 11 + 2.7),
    n3 = N2(am / 60 + 2.2, Y / 55 + 8.8) + 0.25 * N2(am / 12 + 8.3, Y / 12 + 0.6);
  L.rough = 0.55 + 0.45 * N2(am / 3.1 + 2.9, Y / 3.1 + 7.7) + 0.35 * N2(am / 13 + 5, Y / 13);   // how well an interface reflects here
  const dm = d * 10, bs = cageBands(a);
  L.a = a; L.d = d; L.sub = d > mg; L.stern = false;
  for (const b of bs) if ((b[2] >> 4) === 3 && dm >= b[0] - 1 && dm <= b[1] + 1) L.stern = true;
  let fat, mus;
  if (L.stern) { fat = 4.2 + 1.2 * n1; mus = 0.8; }
  else if (!L.sub) {
    fat = 5.6 + 2.2 * n1 + 1.5 * sstep(50, 100, a);
    const pec = sstep(6, 16, a) * (1 - 0.45 * sstep(55, 85, a)) * (1 - 0.5 * sstep(13, 20, d));
    mus = 3.5 + 10.5 * pec + 1.6 * n2;
  } else { fat = 8.5 + 3 * n1; mus = 10.5 + 1.5 * n2; }
  L.fatB = 1.9 + fat;                 // bottom of the fat
  L.musB = L.fatB + 0.75 + mus;        // bottom of the outer muscles = rib line
  L.pl = L.sub ? L.musB + 1.2 : L.musB + 5.3 + 0.5 * n3;   // parietal pleura (or peritoneum below the margin)
  L.midF = L.fatB + 0.4 + mus * (0.52 + 0.14 * N2(am / 17 + 4.4, Y / 21 + 9.9));   // fascia between two muscle layers
  // nearest rib or cartilage band (by distance from its edge)
  L.rib = 0; L.ribDist = 99; L.cart = false; L.hh = 7;
  if (!L.sub && !L.stern) {
    let best = 1e9;
    for (const b of bs) {
      const ty = b[2] >> 4; if (ty === 3) continue;
      const hh = (b[1] - b[0]) / 2, dd = dm - (b[0] + b[1]) / 2, ed = Math.abs(dd) - hh;
      if (ed < best) { best = ed; L.ribDist = dd; L.rib = b[2] & 15; L.cart = ty === 2; L.hh = Math.max(3, hh); }
    }
  }
  return L;
};

// ---- the heart in its sac: lies on the diaphragm, apex to the left, front and down. Four chambers, each with its
// own wall (right ventricle thin, left ventricle thick, atria thinner still), septa between them, the mitral and
// tricuspid valves, and the pericardium as a bright line round the outside. Ventricles squeeze in systole, atria
// fill. st.pericardial = liters of fluid in the sac (0 normally). Returns a tissue id, or -1 outside the heart.
const HC = [-14, 4, 76];                                    // middle of the heart (used to aim the probe)
const CH = [ // center x, Y, z; radii; wall mm; 1 = ventricle
  [-8, -18, 98, 34, 30, 16, 4, 1],     // right ventricle: in front, next to the liver in the subxiphoid view
  [-40, -12, 72, 22, 36, 24, 10, 1],   // left ventricle
  [16, 14, 78, 22, 24, 22, 2.5, 0],    // right atrium
  [-24, 20, 50, 24, 18, 18, 2.5, 0]];  // left atrium
USRender.prototype.heartAt = function (x, Y, z) {
  if (x < -80 || x > 52 || Y < -72 || Y > 56 || z < 18 || z > 128) return -1;
  const b = this.beat, st = this.state;
  let sMin = 1e9, inB = -1, sSum = 0;
  for (let i = 0; i < 4; i++) {
    const c = CH[i], k = c[7] ? 1 - 0.14 * b : 1 + 0.07 * b;
    const dx = x - c[0], dy = Y - c[1], dz = z - c[2], u = dx / (c[3] * k), v = dy / (c[4] * k), w = dz / (c[5] * k);
    const q = Math.sqrt(u * u + v * v + w * w), len = Math.sqrt(dx * dx + dy * dy + dz * dz);
    const dist = q > 1e-6 ? len * (1 - 1 / q) : -c[3];       // signed distance to the chamber's inner surface (along the ray)
    if (dist < 0 && inB < 0) inB = i;
    const sw = dist - c[6] * (c[7] ? 1 + 0.25 * b : 1);    // outside of its wall (walls thicken in systole)
    if (sw < sMin) sMin = sw;
    sSum += Math.exp(-sw / 9);
  }
  const sOut = -9 * Math.log(sSum);                         // the outside of the heart: chambers blended into one smooth body
  const pf = st.pericardial || 0, pe = pf > 0.01 ? 22 * Math.min(1, Math.sqrt(pf / 0.8)) : 0;
  const dep = pe > 0 ? 0.45 + 0.55 * clamp((HC[2] - z) / 45 + (HC[1] - Y) / 90, 0, 1) : 0;   // fluid lies back and low first
  const fl = pe * dep;
  if (sOut > fl + 1.6) return -1;
  if (sOut > fl) return FASC;                               // parietal pericardium
  if (sOut > 0) return FLUID;                               // fluid in the sac
  if (sOut > -0.7) return FASC;                             // epicardium
  if (sMin > 0) return HEART;                               // between the chambers: muscle and the fat of the grooves
  // septa: flat walls between neighbors
  const sep = (A, B, half) => {
    let ux = B[0] - A[0], uy = B[1] - A[1], uz = B[2] - A[2]; const L = Math.hypot(ux, uy, uz); ux /= L; uy /= L; uz /= L;
    return Math.abs((x - (A[0] + B[0]) / 2) * ux + (Y - (A[1] + B[1]) / 2) * uy + (z - (A[2] + B[2]) / 2) * uz) < half;
  };
  // the openings between atrium and ventricle: a short channel of blood with the leaflets in it, shut flat in
  // systole, lying back toward the ventricle in diastole. 0 = not here, 1 = leaflet, 2 = blood
  const open = clamp(1 - 2.2 * Math.max(0, b), 0, 1);
  const valve = (A, B, rad) => {
    let ux = B[0] - A[0], uy = B[1] - A[1], uz = B[2] - A[2]; const L = Math.hypot(ux, uy, uz); ux /= L; uy /= L; uz /= L;
    const px = x - (A[0] + B[0]) / 2, py = Y - (A[1] + B[1]) / 2, pz = z - (A[2] + B[2]) / 2;
    const along = px * ux + py * uy + pz * uz, rr = Math.sqrt(Math.max(0, px * px + py * py + pz * pz - along * along));
    if (rr > rad || Math.abs(along) > L * 0.4) return 0;
    const off = along - open * (rad - rr) * 1.1;
    if (Math.abs(off) < 0.9 && rr > rad * (0.12 + 0.62 * open)) return 1;
    return 2;
  };
  const vm = valve(CH[3], CH[1], 13), vt = vm ? 0 : valve(CH[2], CH[0], 14);
  if (vm === 1 || vt === 1) return VWALL;
  if (vm === 2 || vt === 2) return BLOOD;
  if (inB >= 0) {
    if ((inB <= 1 && sep(CH[0], CH[1], 4.5 * (1 + 0.2 * b))) || (inB >= 2 && sep(CH[2], CH[3], 1.4))) return HEART;
    if (inB <= 1 && sep(CH[0], CH[2], 3) || inB <= 1 && sep(CH[1], CH[3], 3)) { /* the valve planes: blood passes only through the valves */ }
    return BLOOD;
  }
  return HEART;
};

// ---- inside the trunk: which tissue at body point (x right, Y toward the head, z front), mm
USRender.prototype.inside = function (x, Y, z, w) {
  const st = this.state, insp = this.insp;
  const rr = Math.hypot(x, z), th = Math.atan2(x, z) * 57.29578, a = Math.abs(th);
  const right = x > 0;
  // spine and great vessels run through chest and belly
  const sx = x, sz = z + 78, sd2 = sx * sx + sz * sz;
  if (sd2 < 26 * 26) {
    // vertebral bodies (waisted) with discs between them
    const m = ((Y + 3000) % 33);
    if (m < 8) { if (sd2 < 24.5 * 24.5) return DISC; }
    else { const rb = 25.5 - 3.0 * Math.sin(Math.PI * (m - 8) / 25); if (sd2 < rb * rb) return BONE; }
  }
  let edgeD = interp(LUNG_EDGE, a) + insp * (0.7 + 1.5 * Math.min(1, a / 90));
  const fL = fluidOf(st, right), fluidHere = fL > 0.02;
  const fv = fluidHere ? Math.min(1, fL / 1.5) : 0;
  if (fluidHere) edgeD += 2.6 * Math.min(1, fL / 0.4);       // the recess opens
  const Yedge = VN - 10 * edgeD;
  // each side has its own dome: flat on top, steep where it runs up the chest wall, a little lower at the midline
  const apex = (right ? -40 : -55) - 12 * insp - 1.0 * Math.max(0, -(z + 10));   // the dome slopes down toward the back
  const ax = Math.abs(x), qx = ax > 62 ? (ax - 62) / 58 : (62 - ax) / 62 * 0.55, qz = (z + 8) / 105;
  const rho = Math.min(1, Math.sqrt(qx * qx + qz * qz));
  const Ydia = Yedge + Math.max(4, apex - Yedge) * (1 - rho * rho);
  this._Ydia = Ydia;
  if (Y > Ydia) {
    // above the diaphragm
    const hc = this.heartAt(x, Y, z);
    if (hc >= 0) return hc;
    // below the heart's front the lungs stop short: the heart lies on the diaphragm behind a little fat (the window
    // under the xiphoid)
    if (Y < -20 + 6 * N3(x / 18 + 1.3, z / 18 + 4.1, 2.2) && x > -80 && x < 26 && z > 40 && z < RS - 10) return FAT;
    if (fluidHere) {
      const wob = 2.5 * Math.sin(6.2832 * this.breathPhase + Y / 14) + 1.5 * N3(x / 9, Y / 9, this.time * 0.8);
      const pot = 0.9 * z + 0.85 * (Y - Yedge) + wob, lev = 4 + 82 * fv;
      if (pot < lev) return FLUID;
      if (pot < lev + 6 + 9 * fv) return ATEL;
    }
    return AIR;
  }
  if (Ydia - Y < 2.2) return DIA;
  // below the diaphragm: organs ride down with it
  const Yo = Y + 11 * insp;
  const ao = Math.hypot(x + 13, z + 50); if (ao < 10) return BLOOD; if (ao < 11.3) return VWALL;
  const iv = Math.pow((x - 24) / 10.5, 2) + Math.pow((z + 46) / 7, 2); if (iv < 1) return BLOOD; if (iv < 1.22) return VWALL;
  for (let s = 0; s < 2; s++) {                          // kidneys: bean shaped, hilum toward the midline
    const kx = s ? -68 : 70, ky = s ? -168 : -178, kz = -48, med = s ? 1 : -1;
    const uy = Yo - ky, uz = z - kz; let ux = x - kx;
    if (Math.abs(uy) > 75 || ux * ux + uz * uz > 2300) continue;
    const t = uy / 54; ux -= med * 7 * t * t;
    const qx = ux / 27, qz = uz / 25, q = qx * qx + t * t + qz * qz + 0.2 * N3(x / 19 + 3, Yo / 19 + 1, z / 19 + 7);
    if (q < 1.08 + 0.09 * (0.5 + N3(x / 13 + 8, Yo / 13 + 2, z / 13 + 6))) {
      if (q > 1) return KFAT;
      const hx = (ux - med * 6) / 12, hy = uy / 31, hz = uz / 10;
      const sq = hx * hx + hy * hy + hz * hz + 0.8 * N3(x / 10 + 2, Yo / 10 + 5, z / 10 + 1);
      if (sq < 1) return KSIN;
      if (sq < 2.6 && N3(x / 8 + 4, Yo / 8, z / 8 + 9) > 0.1) return KPYR;
      return KCORT;
    }
  }
  if (!right || x < 25) {
    const gx = (x + 55) / 42, gy = (Yo + 95) / 48, gz = (z - 25) / 38; if (gx * gx + gy * gy + gz * gz < 1) return GAS;   // stomach
    const px = (x + 92) / 33, py = (Yo + 100) / 64, pz = (z + 36) / 47; if (px * px + py * py + pz * pz < 1) return SPLEEN;
  }
  if (x > -62 - 30 * sstep(40, 110, z) && Yo > -185 + (150 - x) * 0.55 - 0.0018 * Math.pow(Math.max(0, z - 40), 2) + 7 * N3(x / 30 + 2.2, z / 30 + 6.6, 4.4)) {   // the left lobe reaches across under the heart in front
    // liver, with vessels: tubes where two smooth fields cross zero together
    const u = N3(x / 34 + 1.3, Yo / 34 + 6.1, z / 34 + 2.2), v2 = N3(x / 29 + 7.7, Yo / 29 + 0.4, z / 29 + 5.9);
    const t = u * u + v2 * v2;
    if (t < 0.0035) return BLOOD;
    if (t < 0.0062 && N3(x / 60, Yo / 60, z / 60 + 3) > -0.1) return VWALL;   // portal branches have bright walls
    return LIVER;
  }
  return (z > 10 && N3(x / 15 + 2, Yo / 15 + 5, z / 15 + 1) > 0.42) ? GAS : BOWEL;
};

// ---- one frame. Returns this.out (NL x NS, values 0..1, index = line * NS + sample)
USRender.prototype.render = function () {
  const NL = this.NL, NS = this.NS, ds = this.ds, lin = this.probe === 'linear';
  const P = this.pose, st = this.state, Zm = this.Zm, Sm = this.Sm, Tm = this.Tm;
  const th0 = P.th, Y0 = P.v * 1000, psi = (P.psi || 0) * Math.PI / 180, fan = ((P.fan || 0) + (this.jitF || 0)) * Math.PI / 180;
  const t0 = th0 * Math.PI / 180;
  // body axes at the contact point: e_a (round the trunk, toward +th), e_y (toward the head), n (inward)
  const eax = Math.cos(t0), eaz = -Math.sin(t0), nx = -Math.sin(t0), nz = -Math.cos(t0);
  const S0x = RS * Math.sin(t0), S0z = RS * Math.cos(t0);
  // probe long axis in the skin plane (psi 0 = along the trunk, marker toward the head), and the cross direction
  const pA = Math.sin(psi), pY = Math.cos(psi), cA = Math.cos(psi), cY = -Math.sin(psi);
  // at the flank the curved probe is aimed at the front of the spine (the taught RUQ/LUQ view), not at the trunk axis
  let aimS = 0, aimC = 1;
  if (!lin) {
    const zt = -62 * sstep(50, 100, Math.abs(th0)), ax = -S0x, az = zt - S0z, al = Math.hypot(ax, az);
    aimS = (ax * eax + az * eaz) / al; aimC = (ax * nx + az * nz) / al;
  }
  this.aimDeg = Math.atan2(aimS, aimC) * 57.29578;
  // under the xiphoid the curved probe lies almost flat on the belly and is aimed up under the ribs at the heart
  // (toward the left shoulder), looking through the left lobe of the liver: the subxiphoid (subcostal) view
  let hA = null;
  const dC0 = (VN - Y0) / 10, mg0 = marginCm(Math.abs(th0));
  if (!lin && Math.abs(th0) < 30 && dC0 > mg0) {
    // about 40 degrees up from the skin normal toward the head, turned a little toward the heart's side
    const tu = 40 * Math.PI / 180, hxw = clamp((HC[0] - S0x) / 400, -0.25, 0.25);
    let cx = nx * Math.cos(tu) + hxw, cy = Math.sin(tu), cz = nz * Math.cos(tu); const cl = Math.hypot(cx, cy, cz); cx /= cl; cy /= cl; cz /= cl;
    let qx = eax * pA, qy = pY, qz = eaz * pA; const qd = qx * cx + qy * cy + qz * cz; qx -= qd * cx; qy -= qd * cy; qz -= qd * cz;
    const ql = Math.hypot(qx, qy, qz) || 1; qx /= ql; qy /= ql; qz /= ql;
    hA = [cx, cy, cz, qx, qy, qz, cy * qz - cz * qy, cz * qx - cx * qz, cx * qy - cy * qx];   // center, along the probe, across
    this.aimDeg = Math.acos(clamp(-(cx * nx + cz * nz) * -1, -1, 1)) * 57.29578;
  }
  const lat = this.lattice, ilat = 1 / lat, attS = this.attScale * ds * 0.1151;      // dB to nepers
  const insp = this.insp, time = this.time;
  const pR = ptxOf(st, true), pL = ptxOf(st, false);      // lung point per side: air in front of 25 + 80 x fraction degrees
  const slideBase = insp, pulseSlide = (st.rr > 0 ? 0.12 : 0.4) * this.beat;
  const frameSeed = (this.frame * 7919) | 0;

  for (let l = 0; l < NL; l++) {
    // line origin (mm along the probe axis) and direction
    let s0, phi;
    // the marker side (psi 0: toward the head) is on the left of the picture
    if (lin) { s0 = (0.5 - (l + 0.5) / NL) * this.width; phi = 0; }
    else { phi = (0.5 - (l + 0.5) / NL) * 2 * this.half; s0 = this.Rc * Math.sin(phi); }
    s0 += this.jitA;
    const cphi = Math.cos(phi), sphi = Math.sin(phi), cf = Math.cos(fan), sf = Math.sin(fan);
    // direction: inward * cphi*cf + probe axis * sphi + cross * cphi*sf
    let dA = pA * sphi + cA * cphi * sf, dN = cphi * cf, dYc = pY * sphi + cY * cphi * sf;
    if (aimS !== 0) { const qa = dA * aimC + dN * aimS, qn = dN * aimC - dA * aimS; dA = qa; dN = qn; }
    let dirx = eax * dA + nx * dN, dirz = eaz * dA + nz * dN;
    if (hA) {
      const k0 = cphi * cf, k2 = cphi * sf;
      dirx = hA[0] * k0 + hA[3] * sphi + hA[6] * k2; dYc = hA[1] * k0 + hA[4] * sphi + hA[7] * k2; dirz = hA[2] * k0 + hA[5] * sphi + hA[8] * k2;
      dA = dirx * eax + dirz * eaz; dN = Math.max(0.05, dirx * nx + dirz * nz);
    }
    const oA = s0 * pA + this.jitE * cA, oY = s0 * pY + this.jitE * cY;                          // origin offsets in the skin plane
    let px = S0x + eax * oA, py = Y0 + oY, pz = S0z + eaz * oA;
    let dx = dirx * ds, dy = dYc * ds, dz = dirz * ds;
    let trans = 1, stopS = -1, stopK = 0, prevId = GEL, mirrored = false, inWall = true, boneS = -1;
    const base = l * NS;
    let L = null, lastWallS = -99, wallTh = 0, wallY = 0, ribE1 = 0;
    for (let s = 0; s < NS; s++) {
      const zz = (s + 0.5) * ds;
      const w = zz * dN * (1 + 0.04 * (this.jitP || 0));     // depth under the (flattened) skin; probe pressure squeezes it a little
      const mapA = oA + zz * dA, mapY = Y0 + oY + zz * dYc;
      let id, sc, zimp, bump = 0, rough = 1;
      let tx = px, ty = py, tz = pz;                           // texture coordinates (move with the tissue)
      if (inWall) {
        if (L === null || (!hA && s - lastWallS >= (lin ? 400 : 6))) { wallTh = th0 + mapA / MMDEG; wallY = mapY; L = this.wallAt(wallTh, wallY); lastWallS = s; }
        if (w >= L.pl || (hA && zz > 1.25 * L.pl)) { inWall = false; }
      }
      if (inWall) {
        const am = wallTh * MMDEG;
        if (w < 1.9) { id = DERM; }
        else if (w < L.fatB) {
          id = FAT;
          const q = Math.abs(N3((mapA + am) / 15 + 0.0, mapY / 15, w / 3.4 + 11.1));
          if (q < 0.015) bump = 1 - q / 0.015;                 // septa: thin wavy sheets
        }
        else if (w < L.fatB + 0.75) { id = FASC; rough = L.rough; }
        else if (w < L.musB) {
          id = MUSC;
          if (Math.abs(w - L.midF) < 0.38) { id = FASC; rough = 0.25 + 0.75 * L.rough; }
          else {
            // fibers run round the trunk: long streaks along them, dots across them
            const fa = th0 * MMDEG + mapA;
            const q = Math.abs(N3(fa / 34 + 3.3, mapY / 2.4 + 0.7, (w + 0.16 * fa) / 1.5 + 4.4));
            if (q < 0.03) bump = 0.6 * (1 - q / 0.03);
            // perimysium: thin broken sheets parallel to the skin, seen as short bright streaks
            const q2 = Math.abs(N3(fa / 7 + 1.9, mapY / 7 + 8.3, w / 0.8 + 2.6));
            if (q2 < 0.03) bump = Math.max(bump, 0.75 * (1 - q2 / 0.03));
          }
        }
        else if (L.stern) { id = BONE; }
        else if (L.sub) { id = FASC; }
        else {
          // rib layer: rib or cartilage section, else intercostal muscles
          id = ICM;
          const rv = hash3(L.rib, wallTh > 0 ? 1 : 2, 5), ht = (L.pl - L.musB) * 0.5 - 0.15, wc = L.musB + 0.3 + ht + ((rv & 255) / 255 - 0.5) * 0.9, hh = L.hh;
          const e1 = Math.abs(L.ribDist) / hh, e2 = Math.abs(w - wc) / ht, q = e1 * e1 * e1 + e2 * e2;   // a rib is a flattened oval: gentle top, rounded corners
          ribE1 = e1;
          if (q < 1) id = L.cart ? (q > 0.72 ? FASC : CART) : BONE;
          else if (w < L.musB + 0.75) id = FASC;                                      // membrane over the space
          else if (Math.abs(w - (L.musB + 0.3 + ht)) < 0.18 && e1 > 1.05) id = FASC;  // between the intercostal layers
        }
      } else if (mirrored) {
        id = this.inside(px, py, pz, w);
        if (id === AIR || id === DIA || id === ATEL || id === FLUID) id = LIVER;      // only the organ is mirrored
        ty += 11 * insp;
      } else {
        id = this.inside(px, py, pz, w);
        if (id >= LIVER && id !== HEART && id !== ATEL && id !== FLUID && id !== DIA) ty += 11 * insp;
      }
      if (this.dbg) this.dbg[base + s] = id + 1;
      // events
      if (id === BONE) { if (boneS < 0) boneS = s; }
      else if (id === AIR) {
        if (prevId === DIA && !mirrored && !lin) {
          // air-backed diaphragm: follow the reflected beam (mirror image)
          const e = 2, y0 = this._Ydia;
          this.inside(px + e, py, pz, w); const gx = (this._Ydia - y0) / e;
          this.inside(px, py, pz + e, w); const gz = (this._Ydia - y0) / e;
          let mx = -gx, my = 1, mz = -gz; const ml = Math.hypot(mx, my, mz); mx /= ml; my /= ml; mz /= ml;
          const dot = dx * mx + dy * my + dz * mz;
          dx -= 2 * dot * mx; dy -= 2 * dot * my; dz -= 2 * dot * mz;
          mirrored = true; trans *= 0.5; id = DIA;
          Zm[base + s] = 0; Sm[base + s] = 0; Tm[base + s] = trans;   // a strong interface here
          this.re[base + s] = 5.0 * trans; this.im[base + s] = 0; if (s > 1) { this.re[base + s - 1] += 3.0 * trans; this.re[base + s - 2] += 1.2 * trans; }
          px += dx; py += dy; pz += dz; prevId = id; continue;
        }
        stopS = s; stopK = boneS >= 0 ? 1 : 2;      // behind bone nothing comes back: no pleural line, no reverberation
      }
      else if (id === GAS) { stopS = s; stopK = 3; }
      if (stopK) {
        Zm[base + s] = 0; Sm[base + s] = 0; Tm[base + s] = trans;
        if (stopK === 2) {
          // does lung touch the wall here (or is it free air)?
          const thl = th0 + mapA / MMDEG, al = Math.abs(thl);
          let c = 1;
          const pf = thl > 0 ? pR : pL; if (pf > 0) { const thLP = 25 + 80 * pf - 4 * insp; c = sstep(thLP - 0.6, thLP + 0.6, al); }
          this.contact[l] = c;
          const dcm = (VN - mapY) / 10, amp = 4.5 + 11 * clamp((dcm - 8) / 14, 0, 1) * (0.4 + 0.6 * Math.min(1, al / 90));
          const stillHere = !!st.still && hasSide(st.still, thl > 0);   // a lung that is not ventilated
          const lf = lungFindings(st, thl, dcm); this.lfB[l] = lf.b; this.lfC[l] = lf.cons; this.lfI[l] = lf.irr;
          this.surfA[l] = thl * MMDEG; this.surfY[l] = mapY + c * (stillHere ? 0.4 * this.beat : (amp * slideBase) * lf.slide + pulseSlide);
          this.surfU[l] = this.surfA[l] * pA + this.surfY[l] * pY;   // lung surface position along the probe: the texture under the pleura rides on it   // lung surface coordinate
        }
        break;
      }
      zimp = Z_T[id] + 0.5 * bump; sc = S_T[id] * (1 + 1.5 * bump);
      if (id === FASC && rough < 1) { zimp = 1.68 + 0.3 * clamp(rough, 0.12, 1); sc *= clamp(rough, 0.3, 1); }
      // scatterers fixed in the tissue
      const h = hash3(Math.floor(tx * ilat), Math.floor(ty * ilat), Math.floor(tz * ilat));
      const g1 = GAUSS[h & 2047], g2 = GAUSS[(h >>> 11) & 2047];
      if (inWall && id !== FASC) {
        const am2 = wallTh * MMDEG;
        const nS = N3((mapA + am2) / 2.6 + 5.5, mapY / 2.6 + 1.1, w / 0.5 + 7.3) + 0.5 * N3((mapA + am2) / 9 + 2.2, mapY / 9, w / 1.6 + 3.3);
        sc *= 0.22 + 1.9 * Math.max(0, 0.45 + nS) * Math.max(0, 0.45 + nS);
        if ((h >>> 23) < 6) sc *= 3.2;                          // a few strong point scatterers
      }
      if (id === LIVER || id === SPLEEN) sc *= 1 + 0.22 * N3(tx / 6 + 1, ty / 6, tz / 6 + 2);
      else if (id === BOWEL) sc *= 0.6 + 0.9 * Math.abs(N3(tx / 5, ty / 5 + 3, tz / 5));
      else if (id === KFAT || id === DIA) sc *= 0.45 + 1.1 * Math.abs(N3(tx / 7 + 2.7, ty / 7 + 1.3, tz / 7 + 4.1));   // fat and the diaphragm are bright but not an even drawn line
      else if (id === ATEL) { if ((h >>> 22) < 22) sc *= 5; }
      else if (id === FLUID) {
        // blood in the chest is not empty black: faint swirling specks that drift with the heartbeat and breathing,
        // cells settling toward the back (a man on his back), and a few loose strands of early clot
        const sw = N3(tx / 9 + time * 0.22, ty / 9 - time * 0.05, tz / 9 + time * 0.17);
        sc *= 1 + 2.5 * Math.max(0, sw) + 3.5 * sstep(-20, -70, tz);
        const hp = hash3(Math.floor(tx / 1.1 + time * 0.6), Math.floor(ty / 1.1), Math.floor(tz / 1.1 - time * 0.4));
        if ((hp & 1023) < 14) sc += 0.06 * (0.5 + (hp >>> 22) / 1024);
        if (Math.abs(N3(tx / 14 + 7.1, ty / 14 + time * 0.03, tz / 14 + 2.3)) < 0.018) sc += 0.05;
      }
      if (id === BONE && boneS >= 0 && (s - boneS) * ds < 0.6) sc = 0.55 * (1 - 0.85 * Math.pow(Math.min(1, ribE1), 4));   // the cortex echoes where it faces the probe, not on its steep sides   // cortical bone: a thin bright granular band
      this.re[base + s] = sc * g1 * trans; this.im[base + s] = sc * g2 * trans;
      Zm[base + s] = zimp; Tm[base + s] = trans;
      trans *= Math.exp(-A_T[id] * attS); if (trans > 2.0) trans = 2.0;
      px += dx; py += dy; pz += dz; prevId = id;
    }
    this.stopS[l] = stopS; this.stopK[l] = stopK; this.boneS[l] = boneS;
    if (stopS >= 0) { const zv = Zm[base + stopS], tv = Tm[base + stopS]; for (let s = stopS; s < NS; s++) { Zm[base + s] = zv; Tm[base + s] = tv; this.re[base + s] = 0; this.im[base + s] = 0; } }
  }

  // ---- specular echoes from the impedance map (slant makes them weaker)
  const re = this.re, im = this.im, t1 = this.t1, t2 = this.t2;
  const KS = 3.4;
  for (let l = 0; l < NL; l++) {
    const lm = l > 0 ? l - 1 : l, lp = l < NL - 1 ? l + 1 : l, b = l * NS, bm = lm * NS, bp = lp * NS;
    for (let s = 1; s < NS - 1; s++) {
      const zz = (s + 0.5) * ds;
      const dxmm = lin ? this.width / NL : (this.Rc + zz) * (2 * this.half / NL);
      const gs = Zm[b + s + 1] - Zm[b + s - 1] + 0.5 * (Zm[bm + s + 1] - Zm[bm + s - 1] + Zm[bp + s + 1] - Zm[bp + s - 1]);
      const gx = (Zm[bp + s] - Zm[bm + s] + 0.5 * (Zm[bp + s - 1] - Zm[bm + s - 1] + Zm[bp + s + 1] - Zm[bm + s + 1])) * (ds / dxmm) / (lp - lm) * 2;
      const mag = Math.sqrt(gs * gs + gx * gx);
      if (mag < 0.01) { t1[b + s] = 0; continue; }
      const c = Math.abs(gs) / mag, zs = Zm[b + s + 1] + Zm[b + s - 1] + 0.2;
      const big = mag > 1.2;
      // bone shows its near surface only: nothing from its sides or from the far side
      if (Zm[b + s - 1] > 5 || Zm[b + s] > 5 || Zm[b + s + 1] > 5) { t1[b + s] = gs > 0 ? KS * Math.min(0.5 * gs / zs, 0.62) * c * c : 0; continue; }
      const R = (0.5 * Math.abs(gs) / zs) * (big ? Math.sqrt(c) : c * c * c * c);
      t1[b + s] = KS * (big ? Math.min(R, 0.62) : R);
    }
    t1[b] = 2.2; t1[b + 1] = 1.2; t1[b + NS - 1] = 0;          // the probe face rings a little
  }
  for (let l = 0; l < NL; l++) {
    const b = l * NS, sS = this.stopS[l], end = sS >= 0 ? Math.min(NS - 1, sS + 1) : NS - 1;
    for (let s = 0; s <= end; s++) {
      const R = t1[b + s]; if (R === 0) continue;
      const h = hash3(l, s >> 1, 911), tr = Tm[b + s];
      re[b + s] += R * tr * (0.85 + 0.2 * GAUSS[h & 2047]); im[b + s] += R * tr * 0.2 * GAUSS[(h >>> 11) & 2047];
    }
  }

  // ---- behind bone, air and gas
  const rnd = this.rnd;
  for (let l = 0; l < NL; l++) {
    const sS = this.stopS[l], k = this.stopK[l]; if (sS < 0) continue;
    const b = l * NS, tr = Tm[b + sS];
    if (k === 1) continue;
    if (k === 3) {
      // gas: dirty shadow
      for (let s = sS + 2; s < NS; s++) { const dd = (s - sS) * ds, a = 0.5 * tr * Math.exp(-dd / 22) * (0.6 + 0.4 * Math.sin(dd * 1.9 + l * 0.3)); const h = hash3(l >> 1, s, frameSeed & 3); re[b + s] = a * GAUSS[h & 2047]; im[b + s] = a * GAUSS[(h >>> 11) & 2047]; }
      continue;
    }
    // air: reverberations of everything above it. With lung against the wall the echo strength follows the
    // lung surface, which moves; with free air it is constant.
    const c = this.contact[l], sa = sS;
    const su = this.surfA[l] / 0.55, sv = this.surfY[l] / 0.55, uL = this.surfU[l], evoL = this.contact[l] > 0.5 ? this.evo : 0;
    let m = 1;
    if (c > 0) { const q = N2(su, sv) * 0.9 + 0.35 * N2(su * 2.7 + 5, sv * 2.7 + 2); m = 1 + c * (clamp(q * 0.6, -0.4, 0.45) + 0.06 * (rnd() - 0.5)); }
    const g1 = 0.20 * m, g2 = (lin ? 0.115 : 0.15) * m * m + 0.05 * (1 - c) * m * m, g3 = ((lin ? 0.05 : 0.1) + 0.035 * (1 - c)) * m * m * m;
    { const gr = 0.72 + 0.5 * N2(su * 1.9 + 3.3, sv * 1.9 + 8.1) + 0.3 * N2(l * 0.37 + 1.7, 4.4);
      const ir = this.lfI[l], brk = ir > 0 ? clamp(0.5 + 1.6 * N2(uL / 1.3 + 2.9, 7.7), 0, 1) : 1;   // a rough pleura is broken up
      const pa = 1.0 * tr * (0.6 + 0.4 * m) * clamp(gr, 0.35, 1.5) * (1 - 0.55 * ir * (1 - brk)); re[b + sa - 1] += 0.5 * pa; re[b + sa] = pa; im[b + sa] = 0.15 * pa * (m - 1);
      // the pleura and the first bounces inside it make a band about a millimeter thick, grainy along its length
      // (thicker and lumpy when the pleura is irregular)
      const nb = 7 + Math.round(ir * 9 * (0.5 + 0.5 * N2(uL / 2.1 + 1.1, 3.3)));
      for (let j = 1; j <= nb && sa + j < NS; j++) { const hq = hash3(Math.floor(uL / 0.3), j, 61); re[b + sa + j] = pa * (1 - j / (nb + 1.5)) * (0.75 + 0.35 * (1 + ir) * GAUSS[hq & 2047]); im[b + sa + j] = pa * 0.25 * (1 + ir) * GAUSS[(hq >>> 11) & 2047]; } }
    // comet tails from points on the lung surface (few and short in a normal lung; long ones are B-lines)
    let tail = 0, tailLen = 0, cell = 0;
    if (c > 0.5) {
      const cx = Math.floor(this.surfA[l] / 5), cy = Math.floor(this.surfY[l] / 5);
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        const h = hash3(cx + i, cy + j, 31337), pr = (h & 1023) / 1023;
        const isB = pr < this.lfB[l] * 0.85, isZ = !isB && pr < 0.10 + this.lfB[l] * 0.55;
        if (!isB && !isZ) continue;
        const ox = (cx + i + ((h >>> 10) & 255) / 255) * 5, oy = (cy + j + ((h >>> 18) & 255) / 255) * 5;
        // in-plane distance along the probe axis and out-of-plane distance
        const da = this.surfA[l] - ox, dyy = this.surfY[l] - oy;
        const along = da * pA + dyy * pY, across = da * cA + dyy * cY;
        const wv = Math.exp(-Math.pow(along / (isB ? 1.1 : 0.5), 2) - Math.pow(across / 1.8, 2));
        if (wv > tail) { tail = wv; tailLen = isB ? 400 : 2 + 4 * ((h >>> 26) / 63); cell = h; }
      }
      tail *= c;
    }
    for (let s = sa + 2; s < NS; s++) {
      // the wall echoes again under the pleura: its bright lines (A-lines) and, weaker, its speckle (streaky texture)
      let v = 0, u = 0, w2 = 0;
      let src = s - sa; if (src <= sa + 1) { v += g1 * t1[b + src]; w2 += g1 * Math.sqrt(re[b + src] * re[b + src] + im[b + src] * im[b + src]); }
      src = s - 2 * sa; if (src >= 0 && src <= sa + 1) { v += g2 * t1[b + src]; w2 += g2 * Math.sqrt(re[b + src] * re[b + src] + im[b + src] * im[b + src]); }
      src = s - 3 * sa; if (src >= 0 && src <= sa + 1) { v += g3 * t1[b + src]; w2 += g3 * Math.sqrt(re[b + src] * re[b + src] + im[b + src] * im[b + src]); }
      for (let k = 4; k <= 7; k++) { src = s - k * sa; if (src < 0) break; if (src <= sa + 1) { const gk = g3 * Math.pow((lin ? 0.62 : 0.75) * m, k - 3); v += gk * t1[b + src]; w2 += gk * Math.sqrt(re[b + src] * re[b + src] + im[b + src] * im[b + src]); } }
      { const q = lungTexE(uL, s, 5, evoL), q0 = q[0], q1 = q[1]; w2 *= 0.9 * tr; u = v * 0.35 * q1 * tr + w2 * q1; v = v * tr * (0.8 + 0.3 * q0) + w2 * q0; }
      const dd = (s - sa) * ds;
      if (tail > 0.02) {
        const keep = 1 - (tailLen > 100 ? Math.min(1, 1.25 * tail) : 0.93 * tail * Math.exp(-dd / tailLen));   // a B-line wipes out the A-lines it crosses
        v *= keep; u *= keep;
        const hb = hash3(cell & 0xffff, Math.floor(dd / 0.42), 77) ^ hash3(l, s, 91);
        // a B-line is a reverberation inside fluid-filled spaces: grainy, with brighter rings stacked down it
        const ring = tailLen > 100 ? 0.75 + 0.45 * Math.max(0, N2((cell & 1023) * 0.37 + 2.1, dd / 2.2 + evoL * 0.2)) : 1;
        const ta = tail * tr * ring * (tailLen > 100 ? 1.15 * Math.exp(-dd / 260) : 0.9 * Math.exp(-dd / tailLen));
        v += ta * (0.65 + 0.3 * GAUSS[hb & 2047]); u += ta * 0.55 * GAUSS[(hb >>> 11) & 2047];
      }
      const fall = Math.exp(-dd / (lin ? 75 : 130));
      const qn = lungTexE(uL, s, 9, evoL), hb2 = hash3(l, s, frameSeed);
      const hz = (0.45 + 0.55 * c) * (lin ? 0.115 : 0.2) * tr * Math.exp(-dd / (lin ? 34 : 70)) * (0.55 + 0.45 * m) + 0.025 * tr;
      // reverberation in air breaks into short horizontal streaks of varying strength; they ride on the lung surface
      const stk = Math.max(0, 0.25 + N3(uL / 2.4 + 3.1, dd / (lin ? 0.55 : 0.4) + 1.7, evoL * 0.35 + 5.5) + 0.45 * N3(uL / 0.9 + 7.7, dd / 0.3, evoL * 0.35 + 1.1));
      const hzs = hz * (lin ? 0.35 + 2.2 * stk * stk : 0.6 + 1.1 * stk * stk) * (tailLen > 100 ? 1 - 0.8 * Math.min(1, tail) : 1);
      t2[b + s] = v * fall; this.env[b + s] = u * fall;
      const keepPl = s <= sa + 7 ? 1 : 0; re[b + s] = keepPl * re[b + s] + hzs * (0.92 * qn[0] + 0.4 * GAUSS[hb2 & 2047]); im[b + s] = keepPl * im[b + s] + hzs * (0.92 * qn[1] + 0.4 * GAUSS[(hb2 >>> 11) & 2047]);
    }
    for (let s = sa + 2; s < NS; s++) {
      const r3 = s - sa > 2 * sa ? 7 : (s - sa > sa ? 5 : 3); let av = 0, au = 0, n = 0;
      for (let j = -r3; j <= r3; j++) { const q = s + j; if (q >= sa + 2 && q < NS) { av += t2[b + q]; au += this.env[b + q]; n++; } }
      re[b + s] += 1.6 * av / n; im[b + s] += 1.6 * au / n;
    }
    // many B-lines run together into a white lung: the space under the pleura fills with bright streaky echo
    const wb = clamp((this.lfB[l] - 0.72) / 0.25, 0, 1) * c;
    if (wb > 0) for (let s = sa + 3; s < NS; s++) {
      const dd = (s - sa) * ds, q = lungTexE(uL * 0.5, s, 13, evoL), a = wb * tr * 0.42 * Math.exp(-dd / (lin ? 90 : 160));
      re[b + s] = re[b + s] * (1 - 0.5 * wb) + a * q[0]; im[b + s] = im[b + s] * (1 - 0.5 * wb) + a * q[1];
    }
    // consolidation: airless lung under the pleura looks like tissue (liver-like grain), with bright dots and
    // branches of air in the small airways that move with breathing, and a ragged bright edge where aerated lung
    // starts again (the shred sign)
    const cd = this.lfC[l] * c;
    if (cd > 1.5) {
      const edge = cd * (0.55 + 0.45 * N2(uL / 4.5 + 1.3, cd * 0.03 + 6.1)) + 2.5 * N2(uL / 1.1 + 8.8, 2.2);
      const se = Math.min(NS - 1, sa + Math.round(edge / ds));
      for (let s = sa + 4; s <= se; s++) {
        const dd = (s - sa) * ds, h = hash3(Math.floor(uL / 0.3), Math.floor(dd / 0.22), 177);
        let a = 0.11 * tr * Math.exp(-dd / 120) * (0.7 + 0.6 * Math.max(0, N3(uL / 1.6 + 2.2, dd / 1.6 + 4.4, 6.6) + 0.4));
        const br = Math.abs(N3(uL / 3.2 + 4.1, dd / 2.6 + 1.9, 2.2));
        if (br < 0.04 && dd > 2) a *= 6 * (1 - br / 0.04) + 1;          // air bronchograms
        re[b + s] = a * GAUSS[h & 2047]; im[b + s] = a * GAUSS[(h >>> 11) & 2047];
      }
      for (let j = 0; j < 6 && se + j < NS; j++) { const h = hash3(Math.floor(uL / 0.3), j, 199), a = 0.75 * tr * (1 - j / 6); re[b + se + j] += a * (0.6 + 0.4 * GAUSS[h & 2047]); im[b + se + j] += a * 0.3 * GAUSS[(h >>> 11) & 2047]; }
      for (let s = se + 6; s < NS; s++) { re[b + s] *= 0.55; im[b + s] *= 0.55; }
    }
  }

  // ---- shadow behind bone. The beam is formed by a stretch of the array, so a shadow has soft edges and a
  // narrow bone's shadow fills in with depth.
  let anyBone = false; for (let l = 0; l < NL; l++) if (this.boneS[l] >= 0) { anyBone = true; break; }
  if (anyBone) {
    const bS = this.boneS;
    for (let l = 0; l < NL; l++) {
      // nearest blocked line decides the depth the shadow starts at
      let zr = -1, best = 1e9;
      for (let j = -48; j <= 48; j += 2) { const q = l + j; if (q < 0 || q >= NL || bS[q] < 0) continue; if (Math.abs(j) < best) { best = Math.abs(j); zr = bS[q]; } }
      if (zr < 0) continue;
      const b = l * NS, zrmm = (zr + 0.5) * ds, dxr = lin ? this.width / NL : (this.Rc + zrmm) * (2 * this.half / NL);
      const sa = this.stopK[l] === 2 ? this.stopS[l] : NS;
      let last = 1, lastS = -1;
      const nc = Math.round(0.6 / ds);                       // the cortex itself still echoes
      for (let s = zr + nc; s < NS; s++) {
        const se = s > sa ? sa : s;
        let f = last;
        if (se !== lastS) {
          const z = (se + 0.5) * ds, A = clamp(z / (lin ? 1.7 : 3.0), 2.0, lin ? 16 : 22), sp = A * 0.5 * (1 - zrmm / z) / dxr;
          let open = 0;
          for (let j = -3; j <= 3; j++) { let q = Math.round(l + j / 3 * sp); q = q < 0 ? 0 : (q >= NL ? NL - 1 : q); if (bS[q] < 0 || se <= bS[q]) open++; }
          f = (lin ? 0.002 : 0.04) + (lin ? 0.998 : 0.96) * open / 7; last = f; lastS = se;
        }
        if (f < 1) {
          // what fills a real shadow: side lobes and the beam's thickness, a featureless gray that fades with depth
          const cl = (1 - f) * ((this.look && this.look.shf != null) ? this.look.shf : (lin ? 0.028 : 0.03)) * Math.min(1, Tm[b + s]) * Math.exp(-(s - zr) * ds / (lin ? 45 : 70)), hc = hash3(l, s, 4243 + (frameSeed & 1));
          re[b + s] = re[b + s] * f + cl * GAUSS[hc & 2047]; im[b + s] = im[b + s] * f + cl * GAUSS[(hc >>> 11) & 2047];
        }
      }
    }
  }

  // ---- point spread function: short along the beam, wider across it and widest away from the focus
  this.blur();

  // ---- envelope, receiver noise, gain, log compression, persistence
  const env = this.env, out = this.out, gain = this.gain;
  const LK = this.look || {}, ref = LK.ref || (lin ? 2.6 : 2.3), dr = LK.dr || (lin ? 60 : 56), gam = LK.gam || (lin ? 1.6 : 1.5);
  if (!this.gmap) { this.gmap = new Float32Array(NL * NS); for (let l = 0; l < NL; l++) for (let s = 0; s < NS; s++) { const zf = s / NS; this.gmap[l * NS + s] = (1 + 0.13 * N2(l / 21 + 2.2, s / 70 + 5.1) + 0.06 * N2(l / 6 + 9.1, s / 25 + 1.3)) * (lin ? 1 : 1 - 0.22 * zf * zf); } }
  const gmap = this.gmap;
  for (let l = 0; l < NL; l++) {
    const b = l * NS, lg = this.lineGain[l];
    for (let s = 0; s < NS; s++) {
      const i = b + s, zf = s / NS;
      const nz = 0.0065 * (1 + 3.2 * zf * zf);
      const a = re[i] + nz * GAUSS[(rnd() * 2047) | 0], c = im[i] + nz * GAUSS[(rnd() * 2047) | 0];
      env[i] = Math.sqrt(a * a + c * c) * lg * gain * gmap[i];
    }
  }
  const keep = this.prev ? 0.38 : 0;
  if (!this.prev) this.prev = new Float32Array(NL * NS);
  const prev = this.prev;
  if (!this.vt) { this.vt = new Float32Array(NL * NS); this.srs = new Float32Array(NL * NS); this.srt = new Float32Array(NL * NS); }
  const vt = this.vt;
  for (let l = 0; l < NL; l++) {
    const b = l * NS, bm = (l > 0 ? l - 1 : l) * NS, bp = (l < NL - 1 ? l + 1 : l) * NS;
    for (let s = 0; s < NS; s++) {
      const i = b + s, sm = s > 0 ? s - 1 : s, sp = s < NS - 1 ? s + 1 : s;
      const e2 = 0.5 * env[i] * env[i] + 0.25 * (env[bm + s] * env[bm + s] + env[bp + s] * env[bp + s]);   // light smoothing, mostly across the beam
      let v = (10 * Math.log10(e2 / (ref * ref) + 1e-14) + dr) / dr;
      v = v < 0 ? 0 : (v > 1 ? 1 : v);
      vt[i] = Math.pow(v, gam) * 0.99 + 0.01;         // gray map
    }
  }
  // speckle reduction, as handheld scanners do by default (compounding plus filtering): the grain is smoothed,
  // mostly across the beam, and only part of the fine detail is kept, so tissue reads as streaky gray, not static
  this.srf(vt);
  const kd = LK.kd != null ? LK.kd : (lin ? 0.42 : 0.5), sm = this.srs, rej = LK.rej != null ? Math.max(1e-3, LK.rej) : 0.07, irj = 1 / (1 - rej);
  for (let i = 0; i < NL * NS; i++) {
    let v = sm[i] + kd * (vt[i] - sm[i]);
    v = keep * prev[i] + (1 - keep) * v;
    prev[i] = v;
    // reject: the lowest grays go to black with a soft knee, as a scanner's default reject does
    out[i] = (v < 2 * rej ? v * v / (4 * rej) : v - rej) * irj;
  }
  return out;
};

// speckle-reduction smoothing of the gray image: gaussian, wide across the beam, short along it
USRender.prototype.srf = function (src) {
  const NL = this.NL, NS = this.NS, tmp = this.srt, dst = this.srs, lin = this.probe === 'linear';
  if (!this.srk) {
    const mk = sg => { const R = Math.ceil(sg * 2.5), k = new Float32Array(R + 1); let sum = 0; for (let i = 0; i <= R; i++) { k[i] = Math.exp(-i * i / (2 * sg * sg)); sum += (i ? 2 : 1) * k[i]; } for (let i = 0; i <= R; i++) k[i] /= sum; return k; };
    this.srk = [mk(lin ? 3.2 : 1.9), mk((lin ? 0.16 : 0.35) / this.ds)];
  }
  const kl = this.srk[0], ka = this.srk[1], Rl = kl.length - 1, Ra = ka.length - 1;
  for (let l = 0; l < NL; l++) {
    const b = l * NS;
    for (let s = 0; s < NS; s++) {
      let acc = ka[0] * src[b + s];
      for (let i = 1; i <= Ra; i++) { const sm = s - i < 0 ? 0 : s - i, sp = s + i >= NS ? NS - 1 : s + i; acc += ka[i] * (src[b + sm] + src[b + sp]); }
      tmp[b + s] = acc;
    }
  }
  for (let l = 0; l < NL; l++) {
    for (let s = 0; s < NS; s++) {
      let acc = kl[0] * tmp[l * NS + s];
      for (let i = 1; i <= Rl; i++) { const lm = l - i < 0 ? 0 : l - i, lp = l + i >= NL ? NL - 1 : l + i; acc += kl[i] * (tmp[lm * NS + s] + tmp[lp * NS + s]); }
      dst[l * NS + s] = acc;
    }
  }
};

// separable blur of the complex field; lateral width depends on depth
USRender.prototype.blur = function () {
  const NL = this.NL, NS = this.NS, re = this.re, im = this.im, t1 = this.t1, t2 = this.t2, lin = this.probe === 'linear';
  // axial: about 0.45 mm FWHM for the linear probe (7.5 MHz class), about 0.8 mm for the curved one (3.5 MHz class)
  if (!this.kax) {
    const sa = lin ? 0.10 / this.ds : 0.26 / this.ds, Ra = Math.max(2, Math.ceil(sa * 2.5)), k = new Float32Array(Ra + 1); let sq = 0;
    for (let i = 0; i <= Ra; i++) { k[i] = Math.exp(-i * i / (2 * sa * sa)); sq += (i ? 2 : 1) * k[i] * k[i]; }
    for (let i = 0; i <= Ra; i++) k[i] /= Math.sqrt(sq);
    this.kax = k;
  }
  const kax = this.kax, Ra = kax.length - 1;
  for (let pass = 0; pass < 2; pass++) {
    const src = pass ? im : re, dst = pass ? t2 : t1;
    for (let l = 0; l < NL; l++) {
      const b = l * NS;
      for (let s = 0; s < NS; s++) {
        let acc = kax[0] * src[b + s];
        for (let i = 1; i <= Ra; i++) { const sm = s - i < 0 ? 0 : s - i, sp = s + i >= NS ? NS - 1 : s + i; acc += kax[i] * (src[b + sm] + src[b + sp]); }
        dst[b + s] = acc;
      }
    }
  }
  // lateral: gaussian whose sigma (in lines) depends on depth
  const focus = lin ? 0.32 : 0.45;
  if (!this.kern) {
    this.kern = [];
    for (let s = 0; s < NS; s++) {
      const zf = (s + 0.5) / NS;
      const sig = lin ? 2.1 + 3.6 * Math.abs(zf - focus) : 1.9 + 2.6 * Math.abs(zf - focus) + 1.2 * (1 - zf);
      const R = Math.min(18, Math.ceil(sig * 2.6)), k = new Float32Array(R + 1); let sum = 0, sq = 0;
      for (let i = 0; i <= R; i++) { k[i] = Math.exp(-i * i / (2 * sig * sig)); sum += (i ? 2 : 1) * k[i]; }
      for (let i = 0; i <= R; i++) { k[i] /= sum; sq += (i ? 2 : 1) * k[i] * k[i]; }
      const nrm = 1 / Math.sqrt(sq); for (let i = 0; i <= R; i++) k[i] *= nrm;
      this.kern.push(k);
    }
  }
  for (let pass = 0; pass < 2; pass++) {
    const src = pass ? t2 : t1, dst = pass ? im : re;
    for (let s = 0; s < NS; s++) {
      const k = this.kern[s], R = k.length - 1;
      for (let l = 0; l < NL; l++) {
        let acc = k[0] * src[l * NS + s];
        for (let i = 1; i <= R; i++) { const lm = l - i < 0 ? 0 : l - i, lp = l + i >= NL ? NL - 1 : l + i; acc += k[i] * (src[lm * NS + s] + src[lp * NS + s]); }
        dst[l * NS + s] = acc * 0.36;
      }
    }
  }
};

// ---- raster for display: W x H gray bytes. Linear: a rectangle to scale. Curved: the fan.
USRender.prototype.geometry = function (W, H) {
  const lin = this.probe === 'linear';
  if (lin) { const sc = Math.min(W / this.width, H / this.depth); return { scale: sc, x0: (W - this.width * sc) / 2, y0: 0, w: this.width * sc, h: this.depth * sc }; }
  const span = 2 * (this.Rc + this.depth) * Math.sin(this.half), top = this.Rc * Math.cos(this.half) - this.Rc, hgt = this.depth - top;
  const sc = Math.min(W / span, H / hgt); return { scale: sc, x0: W / 2, y0: -top * sc, w: span * sc, h: hgt * sc };
};
USRender.prototype.raster = function (W, H, dst) {
  const NL = this.NL, NS = this.NS, out = this.out, lin = this.probe === 'linear', g = this.geometry(W, H);
  const key = W + 'x' + H;
  if (this.lutKey !== key) {
    this.lutKey = key; this.lutI = new Int32Array(W * H); this.lutW = new Float32Array(W * H * 2);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let fl, fs;
      if (lin) { fl = (x + 0.5 - g.x0) / g.scale / this.width * NL - 0.5; fs = (y + 0.5) / g.scale / this.ds - 0.5; }
      else { const X = (x + 0.5 - g.x0) / g.scale, Yv = (y + 0.5 - g.y0) / g.scale; const ph = Math.atan2(X, Yv + this.Rc), r = Math.hypot(X, Yv + this.Rc) - this.Rc; fl = (ph / (2 * this.half) + 0.5) * NL - 0.5; fs = r / this.ds - 0.5; }
      const i = y * W + x;
      if (fl < -0.5 || fl > NL - 0.5 || fs < 0 || fs > NS - 1) { this.lutI[i] = -1; continue; }
      const l0 = clamp(Math.floor(fl), 0, NL - 2), s0 = clamp(Math.floor(fs), 0, NS - 2);
      this.lutI[i] = l0 * NS + s0; this.lutW[2 * i] = clamp(fl - l0, 0, 1); this.lutW[2 * i + 1] = clamp(fs - s0, 0, 1);
    }
  }
  const li = this.lutI, lw = this.lutW;
  for (let i = 0, n = W * H; i < n; i++) {
    const j = li[i]; if (j < 0) { dst[i] = 0; continue; }
    const wl = lw[2 * i], ws = lw[2 * i + 1];
    const v = (1 - wl) * ((1 - ws) * out[j] + ws * out[j + 1]) + wl * ((1 - ws) * out[j + NS] + ws * out[j + NS + 1]);
    dst[i] = v * 255;
  }
  return g;
};

// ---- the scanner's own screen text, drawn over a raster on a 2D canvas. Same layout in the preview and the game.
// Typeset the way cart and point-of-care scanners set their screen text (pass 5b):
//  - one plain grotesque sans (Arial / Helvetica class), regular weight only, no bold, italics, shadows or outlines;
//    figures are tabular, so a value that changes does not make its neighbours jump
//  - small: about 2.6 % of the picture height, one size for every label and every depth number
//  - light gray on the black border (never over the picture), dimmer gray for the minor depth ticks
//  - preset and transducer at top left, then the B-mode parameter block as short labels with right-aligned values
//    (Frq, Gn, D, DR, FR, the abbreviations scanners use), no units in the block
//  - acoustic output indices top right as "MI 0.7" and "TIS 0.1" (the IEC 60601-2-37 names, shown on every frame)
//  - depth scale in cm down the right edge of the picture: tick every 0.5 cm, number every cm (every 2 cm past
//    10 cm), focal zone marker beside it, a small vertical grayscale bar on the left
//  - orientation marker beside the top corner of the picture on the marker side
USRender.FONT = 'Arial, "Helvetica Neue", Helvetica, "Liberation Sans", "Nimbus Sans", sans-serif';
USRender.TXT = '#cdcdcd'; USRender.DIM = '#7d7d7d';
USRender.typeset = function (ctx, f) {
  const fs = Math.max(9, Math.round(11 * f));
  ctx.font = fs + 'px ' + USRender.FONT;
  if ('fontKerning' in ctx) ctx.fontKerning = 'normal';
  if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
  if ('fontVariantNumeric' in ctx) ctx.fontVariantNumeric = 'tabular-nums';
  return fs;
};
USRender.prototype.overlay = function (ctx, g, W, H, info) {
  info = info || {};
  const lin = this.probe === 'linear', f = Math.max(0.7, (info.fH || H) / 420), pad = Math.round(6 * f);
  const TXT = USRender.TXT, DIM = USRender.DIM;
  ctx.save();
  const fs = USRender.typeset(ctx, f), lh = Math.round(fs * 1.32), asc = Math.round(fs * 0.8);
  ctx.textBaseline = 'alphabetic';
  // left column: preset, transducer, then the B-mode block (label left, value right aligned on one column)
  const fr = info.fps ? Math.round(info.fps) : (lin ? 24 : 18);
  const head = [info.preset || (lin ? 'Lung' : 'Abdomen'), lin ? 'L12-4' : 'C5-2'];
  const rows = [['Frq', lin ? '10.0' : '3.5'], ['Gn', String(info.gain || (lin ? 52 : 58))], ['D', (this.depth / 10).toFixed(1)],
    ['DR', String(lin ? 60 : 56)], ['FR', String(fr)]];
  let y = pad + asc;
  ctx.fillStyle = TXT; ctx.textAlign = 'left';
  for (let i = 0; i < head.length; i++, y += lh) ctx.fillText(head[i], pad, y);
  y += Math.round(lh * 0.45);
  ctx.fillStyle = DIM; ctx.fillText('B', pad, y); y += lh;
  const vx = pad + Math.round(fs * 4.6);
  for (let i = 0; i < rows.length; i++, y += lh) {
    ctx.fillStyle = TXT; ctx.textAlign = 'left'; ctx.fillText(rows[i][0], pad, y);
    ctx.textAlign = 'right'; ctx.fillText(rows[i][1], vx, y);
  }
  // acoustic output indices, top right
  ctx.textAlign = 'right'; ctx.fillStyle = TXT;
  ctx.fillText('MI ' + (lin ? '0.7' : '1.1'), W - pad, pad + asc);
  ctx.fillText('TIS ' + (lin ? '0.1' : '0.3'), W - pad, pad + asc + lh);
  // orientation marker: beside the top corner of the image on the marker side (left)
  const topL = lin ? g.x0 : W / 2 - this.Rc * Math.sin(this.half) * g.scale;
  ctx.fillStyle = '#7fb3e6'; ctx.beginPath(); ctx.arc(Math.round(topL - (lin ? 8 : 14) * f), Math.round(Math.max(0, g.y0) + 6 * f), Math.max(2, Math.round(3.5 * f)), 0, 2 * Math.PI); ctx.fill();
  // depth scale: ticks every 5 mm, numbers every cm (every 2 cm past 10 cm), focal zone marker
  ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  const imgR = lin ? g.x0 + g.w : W / 2 + g.w / 2, xs = Math.round(Math.min(W - pad, imgR + 26 * f)), top = Math.round(pad + asc + lh * 1.6);
  for (let d = 0; d <= this.depth + 0.1; d += 5) {
    const yy = Math.round(g.y0 + d * g.scale); if (yy > H - 2) break;
    const cm = d % 10 === 0, lab = cm && d > 0 && (this.depth <= 100 || d % 20 === 0);
    if (yy < top && xs > W - pad - 64 * f) continue;          // keep clear of the MI / TIS readout
    ctx.fillStyle = cm ? TXT : DIM;
    ctx.fillRect(xs - Math.round((cm ? 6 : 3) * f), yy, Math.round((cm ? 6 : 3) * f), Math.max(1, Math.round(f)));
    if (lab && yy < H - fs && yy > top) ctx.fillText(String(d / 10), xs - Math.round(9 * f), yy);
  }
  const fy = Math.round(g.y0 + (lin ? 0.45 : 0.45) * this.depth * g.scale), tx = xs - Math.round(23 * f);
  ctx.fillStyle = TXT; ctx.beginPath(); ctx.moveTo(tx, fy); ctx.lineTo(tx + 5 * f, fy - 3.5 * f); ctx.lineTo(tx + 5 * f, fy + 3.5 * f); ctx.closePath(); ctx.fill();
  // grayscale bar
  const bh = Math.round(H * 0.2), bw = Math.max(3, Math.round(4 * f)), bx = pad, by = Math.round(Math.max(y + 4 * f, H * 0.5 - bh / 2));
  if (by + bh < H - pad) for (let i = 0; i < bh; i++) { const q = Math.round(255 * (1 - i / (bh - 1))); ctx.fillStyle = 'rgb(' + q + ',' + q + ',' + q + ')'; ctx.fillRect(bx, by + i, bw, 1); }
  ctx.restore();
};

// ---- M-mode: one beam (the middle one) drawn against time. A sweep with an erase bar, as scanners show it.
// The renderer's frame rate is lower than a real M-mode line rate, so the columns between two frames are blended.
USRender.prototype.mline = function (h, dst) {
  const NL = this.NL, NS = this.NS, out = this.out, l0 = (NL >> 1) - 1;
  for (let r = 0; r < h; r++) {
    const fs = (r + 0.5) / h * (NS - 1), s0 = Math.min(NS - 2, Math.floor(fs)), w = fs - s0;
    let v = 0; for (let l = l0; l <= l0 + 1; l++) v += (1 - w) * out[l * NS + s0] + w * out[l * NS + s0 + 1];
    dst[r] = v * 127.5;
  }
  return dst;
};
USRender.MStrip = function (w, h, sweepSec) {
  this.w = w; this.h = h; this.sweep = sweepSec || 3; this.buf = new Uint8Array(w * h); this.pos = 0; this.acc = 0;
  this.cur = new Uint8Array(h); this.prev = null; this.seed = 12345;
};
USRender.MStrip.prototype.push = function (r, dt) {
  const h = this.h, w = this.w; r.mline(h, this.cur);
  if (!this.prev) { this.prev = Uint8Array.from(this.cur); }
  this.acc += dt * w / this.sweep; let n = Math.floor(this.acc); this.acc -= n; if (n > w) n = w;
  for (let i = 1; i <= n; i++) {
    const t = i / n, x = this.pos;
    // between two frames: where the tissue on this line moved (a sliding lung) the in-between columns break up into
    // grain (the seashore's sand); where it stayed put (wall, a still lung) they stay smooth lines
    for (let y = 0; y < h; y++) {
      const a = this.prev[y], d = this.cur[y] - a, md = Math.min(1, Math.abs(d) / 12);
      this.seed = (this.seed * 1664525 + 1013904223) >>> 0;
      const tt = Math.min(1, Math.max(0, t + md * 2.6 * ((this.seed >>> 8) / 16777216 - 0.5)));
      this.buf[y * w + x] = a + d * tt;
    }
    this.pos = (this.pos + 1) % w;
  }
  for (let k = 0; k < 6; k++) { const x = (this.pos + k) % w; for (let y = 0; y < h; y++) this.buf[y * w + x] = 0; }   // erase bar
  this.prev.set(this.cur);
};
// copy into a 32-bit RGBA pixel array (the same warm gray tint as the picture) at x0, y0 of a W wide image
USRender.MStrip.prototype.blit = function (px, W, x0, y0) {
  const w = this.w, h = this.h, b = this.buf;
  for (let y = 0; y < h; y++) { const o = (y0 + y) * W + x0, i0 = y * w; for (let x = 0; x < w; x++) { const q = b[i0 + x]; px[o + x] = 0xff000000 | (q << 16) | (((q * 250) >> 8) << 8) | ((q * 244) >> 8); } }
};
// the M-mode cursor on the picture and the strip's own depth scale and time marks
USRender.prototype.moverlay = function (ctx, g, W, Ht, sx, sy, sw, sh) {
  const f = Math.max(0.7, (sy + sh) / 420), lin = this.probe === 'linear';
  ctx.save(); ctx.strokeStyle = 'rgba(205,205,205,0.75)'; ctx.lineWidth = Math.max(1, Math.round(f)); ctx.setLineDash([3 * f, 4 * f]);
  const cx = lin ? g.x0 + g.w / 2 : W / 2, top = lin ? g.y0 : g.y0;
  ctx.beginPath(); ctx.moveTo(cx, top); ctx.lineTo(cx, Math.min(Ht, g.y0 + g.h)); ctx.stroke(); ctx.setLineDash([]);
  ctx.fillStyle = USRender.TXT; const fs = USRender.typeset(ctx, f); ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  const xs = sx + sw + Math.round(26 * f);
  for (let d = 0; d <= this.depth + 0.1; d += 10) {
    const y = Math.round(sy + d / this.depth * sh); if (y > sy + sh) break;
    const lab = d > 0 && (this.depth <= 100 || d % 20 === 0);
    ctx.fillRect(xs - Math.round(6 * f), y, Math.round(6 * f), Math.max(1, Math.round(f)));
    if (lab && y < sy + sh - 6 * f) ctx.fillText(String(d / 10), xs - Math.round(9 * f), y);
  }
  ctx.fillStyle = USRender.DIM; for (let t = 0; t <= 3; t++) { const x = Math.round(sx + t / 3 * (sw - 1)); ctx.fillRect(x, sy + sh + Math.round(2 * f), Math.max(1, Math.round(f)), Math.round(5 * f)); }
  ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillStyle = USRender.TXT; ctx.fillText('M', sx, sy + sh + Math.round(8 * f));
  ctx.restore();
};

// what the chest map says is under a place (for labels and tests; mirrors ACME_fnc_efastUnder)
USRender.under = function (th, v) {
  const a = Math.abs(th), d = (VN - v * 1000) / 10, dm = d * 10, mg = marginCm(a), bs = cageBands(a);
  for (const b of bs) if ((b[2] >> 4) === 3 && dm >= b[0] && dm <= b[1]) return { view: 'bone', name: d < 4.5 ? 'manubrium' : (d < 14 ? 'sternal body' : 'xiphoid') };
  if (a < 30 && d > mg) return { view: 'sub', name: 'under the xiphoid (heart)' };
  if (d > mg) return { view: 'sub', name: 'below the costal margin' };
  let above = 0;
  for (const b of bs) {
    const ty = b[2] >> 4, k = b[2] & 15; if (ty === 3) continue;
    if (dm >= b[0] && dm <= b[1]) return { view: 'rib', name: (ty === 2 ? 'costal cartilage ' : 'rib ') + k };
    if (b[1] < dm && k > above) above = k;
  }
  // at the flank, below the lung's lower edge the probe looks through the space at liver or spleen
  if (a >= 55 && d > interp(LUNG_EDGE, a) + 1) return { view: 'sub', name: 'intercostal space ' + Math.max(1, above) + ' (below the lung)' };
  return { view: 'ics', name: 'intercostal space ' + Math.max(1, above) };
};
USRender.lungFindings = function (st, th, dcm) { const r = lungFindings(st, th, dcm); return { b: r.b, cons: r.cons, irr: r.irr, slide: r.slide }; };
USRender.ptxOf = ptxOf; USRender.fluidOf = fluidOf;
USRender.ribLineCm = ribLineCm; USRender.marginCm = marginCm; USRender.cageBands = cageBands; USRender.VN = VN; USRender.MMDEG = MMDEG;

if (typeof module !== 'undefined' && module.exports) module.exports = USRender; else root.USRender = USRender;
})(typeof self !== 'undefined' ? self : this);
