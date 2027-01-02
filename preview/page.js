// The preview for a person: play a motion, look round, mark what should change, copy it for an agent. The address holds the whole state.
import { DRAWN, HELD, fileOf, Stage } from "./stage.js";
import { Drawing } from "./drawing.js";

const $ = id => document.getElementById(id), q = new URLSearchParams(location.search), bare = q.has("bare"), num = (k, d) => q.has(k) && isFinite(+q.get(k)) ? +q.get(k) : d, STEP = 0.05;
const NAMES = {body: "Whole body", half: "Upper body", legs: "Legs", face: "Face"}, TURNS = {Front: 0, "45°": 45, Side: 90, Back: 180};
document.body.classList.toggle("bare", bare);
const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside); return e; };
const segments = (id, options, get, set) => { const all = options.map(([label, value]) => { const b = make("button", {textContent: label, onclick: () => { set(value); press(); keep(); }}); $(id).append(b); return [b, value]; }), press = () => all.forEach(([b, v]) => b.setAttribute("aria-pressed", get() === v)); press(); return press; };
const say = text => { $("message").textContent = text; $("message").hidden = !text; };

const stage = window.stage = await Stage.create($("canvas"), () => [$("view").clientWidth || 1, $("view").clientHeight || 1]), view = stage.view, notes = new WeakMap();
stage.renderer.setPixelRatio(bare ? 1 : devicePixelRatio);
Object.assign(view, {frame: NAMES[q.get("view")] ? q.get("view") : "body", yaw: num("yaw", 0), pitch: num("pitch", 4), zoom: num("zoom", 1), pan: [num("x", 0), num("y", 0)]});
stage.clay = {clay: true, wireframe: "wireframe", rig: "rig"}[q.get("surface")] ?? false; stage.skeleton = q.has("bones"); stage.colliders = stage.skeleton || q.has("colliders"); stage.face = q.get("face"); stage.gaze = q.get("gaze") === "viewer" ? "viewer" : q.get("gaze")?.split(",").map(Number) ?? null; stage.hidden = new Set((q.get("hide") ?? "").split(",").filter(Boolean));

