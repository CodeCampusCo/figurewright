// The drawn expressions beside the model making them, both laid out from the middle between the pupils, in eye distances: x to the picture's right, y down.
import * as THREE from "three";
window.drawn = async ({image, faces}, folder, only) => {
  const U = 150, X = 1.0, UP = 0.65, DOWN = 1.45, W = 2 * X * U, H = (UP + DOWN) * U, names = Object.keys(faces).filter(n => !only.length || only.includes(n)), cols = 3;
  const c = Object.assign(document.createElement("canvas"), {width: cols * (2 * W + 16), height: Math.ceil(names.length / cols) * (H + 26)}), g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.imageSmoothingQuality = "high";
  const pic = await createImageBitmap(await (await fetch(folder + "sheets/" + encodeURIComponent(image))).blob()), {vrm, renderer, scene} = stage, em = vrm.expressionManager;
  const at = new THREE.Vector3(), iris = new THREE.Box3(); for (const o of stage.meshes) if (/^iris/.test(o.userData.name)) { const p = o.geometry.attributes.position; for (const i of o.geometry.index.array) { at.fromBufferAttribute(p, i); if (at.x > 0) iris.expandByPoint(at); } }
  const far = iris.min.x + iris.max.x, eye = (iris.min.y + iris.max.y) / 2, cam = new THREE.OrthographicCamera(-X * far, X * far, eye + UP * far, eye - DOWN * far, 0.1, 10); cam.position.set(0, 0, 4); vrm.humanoid.resetNormalizedPose(); stage.size = () => [W, H]; stage.aim();
  const grid = (x, y) => { g.font = "10px sans-serif"; for (let i = -10 * X; i <= 10 * X; i++) { g.strokeStyle = i % 5 ? "#0a84ff30" : "#e0218a80"; g.beginPath(); g.moveTo(x + (X + i / 10) * U, y); g.lineTo(x + (X + i / 10) * U, y + H); g.stroke(); } for (let i = Math.ceil(-10 * UP); i <= 10 * DOWN; i++) { const v = y + (UP + i / 10) * U; g.strokeStyle = i % 5 ? "#0a84ff30" : "#e0218a80"; g.beginPath(); g.moveTo(x, v); g.lineTo(x + W, v); g.stroke(); if (i % 5 === 0) { g.fillStyle = "#c00"; g.fillText(i / 10, x + 2, v - 2); } } };
  names.forEach((n, i) => {
    const x = i % cols * (2 * W + 16), y = Math.floor(i / cols) * (H + 26) + 20, [lx, ly, rx, ry] = faces[n], d = rx - lx, mx = (lx + rx) / 2, my = (ly + ry) / 2; g.fillStyle = "#222"; g.font = "13px sans-serif"; g.fillText(n, x + 4, y - 6);
    g.drawImage(pic, mx - X * d, my - UP * d, 2 * X * d, (UP + DOWN) * d, x, y, W, H); for (const k of Object.keys(em.expressionMap)) em.setValue(k, k === n ? 1 : 0); vrm.update(1 / 60); renderer.render(scene, cam); g.drawImage(renderer.domElement, x + W, y, W, H); grid(x, y); grid(x + W, y);
  });
  document.body.className = ""; document.body.style.cssText = "display:block;overflow:visible;height:auto"; c.style.cssText = "position:static;width:auto;height:auto;display:block"; document.body.replaceChildren(c); return `one eye distance is ${(far * 1000).toFixed(1)} mm`;
};
