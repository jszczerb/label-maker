"""Run with: python3 -m unittest discover -s tests   (from the project folder)

The driver tests need Ubuntu's printer-driver-dymo; the scan tests need zbar-tools.
Set LABEL_TEST_PRN to a folder where CUPS queues Dymo_Label and Dymo_Tape write
label.prn and tape.prn to also test printing through CUPS itself.
"""
import base64, io, json, os, random, shutil, subprocess, sys, tempfile, threading, time, unittest, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageChops
from labelprinter import codes, fonts, layout, media, printing, raster, server, simulator
from labelprinter.store import Store

T = lambda text, **k: dict(type="text", text=text, **k)
C = lambda kind, data, **k: dict(type="code", kind=kind, data=data, **k)
def D(id, *items, **k):
    m = k.pop("m", None) or {"id": id}
    return dict(media=m, panels=[{"items": list(items)}], **k)
ALL = media.CATALOG["labels"] + media.CATALOG["tapes"]

def expected(r, img):
    """What should come off the print head for this label."""
    if r.media.kind == "label":
        e = Image.new("1", (672, img.height), 0); e.paste(img, (0, 0))
    else:
        e = Image.new("1", (128, r.media.h), 0); e.paste(img, ((128 - img.width) // 2, 75))
    return e
def same(a, b):
    """Equal dot for dot, ignoring blank lines the driver drops at the end of a label."""
    h = max(a.height, b.height)
    x, y = (Image.new("1", (a.width, h), 0) for _ in "ab"); x.paste(a, (0, 0)); y.paste(b, (0, 0))
    return a.width == b.width and ImageChops.logical_xor(x, y).getbbox() is None
def printing_bytes(path):
    with open(path, "rb") as f: return f.read()
def scan(img):
    big = Image.new("L", (img.width + 80, img.height + 80), 255); big.paste(0, (40, 40), img.convert("L"))
    big = big.resize((big.width * 2, big.height * 2), Image.NEAREST)
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        big.save(f.name)
        return subprocess.run(["zbarimg", "-q", "--raw", f.name], capture_output=True, text=True).stdout.strip()

class Catalog(unittest.TestCase):
    def test_everything_has_a_sane_shape(self):
        for e in ALL:
            r = layout.render(D(e["id"], T("Ab")))
            self.assertTrue(r.fits and not r.empty, e["id"])
            x, y, w, h = r.media.area
            self.assertLessEqual(w, 672 if e["kind"] == "label" else 128, e["id"])
            self.assertTrue(x >= 0 and y >= 0 and x + w <= r.media.w + 1 and y + h <= r.media.h + 1, e["id"])
    def test_custom(self):
        for m in ({"shape": "rect", "w_mm": 40, "h_mm": 60}, {"shape": "round", "w_mm": 50}, {"shape": "continuous", "w_mm": 57}, {"shape": "rect", "w_mm": 62, "h_mm": 10}, {"shape": "rect", "w_mm": 10, "h_mm": 10}, {"shape": "round", "w_mm": 10}):
            self.assertTrue(layout.render(D(None, T("Hi"), m={"custom": m})).fits, m)

class Fitting(unittest.TestCase):
    def test_too_big_is_flagged_and_nothing_red_prints(self):
        r = layout.render(D("30330", T("Way too large", size=60)))
        self.assertFalse(r.fits); self.assertEqual(r.problems[0]["kind"], "fit")
        self.assertEqual(layout.bitmap(r).size, r.media.area[2:])
    def test_fit_always_fits(self):
        rnd = random.Random(4); words = "Box Winter gjpqy ÉÅ Tools 2026 Christmas-lights Attic a I WWWWWW ... Ünder".split()
        for n in range(300):
            e = rnd.choice(ALL)
            items = [T("\n".join(" ".join(rnd.choices(words, k=rnd.randint(1, 3))) for _ in range(rnd.randint(1, 2))), font=rnd.choice(list(fonts.FAMILIES)), bold=rnd.random() < .5,
                       italic=rnd.random() < .3, rel=rnd.choice([.6, 1, 1.6]), align=rnd.choice(["left", "center", "right"]), wrap=rnd.random() < .5) for _ in range(rnd.randint(1, 2))]
            d = D(e["id"], *items, rot=rnd.choice([None, 0, 90, 180, 270])); d["panels"][0]["valign"] = rnd.choice(["top", "middle", "bottom"])
            r = layout.render(d)
            tiny = any(i["pt"] <= layout.MIN_PT + .5 for i in r.items)
            self.assertTrue(r.fits or tiny, (n, e["id"], d))
    def test_turning_keeps_every_dot(self):
        a = layout.bitmap(layout.render(D("30332", T("R7"), rot=0)))
        b = layout.bitmap(layout.render(D("30332", T("R7"), rot=180)))
        self.assertGreater(sum(a.convert("L").histogram()[1:]), 500); self.assertGreater(sum(b.convert("L").histogram()[1:]), 500)
    def test_missing_letters_are_named(self):
        r = layout.render(D("30256", T("Party \U0001F389")))
        self.assertTrue(any(p["kind"] == "missing" for p in r.problems))
    def test_different_ends(self):
        d = D("30299", T("$25")); d["same"] = False; d["panels"].append({"items": [T("14K")]})
        self.assertEqual({(i["zone"], i["panel"]) for i in layout.render(d).items}, {(0, 0), (1, 1)})

@unittest.skipUnless(simulator.driver_installed(), "needs printer-driver-dymo")
class Driver(unittest.TestCase):
    def check(self, design, copies=1, nudge=(0, 0)):
        r = layout.render(design); img = layout.bitmap(r, nudge); md = r.media
        data = simulator.run_driver(raster.document(img, md, copies), md.kind, " ".join(f"{k}={v}" for k, v in printing.options(md, "Normal").items()))
        pages = simulator.read(md.kind, data)
        self.assertEqual(len(pages), copies)
        for p in pages: self.assertTrue(same(p["image"], expected(r, img)), design)
        return r, pages
    def test_every_label_and_tape_dot_for_dot(self):
        for e in ALL:
            r, pages = self.check(D(e["id"], T("Test gjÉ\n" + e["id"]), C("qr", e["id"])), 2)
            if e["kind"] == "tape":
                self.assertEqual(pages[0]["heat"], e["heat"]); self.assertEqual(pages[0]["image"].height, r.media.h)
            elif e.get("continuous"): self.assertEqual(pages[0]["length"], 0xFFFF)
            else: self.assertLessEqual(abs(pages[0]["length"] - r.media.h), 3, e["id"])
    def test_nudge(self):
        a, b = (layout.bitmap(layout.render(D("30256", T("X"))), n).getbbox() for n in ((0, 0), (1, 2)))
        self.assertEqual((b[0] - a[0], b[1] - a[1]), (12, 24)); self.check(D("30256", T("X")), nudge=(1, 2))
    def test_shortest_tape(self):
        r, p = self.check(D("45013", T("I"))); self.assertEqual(p[0]["image"].height, 75 + 133 + 75)

@unittest.skipUnless(shutil.which("zbarimg"), "needs zbar-tools")
class Scanning(unittest.TestCase):
    def test_codes_read_back(self):
        for kind, data, want in [("qr", "https://example.com/box/12?x=é", None), ("qr", "A" * 300, None), ("code128", "A3-00417", None), ("code128", "123456", None), ("code128", "1234567", None), ("code128", "ab12345678cd", None),
                                 ("code128", "x99", None), ("code128", "12", None), ("code39", "FLOUR 12", None), ("ean13", "4006381333931", None), ("ean13", "400638133393", "4006381333931"), ("upca", "036000291452", "0036000291452")]:
            r = layout.render(D("30256", C(kind, data), rot=90)); img = layout.bitmap(r).transpose(Image.Transpose.ROTATE_90)
            got = scan(img); self.assertIn(got, (want or data, (want or data).lstrip("0")), kind)
    def test_random_code128(self):
        rnd = random.Random(1)
        for _ in range(40):
            s = "".join(rnd.choice("0123456789012345678901234567890abcXYZ-/ ") for _ in range(rnd.randint(1, 16))).strip() or "1"
            img = layout.bitmap(layout.render(D("30256", C("code128", s), rot=90))).transpose(Image.Transpose.ROTATE_90); self.assertEqual(scan(img), s)
    def test_qr_on_small_tape(self):
        img = layout.bitmap(layout.render(D("45013", T("Pump"), C("qr", "PUMP 2")))).transpose(Image.Transpose.ROTATE_90); self.assertEqual(scan(img), "PUMP 2")
    def test_bad_codes_explain(self):
        for k, v in [("ean13", "123"), ("ean13", "4006381333930"), ("code39", "é"), ("code128", "é"), ("qr", ""), ("qr", "x" * 3000)]:
            r = layout.render(D("30256", C(k, v))); self.assertTrue(r.problems[0]["stop"], (k, v))

class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir, cls.mirror = tempfile.mkdtemp(), tempfile.mkdtemp()
        server.Handler.store = Store(cls.dir, cls.mirror)
        cls.srv = server.listen(0); cls.url = f"http://localhost:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def call(self, path, body=None, head=True):
        data = body if isinstance(body, bytes) else None if body is None else json.dumps(body).encode()
        q = urllib.request.Request(self.url + path, data, {"X-Label-Printer": "1"} if head else {})
        try:
            with urllib.request.urlopen(q, timeout=20) as r: return r.status, r.read()
        except urllib.error.HTTPError as e:
            with e: return e.code, e.read()
    def test_pages(self):
        for p in ("/", "/app.js", "/style.css", "/icon.svg", "/icon-192.png", "/app.webmanifest", "/api/catalog", "/api/status", "/healthz"): self.assertEqual(self.call(p)[0], 200, p)
        for p in ("/../server.py", "/%2e%2e/server.py", "/nope.js", "/catalog.json", "//etc/passwd"): self.assertEqual(self.call(p)[0], 404, p)
    def test_page_needs_nothing_from_the_internet(self):
        import re
        for p in ("/", "/app.js", "/style.css"):
            self.assertEqual([u for u in re.findall(rb"https?://[^\s\"'`)]+", self.call(p)[1]) if b"w3.org" not in u], [], p)
    def test_other_sites_cannot_print(self): self.assertEqual(self.call("/api/print", {}, head=False)[0], 403)
    def test_rubbish_is_refused_politely(self):
        good = D("30256", T("x"))
        bad = [b"", b"nope", b"[]", {}, {"media": 3}, {"media": {"id": "zzz"}, "panels": [{"items": []}]}, {**good, "panels": []}, {**good, "panels": [3]}, {**good, "panels": [{"items": [3]}]}, {**good, "panels": [{"items": [T("x", size="huge")]}]},
               {**good, "panels": [{"items": [T("x", size=float("nan"))]}]}, {**good, "panels": [{"items": [T("x", dx=1e9)]}]}, {**good, "media": {"custom": {"w_mm": 500, "h_mm": 20}}}, {**good, "media": {"custom": {"shape": "star", "w_mm": 30}}}, {"media": {"id": "45013", "length_mm": 1e9}, "panels": good["panels"]}]
        for b in bad:
            code, out = self.call("/api/preview", b); self.assertEqual(code, 400, (b, out)); self.assertIn("error", json.loads(out))
        self.assertEqual(self.call("/api/preview", {**good, "media": {"custom": 5}})[0], 400)
        self.assertEqual(self.call("/api/preview", {**good, "panels": [{"items": [T("W" * 4000, size=600)]}]})[0], 200)
    def test_nothing_or_too_big_does_not_print(self):
        self.assertEqual(self.call("/api/print", {"design": D("30256"), "practice": True})[0], 400)
        self.assertEqual(self.call("/api/print", {"design": D("30330", T("Way too large", size=60)), "practice": True})[0], 409)
        for c in (0, 100, "x"): self.assertEqual(self.call("/api/print", {"design": D("30256", T("x")), "practice": True, "copies": c})[0], 400)
    def test_practice_print(self):
        code, out = self.call("/api/print", {"design": D("30256", T("x")), "practice": True, "copies": 3}); j = json.loads(out); self.assertEqual((code, j["pieces"]), (200, 3))
        self.assertTrue(self.call("/api/sim.png?id=" + j["job"])[1].startswith(b"\x89PNG"))
    def test_save_open_delete_backup(self):
        s = json.loads(self.call("/api/save", {"name": "Büro", "design": D("30256", T("x"))})[1])
        self.assertIn("Büro", [d["name"] for d in json.loads(self.call("/api/designs")[1])])
        back = json.loads(self.call("/api/backup")[1]); copy = json.loads(printing_bytes(os.path.join(self.mirror, "label-printer-backup.json"))); self.assertEqual(copy["designs"], back["designs"])
        self.assertEqual(self.call("/api/delete", {"id": s["id"]})[0], 200); self.assertEqual(json.loads(self.call("/api/restore", back)[1])["restored"], 1)
        self.assertEqual(json.loads(self.call("/api/restore", back)[1])["restored"], 0)
        for i in ("../settings", "x", None, s["id"][:-1] + "Z"): self.assertEqual(self.call("/api/delete", {"id": i})[0], 400)
        for b in ({}, {"app": "label-printer", "designs": 4}): self.assertEqual(self.call("/api/restore", b)[0], 400)
        self.assertEqual(self.call("/api/settings", {"nudge_label": [99, 0]})[0], 400)
    def test_many_at_once(self):
        res = []
        ts = [threading.Thread(target=lambda n=n: res.append(self.call("/api/preview", D("30256", T(f"Label {n}")))[0])) for n in range(30)]
        [t.start() for t in ts]; [t.join() for t in ts]; self.assertEqual(res, [200] * 30)

PRN = os.environ.get("LABEL_TEST_PRN")
@unittest.skipUnless(PRN, "set LABEL_TEST_PRN to test through CUPS")
class ThroughCups(unittest.TestCase):
    def test_print_through_the_queue(self):
        for d, kind in ((D("30256", T("Through CUPS"), C("qr", "cups")), "label"), (D("45021", T("BREAKERS")), "tape"), (D("30854", T("Round")), "label"), (D("30270", T("Long roll")), "label")):
            r = layout.render(d); f = os.path.join(PRN, kind + ".prn"); open(f, "w").close()
            j = printing.send(r, 2, "Dymo_" + kind.capitalize(), {})
            for _ in range(60):
                st = printing.job_state(j["job"])
                if st["state"] != "waiting": break
                time.sleep(.25)
            self.assertEqual(st["state"], "done", st)
            pages = simulator.read(kind, printing_bytes(f)); self.assertEqual(len(pages), 2)
            for p in pages: self.assertTrue(same(p["image"], expected(r, layout.bitmap(r))))
            if kind == "tape": self.assertEqual(pages[0]["heat"], 10)

if __name__ == "__main__": unittest.main()
