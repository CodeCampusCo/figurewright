import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMAnimationLoaderPlugin, createVRMAnimationClip } from "@pixiv/three-vrm-animation";

// A switch lasts BASE seconds plus PER_RADIAN for each radian of the furthest limb, LONGEST at most.
const BASE = 0.2, PER_RADIAN = 0.14, LONGEST = 0.55;
// Limits to the speed carried over, so that one bad frame cannot fling a limb: radians a second, and hip heights a second.
const TURN_LIMIT = 12, HIPS_LIMIT = 4;
// The expressions a motion may hold, and the seconds the face takes to go over to a new motion's.
const FACES = ["relaxed", "happy"], FACE_FADE = 0.35;

const loader = new GLTFLoader();
loader.register(p => new VRMAnimationLoaderPlugin(p));

/// A VRMA file as it moves this model: `duration`, and `pose(t)`, the bones' rotations by name, the hips' place and the face's
/// weights by expression, 0 for one the file does not hold.
export async function loadMotion(url, vrm) {
  const clip = createVRMAnimationClip((await loader.loadAsync(url)).userData.vrmAnimations[0], vrm);
  const sampler = name => clip.tracks.find(t => t.name === name)?.createInterpolant();
  const bones = Object.keys(vrm.humanoid.humanBones).map(bone => {
    const node = vrm.humanoid.getNormalizedBoneNode(bone);
    return [bone, node && sampler(`${node.name}.quaternion`)];
  }).filter(([, s]) => s);
  const hips = sampler(`${vrm.humanoid.getNormalizedBoneNode("hips").name}.position`);
  const faces = FACES.map(name => [name, sampler(vrm.expressionManager?.getExpressionTrackName(name))]);
  const rest = new THREE.Vector3(...vrm.humanoid.normalizedRestPose.hips.position);
  const lift = vrm.humanoid.getRawBoneNode("hips").userData.lift ?? 0, leg = 1 - lift / rest.y;   // what of the height is sole is no leg: a squat goes down by the leg alone
  const place = h => { h.multiplyScalar(leg).y += lift; return h; };
  return {
    duration: clip.duration,
    pose: t => ({
      rotations: Object.fromEntries(bones.map(([bone, s]) => [bone, new THREE.Quaternion().fromArray(s.evaluate(t))])),
      hips: hips ? place(new THREE.Vector3().fromArray(hips.evaluate(t))) : rest.clone(),
      face: Object.fromEntries(faces.map(([name, s]) => [name, s ? s.evaluate(t)[0] : 0])),
    }),
  };
}

const still = new THREE.Quaternion();
/// A rotation as its axis times its angle, the short way round, and back.
export const toVector = q => {
  const s = Math.hypot(q.x, q.y, q.z);
  return new THREE.Vector3(q.x, q.y, q.z).multiplyScalar(s < 1e-7 ? 0 : Math.sign(q.w || 1) * 2 * Math.atan2(s, Math.abs(q.w)) / s);
};
export const toRotation = v => {
  const angle = v.length();
  return angle < 1e-7 ? new THREE.Quaternion() : new THREE.Quaternion().setFromAxisAngle(v.clone().divideScalar(angle), angle);
};
const between = (from, to) => toVector((from ?? still).clone().invert().multiply(to ?? still));
/// The same rotation as `v`, the way round that is nearer to `x`: past half a turn the short way changes sides.
const nearer = (v, x) => {
  const angle = v.length();
  if (angle < 1e-7) return v;
  const other = v.clone().multiplyScalar(1 - 2 * Math.PI / angle);
  return other.distanceTo(x) < v.distanceTo(x) ? other : v;
};
/// From `x` moving at `v` to nothing after `T` seconds, with no jolt at either end.
const fade = ({x, v}, T, t) => {
  const u = t / T, left = (1 - u) ** 3;
  return x.clone().multiplyScalar(left * (1 + 3 * u + 6 * u * u)).addScaledVector(v, T * u * left * (1 + 3 * u));
};

/// Plays motions on a model, one at a time. A motion is {clip, loop, carry}: `clip` from loadMotion, `carry` "in" when it walks in from
/// off stage, "out" when it leaves. A new one may come at any moment: the body goes on from the pose and speed it has.
/// It writes the bones and the motion's face; the caller then calls `vrm.update`.
export class Player {
  /// `flat`: a walk in or out is shown across the view only, not towards the viewer.
  constructor(vrm, {flat = false} = {}) {
    this.vrm = vrm;
    this.flat = flat;
    this.restZ = vrm.humanoid.normalizedRestPose.hips.position[2];
    this.hipsLimit = HIPS_LIMIT * vrm.humanoid.normalizedRestPose.hips.position[1];
    // three-vrm (3.5.5, and still 3.7.0) measures a spring joint's length to where its child stood a frame ago: a fast body makes it too long or too short, and it jumps
    const renew = (node, top) => { if (node && node !== top) { renew(node.parent, top); node.updateWorldMatrix(false, false); } };
    for (const joint of vrm.springBoneManager?.joints ?? []) { const update = joint.update; joint.update = function (dt) { renew(this.child, this.bone); update.call(this, dt); }; }
    this.clear();
  }

