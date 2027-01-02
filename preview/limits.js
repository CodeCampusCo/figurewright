// Where a pose by hand goes beyond what people's joints can do. It holds nothing back: the page shows it in red.
import * as THREE from "three";

/// Degrees from standing upright with the arms hanging, least and most, each the wide end of what the sources give. What has no good source is not here and never red: the toes, how far a foot turns, how far fingers spread and turn at the knuckle.
/// Sources: 1 https://wikem.org/wiki/Joint_ROM_(Table)  2 https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html  3 https://www.physio-pedia.com/Lumbar_Spine_Range_Of_Motion  4 https://doi.org/10.1016/j.jbiomech.2018.07.041  5 https://www.kenhub.com/en/library/anatomy/sternoclavicular-joint  6 https://gpnotebook.com/en-GB/pages/musculoskeletal-medicine/sternoclavicular-joint-anatomy/movements  7 https://orthofixar.com/?p=5543  8 https://pubmed.ncbi.nlm.nih.gov/30321953/  9 https://pmc.ncbi.nlm.nih.gov/articles/PMC9218764/table/T1  10 https://pmc.ncbi.nlm.nih.gov/articles/PMC5241541/table/T5
const PEOPLE = {
  back: {forward: [-25, 60], side: [-33, 33], turn: [-30, 30]},   // 1, 3 and 4 together
  neck: {forward: [-75, 60], side: [-45, 45], turn: [-80, 80]},   // 1
  collarbone: {up: [-14, 46], forward: [-17.5, 17.5], turn: [-40, 0]},   // 5, 6, which give the whole way: 60 up and down, parted as the 10 and 3 cm are; 35 ahead and back, parted in halves (chosen); 40 of turn, backwards
  shoulder: {behind: [-180, 50], across: [-180, 50], turn: [-90, 90]},   // 1, 2
  elbow: {bend: [-5, 150], side: [0, 0]},   // 2
  forearm: {turn: [-91, 91]},   // 2
  wrist: {down: [-60, 80], side: [-30, 20]},   // 1, 2
  hip: {forward: [-30, 134], out: [-20, 40], turn: [-40, 50]},   // 1, 2
  knee: {bend: [-2, 150], side: [0, 0], turn: [-30, 40]},   // 1, 2, 7
  ankle: {up: [-62, 52], side: [-15, 35]},   // 2, 8, 10
  Proximal: {bend: [-45, 90]}, Intermediate: {bend: [0, 100], side: [0, 0], turn: [0, 0]}, Distal: {bend: [-20, 70], side: [0, 0], turn: [0, 0]},   // 9
  ThumbMetacarpal: {bend: [0, 70]}, ThumbProximal: {bend: [0, 55]}, ThumbDistal: {bend: [0, 90]},   // 9
};
/// Degrees more, for supple people and for what these angles leave out of a real joint (chosen).
const MORE = 20;

