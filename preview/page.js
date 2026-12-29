// The preview for a person: play a motion, look round, mark what should change, copy it for an agent. The address holds the whole state.
import { Stage } from "./stage.js";

const $ = id => document.getElementById(id), q = new URLSearchParams(location.search), bare = q.has("bare"), num = (k, d) => q.has(k) && isFinite(+q.get(k)) ? +q.get(k) : d, STEP = 0.05;
const NAMES = {body: "Whole body", half: "Upper body", legs: "Legs", face: "Face"}, TURNS = {Front: 0, "45°": 45, Side: 90, Back: 180};
document.body.classList.toggle("bare", bare);
const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside); return e; };
const segments = (id, options, get, set) => { const all = options.map(([label, value]) => { const b = make("button", {textContent: label, onclick: () => { set(value); press(); keep(); }}); $(id).append(b); return [b, value]; }), press = () => all.forEach(([b, v]) => b.setAttribute("aria-pressed", get() === v)); press(); return press; };
const say = text => { $("message").textContent = text; $("message").hidden = !text; };

const stage = window.stage = await Stage.create($("canvas"), () => [$("view").clientWidth || 1, $("view").clientHeight || 1]), view = stage.view, notes = new Map();
stage.renderer.setPixelRatio(bare ? 1 : devicePixelRatio);
Object.assign(view, {frame: NAMES[q.get("view")] ? q.get("view") : "body", yaw: num("yaw", 0), pitch: num("pitch", 4), zoom: num("zoom", 1), pan: [num("x", 0), num("y", 0)]});
stage.clay = q.get("surface") === "clay"; stage.skeleton = q.has("bones"); stage.face = q.get("face"); stage.hidden = new Set((q.get("hide") ?? "").split(",").filter(Boolean));

const round = (x, n = 3) => +x.toFixed(n), spotText = m => [...m.rest.toArray().map(x => round(x, 4)), m.material].join("_");
function address() {
  const p = new URLSearchParams({character: stage.name, motion: stage.motion?.id ?? "stand"}), put = (k, v, d) => { if (v !== d) p.set(k, v); };
  if (stage.paused) p.set("t", round(stage.time)); put("view", view.frame, "body"); put("yaw", round(view.yaw, 0), 0); put("pitch", round(view.pitch, 0), 4); put("zoom", round(view.zoom, 2), 1); put("x", round(view.pan[0]), 0); put("y", round(view.pan[1]), 0);
  if (stage.clay) p.set("surface", "clay"); if (stage.skeleton) p.set("bones", ""); if (stage.face) p.set("face", stage.face); if (stage.hidden.size) p.set("hide", [...stage.hidden].join());
  if (stage.marks.length) p.set("spots", stage.marks.map(m => spotText(m)).join("*"));
  return `${location.origin}${location.pathname}?${p}`;
}
const side = yaw => { const a = ((Math.round(yaw) % 360) + 540) % 360 - 180, n = Math.abs(a); return `${n < 10 ? "front" : n > 170 ? "back" : `${n}° towards ${a > 0 ? "its left" : "its right"} side`}`; };
/// What the agent gets. Places are in the T-pose, in metres: x to the character's left, y up, z forward.
function reference() {
  const lines = [`Figurewright: ${stage.name}, build ${stage.build}`, `Motion: ${stage.motion.id} at ${stage.time.toFixed(2)} of ${stage.clip.duration.toFixed(2)} s${stage.paused ? "" : " (playing)"}`, `Seen from: ${side(view.yaw)}, ${NAMES[view.frame].toLowerCase()}`];
  stage.marks.forEach((m, i) => lines.push(`${i + 1}. ${m.layer} (part ${m.part ?? "?"}, piece ${m.piece ?? "?"}, material ${m.material}) at x ${m.rest.x.toFixed(3)}, y ${m.rest.y.toFixed(3)}, z ${m.rest.z.toFixed(3)}; near the ${m.near}, bones ${m.bones.map(([b, w]) => `${b} ${Math.round(w * 100)}%`).join(", ")}`, ...(notes.get(m)?.trim() ? [`   Change: ${notes.get(m).trim()}`] : [])));
  return [...lines, `Open: ${address()}`].join("\n");
}
let kept = 0; const keep = () => { clearTimeout(kept); kept = setTimeout(() => { if (!bare && stage.motion) history.replaceState(null, "", address()); if ($("text").offsetParent) $("text").textContent = reference(); }, 150); };

