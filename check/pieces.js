// Pieces of the clothes that lie on each other at rest and cut into each other in a motion: a shirt and the armour over it, cloth and a fold laid on it. Skin is through.py's. pieces({part, parts}) plays every parts-th motion, but not the lifted ones.
import * as THREE from "three";
const V = (...a) => new THREE.Vector3(...a), CELL = 0.02;
/// Choices, in metres on a figure whose head joint is 1.335 m high, scaled to this one. ON: how far over a point another piece may lie at rest to count as lying on it; less loses loose layers such as trousers in a boot, more takes in what only comes near.
/// DEEP: how far under the point that piece is then looked for; less loses deep cuts, more meets the far side of a limb. LEAST: shallower cuts let through; more loses strokes, which lie about a millimetre above their cloth.
const ON = 0.02, DEEP = 0.03, LEAST = 0.001;
window.pieces = async ({part = 0, parts = 1, times = 8, on = ON, deep = DEEP, least = LEAST, still = false} = {}) => {
  const U = (stage.head - stage.lift) / 1.335; on *= U; deep *= U; least *= U;
  const P = [], from = [], F = [], one = new Map();   // points at one place are one
  for (const o of stage.meshes.filter(o => (/^Clothes/.test(o.name) || /^Clothes/.test(o.parent.name)) && !/^(skin|underlayer)/.test(o.userData.name))) { const at = o.geometry.attributes.position, I = o.geometry.index, id = i => { const k = o.userData.name + [at.getX(i), at.getY(i), at.getZ(i)].map(x => x.toFixed(5)); if (!one.has(k)) { one.set(k, P.length); P.push(V().fromBufferAttribute(at, i)); from.push([o, i]); } return one.get(k); };
    for (let t = 0; t < I.count; t += 3) { const f = [0, 1, 2].map(k => id(I.getX(t + k))); if (new Set(f).size === 3) F.push(f); } }
  const up = P.map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; for (const [a, b, c] of F) { up[root(a)] = root(b); up[root(b)] = root(c); } const piece = P.map((_, i) => root(i)), name = i => from[i][0].userData.name, both = (i, j) => [name(i), name(j)].sort().join(" and ");
  const normals = P => { const N = P.map(() => V()), a = V(), b = V(); for (const f of F) { a.subVectors(P[f[1]], P[f[0]]).cross(b.subVectors(P[f[2]], P[f[0]])); f.forEach(i => N[i].add(a)); } return N.map(n => n.normalize()); };
  const cells = P => { const G = new Map(); F.forEach((f, n) => { const q = f.map(i => P[i]), [a, b] = [0, 1].map(k => ["x", "y", "z"].map(c => Math.floor((k ? Math.max : Math.min)(...q.map(p => p[c])) / CELL))); for (let x = a[0]; x <= b[0]; x++) for (let y = a[1]; y <= b[1]; y++) for (let z = a[2]; z <= b[2]; z++) { const k = `${x},${y},${z}`; G.has(k) ? G.get(k).push(n) : G.set(k, [n]); } }); return G; };
  const ray = new THREE.Ray(), hit = V(), u = V(), face = V(), e = V();
  /// The nearest face that ok(piece) allows from p along d within far: [piece, how far, whether its back or its front is met].
  const meet = (P, G, p, d, far, ok) => { ray.set(p, d); let best = null; const seen = new Set(); for (let s = 0; s <= far + CELL / 2; s += CELL / 2) { u.copy(p).addScaledVector(d, s); const k = `${Math.floor(u.x / CELL)},${Math.floor(u.y / CELL)},${Math.floor(u.z / CELL)}`; for (const n of G.get(k) ?? []) { if (seen.has(n)) continue; seen.add(n); const [a, b, c] = F[n]; if (!ok(piece[a]) || !ray.intersectTriangle(P[a], P[b], P[c], false, hit)) continue; const l = hit.distanceTo(p); if (l <= far && (!best || l < best[1])) best = [piece[a], l, face.subVectors(P[b], P[a]).cross(e.subVectors(P[c], P[a])).dot(d) < 0, a]; } } return best; };
  const N0 = normals(P), G0 = cells(P), under = []; P.forEach((p, i) => { const h = meet(P, G0, p, N0[i], on, q => q !== piece[i]); if (h && h[2]) under.push([i, h[0], h[3]]); });
  const found = new Map(); let looked = 0;
  for (const m of stage.motions.filter(m => !m.of && !m.travel).filter((_, i) => i % parts === part)) { await stage.play(m.id, {fresh: true}); for (let k = 0; k < times; k++) { const t = +(stage.clip.duration * (k + 0.5) / times).toFixed(2); stage.seek(t); if (still) { stage.vrm.humanoid.resetNormalizedPose(); stage.vrm.humanoid.update(); stage.vrm.nodeConstraintManager?.update(); stage.vrm.springBoneManager?.reset(); } stage.scene.updateMatrixWorld(true); looked++;
    const Q = from.map(([o, i]) => o.getVertexPosition(i, V()).applyMatrix4(o.matrixWorld)), N = normals(Q), G = cells(Q), now = new Map();
    for (const [i, over, j] of under) { if (meet(Q, G, Q[i], N[i], deep, q => q === over)) continue; const h = meet(Q, G, Q[i], u.copy(N[i]).negate().clone(), deep, q => q === over); if (!h || h[1] < least) continue; const key = both(i, j), r = now.get(key) ?? {n: 0, deep: 0}; r.n++; if (h[1] > r.deep) { r.deep = h[1]; r.at = P[i].clone().setY(P[i].y - stage.lift).toArray().map(x => +x.toFixed(3)); } now.set(key, r); }
    for (const [key, r] of now) { const f = found.get(key) ?? {key, sum: 0, worst: {n: 0}}; f.sum += r.n; if (r.n > f.worst.n) f.worst = {...r, m: m.id, t}; found.set(key, f); } } }
  const of = {}; for (const [i, , j] of under) { const k = both(i, j); of[k] = (of[k] ?? 0) + 1; }
  return {looked, of, found: [...found.values()]};
};