const drawing = window.drawing = new Drawing($("drawing"), focus => { list(); if (focus) $("marks").lastChild.querySelector("textarea").focus(); }); let current = null, who = [], pictures = {}, drawn = false, ask = null;
const found = async url => { const r = await fetch(url, {cache: "no-store"}).catch(() => null); return r?.ok ? r.json() : null; };
const home = name => name?.split("/")[0], title = n => n[0].toUpperCase() + n.slice(1);
const round = (x, n = 3) => +x.toFixed(n), spotText = m => [...m.rest.toArray().map(x => round(x, 4)), m.material].join("_");
function address() {
  const p = new URLSearchParams({character: current, motion: stage.motion?.id ?? DRAWN.id}), put = (k, v, d) => { if (v !== d) p.set(k, v); };
  if (stage.paused) p.set("t", round(stage.time)); put("view", view.frame, "body"); put("yaw", round(view.yaw, 0), 0); put("pitch", round(view.pitch, 0), 4); put("zoom", round(view.zoom, 2), 1); put("x", round(view.pan[0]), 0); put("y", round(view.pan[1]), 0);
  if (stage.clay) p.set("surface", stage.clay === true ? "clay" : stage.clay); if (stage.skeleton) p.set("bones", ""); else if (stage.colliders) p.set("colliders", ""); if (stage.face) p.set("face", stage.face); if (stage.gaze) p.set("gaze", stage.gaze === "viewer" ? "viewer" : stage.gazed?.join() ?? "0,0"); if (stage.hidden.size) p.set("hide", [...stage.hidden].join());
  if (stage.marks.length) p.set("spots", stage.marks.map(m => spotText(m)).join("*"));
  if (drawn) p.set("drawing", drawing.view);
  return `${location.origin}${location.pathname}?${p}`;
}
const side = yaw => { const a = ((Math.round(yaw) % 360) + 540) % 360 - 180, n = Math.abs(a); return `${n < 10 ? "front" : n > 170 ? "back" : `${n}° towards ${a > 0 ? "its left" : "its right"} side`}`; };
/// What the agent gets. Places are in the T-pose, in metres: x to the character's left, y up, z forward.
function reference() {
  const lines = [`Figurewright: ${current}${stage.name ? `, build ${stage.build}` : ""}`]; if (ask) lines.push(`Step ${ask.step}, ${ask.steps[ask.step - 1]} (ask ${ask.ask}): ${untouched() ? "looks right" : "changes"}`);
  if (stage.motion && (!drawn || stage.marks.length)) lines.push(stage.motion.by ? "Pose: by hand; the link holds it, and its `motion` is a name that check/sheet.sh can show" : stage.motion.turns ? `Pose: ${stage.motion.id}, ${stage.motion === DRAWN ? "as drawn" : "held"}` : `Motion: ${stage.motion.id} at ${stage.time.toFixed(2)} of ${stage.clip.duration.toFixed(2)} s${stage.paused ? "" : " (playing)"}`, `Seen from: ${side(view.yaw)}, ${NAMES[view.frame].toLowerCase()}`, ...(stage.gazed ? [`Eyes: ${Math.abs(stage.gazed[0])}° to its ${stage.gazed[0] < 0 ? "right" : "left"}, ${Math.abs(stage.gazed[1])}° ${stage.gazed[1] < 0 ? "up" : "down"}`] : []), ...(stage.face ? [`Expression: ${stage.face}`] : []));
  stage.marks.forEach((m, i) => lines.push(`${i + 1}. ${m.layer} (part ${m.part ?? "?"}, piece ${m.piece ?? "?"}, material ${m.material}) at x ${m.rest.x.toFixed(3)}, y ${m.rest.y.toFixed(3)}, z ${m.rest.z.toFixed(3)}; near the ${m.near}, bones ${m.bones.map(([b, w]) => `${b} ${Math.round(w * 100)}%`).join(", ")}`, ...(notes.get(m)?.trim() ? [`   Change: ${notes.get(m).trim()}`] : [])));
  return [...lines, ...drawing.lines(notes), `Open: ${address()}`].join("\n");
}
const untouched = () => !stage.marks.length && !drawing.marks.length && !drawing.moved.size, copyLabel = () => ask?.state === "waiting" && untouched() ? "Looks right, copy answer" : "Copy for agent";
/// Whatever changes the picture calls keep or wake: when nothing moves, nothing is drawn.
let kept = 0, frame = 0, loop = null; const wake = () => { stage.rest = null; if (loop && !frame) frame = requestAnimationFrame(loop); }, keep = () => { wake(); clearTimeout(kept); kept = setTimeout(() => { $("copy").textContent = copyLabel(); if (!bare && current && (stage.vrm || drawn)) history.replaceState(null, "", address()); if ($("text").offsetParent) $("text").textContent = reference(); }, 150); };

