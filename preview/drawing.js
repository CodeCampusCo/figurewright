// The character's drawings: shows one view at a time, lets the person drag a landmark to its right place, and marks spots.
export class Drawing {
  marks = []; moved = new Map(); view = null;
  constructor(box, changed) {   // changed() after anything the person did
    this.box = box; this.changed = changed; this.img = document.createElement("img"); this.img.draggable = false; this.layer = document.createElement("div"); box.append(this.img, this.layer);
    let drag = null; box.oncontextmenu = e => e.preventDefault();
    box.onpointerdown = e => { const name = e.target.dataset?.point; drag = {x: e.clientX, y: e.clientY, far: 0, name}; box.setPointerCapture(e.pointerId); };
    box.onpointermove = e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far += Math.hypot(dx, dy); Object.assign(drag, {x: e.clientX, y: e.clientY}); if (drag.far < 4) return; if (drag.name) { this.moved.set(`${this.view}/${drag.name}`, this.at(e)); this.draw(); } else { this.x += dx; this.y += dy; this.place(); } };
    box.onpointerup = e => { const d = drag; drag = null; if (!d) return; if (d.far >= 4) { if (d.name) this.changed(); return; } if (d.name) return; const p = this.at(e); if (p[0] < 0 || p[1] < 0 || p[0] > this.img.naturalWidth || p[1] > this.img.naturalHeight) return; this.marks.push({view: this.view, at: p}); this.draw(); this.changed(true); };
    box.onpointercancel = () => { drag = null; };
    box.addEventListener("wheel", e => { e.preventDefault(); const r = box.getBoundingClientRect(), k = Math.exp(-e.deltaY * 0.0015), px = e.clientX - r.left, py = e.clientY - r.top; this.x = px - (px - this.x) * k; this.y = py - (py - this.y) * k; this.k *= k; this.place(); }, {passive: false});
    new ResizeObserver(() => { if (this.view && box.clientWidth) this.fit(); }).observe(box);
  }
  load(name, sheet) { Object.assign(this, {name, sheet, marks: [], view: null}); this.moved.clear(); }
  get views() { return Object.keys(this.sheet?.views ?? {}); }
  async show(view) {
    this.view = this.views.includes(view) ? view : this.views[0]; const v = this.sheet.views[this.view], url = `../characters/${this.name}/sheets/${encodeURIComponent(v.image)}`;
    if (this.img.getAttribute("src") !== url) { this.img.src = url; await this.img.decode().catch(() => {}); } this.fit();
  }
  fit() { const v = this.sheet.views[this.view], [x0, y0, x1, y1] = v.box ?? [0, 0, this.img.naturalWidth || 1, this.img.naturalHeight || 1], w = this.box.clientWidth, h = this.box.clientHeight; this.k = Math.min(w / (x1 - x0), (h - 70) / (y1 - y0)) * 0.94; this.x = w / 2 - (x0 + x1) / 2 * this.k; this.y = h / 2 + 20 - (y0 + y1) / 2 * this.k; this.draw(); }
  at(e) { const r = this.box.getBoundingClientRect(); return [(e.clientX - r.left - this.x) / this.k, (e.clientY - r.top - this.y) / this.k].map(Math.round); }
  place() { this.img.style.transform = `translate(${this.x}px,${this.y}px) scale(${this.k})`; for (const e of this.layer.children) e.style.transform = `translate(${this.x + e.px[0] * this.k}px,${this.y + e.px[1] * this.k}px)`; }
  draw() {
    const pin = (cls, text, px, name) => { const e = document.createElement("span"); e.className = cls; e.px = px; if (name) { e.dataset.point = name; e.title = `Drag to move: ${name}`; const l = document.createElement("i"); l.textContent = text; l.dataset.point = name; e.append(l); } else e.textContent = text; return e; };
    this.layer.replaceChildren(...Object.entries(this.sheet.views[this.view].points ?? {}).map(([n, p]) => { const to = this.moved.get(`${this.view}/${n}`); return pin(`point${/edge|front|back|toe|heel/.test(n) ? " edge" : ""}${to ? " moved" : ""}`, n, to ?? p, n); }), ...this.marks.flatMap((m, i) => m.view === this.view ? [pin("pin", `D${i + 1}`, m.at)] : [])); this.place();
  }
  /// Where things are, in pixels of the image from its top left.
  lines(notes) {
    const file = v => `${v} view, sheets/${this.sheet.views[v].image}`;
    return [...[...this.moved].map(([k, p]) => { const [v, n] = k.split("/"); return `Moved ${n} (${file(v)}) from ${this.sheet.views[v].points[n].join(", ")} to ${p.join(", ")} px`; }), ...this.marks.flatMap((m, i) => [`D${i + 1}. Drawing (${file(m.view)}) at ${m.at.join(", ")} px`, ...(notes.get(m)?.trim() ? [`   Change: ${notes.get(m).trim()}`] : [])])];
  }
}
