// Where every node of a character is with its skirt and hair hanging or swinging, without a browser: the preview's own stage and player, run in node.
//   node check/swing.mjs model.vrm < asked.json > places.json
// asked: [{"motion": "walk", "t": 0.4, "caught": true}, {"turns": {"leftUpperLeg": [9 numbers of a matrix, row by row]}}, ...]. A motion is held at t until things hang still, or caught in the swing; a pose is held.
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
GLTFLoader.prototype.loadAsync = function (url) { return this.parseAsync(read(new URL(url, PREVIEW)), ""); };

if (!process.argv[2]) { console.error("node check/swing.mjs model.vrm < asked.json > places.json"); process.exit(2); }

const loader = new GLTFLoader(); loader.register(p => new VRMLoaderPlugin(p));
const file = await loader.parseAsync(read(process.argv[2]), ""), vrm = file.userData.vrm, nodes = [];
for (const [o, at] of file.parser.associations) if (o.isObject3D && at.nodes !== undefined) nodes[at.nodes] ??= o;
const stage = Object.assign(new Stage(), {vrm, player: new Player(vrm), clips: {}, travelled: 0, grid: new THREE.Object3D(), motions: JSON.parse(fs.readFileSync(new URL("../motions/motions.json", import.meta.url)))});
vrm.update(0);

const places = [], HOLD = 240;   // updates that a pose is held for on top of the preview's: 60 left a skirt up to 2 cm from where it comes to rest

for (const {motion, t = 0, caught, turns} of JSON.parse(fs.readFileSync(0))) {
  if (turns) {
    const rotations = Object.fromEntries(Object.entries(turns).filter(([bone]) => vrm.humanoid.getNormalizedBoneNode(bone)).map(([bone, m]) => [bone, new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().setFromMatrix3(new THREE.Matrix3().set(...m)))]));
    stage.motion = {}; stage.clip = {duration: 1, pose: () => ({rotations: {...rotations}, hips: new THREE.Vector3(...vrm.humanoid.normalizedRestPose.hips.position), face: {relaxed: 0, happy: 0}})};
    stage.player.clear(); stage.player.play({clip: stage.clip, loop: false, carry: null}); stage.seek(0);
    for (let i = 0; i < HOLD; i++) vrm.update(1 / 60);
  } else {
    await stage.play(motion, {fresh: true}); const d = stage.clip.duration, at = stage.motion.loop ? (t % d + d) % d : t;
    caught ? stage.arrive(at) : stage.seek(at);
  }
  vrm.scene.updateMatrixWorld(true); places.push(nodes.map(o => o.matrixWorld.toArray()));
}
process.stdout.write(JSON.stringify(places));
