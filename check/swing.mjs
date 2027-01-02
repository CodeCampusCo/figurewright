// Where every node of a character is with its skirt and hair hanging or swinging, without a browser: the preview's own stage and player, run in node.
//   node check/swing.mjs model.vrm < asked.json > places.json
// asked: [{"motion": "walk", "t": 0.4, "caught": true}, {"turns": {"leftUpperLeg": [9 numbers of a matrix, row by row]}}, ...]. A motion is held at t for a second, as the preview shows a moment, or caught in the swing; a pose is held until things hang still. "scale" makes the whole figure larger or smaller, places too. "after", turns as well, is a pose held before the one in "turns".
// places: for each of them the matrix of each node in the world, by the file's numbers, column by column. Ends with 3 when this node is too old.
import module from "node:module";
import fs from "node:fs";

if (!module.registerHooks) { console.error(`node ${process.version} is too old: 22.15 or 23.5 and later will do`); process.exit(3); }
const PREVIEW = new URL("../preview/", import.meta.url).href, VENDOR = PREVIEW + "vendor/";
const NAMES = {"three": "three.module.min.js", "@pixiv/three-vrm": "three-vrm.module.min.js", "@pixiv/three-vrm-animation": "three-vrm-animation.module.min.js"};   // as in preview/index.html
module.registerHooks({
  resolve: (name, context, next) => next(NAMES[name] ? VENDOR + NAMES[name] : name.startsWith("three/addons/") ? VENDOR + name.slice(6) : name, context),
  load: (url, context, next) => next(url, url.startsWith(PREVIEW) ? {...context, format: "module"} : context),
});
globalThis.self ??= globalThis; console.warn = () => {};
const read = file => new Uint8Array(fs.readFileSync(file)).buffer;
const THREE = await import("three"), {GLTFLoader} = await import("three/addons/loaders/GLTFLoader.js"), {VRMLoaderPlugin} = await import("@pixiv/three-vrm");
const {Stage} = await import("../preview/stage.js"), {Player} = await import("../preview/player.js");
THREE.TextureLoader.prototype.load = (url, done) => { const t = new THREE.Texture(); done?.(t); return t; };   // nobody looks at images here
GLTFLoader.prototype.loadAsync = function (url) { return this.parseAsync(read(new URL(url, PREVIEW)), ""); };

if (!process.argv[2]) { console.error("node check/swing.mjs model.vrm < asked.json > places.json"); process.exit(2); }

const loader = new GLTFLoader(); loader.register(p => new VRMLoaderPlugin(p));
const file = await loader.parseAsync(read(process.argv[2]), ""), vrm = file.userData.vrm, nodes = await file.parser.getDependencies("node");
const settle = () => { vrm.scene.updateMatrixWorld(true); for (const o of nodes) if (!o.parent) o.updateMatrixWorld(true); };   // some may lie outside the scene
const list = folder => { const file = new URL(`../${folder}/motions.json`, import.meta.url); return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : []; };
const stage = Object.assign(new Stage(), {vrm, player: new Player(vrm), clips: {__proto__: null}, travelled: 0, grid: new THREE.Object3D(), motions: list("motions")});
const asked = JSON.parse(fs.readFileSync(0)); if (asked.some(a => a.motion && !stage.named(a.motion))) stage.own = list("local/motions");   // read only for one that is not the tool's
const odd = asked.flatMap(a => a.motion ? stage.odd(a.motion) : []); if (odd.length) { console.error(`neither a held pose nor a bone of this figure with three numbers: ${odd.join(", ")}`); process.exit(1); }
vrm.update(0);

// A pose is held until nothing on springs gets further than STILL metres from its place within a second, for MOST seconds at the longest. Both are chosen. The preview holds a moment for one second, which left a skirt up to 2 cm from its rest.
const places = [], STILL = 1e-4, MOST = 30;
const ends = () => [...vrm.springBoneManager?.joints ?? []].map(j => (j.child ?? j.bone).getWorldPosition(new THREE.Vector3()));
function rest() {
  let from = ends(), still = 0;
  for (let i = 0; i < MOST * 60 && still < 60; i++) {
    vrm.update(1 / 60); still++;
    const now = ends(); if (now.some((p, k) => p.distanceTo(from[k]) > STILL)) { from = now; still = 0; }
  }
  return still === 60;
}

for (const {motion, t = 0, caught, turns, after, scale = 1} of asked) {
  // each from the rest pose, whatever was asked before
  vrm.scene.scale.setScalar(scale); stage.travelled = vrm.scene.position.z = 0; vrm.humanoid.resetNormalizedPose(); vrm.humanoid.update(); vrm.scene.updateMatrixWorld(true); vrm.springBoneManager?.reset();
  if (turns) for (const held of after ? [after, turns] : [turns]) {
    const rotations = Object.fromEntries(Object.entries(held).filter(([bone]) => vrm.humanoid.getNormalizedBoneNode(bone)).map(([bone, m]) => [bone, new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().setFromMatrix3(new THREE.Matrix3().set(...m)))]));
    stage.motion = {}; stage.clip = {duration: 1, pose: () => ({rotations: {...rotations}, hips: new THREE.Vector3(...vrm.humanoid.normalizedRestPose.hips.position), face: {relaxed: 0, happy: 0}})};
    const move = {clip: stage.clip, loop: false, carry: null};
    if (held === (after ?? turns)) { stage.player.clear(); stage.player.play(move); } else stage.player.motion = move;      // played anew, the springs would begin from rest
    stage.seek(0);
    if (!rest()) console.error(`pose ${places.length + 1} of those asked still moves after ${MOST} s`);
  }
  else {
    await stage.play(motion, {fresh: true}); const d = stage.clip.duration, at = stage.motion.loop ? (t % d + d) % d : t;
    caught ? stage.arrive(at) : stage.seek(at);
  }
  settle(); places.push(nodes.map(o => o.matrixWorld.toArray()));
}
process.stdout.write(JSON.stringify(places));
