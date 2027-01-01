// What pictures cannot be trusted for, measured in the preview's own stage while a motion plays. Each returns one line for each motion.
import * as THREE from "three";
const V = (...a) => new THREE.Vector3(...a), pack = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide}), none = new THREE.MeshBasicMaterial({visible: false}), FPS = 60, pc = x => `${(100 * x).toFixed(1)}%`;
/// mm: anything further off is the far side of the garment or of the body, not something that came through.
const FAR = 40;
const bone = b => stage.vrm.humanoid.getRawBoneNode(b);

/// Plays each motion from a cut, lets a second go by, then calls look() every few frames for four seconds.
async function watch(motions, every, look) {
  const out = {}; for (const id of motions) {
    await stage.play(id, {fresh: true}); for (let i = 0; i < FPS; i++) stage.step(1 / FPS); const r = {n: 0, bad: 0, sum: 0, worst: 0, at: 0, deep: 0};
    for (let f = 0; f < 4 * FPS; f++) { stage.step(1 / FPS); if (f % every) continue; stage.scene.updateMatrixWorld(true); const [share, deep] = look(id); r.n++; r.bad += share > 0; r.sum += share; if (share > r.worst) { r.worst = share; r.at = stage.time; } r.deep = Math.max(r.deep, deep); }
    out[id] = `mean ${pc(r.sum / r.n)}, worst ${pc(r.worst)} at ${r.at.toFixed(2)} s, in ${r.bad} of ${r.n} moments, deepest ${r.deep.toFixed(0)} mm`;
  } return out;
}
/// Depth pictures of some meshes alone: depth(camera) gives (point) => how far, in mm, the point lies behind what is seen there; null where nothing is.
function depths(size, far, chosen) {
  const {renderer, scene} = stage, rt = new THREE.WebGLRenderTarget(size, size), px = new Uint8Array(size * size * 4), all = []; stage.vrm.scene.traverse(o => { if (o.isMesh) all.push(o); }); const v = V();
  return cam => {
    const was = all.map(o => [o.visible, o.material]), bg = scene.background, grid = stage.grid.visible; stage.grid.visible = false; scene.background = null;
    all.forEach(o => { const m = [o.material].flat(); o.visible = m.some(x => chosen(o, x)); o.material = m.length > 1 ? m.map(x => chosen(o, x) && !x.isOutline ? pack : none) : pack; });
    renderer.setRenderTarget(rt); renderer.setClearColor(0xffffff, 1); renderer.clear(); renderer.render(scene, cam); renderer.readRenderTargetPixels(rt, 0, 0, size, size, px); renderer.setRenderTarget(null); all.forEach((o, i) => { [o.visible, o.material] = was[i]; }); scene.background = bg; stage.grid.visible = grid;
    return p => { v.copy(p).project(cam); const x = Math.floor((v.x / 2 + 0.5) * size), y = Math.floor((v.y / 2 + 0.5) * size); if (x < 0 || y < 0 || x >= size || y >= size) return null; const k = 4 * (y * size + x); return px[k] === 255 && px[k + 1] === 255 ? null : ((v.z / 2 + 0.5) - px[k] / 256 - px[k + 1] / 65536 - px[k + 2] / 16777216) * far * 1000; };
  };
}
/// The bone that carries a joint which only follows another by a constraint; any other bone itself.
const carrier = b => [...stage.vrm.nodeConstraintManager?.constraints ?? []].some(c => c.destination === b) ? carrier(b.parent) : b;
const held = (o, i, ok) => { const I = o.geometry.attributes.skinIndex, W = o.geometry.attributes.skinWeight; let s = 0; for (let k = 0; k < 4; k++) if (ok(carrier(o.skeleton.bones[I.getComponent(i, k)]))) s += W.getComponent(i, k); return s > 0.5; };
/// Points of the meshes that chosen bones hold, each place once.
function points(mesh, ok, step = 1) { const out = []; for (const o of stage.meshes.filter(mesh)) { const seen = new Set(), P = o.geometry.attributes.position, used = o.geometry.index; for (let t = 0; t < used.count; t++) { const i = used.getX(t), key = [P.getX(i), P.getY(i), P.getZ(i)].map(x => x.toFixed(5)).join(); if (seen.has(key)) continue; seen.add(key); if (seen.size % step === 0 && held(o, i, ok)) out.push([o, i]); } } return out; }
const place = ([o, i]) => o.getVertexPosition(i, V()).applyMatrix4(o.matrixWorld);