function list() {
  $("empty").hidden = stage.marks.length > 0; $("pins").replaceChildren(...stage.marks.map((_, i) => make("b", {textContent: i + 1})));
  $("marks").replaceChildren(...stage.marks.map((m, i) => { const note = make("textarea", {rows: 1, placeholder: "What should change?", value: notes.get(m) ?? "", oninput: () => { notes.set(m, note.value); keep(); }}); note.setAttribute("aria-label", `Note for spot ${i + 1}`);
    const drop = make("button", {textContent: "×", onclick: () => { stage.marks.splice(stage.marks.indexOf(m), 1); list(); }}); drop.setAttribute("aria-label", `Remove spot ${i + 1}`);
    return make("li", {}, make("b", {className: "n", textContent: i + 1}), make("div", {}, make("strong", {textContent: m.layer}), make("small", {textContent: `near the ${m.near}`})), drop, note); })); keep();
}
const pressed = {}, motionButtons = [];
const playing = on => { stage.paused = !on; $("toggle").classList.toggle("paused", !on); $("toggle").setAttribute("aria-label", on ? "Pause" : "Play"); keep(); };
const seek = t => { playing(false); stage.seek(t); keep(); }, arrive = t => { playing(false); stage.arrive(t); keep(); }, forward = () => { playing(false); for (let i = 0; i < 3; i++) stage.step(STEP / 3); keep(); }, backward = () => arrive(stage.time - STEP);
async function play(id, how) { await stage.play(id, how); motionButtons.forEach(([b, m]) => b.setAttribute("aria-pressed", m === id)); $("time").max = stage.clip.duration; if (!how) playing(true); keep(); }

for (const group of [...new Set(stage.motions.map(m => m.group))]) { $("motions").append(make("h2", {textContent: group})); for (const m of stage.motions.filter(m => m.group === group)) { const b = make("button", {textContent: m.name, onclick: () => play(m.id)}); motionButtons.push([b, m.id]); $("motions").append(b); } }
pressed.frame = segments("views", Object.entries(NAMES).map(([k, n]) => [n, k]), () => view.frame, k => Object.assign(view, {frame: k, zoom: 1, pan: [0, 0]})); $("views").append(document.createElement("i"));
pressed.yaw = segments("views", Object.entries(TURNS), () => ((Math.round(view.yaw) % 360) + 360) % 360, y => Object.assign(view, {yaw: y, pitch: 4}));
pressed.surface = segments("surface", [["Colour", false], ["Clay", true]], () => stage.clay, v => { stage.clay = v; stage.show(); }); segments("speed", [["1×", 1], ["½×", 0.5], ["¼×", 0.25]], () => stage.speed, v => { stage.speed = v; });

async function open(name, {motion = "stand", at = null, spots = []} = {}) {
  say("Loading…"); try { await stage.load(name); } catch (e) { say(e.message); return; } say("");
  const names = stage.faces; $("face").replaceChildren(make("option", {value: "", textContent: "As in the motion"}), ...names.map(n => make("option", {value: n, textContent: n}))); if (!names.includes(stage.face)) stage.face = null; $("face").value = stage.face ?? "";
  $("groups").replaceChildren(...Object.entries(stage.spec.layers).map(([g, [label]]) => { const b = make("button", {textContent: label, onclick: () => { stage.hidden.has(g) ? stage.hidden.delete(g) : stage.hidden.add(g); stage.show(); b.setAttribute("aria-pressed", !stage.hidden.has(g)); keep(); }}); b.setAttribute("aria-pressed", !stage.hidden.has(g)); return b; }));
  await play(stage.motions.some(m => m.id === motion) ? motion : "stand", {fresh: true}); if (at != null) arrive(at); else playing(!stage.paused);
  for (const s of spots) { const [x, y, z, ...material] = s.split("_"), m = await stage.spotAt(stage.vrm.scene.position.clone().set(+x, +y, +z), material.join("_")); if (m) stage.marks.push(m); } list();
}
const who = await (await fetch("../characters/index.json", {cache: "no-store"})).json(); $("character").append(...who.map(n => make("option", {value: n, textContent: n[0].toUpperCase() + n.slice(1)})));
const first = who.includes(q.get("character")) ? q.get("character") : who[0]; $("character").value = first; $("character").onchange = e => open(e.target.value, {motion: stage.motion?.id});
$("face").onchange = e => { stage.face = e.target.value || null; if (stage.paused) stage.arrive(stage.time); keep(); }; $("skeleton").checked = stage.skeleton; $("skeleton").onchange = e => { stage.skeleton = e.target.checked; stage.show(); keep(); };
$("toggle").onclick = () => playing(stage.paused); $("back").onclick = backward; $("next").onclick = forward; $("time").oninput = e => seek(+e.target.value); $("time").onchange = e => arrive(+e.target.value); document.querySelector("details").ontoggle = keep;
$("copy").onclick = async () => { const text = reference(); let ok = true; try { await navigator.clipboard.writeText(text); } catch { ok = false; document.querySelector("details").open = true; $("text").textContent = text; getSelection().selectAllChildren($("text")); } $("copy").textContent = ok ? "Copied" : "Press ⌘C or Ctrl+C to copy"; setTimeout(() => { $("copy").textContent = "Copy for agent"; }, 1800); };
addEventListener("keydown", e => { if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && e.target.type !== "range" || e.metaKey || e.ctrlKey) return; const act = {" ": () => playing(stage.paused), ArrowLeft: backward, ArrowRight: forward}[e.key]; if (act && !(e.key === " " && e.target.tagName === "BUTTON")) { e.preventDefault(); act(); } });

