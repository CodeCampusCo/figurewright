// One character on a floor: loads it, plays the test motions with player.js, shows it, and says what lies under a point.
// The page and the checks both use it, so an agent sees what a person sees.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { Player, loadMotion, toRotation, toVector } from "./player.js";
import {beyond} from "./limits.js";

const V = (...a) => new THREE.Vector3(...a), FOV = 22, SETTLE = 60, RUN_UP = 1.5, REST = 0.6, STILL = 1e-4, GAIN = 12, TWIST = 0.5;   // updates before a still moment is shown; seconds played before a moment that is come to; seconds between two rounds of a motion that is no loop; metres that hair and cloth at rest stay within for a second (chosen); metres a second gained or lost in each second by one who sets off or stops, so that the hair is not torn along (chosen); degrees that a held bone twists for each pixel (chosen)
const AXES = {x: V(1, 0, 0), y: V(0, 1, 0), z: V(0, 0, 1)};
/// How each kind of joint is drawn in the rig: colour, and half its dot in pixels.
const LEFT = [0x3b9be0, 5], RIGHT = [0xee7d4a, 5], MIDDLE = [0xffffff, 5], HELPER = [0xa58bd6, 2.2], RED = new THREE.Color(0xff0000), SPRING = [0x7fa65a, 2.2];
const json = async url => { const r = await fetch(url, {cache: "no-store"}); if (!r.ok) throw Error(`${url}: ${r.status}`); return r.json(); };
/// Where each view looks and how much it takes in, as shares of the character's height; the face goes by the head.
export const VIEWS = {body: [0.54, 1.26], half: [0.75, 0.62], face: null, legs: [0.27, 0.62]};
/// Where the finished file of "character" or "character/outfit" lies.
export const fileOf = name => { const [who, outfit] = name.split("/"); return `../characters/${who}/out/${outfit ? outfit + "/" : ""}${who}.vrm`; };
/// The file's own T-pose, held: what the page opens with. It is not in motions.json, so no check counts it as a motion.
export const DRAWN = {id: "t-pose", name: "As drawn (T-pose)", loop: true, turns: {}};
/// Arms raised by the side, to look at the shoulders by. Degrees, chosen: above level; forward of straight out; the shoulder bone's share, by the rule of check/lift.py; and the turn outwards, which the upper arm and the elbow share, and the forearm's, told at the hand as in the clips. Together they bring the palm, down in the T-pose, forward at 90 and inward at 180. Each within what a person can do.
const raised = (id, name, above, ahead, rise, upper, elbow, hand) => ({id, name, loop: true, room: [0.62, 1.42], turns: {Shoulder: [["z", rise]], UpperArm: [["x", -upper], ["z", above], ["y", -ahead], ["z", -rise, "Shoulder"]], LowerArm: [["y", -8], ["x", -elbow]], Hand: [["x", -hand]],
  ...Object.fromEntries(["Index", "Middle", "Ring", "Little"].flatMap((f, i) => [["Proximal", 8 + 3 * i], ["Intermediate", 14 + 3 * i], ["Distal", 8]].map(([part, bend]) => [f + part, [["z", -bend]]])))}});
/// What is held: no clip file, and no motion that the checks play. turns: a left bone without its side and its turns about the T-pose's axes, the first done first; the right one mirrors it. A bone named after a turn is the one it makes up for, and without that bone it is left out. room: what the whole-body view takes in, as in VIEWS, so that raised hands are in it, below the buttons too.
export const HELD = [DRAWN, raised("arms-slanting", "Arms up, slanting", 45, 15, 23, 20, 25, 45), raised("arms-overhead", "Arms up, overhead", 74, 30, 33, 40, 40, 65)];

/// A node's turn in the world, and giving it one.
const turnOf = n => n.getWorldQuaternion(new THREE.Quaternion()), turnTo = (n, q) => n.quaternion.copy(turnOf(n.parent).invert().multiply(q));

/// A pose made by hand is a motion whose name holds it all, so whatever plays a motion by its name can show it: "pose*arms-slanting*leftUpperArm_0_-15_40*...", the held pose that it came from, unless that is the T-pose, and for each bone that stands otherwise than there the axis of its turn from the T-pose times the degrees, x to the character's left, y up, z forward, as normalised bones have them. `at`: how far the hips are from their place, in heights of them over the soles. A part with a number past all sense is left out like one that is none (the limit is chosen).
const HAND = "pose*", DEGREES = 180 / Math.PI, FLIP = vrm => vrm.meta.metaVersion === "0" ? -1 : 1;   // a figure of VRM 0 looks the other way
const CALM = 3, SPIN = 6;   // for #bend (chosen): at 6 the bone above keeps up from about 10 degrees of bend on
const byHand = id => { const parts = id.slice(HAND.length).split("*"), from = HELD.find(m => parts.includes(m.id)) ?? DRAWN, by = Object.fromEntries(parts.map(p => p.split("_")).map(([n, ...v]) => [n, v.map(Number)]).filter(([, v]) => v.length && v.every(x => Math.abs(x) < 1e4))); return {id, name: "By hand", loop: true, turns: {}, by, from, room: from.room}; };
const heldClip = (motion, vrm) => ({duration: 1, pose: () => ({rotations: Object.fromEntries(Object.entries(motion.turns).flatMap(([bone, turns]) => [["left", 1], ["right", -1]].filter(([side]) => vrm.humanoid.getNormalizedBoneNode(side + bone)).map(([side, s]) => [side + bone, turns.filter(([, , bone]) => !bone || vrm.humanoid.getNormalizedBoneNode(side + bone)).reduce((q, [axis, by]) => q.premultiply(new THREE.Quaternion().setFromAxisAngle(AXES[axis], by * (axis === "x" ? 1 : s) * (axis !== "y" && vrm.meta.metaVersion === "0" ? -1 : 1) * Math.PI / 180)), new THREE.Quaternion())]))), hips: V(...vrm.humanoid.normalizedRestPose.hips.position), face: {relaxed: 0, happy: 0}})});
function handClip({by, from}, vrm) {
  const h = vrm.humanoid, f = FLIP(vrm), three = k => by[k]?.length === 3 && V(by[k][0] * f, by[k][1], by[k][2] * f), rest = V(...h.normalizedRestPose.hips.position), lift = h.getRawBoneNode("hips").userData.lift ?? 0, turned = Object.keys(h.humanBones).filter(three);
  return {duration: 1, pose: () => ({rotations: {...heldClip(from, vrm).pose().rotations, ...Object.fromEntries(turned.map(b => [b, toRotation(three(b).divideScalar(DEGREES))]))}, hips: rest.clone().addScaledVector(three("at") || V(), rest.y - lift), face: {relaxed: 0, happy: 0}})};
}

