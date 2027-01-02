// Many views of one character on one sheet, in the preview's own stage. sheet({cols, size, shots: [[motion, time, view, yaw, pitch, expression, gaze], ...]}, look); faces: [yaw, ...] in place of shots shows every expression the character has
window.sheet = async ({cols, size: [w, h], shots, faces}, {clay = false, hide = [], zoom = 1} = {}) => {
  shots ??= stage.faces.flatMap(n => faces.map(yaw => ["stand", 0.5, "face", yaw, 4, n]));
  const c = Object.assign(document.createElement("canvas"), {width: cols * w, height: Math.ceil(shots.length / cols) * h}), g = c.getContext("2d"); let was = null;
  stage.size = () => [w, h]; stage.clay = clay; stage.hidden = new Set(hide); stage.show();
  for (const [i, [motion, t, frame, yaw, pitch = 4, face = null, gaze = null]] of shots.entries()) {
    stage.face = face; stage.gaze = gaze; const now = [motion, t, face, gaze].join(); if (was !== now) { const odd = stage.odd(motion); if (odd.length) throw Error(`neither a held pose nor a bone of this figure with three numbers: ${odd.join(", ")}`); await stage.play(motion, {fresh: true}); stage.arrive(t); was = now; } Object.assign(stage.view, {frame, yaw, pitch, zoom, pan: [0, 0]}); stage.draw();
    const x = i % cols * w, y = Math.floor(i / cols) * h; g.drawImage(stage.renderer.domElement, x, y, w, h); g.fillStyle = "#555"; g.font = "13px sans-serif"; g.fillText(`${motion} ${t} s, ${yaw}°${pitch !== 4 ? `, from ${pitch > 0 ? "above" : "below"}` : ""}${face ? `, ${face}` : ""}${gaze ? `, eyes ${gaze}` : ""}`, x + 8, y + 18);
  }
  c.style.cssText = "position:static;width:auto;height:auto;display:block"; document.body.className = ""; document.body.style.cssText = "display:block;overflow:visible;height:auto"; document.body.replaceChildren(c);
};