const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1), DEGREES = 180 / Math.PI, asin = v => DEGREES * Math.asin(Math.max(-1, Math.min(1, v))), atan = (y, x) => DEGREES * Math.atan2(y, x), to = (q, v) => v.clone().applyQuaternion(q);
const about = (q, v) => { const a = 2 * atan(v.dot(q), q.w); return a > 180 ? a - 360 : a < -180 ? a + 360 : a; };   // the turn about a bone's length, before the shortest swing to where it points
const back = (a, ahead) => ahead < 0 ? Math.sign(a || 1) * 180 - a : a;   // an angle that goes on past a right one
const upright = q => { const u = to(q, Y); return {forward: atan(u.z, u.y), side: asin(u.x), turn: about(q, Y)}; }, finger = q => { const d = to(q, X); return {bend: atan(-d.y, d.x), side: asin(d.z), turn: about(q, X)}; }, whole = q => ({bend: 2 * DEGREES * Math.acos(Math.min(1, Math.abs(q.w)))});
/// The movements that a joint's turn from the T-pose comes to, all as on the left side: x to the left, y up, z forward; there the arm points to x and the leg down.
const MOVES = {
  back: upright, neck: upright,
  collarbone: q => { const d = to(q, X); return {up: back(asin(d.y), d.x), forward: back(asin(d.z), d.x), turn: about(q, X)}; },
  // raised, an arm goes less far behind, until it is the one way up; behind the back it hardly crosses over; raised or ahead, the middle of its turn lies further out (halfway to a quarter turn, chosen)
  shoulder: q => { const d = to(q, X), behind = asin(-d.z), ahead = Math.max(0, d.z), up = Math.max(0, d.y); return {behind: behind + 50 * up, across: asin(-d.x) + Math.max(0, Math.min(40, behind)), turn: -about(q, X) - 45 * Math.min(1, ahead + up)}; },
  elbow: q => { const d = to(q, X); return {bend: atan(d.z, d.x), side: asin(d.y)}; },
  forearm: (q, parts) => ({turn: parts.reduce((all, p) => all + about(p, X), 0)}),   // the hand hardly turns on the forearm: what either has is the forearm's
  wrist: q => { const d = to(q, X); return {down: atan(-d.y, d.x), side: asin(d.z)}; },
  hip: q => { const d = to(q, Y).negate(); return {forward: atan(d.z, -d.y), out: asin(d.x), turn: about(q, Y)}; },
  // a straight knee does not turn: what it may grows with the bend, up to a right angle (chosen)
  knee: q => { const d = to(q, Y).negate(), bend = atan(-d.z, -d.y), turn = about(q, Y), not = 1 - Math.max(0, Math.min(1, bend / 90)); return {bend, side: asin(d.x), turn: turn + not * (turn > 0 ? 40 : -30)}; },
  ankle: q => { const {x, z} = new THREE.Euler().setFromQuaternion(q, "YXZ"); return {up: -x * DEGREES, side: -z * DEGREES}; },
  Proximal: finger, Intermediate: finger, Distal: finger, ThumbMetacarpal: whole, ThumbProximal: whole, ThumbDistal: whole,
};
/// The bones that make up each joint. Where several do, each has to keep within its limits and all together too, and the one that turns most stands for all.
const JOINTS = [["back", "spine", "chest", "upperChest"], ["neck", "neck", "head"], ...["left", "right"].flatMap(s => [["collarbone", "Shoulder"], ["shoulder", "Shoulder", "UpperArm"], ["elbow", "LowerArm"], ["forearm", "LowerArm", "Hand"], ["wrist", "Hand"], ["hip", "UpperLeg"], ["knee", "LowerLeg"], ["ankle", "Foot"],
  ...["Index", "Middle", "Ring", "Little"].flatMap(f => ["Proximal", "Intermediate", "Distal"].map(k => [k, f + k])), ...["ThumbMetacarpal", "ThumbProximal", "ThumbDistal"].map(k => [k, k])].map(([joint, ...bones]) => [joint, ...bones.map(b => s + b)]))];

/// Every movement of every joint that is there: {bone, joint, move, degrees, least, most}. turned(bone): its turn from the T-pose against the bone it hangs from, or nothing. old: a VRM 0 file, which looks the other way.
export function movements(turned, old) {
  return JOINTS.flatMap(([joint, ...bones]) => {
    const f = old ? -1 : 1, s = bones[0].startsWith("right") ? -1 : 1, parts = bones.flatMap(bone => { const q = turned(bone); return q ? [{bone, q: new THREE.Quaternion(f * q.x, s * q.y, f * s * q.z, q.w)}] : []; }); if (!parts.length) return [];
    const {bone} = joint === "shoulder" ? parts.at(-1) : parts.reduce((a, b) => Math.abs(b.q.w) < Math.abs(a.q.w) ? b : a);
    const of = (bone, qs) => Object.entries(MOVES[joint](qs.reduce((all, q) => all.multiply(q), new THREE.Quaternion()), qs)).map(([move, degrees]) => ({bone, joint, move, degrees, least: PEOPLE[joint][move]?.[0], most: PEOPLE[joint][move]?.[1]})).filter(m => m.most !== undefined);
    return [...of(bone, parts.map(p => p.q)), ...parts.length > 1 ? parts.filter(p => !/Shoulder/.test(p.bone)).flatMap(p => of(p.bone, [p.q])) : []];
  });
}

/// The bones shown in red, each by where it points (at) or by the turn about its length (turn).
export function beyond(turned, old) {
  const red = {at: new Set(), turn: new Set()};
  for (const {bone, move, degrees, least, most} of movements(turned, old)) if (degrees < least - MORE || degrees > most + MORE) red[move === "turn" ? "turn" : "at"].add(bone);
  return red;
}