/// How much of some locks lies under the clothes: seen from `from` degrees about the chest, 1.5 mm to FAR behind them. Deeper is taken for hair behind the body.
export async function sunk({chains, from}, motions) {
  const pts = points(o => /^hair/.test(o.userData.name), b => chains.some(c => b.name.startsWith(c))), cam = new THREE.OrthographicCamera(-0.25, 0.25, 0.25, -0.25, 0.1, 2), see = depths(512, 1.9, o => /Clothes/.test(o.name + o.parent.name)), a = from * Math.PI / 180;
  if (!pts.length) return {error: "no such locks"};
  return watch(motions, 6, () => { const c = bone("chest").getWorldPosition(V()); c.y += 0.08; cam.position.set(Math.sin(a), 0, Math.cos(a)).applyQuaternion(bone("chest").getWorldQuaternion(new THREE.Quaternion())).add(c); cam.lookAt(c); cam.updateMatrixWorld(true); const gap = see(cam); let n = 0, deep = 0; for (const p of pts) { const g = gap(place(p)); if (g > 1.5 && g < FAR) { n++; deep = Math.max(deep, g); } } return [n / pts.length, deep]; });
}
/// How much of the body comes through a garment: seen from eight sides, 2 mm to FAR in front of it.
export async function through({cloth, skin, bones, about, lower}, motions) {
  const own = bones.map(bone), pts = points(o => new RegExp(skin).test(o.userData.name), b => own.includes(b), 3), re = new RegExp(cloth), cam = new THREE.OrthographicCamera(-0.5, 0.5, 0.5, -0.5, 0.1, 3), see = depths(384, 2.9, (_, m) => re.test(m.name)); if (!pts.length) return {error: "no such skin"};
  return watch(motions, 12, () => { const c = bone(about).getWorldPosition(V()); c.y -= lower; const P = pts.map(place), hit = new Set(); let deep = 0; for (let k = 0; k < 8; k++) { cam.position.set(c.x + Math.sin(k * Math.PI / 4) * 1.5, c.y, c.z + Math.cos(k * Math.PI / 4) * 1.5); cam.lookAt(c); cam.updateMatrixWorld(true); const gap = see(cam); P.forEach((p, n) => { const g = gap(p); if (g !== null && g < -2 && g > -FAR) { hit.add(n); deep = Math.max(deep, -g); } }); } return [hit.size / pts.length, deep]; });
}
/// How things swing, seen from the bone they hang on: how far, how shakily, and how much a chain bends to and fro along itself (the jelly look).
export async function swing({chains: filter, about}, motions) {
  const root = bone(about), M = stage.vrm.springBoneManager, all = [...M.joints].filter(j => j.child), next = new Map(all.map(j => [j.bone, j])), kids = new Set(all.map(j => j.child)), inv = new THREE.Matrix4();
  const chains = all.filter(j => !kids.has(j.bone) && new RegExp(filter).test(j.bone.name)).map(j => { const c = []; for (let x = j; x; x = next.get(x.child)) c.push(x); return c; }).filter(c => c.length > 1); if (!chains.length) return {error: "no such chains"};
  const at = o => o.getWorldPosition(V()).applyMatrix4(inv), look = c => { const P = [at(c[0].bone), ...c.map(j => at(j.child))]; return {tip: P.at(-1), root: P[0], d: P.slice(1).map((q, i) => q.clone().sub(P[i]).normalize())}; }, now = () => { stage.vrm.scene.updateMatrixWorld(true); inv.copy(root.matrixWorld).invert(); return chains.map(look); };
  stage.player.clear(); stage.vrm.humanoid.resetNormalizedPose(); stage.vrm.humanoid.update(); stage.vrm.nodeConstraintManager?.update(); stage.vrm.scene.updateMatrixWorld(true); M.reset(); const rest = now(), out = {};
  for (const id of motions) {
    await stage.play(id, {fresh: true}); for (let i = 0; i < FPS; i++) stage.step(1 / FPS); const T = chains.map(() => []); let far = 0, waves = 0, n = 0, fast = 0, whole = 0;
    for (let f = 0; f < 5 * FPS; f++) { stage.step(1 / FPS); now().forEach((s, i) => { T[i].push(s.tip); far += s.tip.distanceTo(rest[i].tip) / rest[i].tip.distanceTo(rest[i].root); n++; const e = s.d.map((d, k) => d.clone().sub(rest[i].d[k])); for (let k = 1; k < e.length - 1; k++) waves += e[k - 1].clone().add(e[k + 1]).addScaledVector(e[k], -2).length(); }); }
    for (const t of T) for (let i = 8; i < t.length - 8; i++) { const a = V(); for (let k = -7; k <= 7; k++) a.add(t[i + k]); fast += t[i].distanceToSquared(a.divideScalar(15)); whole += t[i].distanceToSquared(t[i - 8]); }
    out[id] = `swing ${(100 * far / n).toFixed(0)}% of its length, shake ${(100 * Math.sqrt(fast / whole)).toFixed(0)}%, waves ${(waves / n).toFixed(3)}`;
  } return out;
}
/// Cloth that a pose spoils: edges more than half as long again as at rest, and neighbouring faces folded onto each other that at rest were not. Shares of all edges and of all pairs of neighbours.
export async function stretch({cloth}, motions) {
  const list = stage.meshes.filter(o => new RegExp(cloth).test(o.userData.name)); if (!list.length) return {error: "no such cloth"};
  const at = new Map(), pts = [], faces = [];
  for (const o of list) { const P = o.geometry.attributes.position, I = o.geometry.index, id = i => { const k = [P.getX(i), P.getY(i), P.getZ(i)].map(x => x.toFixed(5)).join(); if (!at.has(k)) { at.set(k, pts.length); pts.push([o, i, V().fromBufferAttribute(P, i)]); } return at.get(k); }; for (let t = 0; t < I.count; t += 3) { const f = [0, 1, 2].map(k => id(I.getX(t + k))); if (new Set(f).size === 3) faces.push(f); } }
  const edges = new Map(); faces.forEach((f, n) => f.forEach((a, k) => { const b = f[(k + 1) % 3], key = Math.min(a, b) + "," + Math.max(a, b); if (!edges.has(key)) edges.set(key, {a, b, of: []}); edges.get(key).of.push(n); }));
  const normals = P => faces.map(([a, b, c]) => P[b].clone().sub(P[a]).cross(P[c].clone().sub(P[a])).normalize()), rest = pts.map(p => p[2]), N0 = normals(rest), E = [...edges.values()].map(e => ({...e, long: rest[e.a].distanceTo(rest[e.b])})), pairs = E.filter(e => e.of.length === 2 && N0[e.of[0]].dot(N0[e.of[1]]) > 0.3), out = {};
  for (const id of motions) {
    await stage.play(id, {fresh: true}); for (let i = 0; i < FPS; i++) stage.step(1 / FPS); let n = 0, long = 0, fold = 0, worst = 0, when = 0, most = 0;
    for (let f = 0; f < 4 * FPS; f++) { stage.step(1 / FPS); if (f % 12) continue; stage.scene.updateMatrixWorld(true); const P = pts.map(place), N = normals(P); let l = 0; for (const e of E) { const r = P[e.a].distanceTo(P[e.b]) / e.long; l += r > 1.5; if (e.long > 0.002) most = Math.max(most, r); } const d = pairs.filter(e => N[e.of[0]].dot(N[e.of[1]]) < -0.3).length / pairs.length; l /= E.length; n++; long += l; fold += d; if (l + d > worst) { worst = l + d; when = stage.time; } }
    out[id] = `stretched ${pc(long / n)}, folded ${(100 * fold / n).toFixed(2)}%, worst together ${pc(worst)} at ${when.toFixed(2)} s, longest ${most.toFixed(1)} times`;
  } return out;
}