  /// Forgets the body's pose: what plays next starts with a cut.
  clear() { this.motion = this.offset = this.shown = this.before = this.oldFace = null; this.time = 0; }

  sample(motion, t) {
    const d = motion.clip.duration, pose = motion.clip.pose(motion.loop ? ((t % d) + d) % d : Math.min(Math.max(t, 0), d));
    if (this.flat && motion.carry) pose.hips.z = this.restZ;
    return pose;
  }

  play(motion) {
    if (motion.carry === "in") this.clear();
    this.motion = motion;
    this.time = 0;
    this.offset = null;
    this.cut = !this.shown;
    if (this.cut) return;
    this.oldFace = {weights: this.shown.face, age: 0};
    // The difference now, and one frame ago with the new motion run back by that frame, give the difference and its speed.
    const dt = this.before?.dt, first = this.sample(motion, 0), next = dt && this.sample(motion, dt);
    const rotations = {};
    let furthest = 0;
    for (const bone of new Set([...Object.keys(this.shown.rotations), ...Object.keys(first.rotations)])) {
      const to = first.rotations[bone] ?? still, x = between(to, this.shown.rotations[bone]), v = new THREE.Vector3();
      if (dt) {
        const back = to.clone().multiply(toRotation(between(to, next.rotations[bone])).invert());
        v.copy(x).sub(nearer(between(back, this.before.rotations[bone]), x)).divideScalar(dt).clampLength(0, TURN_LIMIT);
      }
      rotations[bone] = {x, v};
      if (/Arm|Leg|spine|hips/.test(bone)) furthest = Math.max(furthest, x.length());
    }
    const hips = {x: this.shown.hips.clone().sub(first.hips), v: new THREE.Vector3()};
    if (dt) hips.v.copy(this.shown.hips).sub(this.before.hips).sub(next.hips).add(first.hips).divideScalar(dt).clampLength(0, this.hipsLimit);
    this.offset = {rotations, hips, age: 0, length: Math.min(LONGEST, BASE + PER_RADIAN * furthest)};
  }

  /// Moves on by `dt` seconds; true when the motion is not a loop and has ended. It then holds its last pose.
  step(dt) {
    if (!this.motion) return false;
    this.time += dt;
    const pose = this.sample(this.motion, this.time), o = this.offset;
    if (o && (o.age += dt) < o.length) {
      for (const [bone, d] of Object.entries(o.rotations)) pose.rotations[bone] = (pose.rotations[bone] ?? new THREE.Quaternion()).multiply(toRotation(fade(d, o.length, o.age)));
      pose.hips.add(fade(o.hips, o.length, o.age));
    } else this.offset = null;
    const f = this.oldFace;
    if (f && (f.age += dt) < FACE_FADE) {
      for (const name of FACES) pose.face[name] = THREE.MathUtils.lerp(f.weights[name], pose.face[name], THREE.MathUtils.smoothstep(f.age, 0, FACE_FADE));
    } else this.oldFace = null;
    if (dt > 0) this.before = this.shown && {...this.shown, dt};
    this.shown = pose;
    this.vrm.humanoid.resetNormalizedPose();
    for (const [bone, q] of Object.entries(pose.rotations)) this.vrm.humanoid.getNormalizedBoneNode(bone).quaternion.copy(q);
    this.vrm.humanoid.getNormalizedBoneNode("hips").position.copy(pose.hips);
    for (const name of FACES) this.vrm.expressionManager?.setValue(name, pose.face[name]);
    if (this.cut) { this.cut = false; this.settle(); }
    return !this.motion.loop && this.time >= this.motion.clip.duration;
  }

  /// After a cut the hair and clothes hang from the new pose; they are not thrown there from the old one.
  settle() {
    this.vrm.humanoid.update();
    this.vrm.nodeConstraintManager?.update();      // or what hangs on a joint that takes a share of a roll starts from the old one
    this.vrm.scene.updateMatrixWorld(true);
    this.vrm.springBoneManager?.reset();
  }

  /// Where the hips are, in the model's own space.
  get place() { return this.vrm.humanoid.getNormalizedBoneNode("hips").position; }
}
