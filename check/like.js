// Compares a VRM with its character sheet, view by view, both read by the same colour rules. All numbers are in the sheet's pixels.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin } from "@pixiv/three-vrm";

const q = new URLSearchParams(location.search), [WHO, OUTFIT] = q.get("character").split("/"), HOME = `../characters/${WHO}/`, S = await (await fetch(HOME + "limits.json", {cache: "no-store"})).json(), Z = 2;
const loader = new GLTFLoader(); loader.register(p => new VRMLoaderPlugin(p));
const sheet = await createImageBitmap(await (await fetch(HOME + S.sheet)).blob());
const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true}), scene = new THREE.Scene(), sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(0.5, 1.5, 1.5); scene.background = new THREE.Color(0xffffff); scene.add(new THREE.AmbientLight(0xffffff, 1.2), sun);

function pixels(w, h, draw) { const c = new OffscreenCanvas(w, h), g = c.getContext("2d", {willReadFrequently: true}); g.imageSmoothingQuality = "high"; draw(g); return g.getImageData(0, 0, w, h).data; }
// 0 outside, 1 dark, 2 skin, 3 pale
function classes(d, w, h) {
  const out = new Uint8Array(w * h);
  for (let i = 0; i < out.length; i++) { const r = d[4*i], g = d[4*i+1], b = d[4*i+2], l = .3*r + .6*g + .1*b; out[i] = l < 125 ? 1 : r - b > 14 ? 2 : 3; }
  const pale = i => out[i] === 3 && d[4*i+1] > 232, stack = [];
  for (let y = 0; y < h; y++) for (const x of [0, w-1]) if (y < h * .9) stack.push(y*w + x);
  for (let x = 0; x < w; x++) stack.push(x);
  while (stack.length) { const i = stack.pop(); if (!pale(i)) continue; out[i] = 0; const x = i % w; if (x) stack.push(i-1); if (x < w-1) stack.push(i+1); if (i >= w) stack.push(i-w); if (i < w*(h-1)) stack.push(i+w); }
  return out;
}
function shot(yaw, view, slide = 0) {
  const [x0, y0, x1, y1] = view.box, w = (x1-x0)*Z, h = (y1-y0)*Z, m = S.metre, cam = new THREE.OrthographicCamera((x0 - view.centre - slide)*m, (x1 - view.centre - slide)*m, S.height - (y0 - S.top)*m, S.height - (y1 - S.top)*m, .1, 10), a = yaw*Math.PI/180;
  cam.position.set(Math.sin(a)*3, 0, Math.cos(a)*3); cam.lookAt(0, 0, 0); renderer.setSize(w, h, false); renderer.render(scene, cam);
  return pixels(w, h, g => g.drawImage(renderer.domElement, 0, 0));
}
function overlap(a, b, k) { let i = 0, u = 0; for (let n = 0; n < a.length; n++) { const p = k ? a[n] === k : a[n] > 0, r = k ? b[n] === k : b[n] > 0; i += p && r; u += p || r; } return u ? i / u : 1; }
function edges(c, w, h) { const rows = []; for (let y = 0; y < h; y++) { let l = -1, r = -1; for (let x = 0; x < w; x++) if (c[y*w+x]) { if (l < 0) l = x; r = x; } rows.push([l, r]); } return rows; }
// How far one edge lies from the drawing's, row by row: of the whole figure, or of the skin.
function contour(R, C, w, k, view) {
  const [bx, by] = view.box, x0 = (k.columns[0]-bx)*Z, x1 = (k.columns[1]-bx)*Z, d = [], find = (c, y) => { const ok = x => k.of === "skin" ? c[y*w+x] === 2 : c[y*w+x] > 0; if (k.edge === "left") { for (let x = x0; x < x1; x++) if (ok(x)) return x; } else for (let x = x1-1; x >= x0; x--) if (ok(x)) return x; return null; };
  for (let y = (k.rows[0]-by)*Z; y < (k.rows[1]-by)*Z; y++) { const a = find(R, y), b = find(C, y); if (a != null && b != null) d.push([(b-a)/Z, y/Z+by]); }
  const u = d.map(p => Math.abs(p[0])).sort((a, b) => a-b), top = d.reduce((a, b) => Math.abs(b[0]) > Math.abs(a[0]) ? b : a); return {rows: d.filter((_, i) => i % 12 === 0).map(p => [p[1], p[0]]), off50: u[u.length>>1], off95: u[Math.floor((u.length-1)*.95)], worst: top};
}
// What is drawn inside a window: every island of non-skin that does not run out of it.
function island(c, w, box, view) {
  const [bx, by] = view.box, x0 = (box[0]-bx)*Z, x1 = (box[2]-bx)*Z, y0 = (box[1]-by)*Z, y1 = (box[3]-by)*Z, seen = new Set(); let r = null;
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
    const s = y*w+x; if (seen.has(s) || c[s] === 2) continue;
    const st = [s], own = []; let out = false; seen.add(s);
    while (st.length) { const i = st.pop(), X = i % w, Y = (i-X)/w; own.push([X, Y]); for (const [a, b] of [[1,0],[-1,0],[0,1],[0,-1]]) { const nx = X+a, ny = Y+b, n = ny*w+nx; if (nx < x0 || nx >= x1 || ny < y0 || ny >= y1) { out = true; continue; } if (!seen.has(n) && c[n] !== 2) { seen.add(n); st.push(n); } } }
    if (out || own.length < 8) continue;
    r ??= {l: 1e9, r: -1, t: 1e9, b: -1, n: 0}; for (const [X, Y] of own) { r.l = Math.min(r.l, X); r.r = Math.max(r.r, X); r.t = Math.min(r.t, Y); r.b = Math.max(r.b, Y); r.n++; }
  }
  return r && {left: r.l/Z + bx, right: r.r/Z + bx, top: r.t/Z + by, bottom: r.b/Z + by, area: r.n/Z/Z, n: r.n};
}
function patch(c, w, box, view) { const [bx, by] = view.box; let n = 0; for (let y = (box[1]-by)*Z; y < (box[3]-by)*Z; y++) for (let x = (box[0]-bx)*Z; x < (box[2]-bx)*Z; x++) n += c[y*w+x] === 2; return n/Z/Z; }