function list() {
  const row = (label, title, where, m, drop_) => { const note = make("textarea", {rows: 1, placeholder: "What should change?", value: notes.get(m) ?? "", oninput: () => { notes.set(m, note.value); keep(); }}); note.setAttribute("aria-label", `Note for spot ${label}`);
    const drop = make("button", {textContent: "×", onclick: drop_}); drop.setAttribute("aria-label", `Remove spot ${label}`); return make("li", {}, make("b", {className: "n", textContent: label}), make("div", {}, make("strong", {textContent: title}), make("small", {textContent: where})), drop, note); };
  $("empty").hidden = stage.marks.length + drawing.marks.length > 0; $("pins").replaceChildren(...stage.marks.map((_, i) => make("b", {textContent: i + 1})));
  $("marks").replaceChildren(...stage.marks.map((m, i) => row(i + 1, m.layer, `near the ${m.near}`, m, () => { stage.marks.splice(stage.marks.indexOf(m), 1); list(); })), ...drawing.marks.map((m, i) => row(`D${i + 1}`, "Drawing", `${m.view} view`, m, () => { drawing.marks.splice(drawing.marks.indexOf(m), 1); drawing.draw(); list(); }))); keep();
}
/// The drawing or the character in the middle.
async function showDrawing(on, side_) { drawn = Boolean(on && drawing.views.length); document.body.classList.toggle("drawn", drawn); $("drawing").hidden = $("sides").hidden = !drawn; $("mode").hidden = !drawing.views.length; if (drawn) await drawing.show(side_ ?? drawing.view); press(); keep(); }
const press = () => { for (const b of $("mode").children) b.setAttribute("aria-pressed", (b.textContent === "Drawing") === drawn); for (const b of $("sides").children) b.setAttribute("aria-pressed", b.textContent === drawing.view); };
$("mode").append(make("button", {textContent: "Character", onclick: () => showDrawing(false)}), make("button", {textContent: "Drawing", onclick: () => showDrawing(true)}));
function showAsk() { $("ask").hidden = !ask; if (!ask) return; $("where").textContent = `Step ${ask.step} of ${ask.steps.length}: ${ask.steps[ask.step - 1]}`; $("steps").replaceChildren(...ask.steps.map((n, i) => make("li", {title: n, className: i + 1 < ask.step ? "past" : i + 1 === ask.step ? "now" : ""}))); $("todo").textContent = ask.text || (ask.state === "working" ? "Your agent is working on this step." : ""); $("todo").className = ask.state; }
/// Where the agent wants the person to look.
const asked = () => { const p = new URLSearchParams(ask.view); if (home(p.get("character")) !== home(current)) p.set("character", current); if (ask.show === "drawing" && !p.has("drawing")) p.set("drawing", drawing.views[0] ?? ""); return p; };
const readAsk = async () => { const a = await found(`../characters/${home(current)}/out/ask.json`); return a?.state === "done" ? null : a; };
const pressed = {}, motionButtons = [];
const playing = on => { stage.paused = !on; $("toggle").classList.toggle("paused", !on); $("toggle").setAttribute("aria-label", on ? "Pause" : "Play"); keep(); };
const seek = t => { playing(false); stage.seek(t); keep(); }, arrive = t => { playing(false); stage.arrive(t); keep(); }, forward = () => { playing(false); for (let i = 0; i < 3; i++) stage.step(STEP / 3); keep(); }, backward = () => arrive(stage.time - STEP);
/// Whose motion it is, as a link to where it comes from.
const credit = c => { const {text = "", link = ""} = c ?? {}, a = $("credit"); a.textContent = text; /^https?:\/\//i.test(link) ? a.href = link : a.removeAttribute("href"); };
async function play(id, how) { release(); try { await stage.play(id, how); say(""); } catch (e) { if (stage.wanted !== id) return; if (how) await play(DRAWN.id, how); say(`"${id}" cannot be played: ${e.message}`); return; } if (stage.motion?.id !== id) return; /* another was chosen meanwhile */ chosen(); if (!how) playing(true); keep(); }
/// Tells what stands or plays now.
function chosen() { const {id, turns, from} = stage.motion; motionButtons.forEach(([b, m]) => b.setAttribute("aria-pressed", m === (from?.id ?? id))); document.body.classList.toggle("held", Boolean(turns)); credit(stage.motion.credit); $("time").max = stage.clip.duration; showPosing(); }
/// Posing by hand: what was before each drag since a pose was last chosen, and the two buttons.
const past = []; function showPosing(text) {
  const {still, motion, clay} = stage, undo = still && past.length; if (!still) { stage.lit = null; $("canvas").style.cursor = ""; }
  $("posing").hidden = bare || !still || clay !== "rig" && !motion.by && !undo; $("undo").hidden = !undo; $("reset").hidden = !motion?.by; $("turned").textContent = text ?? (undo || motion?.by ? "" : "Drag a dot to move a bone, its line to twist it, beside them to turn the view · two fingers or Shift + drag to move it");
}
$("reset").onclick = () => { past.push(stage.motion.id); play(stage.motion.from.id); }; $("undo").onclick = () => play(past.pop());

/// motions.json shows what has a group; its button plays the one with lifted shoulders, where there is one.
const choice = (m, id = m.id) => { const b = make("button", {textContent: m.name, onclick: () => { if (stage.vrm) { showDrawing(false); past.length = 0; play(id); } }}); motionButtons.push([b, id]); $("motions").append(b); };
const all = [...stage.motions, ...stage.own], shown = all.filter(m => m.group);
HELD.forEach(m => choice(m)); for (const group of new Set(shown.map(m => m.group))) { $("motions").append(make("h2", {textContent: group})); shown.filter(m => m.group === group).forEach(m => choice(m, all.find(l => l.of === m.id)?.id)); }
if (stage.fault) $("motions").append(make("p", {textContent: stage.fault}));
pressed.frame = segments("views", Object.entries(NAMES).map(([k, n]) => [n, k]), () => view.frame, k => Object.assign(view, {frame: k, zoom: 1, pan: [0, 0]})); $("views").append(document.createElement("i"));
pressed.yaw = segments("views", Object.entries(TURNS), () => ((Math.round(view.yaw) % 360) + 360) % 360, y => Object.assign(view, {yaw: y, pitch: 4}));
pressed.surface = segments("surface", [["Colour", false], ["Clay", true], ["Wireframe", "wireframe"], ["Rig", "rig"]], () => stage.clay, v => { release(); stage.clay = v; stage.skeleton = false; stage.lit = null; stage.show(); showPosing(); }); const still = () => { if (stage.paused && stage.clip) stage.arrive(stage.time); }; pressed.gaze = segments("gaze", [["Ahead", null], ["At you", "viewer"], ["Pointer", "pointer"]], () => stage.gaze && stage.gaze !== "viewer" ? "pointer" : stage.gaze, v => { stage.gaze = v === "pointer" ? {x: 0.5, y: 0.5} : v; still(); }); segments("speed", [["1×", 1], ["½×", 0.5], ["¼×", 0.25]], () => stage.speed, v => { stage.speed = v; });

/// Each expression is a button with the character's own face making it.
const SAID = {blinkLeft: "Wink left", blinkRight: "Wink right", aa: "Ah", ih: "Ih", ou: "Oo", ee: "Eh", oh: "Oh"};
function showFaces(names) {
  const press = () => { [...$("faces").children].forEach((b, i) => b.setAttribute("aria-pressed", stage.face === names[i])); }, pictures = stage.portraits(names, 108);
  $("faces").replaceChildren(...names.map((n, i) => { const label = n ? SAID[n] ?? n[0].toUpperCase() + n.slice(1) : "Auto"; return make("button", {title: n ? label : "As in the motion", onclick: () => { stage.face = n; if (stage.paused) stage.arrive(stage.time); press(); keep(); }}, pictures[i], make("span", {textContent: label})); })); press();
}
/// A button for each outfit that is built, with the picture that the build drew of it; the one shown has it only if it is of the very file. They are made anew only when something in them changed, so that the keyboard stays where it is.
const outfitsOf = own => who.filter(n => n.startsWith(own + "/"));
function showOutfits() {
  const own = home(current), names = [...new Set([own, ...outfitsOf(own), current])], short = n => n.slice(own.length + 1), picture = n => { const e = pictures[short(n)]; return typeof e?.picture === "string" && (n !== stage.name || e.build === stage.build) ? [make("img", {src: e.picture, alt: ""})] : []; }, box = $("outfit"), key = JSON.stringify([names, pictures.text, names.map(n => picture(n).length)]); $("outfits").hidden = names.length < 2;
  if (showOutfits.key !== key) { const at = box.contains(document.activeElement) && document.activeElement.value; showOutfits.key = key; box.replaceChildren(...names.map(n => make("button", {value: n, onclick: () => { if (n === current) return; showDrawing(false); again(n); }}, ...picture(n), make("span", {textContent: n === own ? "First" : title(short(n).replace(/[-_]/g, " "))})))); [...box.children].find(b => b.value === at)?.focus(); }
  for (const b of box.children) b.setAttribute("aria-pressed", b.value === current);
}
/// Reads which outfits are built, and their pictures, one question at a time; an answer that makes no sense changes nothing.
let asking = null;
async function readPictures() {
  const own = home(current); if (asking?.own === own) return; const mine = asking = {own}; try {
    const r = await fetch(`../characters/${own}/out/outfits.json`, {cache: "no-cache"}), text = r.ok ? await r.text() : ""; if (!text || mine !== asking || own !== home(current) || text === pictures.text) return;
    const all = Object.entries(JSON.parse(text)).filter(([, e]) => e?.build); pictures = {text, ...Object.fromEntries(all)}; who = [...who.filter(n => !n.startsWith(own + "/")), ...all.filter(([o]) => o).map(([o]) => `${own}/${o}`)]; showOutfits();
    if (current !== own && stage.name === current && !who.includes(current)) say("The last build of this outfit failed. This is the one before.");
  } catch { /* the names are enough */ } finally { if (mine === asking) asking = null; }
}
/// Spots still to be put on the figure shown, each with its note.
let left = [];
/// late() once another was chosen: each step that had to wait asks, and then leaves all as it is. keep: go on at the moment shown, with the spots that are there when the figures change.
async function show(name, {motion = DRAWN.id, at = null, keep: same = false, spots = []}, late) {
  if (!stage.named(motion)) motion = DRAWN.id;
  const own = home(name), outfits = outfitsOf(own); current = name;
  if (own !== drawing.name) pictures = {}; showOutfits(); if (!pictures.text && outfits.length) readPictures();
  if (own !== drawing.name) { const sheet = await found(`../characters/${own}/sheet.json`), a = await readAsk(); if (late()) return; drawing.load(own, sheet); ask = a; showAsk(); $("sides").replaceChildren(...drawing.views.map(v => make("button", {textContent: v, onclick: () => showDrawing(true, v)}))); await showDrawing(false); }
  say("Loading…"); let on = at == null && !stage.paused; try { if (name !== own && !outfits.includes(name)) throw Error(`The outfit "${name.slice(own.length + 1)}" is not built yet. Run tool/build.sh ${name}, then reload.`); const put = await stage.ready(name, motion); if (late()) return;
    // The one before is drawn until here. From here to draw() nothing waits for anything but what is there, so the next frame has the new one as it is to be.
    if (same && stage.clip) { on = !stage.paused; if (stage.motion.id === motion) at = stage.time; } left = same ? [...stage.marks.map(m => [spotText(m), notes.get(m)]), ...left] : spots.map(s => [s]); opening.changed = true; release(); put(); } catch (e) { if (late()) return; release(); stage.drop(); left = []; list(); say(drawing.views.length && name === own ? "Nothing is built yet." : e.message); await showDrawing(name === own); return; }
  say(""); showOutfits();
  $("eyes").hidden = !stage.vrm.lookAt; const names = stage.faces; $("expression").hidden = !names.length; if (!names.includes(stage.face)) stage.face = null; if (names.length && !bare) showFaces([null, ...names]);
  $("groups").replaceChildren(...Object.entries(stage.spec.layers).filter(([g]) => stage.meshes.some(o => stage.layer(o.userData.name) === g)).map(([g, [label]]) => { const b = make("button", {textContent: label, onclick: () => { stage.hidden.has(g) ? stage.hidden.delete(g) : stage.hidden.add(g); stage.show(); b.setAttribute("aria-pressed", !stage.hidden.has(g)); keep(); }}); b.setAttribute("aria-pressed", !stage.hidden.has(g)); return b; }));
  await play(motion, {fresh: true}); if (late()) return; at == null ? seek(0) : arrive(at); if (on) playing(true); draw();
  while (left.length) { const [s, note] = left[0], [x, y, z, ...material] = s.split("_"), m = await stage.spotAt(stage.vrm.scene.position.clone().set(+x, +y, +z), material.join("_")); if (late()) return; left.shift(); if (m) { stage.marks.push(m); notes.set(m, note); } } list();
}
/// The one way to show another figure: the last one asked for counts.
let opening = null; const open = async (name, how = {}) => { const mine = opening = {how}; try { await show(name, how, () => opening !== mine); } finally { if (opening === mine) opening = null; } };
/// Opens it at the moment shown, with the spots that it has too and their notes; while one is still on its way, as that one was to be.
const again = name => open(name, opening && !opening.changed ? opening.how : {motion: stage.motion?.id, keep: true});
who = await found("../characters/index.json") ?? []; const characters = who.filter(n => !n.includes("/")); $("character").append(...characters.map(n => make("option", {value: n, textContent: title(n)})));   // and "character/outfit" for each outfit that is built
const first = characters.includes(home(q.get("character"))) ? q.get("character") : characters[0]; $("character").value = home(first); $("character").onchange = e => open(e.target.value, {motion: stage.motion?.id});
// `bones` in an address shows bones and colliders over any surface, as the one box for both did; it goes when either is chosen anew.
$("colliders").checked = stage.colliders; $("colliders").onchange = e => { stage.colliders = e.target.checked; stage.skeleton = false; stage.show(); keep(); };
$("toggle").onclick = () => playing(stage.paused); $("back").onclick = backward; $("next").onclick = forward; $("time").oninput = e => seek(+e.target.value); $("time").onchange = e => arrive(+e.target.value); document.querySelector("details").ontoggle = keep;
$("copy").onclick = async () => { const text = reference(); let ok = true; try { await navigator.clipboard.writeText(text); } catch { ok = false; document.querySelector("details").open = true; $("text").textContent = text; getSelection().selectAllChildren($("text")); } $("copy").textContent = ok ? "Copied" : "Press ⌘C or Ctrl+C to copy"; setTimeout(() => { $("copy").textContent = copyLabel(); }, 1800); };
addEventListener("keydown", e => { if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && e.target.type !== "range" || e.metaKey || e.ctrlKey) return; const act = {" ": () => playing(stage.paused), ArrowLeft: backward, ArrowRight: forward}[e.key]; if (act && !(e.key === " " && e.target.tagName === "BUTTON")) { e.preventDefault(); act(); } });

