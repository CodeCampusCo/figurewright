// A character's head as its cover picture, in the preview's own stage, returned as a PNG data URL: arms down, eyes on the viewer, hair at rest.
// The top of hair or headgear and the chin are found in the figure, and lie at the same heights of every picture; `scale` (eyes to chin as a share of the picture) and `eyes` (their height from the top) set the frame by hand, so that several figures get one.
import * as THREE from "three";
const V = (...a) => new THREE.Vector3(...a), RAD = Math.PI / 180, SETTLE = 300, TOP = 0.03, CHIN = 0.78;   // updates of 1/60 s for hair and cloth to come to rest; shares of the picture's height (chosen)
window.cover = ({ground = "#d4d6da", face = {relaxed: 0.7}, scale, eyes, size = 1024} = {}) => {
  const {vrm} = stage, h = vrm.humanoid, em = vrm.expressionManager, points = pick => { const out = []; for (const o of stage.meshes) if (pick(o)) for (let i = 0; i < o.geometry.attributes.position.count; i++) { const p = o.getVertexPosition(i, V()).applyMatrix4(o.matrixWorld); p.mesh = o; p.i = i; out.push(p); } return out; };
  if (!vrm.lookAt) throw Error("the file does not say where its eyes are (lookAt)"); stage.clay = false; stage.hidden = new Set(); stage.show(); h.resetNormalizedPose(); vrm.update(0); vrm.scene.updateMatrixWorld(true);
  // The chin is the skin in the middle that reaches furthest down and forward at once, of what goes with the head alone.
  const eye = vrm.lookAt.getLookAtWorldPosition(V()), head = h.getRawBoneNode("head"), onHead = p => { const {skinIndex: I, skinWeight: W} = p.mesh.geometry.attributes; let w = 0; for (let k = 0; k < 4; k++) if (p.mesh.skeleton.bones[I.getComponent(p.i, k)] === head) w += W.getComponent(p.i, k); return w > 0.9; };
  const skin = points(o => o.isSkinnedMesh && /^skin/.test(o.userData.name)).filter(p => p.y < eye.y && Math.abs(p.x) < 0.01 && onHead(p)); if (!skin.length) throw Error("no chin found: no material named skin on the head"); const long = eye.y - skin.reduce((a, p) => p.z - p.y > a.z - a.y ? p : a).y;
  const turn = (bone, axis, deg) => h.getNormalizedBoneNode(bone)?.rotateOnAxis(axis, deg * RAD); for (const [side, s] of [["left", 1], ["right", -1]]) { turn(side + "Shoulder", V(0, 0, 1), -4 * s); turn(side + "UpperArm", V(0, 0, 1), -72 * s); turn(side + "LowerArm", V(0, 1, 0), -12 * s); }
  const wear = () => { for (const n of Object.keys(em?.expressionMap ?? {})) em.setValue(n, face[n] ?? 0); vrm.lookAt.target = null; vrm.lookAt.lookAt(stage.camera.position); };
  vrm.update(0); vrm.springBoneManager?.reset(); for (let i = 0; i < SETTLE; i++) vrm.update(1 / 60); vrm.scene.updateMatrixWorld(true);
  const top = points(() => true).reduce((m, p) => Math.abs(p.x) < long && p.y > m ? p.y : m, eye.y) - eye.y;
  scale ??= (CHIN - TOP) * long / (long + top); eyes ??= CHIN - scale;
  const span = long / scale, c = stage.camera, far = span / 2 / Math.tan(c.fov * RAD / 2), at = V(0, eye.y + (eyes - 0.5) * span, eye.z); c.aspect = 1; c.up.set(0, 1, 0); c.position.copy(at).add(V(0, Math.sin(2 * RAD), Math.cos(2 * RAD)).multiplyScalar(far)); c.lookAt(at); c.updateProjectionMatrix(); c.updateMatrixWorld(true); wear(); vrm.update(0);
  const r = stage.renderer; stage.grid.visible = false; stage.scene.background = new THREE.Color(ground); r.setSize(size * 2, size * 2, false); r.render(stage.scene, c);   // twice as large, then scaled down
  const out = Object.assign(document.createElement("canvas"), {width: size, height: size}), g = out.getContext("2d"); g.imageSmoothingQuality = "high"; g.drawImage(r.domElement, 0, 0, size, size); return out.toDataURL("image/png");
};
