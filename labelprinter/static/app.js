"use strict";
/* Label Printer page. The server draws every label; this page only shows what it drew. */
const $ = id => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const MM = 25.4;

function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value") el.value = v;
    else if (k === "checked") el.checked = v;
    else if (k === "cls") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat().filter(x => x != null && x !== false));
  return el;
}
function s(tag, attrs, ...kids) {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  el.append(...kids);
  return el;
}
const clone = o => JSON.parse(JSON.stringify(o));
const memory = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window: carry on without */ } },
};

async function api(path, body) {
  let r;
  try {
    r = await fetch("/api/" + path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Label-Printer": "1" }, body: JSON.stringify(body) });
  } catch { throw Object.assign(new Error("Can't reach the label server. Is this device on the home network?"), { offline: true }); }
  let j = {};
  try { j = await r.json(); } catch { /* handled below */ }
  if (!r.ok) throw Object.assign(new Error(j.error || "Something went wrong."), { status: r.status, body: j });
  return j;
}

// ---------- state ----------
let cat = { labels: [], tapes: [], fonts: {}, codes: {} }, byId = {}, status = null, shown = null;
let design, saved = null, panel = 0, chosen = 0, px = 1, dirty = false;

const textItem = (text = "") => ({ type: "text", text, font: "Sans", bold: true, italic: false, align: "center", size: "fit", rel: 1, wrap: false, spacing: 1, dx: 0, dy: 0 });
const codeItem = kind => ({ type: "code", kind, data: "", pos: kind === "qr" ? "left" : "bottom", size: 100, show: true, dx: 0, dy: 0 });
const fresh = media => ({ media: media || { id: "30256" }, rot: null, same: true, panels: [{ valign: "middle", items: [textItem("")] }] });

const entry = m => m.custom ? null : byId[m.id];
const isTape = m => entry(m)?.kind === "tape";
const lengthy = m => isTape(m) || !!entry(m)?.continuous || m.custom?.shape === "continuous";
const cur = () => design.panels[design.same ? 0 : panel] ||= { valign: "middle", items: [textItem("")] };
const pretty = t => {
  const [size, more] = t.replace(/ x /g, " \u00d7 ").split(", ");
  return size + (/mm|length|barbell|tail|ends/.test(t) ? "" : " in") + (more ? ", " + more : "");
};
const frac = mm => {                                 // millimetres as inches in sixteenths
  const n = Math.round(mm / MM * 16), whole = Math.floor(n / 16); let a = n % 16, b = 16;
  while (a && a % 2 === 0) { a /= 2; b /= 2; }
  return (whole || !a ? whole : "") + (whole && a ? "-" : "") + (a ? a + "/" + b : "");
};
function mediaName(m) {
  if (m.custom) {
    const c = m.custom, i = v => frac(v) + " in";
    return { name: "Custom label", size: c.shape === "round" ? i(c.w_mm) + " round" : c.shape === "continuous" ? i(c.w_mm) + " wide roll" : i(c.w_mm) + " \u00d7 " + i(c.h_mm) };
  }
  const e = entry(m); if (!e) return { name: "Unknown label", size: "" };
  return e.kind === "tape" ? { name: e.name, size: `${e.mm} mm D1 tape, ${e.id}` + (e.type !== "Standard" ? ", " + e.type.toLowerCase() : "") } : { name: e.name, size: `${e.id}, ${pretty(e.size)}` };
}

// ---------- preview ----------
let busy = false, again = false, timer = 0;
function changed(redraw = false) {
  dirty = true; memory.set("draft", { design, saved });
  if (redraw) drawPanel();
  clearTimeout(timer); timer = setTimeout(refresh, 70);
}
async function refresh() {
  if (busy) { again = true; return; }
  busy = true;
  const before = shown?.rot;
  try { shown = await api("preview", design); drawStage(); notes(); if (before !== undefined && before !== shown.rot) drawPanel(); }
  catch (e) { shown = null; notes(e.message); }
  busy = false;
  if (again) { again = false; refresh(); }
}

const STOCK = { white: "#ffffff", clear: "#dbe7e9", yellow: "#ffd94f", blue: "#8cc4ee", peach: "#ffcfae", lavender: "#d5c6f2", black: "#1b1b1f", red: "#e8574f",
  green: "#6cc489", silver: "#c3c8cc", gold: "#d5b04c", orange: "#ff9b3d", "fluorescent green": "#8dff4f", "fluorescent red": "#ff6a5c" };

function drawStage() {
  const p = shown, mat = $("mat"), piece = $("piece");
  const W = mat.clientWidth || 360, H = mat.clientHeight || 240, pad = p.pad;
  px = Math.min((W - 32) / (p.w + 2 * pad), (H - 32) / (p.h + 2 * pad), 16 * MM / p.dpi);     // screen pixels per printer dot
  piece.style.width = p.w * px + "px"; piece.style.height = p.h * px + "px";
  const inch = p.dpi * px;
  mat.style.backgroundSize = inch + "px " + inch + "px";
  const art = s("svg", { viewBox: `0 0 ${p.w} ${p.h}`, width: p.w * px, height: p.h * px, "aria-hidden": "true" });
  for (const o of p.outlines) art.append(s("path", { d: o, fill: STOCK[p.colour] || "#fff" }));
  const [ax, ay, aw, ah] = p.area;
  art.append(s("rect", { x: ax, y: ay, width: aw, height: ah, fill: "none", stroke: p.ink === "white" ? "#ffffff" : "#0b84c6", "stroke-opacity": .45, "stroke-width": 1 / px, "stroke-dasharray": `${5 / px} ${4 / px}` }));
  const img = h("img", { src: p.png, alt: "Your label as it will print" });
  Object.assign(img.style, { left: -pad * px + "px", top: -pad * px + "px", width: (p.w + 2 * pad) * px + "px", height: (p.h + 2 * pad) * px + "px" });
  piece.replaceChildren(art, img, ...p.items.map(handle));
  $("sizeText").textContent = `${frac(p.mm[0])} \u00d7 ${frac(p.mm[1])} in  (${Math.round(p.mm[0])} \u00d7 ${Math.round(p.mm[1])} mm)`;
  $("scaleText").textContent = "Each square is 1 inch";
  document.querySelectorAll("[data-fits]").forEach(el => {
    const i = p.items.find(i => i.item === +el.dataset.fits && i.panel === (design.same ? 0 : panel));
    el.textContent = i ? `${Math.round(i.pt)} pt` : "";
  });
}

function handle(i) {
  const it = design.panels[i.panel]?.items[i.item];
  if (!it) return "";
  const b = h("button", { type: "button", cls: "grab" + (i.item === chosen && (design.same || i.panel === panel) ? " on" : ""), "aria-label": (it.type === "code" ? "Code" : "Text") + ". Drag it, or use the arrow keys, to move it." });
  const g = 5, [x, y, w, hh] = i.box;
  Object.assign(b.style, { left: x * px - g + "px", top: y * px - g + "px", width: w * px + 2 * g + "px", height: hh * px + 2 * g + "px" });
  const mm = MM / shown.dpi / px;
  let start = null;
  const select = () => { if (chosen !== i.item || (!design.same && panel !== i.panel)) { chosen = i.item; if (!design.same) panel = i.panel; drawPanel(); } };
  b.addEventListener("pointerdown", e => { start = { x: e.clientX, y: e.clientY, dx: it.dx, dy: it.dy, moved: false }; try { b.setPointerCapture(e.pointerId); } catch { /* fine */ } });
  b.addEventListener("pointermove", e => {
    if (!start) return;
    const ox = e.clientX - start.x, oy = e.clientY - start.y;
    if (!start.moved && Math.hypot(ox, oy) < 5) return;
    start.moved = true; b.style.transform = `translate(${ox}px,${oy}px)`; b.classList.add("on");
    it.dx = +(start.dx + ox * mm).toFixed(2); it.dy = +(start.dy + oy * mm).toFixed(2);
  });
  const drop = () => { if (!start) return; const m = start.moved; start = null; chosen = i.item; if (!design.same) panel = i.panel; drawPanel(); if (m) changed(); else drawStage(); };
  b.addEventListener("pointerup", drop); b.addEventListener("pointercancel", drop);
  b.addEventListener("keydown", e => {
    const d = { ArrowLeft: [-.5, 0], ArrowRight: [.5, 0], ArrowUp: [0, -.5], ArrowDown: [0, .5] }[e.key];
    if (!d) return;
    e.preventDefault(); select(); it.dx = +(it.dx + d[0]).toFixed(2); it.dy = +(it.dy + d[1]).toFixed(2); changed();
  });
  return b;
}

function notes(error) {
  const out = [];
  if (error) out.push(h("p", { cls: "bad" }, error));
  else for (const p of shown.problems) {
    if (p.kind === "data" && !cur().items[p.item]?.data) continue;                 // an empty code box isn't a mistake yet
    out.push(h("p", { cls: p.kind === "fit" || p.stop ? "bad" : "" }, p.text));
  }
  $("notes").replaceChildren(...out.slice(0, 3));
  $("printBtn").disabled = $("practiceBtn").disabled = !!error || !shown || shown.empty;
}

// ---------- the design panel ----------
const seg = (label, options, value, pick) => h("div", { cls: "seg", role: "group", "aria-label": label },
  options.map(([v, t, aria]) => h("button", { type: "button", "aria-pressed": String(v === value), "aria-label": aria, onclick: () => pick(v) }, t)));

function thumb(e) {
  const box = h("span", { cls: "thumb" });
  if (!e) return box;
  let W = e.page[0], H = e.page[1] || 200, shapes = e.outline || (e.zones || [{ r: [0, 0, W, H] }]).map(z => z.c ? { t: "circle", c: z.c, r: z.r } : { t: "rect", r: z.r });
  if (e.continuous) { H = 260; shapes = [{ t: "rect", r: [0, 0, W, H], square: true }]; }
  const turn = H > W * 1.05, fill = STOCK[e.colour] || "#fff";
  const g = s("g", turn ? { transform: `translate(0 ${W}) rotate(-90)` } : {});
  for (const o of shapes) g.append(o.t === "circle" ? s("circle", { cx: o.c[0], cy: o.c[1], r: o.r, fill }) : o.t === "poly" ? s("path", { d: "M" + o.p.map(p => p.join(" ")).join("L") + "Z", fill })
    : s("rect", { x: o.r[0], y: o.r[1], width: o.r[2], height: o.r[3], rx: e.kind === "tape" || o.square ? 0 : 5, fill }));
  const art = s("svg", { viewBox: turn ? `0 0 ${H} ${W}` : `0 0 ${W} ${H}`, width: "100%", height: "100%", "aria-hidden": "true" }, g);
  if (e.kind === "tape") art.append(s("text", { x: 100, y: W * .73, "text-anchor": "middle", "font-size": W * .68, "font-weight": 700, fill: { black: "#16161a", white: "#fff", blue: "#1c3faa", red: "#c81e24" }[e.ink] }, document.createTextNode(e.mm + " mm")));
  box.append(art); return box;
}
const thumbFor = m => {
  if (!m.custom) return thumb(entry(m));
  const c = m.custom, w = c.w_mm / MM * 72, hh = c.shape === "rect" ? c.h_mm / MM * 72 : w;
  return thumb({ page: [w, hh], colour: "white", continuous: c.shape === "continuous", zones: c.shape === "round" ? [{ c: [w / 2, w / 2], r: w / 2 }] : null });
};

function drawPanel() {
  const m = design.media, n = mediaName(m), e = entry(m);
  $("mediaCard").replaceChildren(h("button", { type: "button", cls: "card media", onclick: openPicker }, thumbFor(m), h("span", {}, h("b", {}, n.name), h("small", {}, n.size)), h("span", { cls: "chg" }, "Change")));

  // how the label is turned, and how long the piece is
  const wide = shown ? shown.rot % 180 === 90 : true, tall = shown ? shown.h > shown.w : false;
  const row = h("div", { cls: "row" },
    h("button", { type: "button", onclick: () => { design.rot = (((design.rot ?? shown?.rot ?? 90) + 90) % 360); changed(); } }, "Turn \u21bb"));
  if (lengthy(m)) {
    const auto = !m.length_mm, min = isTape(m) ? 40 : 35;
    row.append(seg("Length", [[true, "Length: auto"], [false, "Set"]], auto, v => { m.length_mm = v ? null : Math.max(min, Math.round((shown ? shown.mm[wide ? 0 : 1] : 90))); changed(true); }));
    if (!auto) row.append(h("label", { cls: "row grow" }, h("input", { type: "number", inputmode: "decimal", step: ".25", min: (min / MM).toFixed(2), value: +(m.length_mm / MM).toFixed(2), "aria-label": "Length in inches", style: "width:96px",
      oninput: ev => { const v = +ev.target.value * MM; if (v > 0) { m.length_mm = +v.toFixed(1); changed(); } } }), "inches"));
  }
  const vs = [["top", "Top"], ["middle", "Middle"], ["bottom", "Bottom"]];
  if (!(lengthy(m) && !tall)) row.append(seg("Up and down", vs, cur().valign, v => { cur().valign = v; changed(true); }));
  $("layoutRow").replaceChildren(row, isTape(m) ? h("p", { cls: "hint", style: "margin-top:8px" }, "The printer leaves about 3/8 inch blank at each end of every tape label.") : "",
    e?.note ? h("p", { cls: "hint", style: "margin-top:8px" }, e.note) : "");

  // labels with more than one part
  const parts = e?.zones || [];
  if (parts.length > 1) {
    const z = h("div", { cls: "row" }, seg("Parts", [[true, "Same on all " + parts.length], [false, "Different"]], design.same, v => {
      design.same = v; panel = 0; chosen = 0;
      if (!v) for (let i = 1; i < parts.length; i++) design.panels[i] ||= { valign: "middle", items: [textItem("")] };
      changed(true); }));
    const go = v => { panel = v; chosen = 0; drawPanel(); if (shown) drawStage(); };
    if (!design.same) z.append(parts.length < 3 ? seg("Which part", parts.map((p, i) => [i, p.name]), panel, go)
      : h("select", { cls: "grow", "aria-label": "Which part", onchange: ev => go(+ev.target.value) }, parts.map((p, i) => h("option", { value: i, selected: i === panel }, p.name))));
    if (e.estimated) z.append(h("p", { cls: "hint" }, "Dymo doesn't publish exactly where the parts sit, so check a first print."));
    $("zones").replaceChildren(z);
  } else { $("zones").replaceChildren(); design.same = true; }

  $("items").replaceChildren(...cur().items.map(itemCard));
  if (shown) document.querySelectorAll("[data-fits]").forEach(el => { const i = shown.items.find(i => i.item === +el.dataset.fits && i.panel === (design.same ? 0 : panel)); el.textContent = i ? `${Math.round(i.pt)} pt` : ""; });
}

function itemCard(it, n) {
  const items = cur().items, set = (k, v, redraw) => { it[k] = v; changed(redraw); };
  const head = h("header", {}, h("h2", {}, it.type === "code" ? cat.codes[it.kind] || "Code" : items.filter(i => i.type === "text").length > 1 ? "Text " + (items.slice(0, n + 1).filter(i => i.type === "text").length) : "Text"),
    (it.dx || it.dy) ? h("button", { type: "button", onclick: () => { it.dx = it.dy = 0; changed(true); } }, "Put back") : null,
    n ? h("button", { type: "button", onclick: () => { [items[n - 1], items[n]] = [items[n], items[n - 1]]; chosen = n - 1; changed(true); } }, "Move up") : null,
    items.length > 1 ? h("button", { type: "button", "aria-label": "Remove", onclick: () => { items.splice(n, 1); chosen = 0; changed(true); } }, "Remove") : null);
  const card = h("div", { cls: "card item" + (n === chosen && items.length > 1 ? " on" : "") }, head);
  card.addEventListener("focusin", () => { if (chosen !== n) { chosen = n; document.querySelectorAll(".item").forEach((c, i) => c.classList.toggle("on", i === n && items.length > 1)); if (shown) drawStage(); } });

  if (it.type === "code") {
    const kinds = Object.entries(cat.codes);
    card.append(h("input", { value: it.data, placeholder: it.kind === "qr" ? "Web address or any text" : "What the barcode holds", "aria-label": "What the code holds", autocapitalize: "off", autocorrect: "off", spellcheck: "false", oninput: e => set("data", e.target.value) }),
      h("div", { cls: "row" },
        h("select", { cls: "grow", "aria-label": "Kind of code", onchange: e => set("kind", e.target.value, true) }, kinds.map(([k, t]) => h("option", { value: k, selected: k === it.kind }, t))),
        h("select", { cls: "grow", "aria-label": "Where it goes", onchange: e => set("pos", e.target.value) }, [["left", "Left of the text"], ["right", "Right of the text"], ["top", "Above the text"], ["bottom", "Below the text"]].map(([k, t]) => h("option", { value: k, selected: k === it.pos }, t)))),
      h("label", { cls: "row" }, "Size", h("input", { cls: "grow", type: "range", min: 20, max: 100, step: 5, value: it.size, oninput: e => set("size", +e.target.value) })),
      it.kind === "qr" ? "" : h("label", { cls: "check" }, h("input", { type: "checkbox", checked: it.show, onchange: e => set("show", e.target.checked) }), "Print the numbers under the bars"));
    return card;
  }

  const lines = Math.min(6, Math.max(2, it.text.split("\n").length));
  const f = cat.fonts[it.font] || { bold: true, italic: true };
  const sizes = it.size === "fit"
    ? [items.filter(i => i.type === "text" && i.size === "fit").length < 2 ? "" : seg("Text size", [[.6, "Small"], [1, "Normal"], [1.6, "Big"]], it.rel, v => set("rel", v, true)), h("span", { cls: "hint", "data-fits": n })]
    : [h("button", { type: "button", "aria-label": "Smaller", onclick: () => set("size", Math.max(4, it.size - 1), true) }, "\u2212"),
       h("input", { type: "number", inputmode: "decimal", min: 4, max: 500, value: it.size, "aria-label": "Text size in points", style: "width:76px", oninput: e => { const v = +e.target.value; if (v >= 3 && v <= 600) set("size", v); } }), "pt",
       h("button", { type: "button", "aria-label": "Bigger", onclick: () => set("size", Math.min(500, it.size + 1), true) }, "+")];
  card.append(
    h("textarea", { rows: lines, value: it.text, placeholder: "Type here", "aria-label": "Text", oninput: e => { e.target.rows = Math.min(6, Math.max(2, e.target.value.split("\n").length)); set("text", e.target.value); } }),
    h("div", { cls: "row" },
      h("select", { cls: "grow", "aria-label": "Typeface", onchange: e => set("font", e.target.value, true) }, Object.keys(cat.fonts).map(k => h("option", { value: k, selected: k === it.font }, k))),
      h("button", { type: "button", cls: "tog", "aria-pressed": String(it.bold && f.bold), "aria-label": "Bold", disabled: !f.bold, onclick: () => set("bold", !it.bold, true) }, h("b", {}, "B")),
      h("button", { type: "button", cls: "tog", "aria-pressed": String(it.italic && f.italic), "aria-label": "Italic", disabled: !f.italic, onclick: () => set("italic", !it.italic, true) }, h("i", {}, "I"))),
    h("div", { cls: "row" }, seg("Line up", [["left", "Left"], ["center", "Center"], ["right", "Right"]], it.align, v => set("align", v, true))),
    h("div", { cls: "row" }, seg("How to size the text", [[true, "Fit"], [false, "Set size"]], it.size === "fit", v => {
      if (v) it.rel = 1;
      const i = shown?.items.find(i => i.item === n && i.panel === (design.same ? 0 : panel)); set("size", v ? "fit" : Math.max(4, Math.round(i?.pt || 12)), true); }), sizes),
    lengthy(design.media) && !design.media.length_mm ? "" : h("label", { cls: "check" }, h("input", { type: "checkbox", checked: it.wrap, onchange: e => set("wrap", e.target.checked) }), "Break long lines to fit"));
  return card;
}

// ---------- dialogs ----------
const dlg = $("dlg");
function open(title, small, ...body) {
  dlg.className = small ? "small" : "";
  dlg.replaceChildren(h("div", { cls: "dh" }, h("h2", { id: "dlgTitle" }, title), h("button", { type: "button", onclick: () => dlg.close() }, "Close")), ...body);
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = 0;
}
const ask = (title, text, yes, no = "Cancel") => new Promise(done => {
  let answer = false;
  open(title, true, h("div", { cls: "db" }, h("p", {}, text), h("div", { cls: "end" }, h("button", { type: "button", onclick: () => dlg.close() }, no), h("button", { type: "button", cls: "go", onclick: () => { answer = true; dlg.close(); } }, yes))));
  dlg.addEventListener("close", () => done(answer), { once: true });
});

function setMedia(m) {
  const wasTape = isTape(design.media);
  design.media = m; if (wasTape !== isTape(m)) design.rot = null;
  design.rot = null; panel = 0; chosen = 0;
  if ((entry(m)?.zones?.length || 1) < 2) design.same = true;
  for (const p of design.panels) for (const i of p.items) i.dx = i.dy = 0;
  if (dlg.open) dlg.close();
  changed(true); refresh().then(drawPanel);
}

let tab = "label", width = 0;
function openPicker() {
  tab = design.media.custom ? "custom" : isTape(design.media) ? "tape" : "label";
  const q = h("input", { type: "search", placeholder: "Search by number, name or size", "aria-label": "Search labels", oninput: () => fill() });
  const tabs = h("div", {}), widths = h("div", {}), list = h("div", { cls: "db" });
  const card = e => h("button", { type: "button", cls: "pick", "aria-current": String(!design.media.custom && design.media.id === e.id), onclick: () => setMedia({ id: e.id }) }, thumb(e),
    h("span", {}, h("b", {}, e.name), h("small", {}, e.kind === "tape" ? e.id + (e.type !== "Standard" ? ", " + e.type.toLowerCase() : "") : e.id.replace(/[TS]$/, "")), h("small", {}, e.kind === "tape" ? e.mm + " mm wide" : pretty(e.size)),
      e.caution ? h("small", { cls: "cau" }, "Dymo advises against it for this printer") : ""));
  const fill = () => {
    tabs.replaceChildren(seg("Kind", [["label", "Labels"], ["tape", "D1 tape"], ["custom", "Custom size"]], tab, v => { tab = v; fill(); }));
    q.hidden = tab === "custom"; widths.replaceChildren();
    if (tab === "custom") { list.replaceChildren(customForm()); return; }
    if (tab === "tape") widths.replaceChildren(seg("Tape width", [[0, "All"], [6, "6 mm", "6 millimetres, a quarter inch"], [9, "9"], [12, "12"], [19, "19"], [24, "24"]], width, v => { width = v; fill(); }));
    const norm = t => t.toLowerCase().replace(/\u00d7/g, "x").replace(/["\u201d]|\bin(ch(es)?)?\b/g, " ").replace(/\s+/g, " ").trim();
    const words = norm(q.value).split(" ").filter(w => w && w !== "x");
    const hit = e => words.every(w => norm([e.id, e.name, e.group, e.size || e.mm + " mm", e.type || "", e.colour, ...e.alt].join(" ")).includes(w));
    const all = (tab === "tape" ? cat.tapes : cat.labels).filter(e => hit(e) && (tab !== "tape" || !width || e.mm === width));
    const groups = new Map(); for (const e of all) groups.set(e.group, [...(groups.get(e.group) || []), e]);
    const last = status?.settings.loaded[tab], top = last && !words.length && byId[last.id] && (tab !== "tape" || !width) ? [byId[last.id]] : [];
    list.replaceChildren(...(top.length ? [h("div", { cls: "group" }, h("h3", {}, "Printed last"), h("div", { cls: "grid" }, top.map(card)))] : []),
      ...[...groups].map(([g, es]) => h("div", { cls: "group" }, h("h3", {}, g + (tab === "tape" ? ` (${{ 6: "1/4", 9: "3/8", 12: "1/2", 19: "3/4", 24: "1" }[es[0].mm]} inch)` : "")), h("div", { cls: "grid" }, es.map(card)))),
      all.length ? "" : h("p", {}, "Nothing matches. You can add it under Custom size."));
  };
  fill();
  open("Choose a label or tape", false, h("div", { cls: "find" }, tabs, q, widths), list);
}

function customForm() {
  let unit = memory.get("unit") || "in";
  const c = { shape: "rect", w_mm: 50.8, h_mm: 76.2, ...(design.media.custom || {}) };
  const wrap = h("div", { cls: "db", style: "padding:0" });
  const draw = () => {
    const show = v => unit === "in" ? +(v / MM).toFixed(3) : +v.toFixed(1), err = h("p", { cls: "err", role: "alert" });
    const field = (label, k) => h("label", { cls: "f" }, label, h("input", { type: "number", inputmode: "decimal", step: "any", min: 0, value: show(c[k]), oninput: e => { c[k] = unit === "in" ? +e.target.value * MM : +e.target.value; } }));
    wrap.replaceChildren(h("p", { cls: "hint" }, "Measure one label with a ruler. The printer takes rolls up to 2-7/16 inches wide and prints up to 2-1/4 inches of that."),
      h("div", { cls: "row" }, seg("Shape", [["rect", "Rectangle"], ["round", "Round"], ["continuous", "Long roll"]], c.shape, v => { c.shape = v; draw(); }), seg("Unit", [["in", "Inches"], ["mm", "mm"]], unit, v => { unit = v; memory.set("unit", v); draw(); })),
      h("div", { cls: "two" }, field(c.shape === "round" ? "Across" : "Width across the roll", "w_mm"), c.shape === "rect" ? field("Length along the roll", "h_mm") : ""), err,
      h("div", { cls: "end" }, h("button", { type: "button", cls: "go", onclick: async () => {
        const m = { custom: { shape: c.shape, w_mm: +(+c.w_mm).toFixed(2), h_mm: +(+c.h_mm).toFixed(2) } };
        try { await api("preview", { ...fresh(m) }); setMedia(m); } catch (e) { err.textContent = e.message; } } }, "Use this size")));
  };
  draw(); return wrap;
}

async function openSaved() {
  const list = h("div", { cls: "db" }, h("p", {}, "Loading."));
  open("Saved labels", false, list);
  const fill = async () => {
    let all; try { all = await api("designs"); } catch (e) { list.replaceChildren(h("p", { cls: "err" }, e.message)); return; }
    list.replaceChildren(...(all.length ? all.map(d => {
      const n = mediaName(d.design.media);
      const row = h("div", { cls: "card saved" }, thumbFor2(d.design.media), h("button", { type: "button", cls: "nm", onclick: () => { load(d); dlg.close(); } }, h("b", {}, d.name), h("small", {}, `${n.name}, ${n.size}`)));
      const del = h("button", { type: "button", onclick: () => { del.replaceWith(h("button", { type: "button", cls: "go", onclick: async () => { try { await api("delete", { id: d.id }); if (saved?.id === d.id) saved = null; } catch (e) { toast(e.message); } fill(); } }, "Really delete")); } }, "Delete");
      row.append(del); return row;
    }) : [h("p", {}, "Nothing saved yet. Press Save under a label to keep it here, on every device in the house.")]));
  };
  fill();
}
const thumbFor2 = m => { const t = thumbFor(m); t.style.cssText = "width:84px;height:54px;flex:none"; return t; };

function load(d) {
  design = { ...fresh(), ...clone(d.design) }; saved = d.id ? { id: d.id, name: d.name } : null; panel = chosen = 0;
  for (const p of design.panels) p.items = p.items.map(i => ({ ...(i.type === "code" ? codeItem(i.kind) : textItem()), ...i }));
  drawPanel(); refresh().then(drawPanel); changed(); dirty = false;
}

function openSave() {
  const first = cur().items.find(i => i.text?.trim() || i.data)?.text?.split("\n").find(l => l.trim()) || "";
  const name = h("input", { value: saved?.name || first.slice(0, 60), "aria-label": "Name", maxlength: 80 }), err = h("p", { cls: "err", role: "alert" });
  const go = async copy => { try { const d = await api("save", { name: name.value, design, id: copy ? undefined : saved?.id }); saved = { id: d.id, name: d.name }; dirty = false; memory.set("draft", { design, saved }); dlg.close(); toast(`Saved \u201c${d.name}\u201d.`); } catch (e) { err.textContent = e.message; } };
  open("Save this label", true, h("form", { cls: "db", onsubmit: e => { e.preventDefault(); go(false); } }, h("label", { cls: "f" }, "Name", name), err,
    h("div", { cls: "end" }, saved ? h("button", { type: "button", onclick: () => go(true) }, "Save as a new one") : "", h("button", { type: "submit", cls: "go" }, saved ? "Save changes" : "Save"))));
  name.select();
}

async function openSettings() {
  await poll(); if (!status) return toast("Can't reach the label server.");
  const st = status.settings, err = h("p", { cls: "err", role: "alert" });
  const put = async b => { try { status = await api("settings", b); showState(); err.textContent = ""; } catch (e) { err.textContent = e.message; } };
  const queue = (kind, label) => h("label", { cls: "f" }, label, h("select", { onchange: e => put({ ["queue_" + kind]: e.target.value }) },
    [["auto", "Find the Dymo by itself" + (st["queue_" + kind] === "auto" && status.printers[kind].queue ? ` (${status.printers[kind].queue})` : "")], ...status.queues.map(q => [q.name, `${q.name}${q.model ? ", " + q.model : ""}`]), ["simulator", "Practice printer (prints nothing)"]]
      .map(([v, t]) => h("option", { value: v, selected: v === st["queue_" + kind] }, t))), h("span", { cls: "hint" }, status.printers[kind].text));
  const nudge = (kind, label) => h("div", { cls: "f" }, label, h("div", { cls: "two" }, ["Right", "Along the roll"].map((t, i) => h("label", { cls: "f hint" }, t + " (mm)", h("input", { type: "number", step: ".25", min: -10, max: 10, value: st["nudge_" + kind][i],
    onchange: e => { const v = [...status.settings["nudge_" + kind]]; v[i] = Math.max(-10, Math.min(10, +e.target.value || 0)); put({ ["nudge_" + kind]: v }); } })))));
  const file = h("input", { type: "file", accept: ".json,application/json", hidden: true, onchange: async e => {
    try { const r = await api("restore", JSON.parse(await e.target.files[0].text())); toast(r.restored === 1 ? "1 label restored." : r.restored + " labels restored."); } catch (x) { err.textContent = x.status ? x.message : "That file isn't a Label Printer backup."; } } });
  open("Settings", false, h("div", { cls: "db" }, err,
    h("div", { cls: "card db" }, queue("label", "Labels go to"), queue("tape", "Tape goes to")),
    h("div", { cls: "card db" }, h("label", { cls: "f" }, "How dark labels print", h("select", { onchange: e => put({ density: e.target.value }) }, [["Light", "Light"], ["Medium", "Medium"], ["Normal", "Normal"], ["Dark", "Dark"]].map(([v, t]) => h("option", { value: v, selected: v === st.density }, t)))),
      h("p", { cls: "hint" }, "If prints land off center, shift them here. Use a minus sign to go the other way."), nudge("label", "Shift labels"), nudge("tape", "Shift tape")),
    h("div", { cls: "card db" }, h("p", {}, "Saved labels are kept on this computer." + (status.mirror ? " A copy goes to the backup folder each time you save." : "")),
      status.mirror_problem ? h("p", { cls: "err" }, status.mirror_problem) : "",
      h("div", { cls: "row" }, h("a", { href: "/api/backup", download: "label-printer-backup.json" }, "Download a backup"), h("button", { type: "button", onclick: () => file.click() }, "Restore a backup"), file)),
    h("p", { cls: "hint" }, "Label Printer " + status.version)));
}

// ---------- printing ----------
let toastTimer = 0;
function toast(text, action) {
  clearTimeout(toastTimer);
  $("toast").replaceChildren(h("span", {}, text), action ? h("button", { type: "button", onclick: action[1] }, action[0]) : "");
  $("toast").hidden = false; if (!action) toastTimer = setTimeout(() => { $("toast").hidden = true; }, 6000);
}
const copies = () => Math.max(1, Math.min(99, Math.round(+$("copies").value) || 1));

async function doPrint(practice) {
  const kind = isTape(design.media) ? "tape" : "label", side = status?.printers[kind];
  clearTimeout(timer); await refresh();
  if (!shown || shown.empty) return;
  let anyway = false;
  if (!shown.fits) { if (!await ask("This doesn't fit", "The red part won't print.", "Print anyway", "Go back")) return; anyway = true; }
  if (!practice && side?.queue && side.queue !== "simulator") {
    const last = status.settings.loaded[kind], n = mediaName(design.media);
    if (!last || JSON.stringify([last.id, last.custom]) !== JSON.stringify([design.media.id, design.media.custom]))
      if (!await ask(kind === "tape" ? "Is this tape in the printer?" : "Is this roll in the printer?", `${n.name}, ${n.size}. ${last ? `The last print was on ${mediaName(last).name}, ${mediaName(last).size}. ` : ""}The printer can't tell by itself.`, "Yes, print")) return;
  }
  try {
    const r = await api("print", { design, copies: copies(), practice, anyway });
    if (r.practice) return showPractice(r);
    toast("Printing."); follow(r.job, 0); poll();
  } catch (e) { toast(e.message); }
}
function showPractice(r) {
  open("Practice print", true, h("div", { cls: "db" }, h("p", {}, r.pieces === 1 ? "1 label would come out." : `${r.pieces} labels would come out, each like this one.`),
    h("img", { cls: "simpic", src: "/api/sim.png?id=" + r.job, alt: "What the print head would burn" }), h("p", { cls: "hint" }, r.note + " Nothing was printed.")));
}
async function follow(job, n) {
  if (!job) return;
  await new Promise(r => setTimeout(r, n < 5 ? 1000 : 3000));
  let j; try { j = await api("job?id=" + encodeURIComponent(job)); } catch { return; }
  if (j.state === "waiting" && n < 200) {
    if (j.trouble) toast(j.text, ["Cancel print", async () => { await api("cancel", { id: job }).catch(() => {}); toast("Canceled."); n = 999; }]);
    return follow(job, n + 1);
  }
  if (j.state !== "waiting") toast(j.text);
  poll();
}
async function poll() { try { status = await api("status"); } catch { status = null; } showState(); }
function showState() {
  const b = $("printerState"), t = b.lastElementChild;
  if (!status) { b.className = "state no"; t.textContent = "Can't reach the label server"; return; }
  const p = status.printers[design && isTape(design.media) ? "tape" : "label"];
  b.className = "state " + (p.ok ? "ok" : "no");
  t.textContent = p.queue === "simulator" ? "Practice printer" : p.queue ? (p.ok ? "Dymo ready" : p.text) : "No Dymo set up yet";
}

// ---------- start ----------
$("newBtn").onclick = async () => {
  const has = design.panels.some(p => p.items.some(i => i.text?.trim() || i.data));
  if (dirty && has && !await ask("Start a new label?", "This one hasn't been saved.", "Start new")) return;
  load({ design: fresh(design.media) });
};
$("savedBtn").onclick = openSaved; $("settingsBtn").onclick = $("printerState").onclick = openSettings; $("saveBtn").onclick = openSave;
$("printBtn").onclick = () => doPrint(false); $("practiceBtn").onclick = () => doPrint(true);
$("less").onclick = () => { $("copies").value = Math.max(1, copies() - 1); }; $("more").onclick = () => { $("copies").value = Math.min(99, copies() + 1); };
$("copies").onchange = () => { $("copies").value = copies(); };
document.querySelectorAll("[data-add]").forEach(b => { b.onclick = () => {
  const items = cur().items; if (items.length >= 12) return toast("That's as many parts as one label takes.");
  items.push(b.dataset.add === "text" ? { ...textItem(""), rel: 1 } : codeItem(b.dataset.add)); chosen = items.length - 1; changed(true);
  $("items").lastElementChild.querySelector("textarea,input")?.focus(); }; });
addEventListener("resize", () => { if (shown) drawStage(); });
document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });

(async () => {
  design = fresh();
  try { cat = await api("catalog"); } catch (e) { notes(e.message); return; }
  for (const e of [...cat.labels, ...cat.tapes]) byId[e.id] = e;
  await poll();
  const draft = memory.get("draft");
  if (draft?.design?.panels && (draft.design.media?.custom || byId[draft.design.media?.id])) { load({ design: draft.design, ...(draft.saved || {}) }); dirty = !draft.saved; }
  else load({ design: fresh(status?.settings.loaded.label) });
  showState(); setInterval(() => { if (!document.hidden) poll(); }, 20000);
})();