let drag = null; const canvas = $("canvas"), spun = () => { pressed.yaw(); keep(); }; canvas.oncontextmenu = e => e.preventDefault();
const zoomBy = k => { view.zoom = Math.max(0.4, Math.min(12, view.zoom * k)); keep(); };
/// Two fingers on a screen: together they move the view, apart or closer they zoom.
const pinch = e => { const a = drag.id === e.pointerId ? drag : drag.other, b = a === drag ? drag.other : drag, apart = () => Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), was = apart(); view.pan[0] -= (e.clientX - a.x) / 2 * stage.perPixel; view.pan[1] += (e.clientY - a.y) / 2 * stage.perPixel; Object.assign(a, {x: e.clientX, y: e.clientY}); zoomBy(apart() / was); };
const others = e => drag && drag.id !== e.pointerId && drag.other?.id !== e.pointerId;
canvas.onpointerdown = e => { if (drag) { if (e.pointerType === "touch" && !stage.grip && !drag.other) { Object.assign(drag, {far: 4, hold: null, other: {id: e.pointerId, x: e.clientX, y: e.clientY}}); canvas.setPointerCapture(e.pointerId); } return; } $("hint").hidden = true; drag = {id: e.pointerId, x: e.clientX, y: e.clientY, far: 0, pan: e.button === 2 || e.shiftKey, hold: e.button === 0 && !e.shiftKey && stage.holdAt(...spot(e)), from: spot(e)}; canvas.setPointerCapture(e.pointerId); };
canvas.onpointermove = e => { if (others(e)) return; if (drag?.other) { pinch(e); return; } if (stage.gaze && stage.gaze !== "viewer") { const r = canvas.getBoundingClientRect(); stage.gaze = {x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height}; if (stage.paused && stage.vrm?.lookAt && !drag) stage.seek(stage.time); keep(); } if (!drag) { const at = spot(e), hit = stage.holdAt(...at), was = stage.lit; canvas.title = hit ? `${hit.twist ? "Twist" : hit.bone === "hips" && hit.joint.from ? "Tilt" : "Move"} ${hit.bone}` : stage.jointAt(...at) ?? ""; canvas.style.cursor = !hit ? "" : hit.twist ? "ew-resize" : "grab"; stage.lit = hit; if (hit?.joint !== was?.joint || hit?.twist !== was?.twist) wake(); return; } const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far += Math.hypot(dx, dy); Object.assign(drag, {x: e.clientX, y: e.clientY}); if (drag.far < 4) return;
  if (drag.hold) { if (!stage.grip) { past.push(stage.motion.id); stage.grab(drag.hold, ...drag.from); drag.twist = stage.turned(drag.hold.bone).twist; stage.lit = drag.hold; canvas.style.cursor = drag.hold.twist ? "ew-resize" : "grabbing"; playing(true); } stage.pull(...spot(e)); chosen(); const {bone, joint} = drag.hold, t = stage.turned(bone); drag.twist = t.twist += 360 * Math.round((drag.twist - t.twist) / 360);   /* counts on past half a turn */ showPosing(joint.from ? `${bone}: swing ${Math.round(t.swing)}°, twist ${Math.round(t.twist)}°` : "hips moved"); keep(); return; }
  canvas.classList.add("turning"); if (drag.pan) { view.pan[0] -= dx * stage.perPixel; view.pan[1] += dy * stage.perPixel; } else { view.yaw = (view.yaw - dx * 0.4) % 360; view.pitch = Math.max(-80, Math.min(85, view.pitch + dy * 0.3)); } spun(); };