window.like = async () => {
  const vrm = (await loader.loadAsync(`${HOME}out/${OUTFIT ? OUTFIT + "/" : ""}${WHO}.vrm`)).userData.vrm; vrm.scene.traverse(o => { o.frustumCulled = false; }); scene.add(vrm.scene); for (let i = 0; i < 90; i++) vrm.update(1/60);
  const report = {};
  for (const [name, view] of Object.entries(S.views)) {
    const [x0, y0, x1, y1] = view.box, w = (x1-x0)*Z, h = (y1-y0)*Z, ref = pixels(w, h, g => { g.fillStyle = "#fff"; g.fillRect(0, 0, w, h); g.drawImage(sheet, x0, y0 + view.down, x1-x0, y1-y0, 0, 0, w, h); }), R = classes(ref, w, h);
    let best = null; const T = view.turn ?? 0, D = view.slide ?? 0;   // the drawing's own turn and place are not exact: take the nearest within the stated play
    const attempt = (t, s) => { if (Math.abs(t) > T || Math.abs(s) > D) return; const m = shot(view.yaw + t, view, s), c = classes(m, w, h), o = overlap(R, c) + overlap(R, c, 2); if (!best || o > best.o) best = {o, t, s, m, c}; };
    for (let t = -T; t <= T; t += 4) for (let s = -D; s <= D; s += 4) attempt(t, s);
    const {t: bt, s: bs} = best; for (const t of T ? [-2, 0, 2] : [0]) for (const s of D ? [-2, 0, 2] : [0]) if (t || s) attempt(bt + t, bs + s);
    const bare = o => vrm.scene.traverse(m => { if (m.isMesh && /Hair/.test(m.name + m.parent.name)) m.visible = o; });
    const lines = o => vrm.scene.traverse(m => { for (const t of [m.material].flat()) if (t?.isOutline) t.visible = o; });
    lines(false); const H = classes(shot(view.yaw + best.t, view, best.s), w, h); bare(false); const N = classes(shot(view.yaw + best.t, view, best.s), w, h); bare(true); lines(true);   // the face is measured without the hair, and what the hair hides on its own
    const C = best.c, a = edges(R, w, h), b = edges(C, w, h), off = [];
    for (let y = 0; y < Math.min(h, ((view.outlineTo ?? S.until) - y0)*Z); y++) if (a[y][0] >= 0 && b[y][0] >= 0) for (const k of [0, 1]) off.push([Math.abs(a[y][k]-b[y][k])/Z, Math.round(y/Z + y0), k ? "right" : "left"]);
    off.sort((p, r) => p[0]-r[0]); const at = f => off[Math.floor((off.length-1)*f)], r = report[name] = {turn: best.t, slide: best.s, outline: overlap(R, C), hair: overlap(R, C, 1), skin: overlap(R, C, 2), edge50: at(.5)[0], edge95: at(.95)[0], edgeWorst: at(1), features: {}};
    for (const [f, box] of Object.entries(view.features)) { const p = island(R, w, box, view), pad = S.limits.loose.includes(name) ? 12 : 4, wide = [box[0]-pad, box[1]-4, box[2]+pad, box[3]+4], m = island(N, w, wide, view), seen = island(H, w, wide, view); r.features[f] = !p || !m ? {missing: !p ? "drawing" : "model"} : {width: [p.right-p.left, m.right-m.left], height: [p.bottom-p.top, m.bottom-m.top], dx: (m.left+m.right-p.left-p.right)/2, dy: (m.top+m.bottom-p.top-p.bottom)/2, area: m.area/p.area, clear: !!seen && seen.n === m.n}; }
    for (const [f, k] of Object.entries(view.contours ?? {})) r.features[f] = contour(R, N, w, k, view);
    for (const [f, box] of Object.entries(view.patches ?? {})) r.features[f] = {area: patch(C, w, box, view)/patch(R, w, box, view)};
    for (const kind of ["drawing", "model", "difference"]) {
      const c = Object.assign(document.createElement("canvas"), {width: w, height: h}), g = c.getContext("2d"), d = new ImageData(w, h);
      for (let i = 0; i < w*h; i++) { const v = kind === "drawing" ? ref : best.m; if (kind !== "difference") for (let k = 0; k < 3; k++) d.data[4*i+k] = v[4*i+k]; else { const p = R[i], n = C[i], e = p === n ? (p ? 205 : 255) : 0; d.data.set(e ? [e, e, e] : p === 1 ? [214, 60, 50] : n === 1 ? [40, 90, 210] : [240, 170, 40], 4*i); } d.data[4*i+3] = 255; }
      g.putImageData(d, 0, 0); c.style.width = w/2 + "px"; const fig = document.createElement("figure"); fig.append(c, `${name}: ${kind}`); document.body.append(fig);
    }
  }
  scene.remove(vrm.scene); return report;
};
window.ready = true;
