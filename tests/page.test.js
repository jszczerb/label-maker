// Runs the page's own script in jsdom against a running label server.
// jsdom is a stand-in for a browser: it runs the script and the clicks, but doesn't lay anything out.
// Usage: NODE_PATH=<folder with jsdom>/node_modules node tests/page.test.js http://localhost:8420 [folder for snapshots]
const { JSDOM, VirtualConsole } = require("jsdom"), fs = require("fs"), assert = require("assert");
const base = process.argv[2], snaps = process.argv[3];
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const html = await (await fetch(base + "/")).text(), js = await (await fetch(base + "/app.js")).text();
  const errors = [], vc = new VirtualConsole(); vc.on("jsdomError", e => errors.push(e)); vc.on("error", e => errors.push(e));
  const boot = () => {
    const dom = new JSDOM(html.replace(/<script src.*<\/script>/, ""), { url: base + "/", runScripts: "outside-only", pretendToBeVisual: true, virtualConsole: vc });
    const w = dom.window;
    w.fetch = (u, o) => fetch(new URL(u, base), o);
    Object.defineProperty(w.HTMLElement.prototype, "clientWidth", { get() { return +(process.env.MAT_W || 390); }, configurable: true });
    Object.defineProperty(w.HTMLElement.prototype, "clientHeight", { get() { return +(process.env.MAT_H || 250); }, configurable: true });
    const D = w.HTMLDialogElement.prototype;
    if (!D.showModal) { D.showModal = function () { this.open = true; }; D.close = function () { this.open = false; this.dispatchEvent(new w.Event("close")); }; }
    w.addEventListener("unhandledrejection", e => errors.push(e.reason));
    w.localStorage; if (boot.kept) w.localStorage.setItem("draft", boot.kept);
    w.eval(js); return w;
  };
  let w = boot(); await wait(500);
  let d = w.document;
  const $ = s => d.querySelector(s), $$ = s => [...d.querySelectorAll(s)];
  const btn = (t, root = d) => { const b = [...root.querySelectorAll("button")].find(b => b.textContent.trim() === t || b.getAttribute("aria-label") === t); assert(b, "no button " + t); return b; };
  const type = (el, v) => { el.value = v; el.dispatchEvent(new w.Event("input", { bubbles: true })); };
  const snap = n => { if (!snaps) return; for (const e of $$("input,textarea")) { if (e.tagName === "TEXTAREA") e.textContent = e.value; else if (e.type === "checkbox") e.toggleAttribute("checked", e.checked); else e.setAttribute("value", e.value); } fs.writeFileSync(`${snaps}/${n}.html`, d.documentElement.outerHTML); };
  const ok = m => console.log("ok  " + m);

  assert($("#printBtn").disabled); ok("nothing typed: Print is off");
  type($("textarea"), "WINTER BOOTS\nsize 10"); await wait(350);
  assert(!$("#printBtn").disabled && $("#piece img").src.startsWith("data:image/png")); ok("typing draws a live preview");
  assert.match($("#sizeText").textContent, /^4 × 2-5\/16 in/); ok("size shown: " + $("#sizeText").textContent);
  const sq = parseFloat($("#mat").style.backgroundSize), pw = parseFloat($("#piece").style.width);
  assert(Math.abs(pw / sq - 4) < .01); ok("to scale: a 4 inch label spans 4 squares");
  btn("+ QR code").click(); type($("input[aria-label='What the code holds']"), "https://example.com/boots"); await wait(350);
  assert.equal($$(".grab").length, 2); ok("QR code added next to the text"); snap("shipping");

  const g = $$(".grab")[1], ev = (t, x, y) => g.dispatchEvent(new w.MouseEvent(t, { bubbles: true, clientX: x, clientY: y }));
  ev("pointerdown", 50, 50); ev("pointermove", 50, 70); ev("pointerup", 50, 70); await wait(350);
  btn("Put back"); ok("dragging moves the text, and Put back shows"); btn("Put back").click(); await wait(300);

  btn("Set size").click(); await wait(200); type($("input[aria-label='Text size in points']"), "90"); await wait(350);
  assert.match($("#notes").textContent, /doesn't fit/); ok("too big: a clear sign shows"); snap("toobig");
  btn("Print").click(); await wait(300); assert($("#dlg").open && /won't print/.test($("#dlg").textContent)); btn("Go back", $("#dlg")).click(); ok("printing something that doesn't fit asks first");
  btn("Fit").click(); await wait(350); assert.equal($("#notes").textContent, "");

  $("#mediaCard button").click(); await wait(50); const n1 = $$(".pick").length; snap("picker");
  const find = v => { type($("input[type=search]"), v); return $$(".pick").map(p => p.textContent); };
  assert.equal(find("30332").length, 1); assert(find('1 x 2-1/8"').some(t => /30336/.test(t))); assert(/99012/.test(find("S0722400")[0]));
  ok(`picker lists ${n1} labels and finds them by number, size or European number`);
  find(""); btn("D1 tape").click(); assert.equal($$(".pick").length, 56); snap("tapes"); btn("12").click(); $$(".pick").find(p => /45018/.test(p.textContent)).click(); await wait(500);
  assert.match($("#sizeText").textContent, /× 1\/2 in/); assert.match($("#mediaCard").textContent, /12 mm D1 tape, 45018/); ok("switched to yellow tape: " + $("#sizeText").textContent);
  $$(".item")[1].querySelector("[aria-label=Remove]").click(); type($("textarea"), "WATER SHUTOFF"); await wait(400); snap("tape");

  btn("One more copy").click(); btn("Practice").click(); await wait(900);
  assert.match($("#dlg").textContent, /2 labels would come out/); const pic = await fetch(new URL($(".simpic").getAttribute("src"), base)); assert(pic.ok); snap("practice"); btn("Close").click(); ok("practice print: 2 copies, picture read back through the driver");

  $("#mediaCard button").click(); btn("Custom size").click(); btn("Round").click(); type($("#dlg input[type=number]"), "9"); btn("Use this size").click(); await wait(300);
  assert.match($("#dlg .err").textContent, /between 10 and 62/); ok("a size the printer can't take is refused in words");
  type($("#dlg input[type=number]"), "2"); btn("Use this size").click(); await wait(500); assert.match($("#mediaCard").textContent, /2 in round/); type($("textarea"), "Strawberry\nJam\n2026"); await wait(400); snap("round"); ok("custom round label");
  $("#mediaCard button").click(); btn("Labels").click(); find("30299"); $(".pick").click(); await wait(500); type($("textarea"), "$45");
  btn("Different").click(); await wait(300); { const s = $("select[aria-label='Which part']"); s.value = "1"; s.dispatchEvent(new w.Event("change", { bubbles: true })); } type($("textarea"), "14K"); await wait(350); assert.equal($$(".grab").length, 2); ok("two-ended jewelry tag holds different text at each end"); snap("jewelry");

  btn("Save").click(); type($("#dlg input"), "Ring tag"); $("#dlg form").dispatchEvent(new w.Event("submit", { cancelable: true, bubbles: true })); await wait(400); assert.match($("#toast").textContent, /Saved/);
  boot.kept = w.localStorage.getItem("draft"); w.close(); w = boot(); await wait(600); d = w.document;
  assert.match($("#mediaCard").textContent, /30299/); ok("closing and reopening the page keeps what you were working on");
  btn("Saved").click(); await wait(300); assert.match($("#dlg").textContent, /Ring tag/); snap("saved"); $(".saved .nm").click(); await wait(400); assert.match($("#mediaCard").textContent, /30299/); ok("saved label opens");
  btn("Saved").click(); await wait(300); btn("Delete").click(); btn("Really delete").click(); await wait(300); assert.match($("#dlg").textContent, /Nothing saved yet/); ok("deleted");
  btn("Close").click(); btn("Settings").click(); await wait(400); assert.match($("#dlg").textContent, /Practice printer/); snap("settings"); ok("settings open");
  assert.deepEqual(errors, []); ok("no script errors"); w.close(); process.exit(0);
})().catch(e => { console.error("FAILED", e); process.exit(1); });