/// Several files as one motion.
async function clipOf(motion, vrm, folder) {
  if (motion.by) return handClip(motion, vrm);
  if (motion.turns) return heldClip(motion, vrm);
  if (!motion.files?.length) throw Error("it names no files");
  const parts = await Promise.all(motion.files.map(async ({file, seconds}) => { const c = await loadMotion(`../${folder}/${file}.vrma`, vrm); return {c, d: seconds ?? c.duration}; }));
  return {duration: parts.reduce((s, p) => s + p.d, 0), pose: t => { for (const p of parts) { if (t <= p.d || p === parts.at(-1)) return p.c.pose(Math.min(t, p.c.duration)); t -= p.d; } }};
}

export class Stage {
  view = {yaw: 0, pitch: 4, zoom: 1, frame: "body", pan: [0, 0]};
  motions = []; own = [];   // the tool's, which the checks play, and the user's in local/motions
  speed = 1; going = 0; paused = false; face = null; gaze = null; clay = false; skeleton = false; colliders = false; ends = new Map(); hidden = new Set(); marks = [];
  static async create(canvas, size) { const s = new Stage(); await s.#start(canvas, size); return s; }
  async #start(canvas, size) {
    this.size = size;   // () => [width, height]
    this.renderer = new THREE.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true});
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color(0xeceae5); this.camera = new THREE.PerspectiveCamera(FOV, 1, 0.05, 60);
    // The light of a flat-coloured character, and a side light that shows form in clay.
    const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(0.5, 1.5, 1.5); this.flat = new THREE.Group().add(new THREE.AmbientLight(0xffffff, 1.2), sun);
    this.key = new THREE.DirectionalLight(0xffffff, 2.6); this.form = new THREE.Group().add(new THREE.HemisphereLight(0xffffff, 0x8a8078, 0.9), this.key, this.key.target);
    this.grid = new THREE.GridHelper(12, 48, 0xc3bfb5, 0xd9d6ce); this.grid.position.y = -0.001;
    this.metres = new THREE.GridHelper(40, 40, 0xb0aba0, 0xb0aba0); this.metres.visible = false; this.grid.add(this.metres);   // shown to one who travels: at a run the fine lines pass too fast for the eye
    this.scene.add(this.flat, this.form, this.grid); this.motions = await json("../motions/motions.json");
    try { const r = await fetch("../local/motions/motions.json", {cache: "no-store"}), taken = [...HELD, ...this.motions].map(m => m.id); if (r.ok) this.own = (await r.json()).filter(m => !taken.includes(m.id) && !m.id.startsWith(HAND)); } catch (e) { this.fault = `local/motions/motions.json cannot be read: ${e.message}`; }
  }

  /// name: a character, or "character/outfit" for one that outfits/<outfit>.json dresses otherwise.
  async load(name) { (await this.ready(name))(); }
  /// Loads it with the clip of a motion and changes nothing here. What it gives puts the figure in the place of the one before, at once; play() that motion and come to a moment in the same go, and no frame shows it half ready.
  async ready(name, motion) {
    const [who, outfit] = name.split("/"), url = fileOf(name), r = await fetch(url, {cache: "no-store"});
    if (!r.ok) throw Error(`"${name}" is not built yet. Run tool/build.sh ${name}.`);
    const bytes = await r.arrayBuffer(), spec = {...await json(`../characters/${who}/parts.json`), ...outfit && await json(`../characters/${who}/outfits/${outfit}.json`)}, loader = new GLTFLoader(); loader.register(p => new VRMLoaderPlugin(p));
    const build = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].slice(0, 4).map(b => b.toString(16).padStart(2, "0")).join("");
    const vrm = (await loader.parseAsync(bytes, url)).userData.vrm, clips = {__proto__: null}, m = this.named(motion); if (!vrm) throw Error(`${url} is no VRM.`);
    if (m) await (clips[motion] = this.#clip(m, vrm)).catch(() => {});   // play() tells what is wrong with it
    return () => this.#put({name, build, vrm, spec, stamp: r.headers.get("last-modified"), player: new Player(vrm), clips});
  }
  /// Takes the figure away, and what it holds on the graphics card.
  drop() {
    for (const o of this.vrm ? this.meshes : []) o.material = o.userData.own;   // clay stays for the next one
    for (const {lines, dots} of this.rig ?? []) { lines.dispose(); dots.dispose(); } if (this.vrm) { this.scene.remove(this.vrm.scene); VRMUtils.deepDispose(this.vrm.scene); }
    Object.assign(this, {vrm: null, clip: null, name: null, motion: null, marks: [], pieces: null, helpers: null, rig: null, joints: null, ends: new Map(), lit: null, grip: null});
  }
  #put(what) {
    const {vrm, spec} = what; this.drop(); Object.assign(this, {...what, travelled: 0});
    this.flatNames = new RegExp(spec.unlit); this.meshes = [];
    vrm.scene.traverse(o => { o.frustumCulled = false; if (o.isMesh) { o.userData.own = o.material; o.userData.name = [o.material].flat()[0].name; this.meshes.push(o); } });
    this.scene.add(vrm.scene); vrm.update(0); this.headRest = vrm.humanoid.getRawBoneNode("head").getWorldPosition(V()); this.head = this.headRest.y; this.lift = vrm.humanoid.getRawBoneNode("hips").userData.lift ?? 0; this.tall = new THREE.Box3().setFromObject(vrm.scene, true).max.y;
    this.show();
  }
  /// What is worn and shown together, by material: parts.json names the layers, and the first that fits counts.
  layer(material) { return Object.keys(this.spec.layers).find(k => new RegExp(this.spec.layers[k][1]).test(material)); }
  show() {
    if (!this.vrm) return;
    this.clayMaterial ??= new THREE.MeshStandardMaterial({color: 0xcdbfb0, roughness: 0.85, side: THREE.DoubleSide});
    for (const o of this.meshes) { o.visible = !this.hidden.has(this.layer(o.userData.name)) && !(this.clay && this.flatNames.test(o.userData.name)); o.material = this.clay === "wireframe" ? this.#wired(o) : this.clay ? this.clayMaterial : o.userData.own; }
    this.flat.visible = !this.clay; this.form.visible = Boolean(this.clay);
    if (this.colliders && !this.helpers) this.#helpers(); for (const h of this.helpers ?? []) h.visible = this.colliders;
    const rig = this.rigged; if (rig && !this.rig) this.#rig(); for (const j of this.joints ?? []) j.off = j.skin.length > 0 && j.skin.every(n => this.hidden.has(this.layer(n)));
    for (const {lines, dots} of this.rig ?? []) lines.visible = dots.visible = rig;
  }
  /// Clay, and over it the edges of all its triangles as the file has them: the form lies a hair deeper, so that it hides only the edges behind it.
  #wired(o) {
    this.wire ??= [Object.assign(this.clayMaterial.clone(), {polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1}), new THREE.MeshBasicMaterial({color: 0x1d2b3a, wireframe: true, transparent: true, opacity: 0.35, depthWrite: false})];
    if (!Array.isArray(o.userData.own) && !o.geometry.groups.length) this.wire.forEach((_, i) => o.geometry.addGroup(0, Infinity, i)); return this.wire;   // one with an outline is drawn twice already
  }
  /// Every joint with its look and the joint it hangs from: what VRM names, what a spring moves, and the rest, which helps: joints that follow others and what else carries skin. What a joint only aims at is none. skin: the materials that it carries, or else the one it hangs from, or those that hang from it, so that it goes with their layer; none for what VRM names.
  #joints() {
    const {humanoid: h, springBoneManager: s, nodeConstraintManager: c} = this.vrm, of = new Map(), add = (n, look) => { if (n && !of.has(n)) of.set(n, look); }, main = new Map(), skin = new Map();
    for (const o of this.meshes) { const {skinIndex: I, skinWeight: W} = o.geometry.attributes, used = new Set(); for (let i = 0; i < (I?.count ?? 0); i++) for (let k = 0; k < 4; k++) if (W.getComponent(i, k)) used.add(I.getComponent(i, k)); for (const b of used) { const n = o.skeleton.bones[b]; skin.set(n, [...skin.get(n) ?? [], o.userData.name]); } }
    for (const b of Object.keys(h.humanBones)) { const n = h.getRawBoneNode(b), [colour, r] = b.startsWith("left") ? LEFT : b.startsWith("right") ? RIGHT : MIDDLE; if (n) main.set(n, b); add(n, [colour, /Thumb|Index|Middle|Ring|Little|Eye|jaw/.test(b) ? r * 0.6 : r]); }
    for (const j of s?.joints ?? []) { add(j.bone, SPRING); add(j.child, SPRING); } for (const k of c?.constraints ?? []) add(k.destination, HELPER); for (const n of skin.keys()) add(n, HELPER);
    const over = n => { do n = n.parent; while (n && !of.has(n)); return n; }, above = n => !n || main.has(n) ? null : skin.get(n) ?? above(over(n)), within = (n, top) => n && (n === top || within(n.parent, top)), below = n => [...skin].flatMap(([b, m]) => within(b, n) ? m : []);
    // what ends in nothing gets an end to hold it by: the head over its top, a foot ahead, the rest the way they go on
    for (const [n, b] of [...main]) { if (/Eye|jaw/.test(b) || [...main].some(([m, c]) => !/Eye|jaw/.test(c) && over(m) === n)) continue; const own = h.getNormalizedBoneNode(b), end = new THREE.Object3D(), [colour, r] = of.get(n); own.add(end); main.set(end, b); of.set(end, [colour, r * 0.6]);
      if (b === "head") end.position.y = (this.tall - this.head) * 0.8; else if (/Foot|Toes/.test(b)) end.position.z = this.tall * 0.05 * FLIP(this.vrm); else end.position.copy(own.position).multiplyScalar(0.5); this.ends.set(end, n); }
    return [...of].map(([node, [colour, r]]) => { let from = this.ends.get(node) ?? node.parent; while (from && !(main.has(from) || !main.has(node) && of.has(from))) from = from.parent; return {node, from, colour: new THREE.Color(colour), r, main: main.has(node), bone: main.get(node), skin: main.has(node) ? [] : above(node) ?? below(node)}; });
  }
  /// The rig: a dot with a ring at each joint and a slim line to the one it hangs from, over the figure, those that VRM names over all others, and of each kind the nearer over the farther.
  #rig() {
    const dot = new THREE.CircleGeometry(1, 20, 0, 2 * Math.PI), ring = new THREE.RingGeometry(0.68, 1, 20), P = [...dot.toNonIndexed().attributes.position.array.map(v => v * 0.7), ...ring.toNonIndexed().attributes.position.array], disc = new THREE.BufferGeometry(), dark = dot.index.count;
    disc.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); disc.setAttribute("color", new THREE.Float32BufferAttribute(P.map((_, i) => i < dark * 3 ? 0.03 : 1), 3));
    const line = new THREE.CylinderGeometry(1, 1, 1, 6).translate(0, 0.5, 0); this.joints = this.#joints();
    this.rig = [false, true].map((main, k) => { const joints = this.joints.filter(j => j.main === main), [lines, dots] = [line, disc].map((g, i) => { const m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({vertexColors: g === disc, transparent: true}), joints.length); joints.forEach((j, n) => m.setColorAt(n, j.colour)); m.frustumCulled = false; m.renderOrder = 1000 + 2 * k + i; this.vrm.scene.add(m); return m; });
      lines.onBeforeRender = r => { r.state.buffers.depth.setMask(true); r.clearDepth(); }; return {joints, lines, dots}; });
  }
  /// Puts dots and lines where the joints are now, as large on the screen from near as from far.
  #follow() {
    const {scene} = this.vrm, at = n => scene.worldToLocal(V().setFromMatrixPosition(n.matrixWorld)), m = new THREE.Matrix4(), q = new THREE.Quaternion(), k = this.perPixel / scene.scale.x; scene.updateMatrixWorld(true);
    const near = scene.worldToLocal(this.camera.position.clone()), red = this.#red();
    for (const {joints, lines, dots} of this.rig) { joints.forEach((j, i) => { const {node, from} = j, far = [red.turn, red.at].map(x => x.has(j)), r = j.off ? 0 : j.r * (far[1] ? 1.3 : 1), lit = this.lit?.joint === j ? this.lit.twist ? [2.4, 1] : [1, 1.5] : [1, 1]; const p = at(node), a = from ? at(from) : p, d = p.clone().sub(a), long = d.length();
      lines.setMatrixAt(i, m.compose(a, q.setFromUnitVectors(V(0, 1, 0), long ? d.normalize() : V(0, 1, 0)), V(1, 0, 1).multiplyScalar(r * 0.3 * k * (far[0] ? 1.6 : 1) * lit[0]).setY(long)));
      [lines, dots].forEach((x, n) => x.setColorAt(i, far[n] ? RED : j.colour)); dots.setMatrixAt(i, m.compose(p.addScaledVector(near.clone().sub(p).normalize(), r * k), this.camera.quaternion, V(1, 1, 1).multiplyScalar(r * k * lit[1]))); }); if (joints.length) for (const x of [lines, dots]) x.instanceMatrix.needsUpdate = x.instanceColor.needsUpdate = true; }
  }
  /// The joints that a pose by hand takes beyond what people can do: those whose dot is red, and those whose line is. Motions and the poses of the list are there to check the figure and stay as they are.
  #red() {
    if (this.redFor?.clip === this.clip && this.redFor.rig === this.rig) return this.redFor; const red = {clip: this.clip, rig: this.rig, at: new Set(), turn: new Set()}; this.redFor = red; if (!this.motion?.by) return red;
    const h = this.vrm.humanoid, now = this.clip.pose(0).rotations, to = beyond(b => h.getNormalizedBoneNode(b) && (now[b] ?? new THREE.Quaternion()), FLIP(this.vrm) < 0);
    for (const b of to.at) red.at.add(this.joints.find(j => j.main && j.bone === b && !this.ends.has(j.node))); for (const b of to.turn) red.turn.add(this.#along(b)); return red;
  }
  get rigged() { return this.clay === "rig" || this.skeleton; }
  /// The joint drawn under a point of the picture (0 to 1 from the left and the top), by name, or null.
  jointAt(x, y) {
    if (!this.rigged || !this.rig) return null; const [w, h] = this.size(); let best = {d: 9};
    for (const {node, off} of this.joints) { if (off) continue; const v = V().setFromMatrixPosition(node.matrixWorld).project(this.camera), d = Math.hypot((v.x / 2 + 0.5 - x) * w, (0.5 - v.y / 2 - y) * h); if (d < best.d) best = {d, node}; }
    return best.node ? this.#bone(this.ends.get(best.node) ?? best.node) : null;
  }
  /// Whether the joints can be taken hold of: in a held pose only. Motions are there to check the figure in movement, paused ones too.
  get still() { return Boolean(this.motion?.turns); }
  /// What could be taken hold of under a point of the picture, or null: {joint, bone, twist}. A joint's dot swings the bone that leads to it, and that of the hips moves them; a bone's line twists it. Where a bone forks, as from the hips to the thighs, from the chest to the collarbones and from the hand to the fingers, only the line along its own axis does: the others would swing about it. Of two that lie over each other the nearer one counts.
  holdAt(x, y) {
    if (this.clay !== "rig" || !this.rig || !this.still) return null; const [w, h] = this.size(), at = n => { const p = V().setFromMatrixPosition(n.matrixWorld), far = p.distanceTo(this.camera.position); p.project(this.camera); return [(p.x / 2 + 0.5) * w, (0.5 - p.y / 2) * h, far]; }; let best = null;
    for (const joint of this.joints) { if (!joint.main || /Eye|jaw/.test(joint.bone)) continue; const [a, b, far] = at(joint.node), d = Math.hypot(a - x * w, b - y * h), bone = joint.from ? this.#bone(joint.from) : joint.bone;
      if (d < joint.r + 4) { const rank = d + far * 10; if (!best || best.twist || rank < best.rank) best = {joint, bone, twist: false, rank}; continue; } if (!joint.from || best && !best.twist || this.#along(bone) !== joint) continue;
      const [c, e] = at(joint.from), l = (c - a) ** 2 + (e - b) ** 2, t = Math.max(0, Math.min(1, ((x * w - a) * (c - a) + (y * h - b) * (e - b)) / l)), off = Math.hypot(a + (c - a) * t - x * w, b + (e - b) * t - y * h), rank = off + far * 10; if (off < 6 && (!best || rank < best.rank)) best = {joint, bone, twist: true, rank}; }
    return best;
  }
  /// The joint that a bone points to: where it forks, the one in the middle.
  #along(bone) { const n = this.vrm.humanoid.getRawBoneNode(bone), next = this.joints.filter(j => j.main && j.from === n && !/Eye|jaw/.test(j.bone)); return next.find(j => !/^(left|right)/.test(j.bone)) ?? next.find(j => /Middle/.test(j.bone)) ?? next[0]; }
  /// The pose the figure has now, as the name of a pose by hand.
  #written() {
    const h = this.vrm.humanoid, f = FLIP(this.vrm), rest = V(...h.normalizedRestPose.hips.position), round = (v, digits) => [v.x * f, v.y, v.z * f].map(x => +x.toFixed(digits) || 0).join("_"), turned = q => round(toVector(q).multiplyScalar(DEGREES), 3), from = this.motion.from ?? this.motion, was = heldClip(from, this.vrm).pose().rotations, still = new THREE.Quaternion(), at = round(h.getNormalizedBoneNode("hips").position.clone().sub(rest).divideScalar(rest.y - this.lift), 5);
    return HAND + [...from === DRAWN ? [] : [from.id], ...Object.keys(h.humanBones).flatMap(b => { const n = h.getNormalizedBoneNode(b), now = n && turned(n.quaternion); return n && now !== turned(was[b] ?? still) ? [`${b}_${now}`] : []; }), ...at === "0_0_0" ? [] : [`at_${at}`]].join("*");
  }
  /// Stands in a pose by hand at once; hair and cloth follow as time goes on.
  hold(id) {
    this.wanted = id; this.motion = byHand(id); this.clip = handClip(this.motion, this.vrm); this.going = this.ended = 0; this.#place();
    Object.assign(this.player, {motion: {clip: this.clip, loop: true, carry: null}, offset: null, oldFace: null, time: 0}); this.step(0); this.vrm.scene.updateMatrixWorld(true);
  }
  /// Takes hold at a point of the picture of what holdAt found there; the camera stays until it is let go. A figure still on its way to a pose is there at once.
  /// The hips carry all the rest, so what turns or moves them leaves both feet where they stand, and the knees give way. A thigh's joint tilts the pelvis about the other one, and a twist turns it about itself: then the spine makes up for it, and the upper body keeps its direction. The joint above the pelvis leans both about the two hip joints.
  grab({joint, bone, twist}, x, y) {
    this.aim(); this.player.offset = null; this.step(0); this.hold(this.#written()); const h = this.vrm.humanoid, own = h.getNormalizedBoneNode(bone), at = n => V().setFromMatrixPosition(n.matrixWorld), back = this.camera.getWorldDirection(V()).negate(), moves = !joint.from, hips = bone === "hips", legs = hips && this.#legs(), thigh = /UpperLeg/.test(joint.bone);
    const end = at(joint.node), from = !hips || moves || twist ? at(h.getRawBoneNode(bone)) : thigh ? legs[joint.bone.startsWith("left") ? 1 : 0].places[0].clone() : legs[0].places[0].clone().lerp(legs[1].places[0], 0.5), to = end.clone().sub(from).normalize(), axis = at(this.#along(bone).node).sub(from).normalize(), across = axis.clone().cross(back);
    this.grip = {hinge: !twist && this.#hinge(bone), bone, twist, own, end, from, to, back, axis, moves, legs, trunk: hips && (thigh || twist) && turnOf(h.getNormalizedBoneNode("spine")), plane: new THREE.Plane().setFromNormalAndCoplanarPoint(back, end), start: own.quaternion.clone(), place: at(own), was: turnOf(own), over: turnOf(own.parent), across: (across.length() > 0.1 ? across : V(1, 0, 0).applyQuaternion(this.camera.quaternion)).normalize(), moved: this.moved.clone()};
    this.grip.first = this.#onPlane(x, y);
  }
  #onPlane(x, y) { const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(x * 2 - 1, 1 - y * 2), this.camera); return ray.ray.intersectPlane(this.grip.plane, V()) ?? this.grip.end.clone(); }
  /// Brings what is held to where the pointer is now. A twist counts from where it was taken; a swing goes on from where it is by the shortest turn, since from the start that would flip the roll near the opposite direction. Across its own joint the bone turns about the way one looks.
  pull(x, y) {
    const g = this.grip, way = this.#onPlane(x, y).sub(g.first), turn = new THREE.Quaternion(); if (g.hinge) { const to = g.end.clone().add(way).sub(g.from); if (to.length() < 1e-3) return; this.#bend(g.hinge, to.normalize()); this.hold(this.#written()); return; } let now = g.own.quaternion.clone();
    if (!g.moves) {
      if (g.twist) turn.setFromAxisAngle(g.axis, way.dot(g.across) / this.perPixel * TWIST / DEGREES); else { const to = g.end.clone().add(way).sub(g.from); if (to.length() < 1e-3) return; to.normalize();
        if (g.to.dot(to) < 0) { const side = g.back.clone().addScaledVector(g.to, -g.back.dot(g.to)); if (side.length() > 1e-3) { turn.setFromAxisAngle(side.normalize(), Math.PI); g.to.negate(); } } turn.premultiply(new THREE.Quaternion().setFromUnitVectors(g.to, to)); g.to = to; }
      now = g.over.clone().invert().multiply(turn).multiply(g.over).multiply(g.start).normalize(); if (!g.twist) g.start = now;
    }
    if (!g.legs) g.own.quaternion.copy(now);
    else {
      // as far on the way from the last pose as both feet allow
      const from = g.last ?? {q: g.own.quaternion.clone(), way: V()}, go = t => {
        g.own.quaternion.slerpQuaternions(from.q, now, t); const p = g.moves ? g.place.clone().add(from.way.clone().lerp(way, t)) : g.place.clone().sub(g.from).applyQuaternion(turnOf(g.own).multiply(g.was.clone().invert())).add(g.from);
        g.own.position.copy(g.own.parent.worldToLocal(p)); return this.#fit(g.legs);
      };
      let far = 1; if (!go(1)) { far = 0; for (let step = 0.5; step > 0.001; step /= 2) if (go(far + step)) far += step; go(far); }
      g.last = {q: g.own.quaternion.clone(), way: from.way.clone().lerp(way, far)};
      if (g.trunk) turnTo(this.vrm.humanoid.getNormalizedBoneNode("spine"), g.trunk); this.#stand(g.legs);
    }
    this.hold(this.#written());
  }
  /// For a forearm or a shin, what #bend needs: an elbow and a knee only bend, about one axis, and to point anywhere else the bone above turns about its length. Null for other bones. Straight is where both bones are in line, or as drawn if that is further back; a lower bone drawn aside of that line may lean by as much.
  #hinge(bone) {
    const [, side, limb] = /^(left|right)Lower(Arm|Leg)$/.exec(bone) ?? []; if (!side) return null;
    const h = this.vrm.humanoid, node = b => h.getNormalizedBoneNode(side + b), upper = node("Upper" + limb), lower = node("Lower" + limb), f = FLIP(this.vrm), arm = limb === "Arm", long = lower.position.clone().normalize(), rest = node(arm ? "Hand" : "Foot").position.clone().normalize();
    const axis = (arm ? V(side === "left" ? f : -f, 0, 0) : V(0, -1, 0)).cross(V(0, 0, arm ? f : -f)), flat = rest.clone().projectOnPlane(axis).normalize(), up = axis.clone().cross(flat), q = lower.quaternion.clone(), points = rest.clone().applyQuaternion(q), straight = Math.atan2(long.dot(up), long.dot(flat));
    const o = {upper, lower, start: upper.quaternion.clone(), frame: turnOf(upper), long, rest, axis, flat, up, straight, least: Math.min(0, straight), leans: [axis.dot(rest), axis.dot(long)].map(Math.asin), out: side === "left" ? -1 : 1, turned: 0, last: points.clone().applyQuaternion(turnOf(upper)), off: Math.PI, roll: new THREE.Quaternion()};
    o.roll = this.#joint(o, points).invert().multiply(q); return o;
  }
  /// Where the lower bone points at that bend and lean, as the bone above has it.
  #points({flat, up, axis}, bend, lean) { return flat.clone().multiplyScalar(Math.cos(bend)).addScaledVector(up, Math.sin(bend)).multiplyScalar(Math.cos(lean)).addScaledVector(axis, Math.sin(lean)); }
  /// The joint's turn that brings the lower bone there while the bone above is turned as it is, or as near as a hinge can. What it was off a hinge before, as in a pose from an old link, it may still be, but never more again.
  #joint(o, to) {
    const {axis, flat, up, rest, least, leans} = o, v = to.clone().applyAxisAngle(o.long, -o.turned), b = Math.atan2(up.dot(v), flat.dot(v)), bend = b >= least ? b : b < least - Math.PI / 2 ? Math.PI : least, lean = Math.max(Math.min(...leans), Math.min(Math.max(...leans), Math.asin(Math.max(-1, Math.min(1, axis.dot(v))))));
    const near = this.#points(o, bend, lean), off = near.angleTo(v); o.off = Math.min(o.off, off); const leant = new THREE.Quaternion().setFromUnitVectors(rest, this.#points(o, 0, lean)), all = new THREE.Quaternion().setFromUnitVectors(near, v);
    return new THREE.Quaternion().slerp(all, off > 1e-9 ? o.off / off : 0).multiply(new THREE.Quaternion().setFromAxisAngle(axis, bend)).multiply(leant);
  }
  /// How far the bone above has yet to turn for a hinge to point there. Both leans and all between will do, so what is nearest counts; half a turn goes outwards, on both sides of the body alike.
  #yet({long, axis, flat, up, straight, least, leans, turned, out}, to) {
    const b = to.clone().projectOnPlane(long), wrap = x => x - 2 * Math.PI * Math.round(x / (2 * Math.PI)); if (Math.asin(Math.min(1, b.length())) * DEGREES < CALM) return 0; let best = Infinity;
    for (const way of [1, -1]) {
      const ends = leans.flatMap(lean => { const reach = Math.cos(lean) * Math.hypot(long.dot(flat), long.dot(up)), bend = straight + way * Math.acos(Math.max(-1, Math.min(1, (long.dot(to) - Math.sin(lean) * axis.dot(long)) / reach))); if (bend < least - 1e-6) return []; const a = this.#points({flat, up, axis}, bend, lean).projectOnPlane(long); return a.length() < 1e-4 ? [] : [wrap(Math.atan2(a.clone().cross(b).dot(long), a.dot(b)) - turned)]; });
      if (ends.length === 2 && ends[0] * ends[1] <= 0 && Math.abs(ends[0] - ends[1]) < Math.PI) return 0; for (const x of ends) if (Math.abs(x) < Math.abs(best)) best = x;
    }
    return !isFinite(best) ? 0 : Math.abs(best) * DEGREES < 170 || best * out > 0 ? best : best + out * 2 * Math.PI;
  }
  /// Points a forearm or a shin there. Near straight the turn of the bone above is not settled, and through it would leap to the other side: so it stays as it was within CALM degrees of straight, and turns no more than SPIN degrees for each that the bone below is pulled, which then comes after a little late.
  #bend(o, to) {
    const own = to.clone().applyQuaternion(o.frame.clone().invert()), yet = this.#yet(o, own), room = o.last.angleTo(to) * SPIN; o.last = to; o.turned += Math.max(-room, Math.min(room, yet));
    o.upper.quaternion.copy(o.start).multiply(new THREE.Quaternion().setFromAxisAngle(o.long, o.turned)); o.lower.quaternion.copy(this.#joint(o, own)).multiply(o.roll);
  }
  /// Both legs as they stand, for #stand: hip, knee and ankle with their places and turns, how long thigh and shin are, and where the knee bends to: on where it does, or to where the thigh's front looks if it is all but straight (a twentieth of the leg off the line; chosen).
  #legs() {
    return ["left", "right"].map(side => {
      const nodes = ["UpperLeg", "LowerLeg", "Foot"].map(b => this.vrm.humanoid.getNormalizedBoneNode(side + b)), places = nodes.map(n => n.getWorldPosition(V())), turns = nodes.map(turnOf), [hip, knee, ankle] = places, line = ankle.clone().sub(hip), off = knee.clone().sub(hip).projectOnPlane(line.normalize()), long = [hip.distanceTo(knee), knee.distanceTo(ankle)];
      return {nodes, places, turns, long, line, bend: off.length() > (long[0] + long[1]) / 20 ? off : V(0, 0, FLIP(this.vrm)).applyQuaternion(turns[0])};
    });
  }
  /// Brings the hips as near to where they are now as both legs allow, neither longer nor more folded than they can be, and no hip joint lower than its ankle, unless it was. Whether that could be done.
  #fit(legs) {
    const hips = this.vrm.humanoid.getNormalizedBoneNode("hips"), at = legs.map(l => l.nodes[0].getWorldPosition(V())), by = V(); let off = 0;
    for (let i = 0; i < 200; i++) { off = 0; legs.forEach(({places: [hip, , ankle], long: [a, b]}, k) => {
      const low = Math.min(hip.y, ankle.y) - at[k].y - by.y; if (low > 0) by.y += low;
      const d = at[k].clone().add(by).sub(ankle), is = d.length(), to = Math.max(Math.abs(a - b), Math.min(a + b, is)); by.addScaledVector(is > 1e-6 ? d.divideScalar(is) : V(0, 1, 0), to - is); off = Math.max(off, low, Math.abs(to - is)); }); if (off < 1e-6) break; }
    hips.position.copy(hips.parent.worldToLocal(hips.getWorldPosition(V()).add(by))); return off < 1e-4;
  }
  /// Puts the legs under the hips, with each foot as it stood. Where a knee bends to goes on from where it did, so that it does not flip.
  #stand(legs) {
    legs.forEach(leg => {
      const {nodes, places, turns, long: [a, b], line, bend} = leg, hip = nodes[0].getWorldPosition(V()), now = places[2].clone().sub(hip), d = Math.max(Math.abs(a - b) + 1e-6, Math.min(a + b, now.length())), to = leg.to = (leg.to ?? bend).clone().projectOnPlane(now.normalize()).normalize(), c = Math.max(-1, Math.min(1, (a * a + d * d - b * b) / (2 * a * d))), knee = hip.clone().addScaledVector(now, a * c).addScaledVector(to, a * Math.sqrt(1 - c * c));
      // a hinge: each bone goes from its old direction to the new one with the knee's axis
      const frame = (way, hinge) => { const x = way.clone().normalize(), z = x.clone().cross(hinge).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, z.clone().cross(x), z)); }, was = bend.clone().cross(line), is = to.clone().cross(now);
      [[places[0], places[1], hip, knee], [places[1], places[2], knee, places[2]]].forEach(([p, q, r, s], i) => turnTo(nodes[i], frame(s.clone().sub(r), is).multiply(frame(q.clone().sub(p), was).invert()).multiply(turns[i])));
      turnTo(nodes[2], turns[2]);
    });
  }
  /// How far a bone is from the T-pose, in degrees: first twisted about its own length, then swung from there to where it points.
  turned(bone) {
    const q = this.vrm.humanoid.getNormalizedBoneNode(bone).quaternion, a = this.#along(bone).node, axis = (this.ends.has(a) ? a : this.vrm.humanoid.getNormalizedBoneNode(this.#bone(a))).position.clone().normalize(), t = axis.dot(q), twist = new THREE.Quaternion(axis.x * t, axis.y * t, axis.z * t, q.w);
    if (twist.length() < 1e-6) return {swing: 180, twist: 0}; twist.normalize(); return {swing: 2 * Math.acos(Math.min(1, Math.abs(q.clone().multiply(twist.clone().invert()).w))) * DEGREES, twist: toVector(twist).dot(axis) * DEGREES};
  }
  #helpers() {
    this.helpers = [];
    const wire = new THREE.MeshBasicMaterial({color: 0x2a7fb8, wireframe: true, transparent: true, opacity: 0.22, depthTest: false});
    for (const c of this.vrm.springBoneManager?.colliders ?? []) {
      const {offset, tail, radius} = c.shape, long = tail ? tail.distanceTo(offset) : 0, m = new THREE.Mesh(long ? new THREE.CapsuleGeometry(radius, long, 4, 10) : new THREE.SphereGeometry(radius, 12, 8), wire);
      m.position.copy(offset); if (long) { m.position.lerp(tail, 0.5); m.quaternion.setFromUnitVectors(V(0, 1, 0), tail.clone().sub(offset).normalize()); } m.renderOrder = 8; c.add(m); this.helpers.push(m);
    }
  }

  /// The motion of that name, or undefined.
  named(id) { return id?.startsWith(HAND) ? byHand(id) : this.#all.find(m => m.id === id); }
  /// The parts of a pose by hand that this figure does not take. The page leaves them out; the checks stop.
  odd(id) { const h = this.vrm.humanoid, known = n => n === "at" || h.getNormalizedBoneNode(n), three = v => v.length === 3 && v.every(x => x && Math.abs(x) < 1e4); return id.startsWith(HAND) ? id.slice(HAND.length).split("*").filter(p => { const [n, ...v] = p.split("_"); return p && !HELD.some(m => m.id === p) && !(known(n) && three(v)); }) : []; }
  get #all() { return [...HELD, ...this.motions, ...this.own]; }
  #clip(motion, vrm) { return clipOf(motion, vrm, this.own.includes(motion) ? "local/motions" : "motions"); }
  /// `fresh` starts with a cut; otherwise the body goes over from the pose it has.
  async play(id, {fresh = false} = {}) {
    const motion = this.named(id); if (!motion) throw Error(`No motion "${id}"; there are ${this.#all.map(m => m.id).join(", ")}`);
    this.wanted = id; const {vrm} = this, clip = await (this.clips[id] ??= this.#clip(motion, vrm)); if (this.wanted !== id || this.vrm !== vrm) return;
    if (motion.travel) clip.pace ??= this.#pace(clip); if (fresh) { this.player.clear(); this.travelled = 0; this.going = 0; this.#place(); }
    const was = this.motion; this.motion = motion; this.clip = clip; this.ended = 0; const by = motion.by || was?.by; this.player.play({clip, loop: Boolean(motion.loop), carry: null}); if (by && motion.turns) this.player.offset = null;   // on the way from one pose by hand to another the feet would slide
  }
  get time() { return !this.clip ? 0 : this.motion.loop ? this.player.time % this.clip.duration : Math.min(this.player.time, this.clip.duration); }
  /// Metres a second, in the figure's own measure, at which the foot on the floor stands still; 0 if none goes back. It rolls from heel to ball, so the lowest of these four points counts; the ball lies ahead of the ankle by a seventh of the hips' height (chosen).
  #pace(clip) {
    const h = this.vrm.humanoid, own = (f, v) => this.vrm.scene.worldToLocal(f.localToWorld(v)), feet = ["leftFoot", "rightFoot"].map(b => h.getNormalizedBoneNode(b)); h.resetNormalizedPose(); this.vrm.scene.updateMatrixWorld(true);
    const under = feet.flatMap(f => { const y = -own(f, V()).y; return [[f, V(0, y, 0)], [f, V(0, y, h.normalizedRestPose.hips.position[1] / 7)]]; });
    const at = t => { const p = clip.pose(t); h.resetNormalizedPose(); for (const [b, q] of Object.entries(p.rotations)) h.getNormalizedBoneNode(b).quaternion.copy(q); h.getNormalizedBoneNode("hips").position.copy(p.hips); this.vrm.scene.updateMatrixWorld(true); return under.map(([f, v]) => own(f, v.clone())); };
    const n = 40, dt = clip.duration / n, v = []; for (let i = 0; i < n; i++) { const a = at(i * dt), b = at((i + 0.5) * dt), k = a.reduce((m, p, j) => p.y < a[m].y ? j : m, 0); v.push((a[k].z - b[k].z) / dt * 2); }
    const back = v.filter(x => x > 0).sort((a, b) => a - b); return back[back.length >> 1] ?? 0;   // in a run both feet are off the floor for a while, and the lower one swings forward
  }
  #place() { this.vrm.scene.position.z = this.travelled; this.grid.position.z = Math.round(this.travelled / 0.25) * 0.25; if (this.metres) { this.metres.visible = this.going > 0; this.metres.position.z = Math.round(this.travelled) - this.grid.position.z; } }
  get #speed() { return (this.clip.pace ?? 0) * this.vrm.scene.scale.z; }
  /// Moves on by dt seconds, without drawing.
  step(dt) {
    if (!this.clip) return; const more = this.#speed - this.going; if (more || this.going) { this.going += Math.max(-GAIN * dt, Math.min(GAIN * dt, more)); this.travelled += this.going * dt; this.#place(); }
    if (this.player.step(dt) && (this.ended += dt) > REST) { this.ended = 0; this.player.play({clip: this.clip, loop: false, carry: null}); }
    this.#face(); this.vrm.update(dt);
  }
  /// Whether a held pose stands with hair and cloth come to rest, so that going on would change nothing. Ask after each step that was drawn.
  rests(dt) {
    if (!this.motion?.turns || this.going || this.player.offset || this.player.oldFace) { this.rest = null; return false; }
    const now = [...this.vrm.springBoneManager?.joints ?? []].map(j => V().setFromMatrixPosition((j.child ?? j.bone).matrixWorld));
    if (this.rest?.from.length !== now.length || now.some((p, k) => p.distanceTo(this.rest.from[k]) > STILL)) this.rest = {from: now, age: 0};
    return (this.rest.age += dt) > 1;
  }
  #face() { const em = this.vrm.expressionManager; if (!em) return; for (const n of Object.keys(em.expressionMap)) if (this.face) em.setValue(n, n === this.face ? 1 : 0); else if (n !== "relaxed" && n !== "happy") em.setValue(n, 0); this.#look(); }
  /// Where the eyes look: null ahead, "viewer", a point of the picture (0 to 1 from the left and the top) as {x, y}, or [degrees to its left, degrees down].
  #look() {
    const eyes = this.vrm.lookAt; if (!eyes) return; const g = this.gaze;
    if (!g || Array.isArray(g)) { [eyes.yaw, eyes.pitch] = g ?? [0, 0]; return; }
    this.vrm.scene.updateMatrixWorld(true); this.aim(); const at = V().copy(this.camera.position); if (g !== "viewer") { const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(g.x * 2 - 1, 1 - g.y * 2), this.camera); const head = eyes.getLookAtWorldPosition(V()); at.copy(ray.ray.at(Math.max(0.1, head.distanceTo(this.camera.position) - 0.35), V())); }
    eyes.lookAt(at);
  }
  /// The gaze as [degrees to its left, degrees down], whatever it follows.
  get gazed() { return this.vrm?.lookAt && this.gaze ? [this.vrm.lookAt.yaw, this.vrm.lookAt.pitch].map(Math.round) : null; }
  get faces() { const last = ["sad", "surprised", "angry", "blink", "blinkLeft", "blinkRight", "aa", "ih", "ou", "ee", "oh"], rank = n => n === "relaxed" ? -2 : n === "happy" ? -1 : last.indexOf(n) + 1;   // smiles first
    return Object.keys(this.vrm.expressionManager?.expressionMap ?? {}).filter(n => n !== "neutral" && !n.startsWith("look")).sort((a, b) => rank(a) - rank(b)); }
  /// Shows one moment where the figure is, with hair and cloth hanging as they would after holding it.
  seek(t) {
    this.player.offset = null; this.player.oldFace = null; this.player.time = Math.max(0, Math.min(t, this.clip.duration - 1e-4)); this.ended = 0; this.player.step(0); this.#face();
    for (let i = 0; i < SETTLE; i++) this.vrm.update(1 / 60);
  }

  /// Comes to a moment the way it is reached in play, so that hair and cloth are caught in their swing; one who travels is at full pace, and ends as far from where it was as the moments are apart, by the shorter way round a loop.
  arrive(t) {
    const d = this.clip.duration, end = Math.max(0, Math.min(t, d - 1e-4)), run = this.motion.loop ? end + d * Math.ceil(RUN_UP / d) : end, from = Math.max(0, run - RUN_UP), n = Math.round((run - from) * 60);
    const by = end - this.time; this.going = this.#speed; this.travelled += this.going * ((this.motion.loop ? by - d * Math.round(by / d) : by) - (run - from)); this.#place(); this.player.offset = null; this.player.oldFace = null; this.player.time = from + (this.motion.loop && end < 1e-6 ? 1e-9 : 0); this.ended = 0; this.player.step(0); this.#face(); this.vrm.update(0); if (from === 0) for (let i = 0; i < SETTLE; i++) this.vrm.update(1 / 60);
    for (let i = 0; i < n; i++) this.step((run - from) / n);
  }

  aim() {
    const [w, h] = this.size(), r = this.renderer, s = r.getSize(new THREE.Vector2()); if (s.x !== w || s.y !== h) r.setSize(w, h, false);
    const {yaw, pitch, zoom, frame, pan} = this.view, top = this.tall - this.head, [y, span] = frame === "face" ? [this.head + top * 0.42, top * 1.5] : (frame === "body" && this.motion?.room || VIEWS[frame]).map(k => k * this.tall);
    const wide = frame === "body" ? span * 0.5 : span * 0.8, tan = Math.tan(FOV * Math.PI / 360), far = Math.max(span, wide * h / w) / zoom / 2 / tan, a = yaw * Math.PI / 180, b = pitch * Math.PI / 180;
    const right = V(Math.cos(a), 0, -Math.sin(a)), back = V(Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)), up = back.clone().cross(right), c = this.camera;
    const moved = this.moved = this.grip?.moved ?? (frame === "face" ? this.vrm.humanoid.getRawBoneNode("head").getWorldPosition(V()).sub(this.headRest) : V(0, 0, this.travelled));   // close by, the picture goes with the head, but not while something is held
    this.target = V(0, y, 0).add(moved).addScaledVector(right, pan[0]).addScaledVector(up, pan[1]); c.aspect = w / h; c.position.copy(this.target).addScaledVector(back, far); c.up.copy(up); c.lookAt(this.target); c.updateProjectionMatrix(); c.updateMatrixWorld(true); this.perPixel = 2 * far * tan / h;
    this.key.position.copy(this.target).add(V(Math.sin(a - 0.9) * 2.5, 1.6, Math.cos(a - 0.9) * 2.5)); this.key.target.position.copy(this.target);
  }
  draw() { this.aim(); if (this.rigged && this.rig) this.#follow(); this.renderer.render(this.scene, this.camera); }

  /// A small picture of the face for each expression (null: none), in the pose the character stands in now.
  portraits(names, px) {
    const {size, clay, skeleton, colliders, hidden, view, face, vrm: {expressionManager: em}} = this; Object.assign(this, {size: () => [px, px], clay: false, skeleton: false, colliders: false, hidden: new Set(), view: {frame: "face", yaw: 0, pitch: 4, zoom: 1.45, pan: [0, (this.head - this.tall) * 0.14]}}); this.show();
    const set = n => { for (const k of Object.keys(em.expressionMap)) em.setValue(k, k === n ? 1 : 0); em.update(); };
    const made = names.map(n => { set(n); this.draw(); const c = Object.assign(document.createElement("canvas"), {width: px, height: px}); c.getContext("2d").drawImage(this.renderer.domElement, 0, 0, px, px); return c; });
    set(null); Object.assign(this, {size, clay, skeleton, colliders, hidden, view, face}); this.show(); return made;
  }

  /// The spot under a point of the picture (0 to 1 from the left and the top), or null. A spot's place is the scripts', without the lift.
  async pick(x, y) {
    this.aim(); const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(x * 2 - 1, 1 - y * 2), this.camera);
    for (const o of this.meshes) o.boundingSphere = o.boundingBox = null;
    const hit = ray.intersectObjects(this.meshes.filter(o => o.visible), false).find(h => { const m = [h.object.material].flat()[h.face.materialIndex] ?? h.object.material; return !m.isOutline && m.visible !== false; }); if (!hit) return null;
    const {object: mesh, face} = hit, P = mesh.geometry.attributes.position, now = [face.a, face.b, face.c].map(i => mesh.getVertexPosition(i, V()).applyMatrix4(mesh.matrixWorld)), k = THREE.Triangle.getBarycoord(hit.point, ...now, V()) ?? V(1, 0, 0);
    const rest = V(); [face.a, face.b, face.c].forEach((i, n) => rest.addScaledVector(V().fromBufferAttribute(P, i), k.getComponent(n)));
    rest.y -= this.lift; return this.spot(mesh, [face.a, face.b, face.c][[k.x, k.y, k.z].indexOf(Math.max(k.x, k.y, k.z))], rest);
  }
  /// The spot at a place of the character standing in its T-pose; `material` keeps it on that layer.
  async spotAt(rest, material) {
    let best = null; for (const mesh of this.meshes) { if (material && mesh.userData.name !== material) continue; const P = mesh.geometry.attributes.position; for (let i = 0; i < P.count; i++) { const d = (P.getX(i) - rest.x) ** 2 + (P.getY(i) - this.lift - rest.y) ** 2 + (P.getZ(i) - rest.z) ** 2; if (!best || d < best.d) best = {d, mesh, i}; } }
    return best && this.spot(best.mesh, best.i, rest);
  }
  async spot(mesh, vertex, rest) {
    const G = mesh.geometry.attributes, w = {}; for (let k = 0; k < 4; k++) { const v = G.skinWeight.getComponent(vertex, k); if (v) { const n = mesh.skeleton.bones[G.skinIndex.getComponent(vertex, k)]; w[this.#bone(n)] = (w[this.#bone(n)] ?? 0) + v; } }
    const bones = Object.entries(w).sort((a, b) => b[1] - a[1]).slice(0, 2), material = mesh.userData.name; return {mesh, vertex, rest, material, bones, layer: this.spec.layers[this.layer(material)][0], near: this.#near(mesh.skeleton.bones[G.skinIndex.getComponent(vertex, [0, 1, 2, 3].reduce((a, k) => G.skinWeight.getComponent(vertex, k) > G.skinWeight.getComponent(vertex, a) ? k : a, 0))]), ...await this.#piece(rest, material)};
  }
  #bone(node) { this.boneNames ??= new WeakMap(); if (!this.boneNames.has(node)) this.boneNames.set(node, Object.keys(this.vrm.humanoid.humanBones).find(b => this.vrm.humanoid.getRawBoneNode(b) === node) ?? node.name); return this.boneNames.get(node); }
  /// The body part a bone belongs to: a lock's or a skirt's bones belong to what they hang from.
  #near(node) { const h = this.vrm.humanoid; for (let n = node; n; n = n.parent) { const b = this.#bone(n); if (b in h.humanBones) return b.replace(/[A-Z]/g, c => " " + c.toLowerCase()); } return "body"; }
  /// The built model is a few big meshes; which piece a spot belongs to is read from the parts it was put together from.
  async #piece(rest, material) {
    this.pieces ??= Promise.all([this.spec.source].flat().map(async p => {
      const g = await new GLTFLoader().loadAsync(`../characters/${this.name}/${p}?${this.build}`).catch(() => null), out = []; g?.scene.updateMatrixWorld(true);
      g?.scene.traverse(o => { if (o.isMesh) out.push({part: p.replace(/^.*\/|\.glb$/g, ""), piece: g.parser.json.nodes[g.parser.associations.get(o)?.nodes ?? g.parser.associations.get(o.parent)?.nodes]?.name ?? o.name, material: o.material.name, P: o.geometry.attributes.position, m: o.matrixWorld}); }); return out;
    })).then(a => a.flat());
    let best = null; const v = V(); for (const p of await this.pieces) { if (p.material !== material) continue; for (let i = 0; i < p.P.count; i++) { const d = v.fromBufferAttribute(p.P, i).applyMatrix4(p.m).distanceToSquared(rest); if (!best || d < best.d) best = {d, p}; } }
    return best ? {part: best.p.part, piece: best.p.piece} : {part: null, piece: null};
  }
  /// Where a spot is in the picture now, 0 to 1 from the left and the top.
  onScreen({mesh, vertex}) { const v = mesh.getVertexPosition(vertex, V()).applyMatrix4(mesh.matrixWorld).project(this.camera); return [v.x / 2 + 0.5, 0.5 - v.y / 2]; }
}
