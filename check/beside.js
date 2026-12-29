// The drawing and the dressed character side by side, in the drawn pose and at the same size, with one laid over the other below. Views and marks come from sheet.json
window.beside = async (name, {hide = []} = {}) => {
  const THREE = await import("three"), at = `/characters/${name}/`, S = await (await fetch(at + "sheet.json")).json(), P = S.views.front.points, H = 1100, views = ["front", "side", "back"].filter(v => S.views[v]?.box);
  const hang = Math.atan2(P.wrist[1] - P.shoulder[1], Math.abs(P.wrist[0] - P.shoulder[0])), shots = []; stage.hidden = new Set(hide); stage.show(); await stage.play("stand", {fresh: true}); stage.seek(0.5);
  for (const v of views) {
    const {image, box: [x0, y0, x1, y1], points, faces} = S.views[v], top = points?.top?.[1] ?? P.top[1], floor = points?.floor?.[1] ?? P.floor[1], k = H * 0.92 / (floor - top), w = Math.round((x1 - x0) * k + 80), h = H, turn = v === "front" ? 0 : v === "back" ? 180 : faces === "left" ? 90 : -90;
    const hum = stage.vrm.humanoid; hum.resetNormalizedPose(); for (const [s, d] of [["left", -1], ["right", 1]]) hum.getNormalizedBoneNode(s + "UpperArm").rotation.set(0, 0, d * (v === "side" ? 1.42 : hang)); stage.vrm.update(0); stage.vrm.scene.updateMatrixWorld(true);
    stage.size = () => [w, h]; Object.assign(stage.view, {frame: "body", yaw: turn, pitch: 0, zoom: 1, pan: [0, 0]}); stage.aim(); const c = stage.camera, y = m => (1 - new THREE.Vector3(0, m, 0).project(c).y) / 2 * h; const big = H * 0.92 / (y(0) - y(S.height)); stage.view.zoom = big; stage.draw(); stage.view.pan[1] = (y(0) - h * 0.96) * -stage.perPixel; stage.draw();
    const g0 = y(0), mid = points?.middle?.[0] ?? (x0 + x1) / 2, model = Object.assign(document.createElement("canvas"), {width: w, height: h}); model.getContext("2d").drawImage(stage.renderer.domElement, 0, 0, w, h);
    const img = new Image(); img.src = `${at}sheets/${image}`; await img.decode(); const drawn = Object.assign(document.createElement("canvas"), {width: w, height: h}), g = drawn.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, w, h); g.beginPath(); g.rect(w / 2 + (x0 - mid) * k, 0, (x1 - x0) * k, h); g.clip(); g.drawImage(img, w / 2 - mid * k, g0 - floor * k, img.width * k, img.height * k); shots.push([drawn, model]);
  }
  const W = shots.reduce((s, [d]) => s + d.width * 3, 0), out = Object.assign(document.createElement("canvas"), {width: W, height: H}), o = out.getContext("2d"); let x = 0;
  for (const [d, m] of shots) { o.drawImage(d, x, 0); x += d.width; o.drawImage(m, x, 0); x += d.width; o.drawImage(d, x, 0); o.globalAlpha = 0.5; o.drawImage(m, x, 0); o.globalAlpha = 1; x += d.width; }
  out.style.cssText = "position:static;width:auto;height:auto;display:block"; document.body.className = ""; document.body.style.cssText = "display:block;overflow:visible;height:auto"; document.body.replaceChildren(out);
};