let drag = null; const canvas = $("canvas"), spun = () => { pressed.yaw(); keep(); }; canvas.oncontextmenu = e => e.preventDefault();
canvas.onpointerdown = e => { $("hint").hidden = true; drag = {x: e.clientX, y: e.clientY, far: 0, pan: e.button === 2 || e.shiftKey}; canvas.setPointerCapture(e.pointerId); };
canvas.onpointermove = e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far += Math.hypot(dx, dy); Object.assign(drag, {x: e.clientX, y: e.clientY}); if (drag.far < 4) return; canvas.classList.add("turning"); if (drag.pan) { view.pan[0] -= dx * stage.perPixel; view.pan[1] += dy * stage.perPixel; } else { view.yaw = (view.yaw - dx * 0.4) % 360; view.pitch = Math.max(-80, Math.min(85, view.pitch + dy * 0.3)); } spun(); };
canvas.onpointercancel = () => { drag = null; canvas.classList.remove("turning"); };
canvas.onpointerup = async e => { const d = drag; drag = null; canvas.classList.remove("turning"); if (!d || d.far >= 4 || d.pan || !stage.vrm) return; playing(false); const r = canvas.getBoundingClientRect(), m = await stage.pick((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height); if (m) { stage.marks.push(m); list(); $("marks").lastChild.querySelector("textarea").focus(); } };
canvas.addEventListener("wheel", e => { e.preventDefault(); $("hint").hidden = true; view.zoom = Math.max(0.4, Math.min(12, view.zoom * Math.exp(-e.deltaY * 0.0015))); keep(); }, {passive: false});

function draw() {
  stage.draw(); const [w, h] = stage.size(); stage.marks.forEach((m, i) => { const [x, y] = stage.onScreen(m), pin = $("pins").children[i]; if (pin) pin.style.transform = `translate(${x * w}px,${y * h}px)`; });
  if (stage.clip) { if (document.activeElement !== $("time") || !stage.paused) $("time").value = stage.time; $("clock").textContent = `${stage.time.toFixed(2)} / ${stage.clip.duration.toFixed(2)} s`; }
}
window.redraw = draw; await open(first, {motion: q.get("motion") ?? "stand", at: q.has("t") ? num("t", 0) : null, spots: (q.get("spots") ?? "").split("*").filter(Boolean)});
if (!bare) {   // the checks move time on themselves
  let last = performance.now(); requestAnimationFrame(function loop(now) { if (!stage.paused) stage.step(Math.min(0.05, (now - last) / 1000) * stage.speed); last = now; draw(); requestAnimationFrame(loop); });
  // A character that was built again is shown again, at the same moment and with the same spots.
  setInterval(async () => { const url = `../characters/${stage.name ?? first}/out/${stage.name ?? first}.vrm`, r = await fetch(url, {method: "HEAD", cache: "no-store"}).catch(() => null), now = r?.ok && r.headers.get("last-modified"); if (!now || now === stage.stamp || now !== open.seen) { open.seen = now; return; } const old = stage.marks ?? [], said = old.map(m => notes.get(m)); await open(stage.name ?? first, {motion: stage.motion?.id, at: stage.paused ? stage.time : null, spots: old.map(spotText)}); stage.marks.forEach((m, i) => notes.set(m, said[i])); list(); }, 2000);
}
window.ready = true;