const spot = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; }, letGo = () => { stage.grip = null; drag = null; canvas.style.cursor = ""; wake(); };
/// Another figure, surface or pose takes a bone out of the hand.
function release() { if (stage.grip) letGo(); else if (drag) drag.hold = null; }
canvas.onpointercancel = e => { if (others(e)) return; letGo(); canvas.classList.remove("turning"); };
canvas.onpointerup = async e => { if (others(e)) return; const d = drag; letGo(); canvas.classList.remove("turning"); if (!d || d.far >= 4 || d.pan || !stage.vrm) return; playing(false); const r = canvas.getBoundingClientRect(), own = home(stage.name); let {vrm} = stage, m = await stage.pick((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height); while (m && stage.vrm !== vrm) { vrm = stage.vrm; m = vrm && home(stage.name) === own ? await stage.spotAt(m.rest, m.material) : null; } if (m) { stage.marks.push(m); list(); $("marks").lastChild.querySelector("textarea").focus(); } };
/// Two fingers on a touchpad come as a wheel. What tells them apart: whole lines (Firefox) or steps of 120 are a wheel's; a part sideways, or a wheelDelta of exactly three times the way, a touchpad's. Whatever is in doubt is a wheel. Settled by the first event, until none came for a fifth of a second (chosen). A pinch has ctrlKey.
let scroll = {at: -1e9}; canvas.addEventListener("wheel", e => {
  e.preventDefault(); $("hint").hidden = true; const lines = e.deltaMode, {deltaX: x, deltaY: y, wheelDeltaY: w} = e; if (e.ctrlKey) { zoomBy(Math.exp(-y * 0.01)); return; } if (!x && !y) return;   // deltaMode is read first: Firefox gives pixels to whoever does not ask
  if (e.timeStamp - scroll.at > 200) scroll.slides = !lines && (x !== 0 || w === -3 * y && w % 120 !== 0); scroll.at = e.timeStamp;
  if (scroll.slides) { view.pan[0] += x * stage.perPixel; view.pan[1] -= y * stage.perPixel; keep(); } else zoomBy(Math.exp(-y * (lines ? 33 : 1) * 0.0015));
}, {passive: false});
// Safari tells of a pinch in its own way
let zoomed = 1; canvas.addEventListener("gesturestart", e => { e.preventDefault(); zoomed = view.zoom; }); canvas.addEventListener("gesturechange", e => { e.preventDefault(); zoomBy(zoomed * e.scale / view.zoom); });

function draw() {
  stage.draw(); const [w, h] = stage.size(); stage.marks.forEach((m, i) => { const [x, y] = stage.onScreen(m), pin = $("pins").children[i]; if (pin) pin.style.transform = `translate(${x * w}px,${y * h}px)`; });
  if (stage.clip) { if (document.activeElement !== $("time") || !stage.paused) $("time").value = stage.time; $("clock").textContent = `${stage.time.toFixed(2)} / ${stage.clip.duration.toFixed(2)} s`; }
}
window.redraw = draw; if (!first) say("No characters yet. Ask your agent to make one, then reload."); else await open(first, {motion: q.get("motion") ?? DRAWN.id, at: q.has("t") ? num("t", 0) : null, spots: (q.get("spots") ?? "").split("*").filter(Boolean)});
if (q.has("drawing")) await showDrawing(true, q.get("drawing")); else if (ask && !bare && [...q.keys()].every(k => k === "character") && [...asked().keys()].length > 1) location.replace(`?${asked()}`);
if (!bare) {   // the checks move time on themselves
  let last = null; loop = now => {
    frame = 0;   // first, so that a fault below does not keep the page from being woken
    const dt = last === null ? 0 : Math.min(0.05, (now - last) / 1000) * stage.speed; if (!stage.paused) stage.step(dt); draw();
    const on = !stage.paused && !drawn && stage.clip && !stage.rests(dt); last = on ? now : null; if (on) frame = requestAnimationFrame(loop);
  }; wake();
  new ResizeObserver(wake).observe($("view")); document.addEventListener("visibilitychange", wake); canvas.addEventListener("webglcontextrestored", wake);
  // A character that was built again is shown again, at the same moment and with the same spots.
  setInterval(async () => { const a = await readAsk(); if ((a?.ask ?? 0) !== (ask?.ask ?? 0)) { ask = a; if (a) { location.assign(`?${asked()}`); return; } showAsk(); keep(); }
    if (pictures.text) readPictures();   // an outfit may have been built
    if (opening || current !== home(current) && !who.includes(current)) return; const r = await fetch(fileOf(current), {method: "HEAD", cache: "no-store"}).catch(() => null), now = r?.ok && r.headers.get("last-modified"); if (opening || !now || now === stage.stamp || now !== open.seen) { open.seen = now; return; } await again(current); }, 2000);
}
window.ready = true;
