"""Draws a design. The same drawing makes the preview and the print.

"Reading" coordinates are the label turned so the text is upright. The finished
bitmap is turned to "device" coordinates (see media.py) only at the very end.
"""
import base64, functools, io, math
from PIL import Image, ImageChops, ImageDraw
from . import codes, fonts, media
from .media import MM, BadDesign, num

MIN_PT = 4.5
INKS = {"black": (22, 22, 26), "white": (255, 255, 255), "blue": (28, 63, 170), "red": (200, 30, 36)}
LOST = (232, 38, 60)


# ---------- turning ----------
def turned_size(w, h, rot):
    return (w, h) if rot % 180 == 0 else (h, w)

def to_reading(x, y, w, h, rot):
    """Device point to reading point, for a device page w by h."""
    return {0: (x, y), 90: (y, w - x), 180: (w - x, h - y), 270: (h - y, x)}[rot]

def box_to_reading(b, w, h, rot):
    x, y, bw, bh = b
    x0, y0 = to_reading(x, y, w, h, rot)
    x1, y1 = to_reading(x + bw, y + bh, w, h, rot)
    return min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)


# ---------- text ----------
@functools.lru_cache(maxsize=20000)
def _run_size(file, px, text):
    f = fonts.load(file, px)
    return f.getlength(text), f.getbbox(text, anchor="ls")

@functools.lru_cache(maxsize=4000)
def _line(main, fallback, px, text):
    """(pieces [(file, x, text)], ink left, ink right, ink top above baseline, ink bottom below it, missing)"""
    pieces, x, l, r, t, b = [], 0, None, 0, 0, 0
    found, missing = fonts.runs(text, main, fallback)
    for file, s in found:
        adv, (bl, bt, br, bb) = _run_size(file, px, s)
        pieces.append((file, x, s))
        if br > bl:
            l = x + bl if l is None else min(l, x + bl)
            r, t, b = max(r, x + br), max(t, -bt), max(b, bb)
        x += adv
    return pieces, l or 0, r, t, b, tuple(missing)

def measure(item, px, maxw):
    main, fb = fonts.pick(item["font"], item["bold"], item["italic"])
    lines = []
    for raw in item["text"].split("\n"):
        if item["wrap"] and maxw:
            words, cur = raw.split(" "), ""
            for w in words:
                trial = f"{cur} {w}" if cur else w
                ln = _line(main, fb, px, trial)
                if cur and ln[2] - ln[1] > maxw:
                    lines.append(_line(main, fb, px, cur)); cur = w
                else:
                    cur = trial
            lines.append(_line(main, fb, px, cur))
        else:
            lines.append(_line(main, fb, px, raw))
    pitch = max(1, round(px * 1.16 * item["spacing"]))
    top = lines[0][3] or round(px * .7)
    h = top + pitch * (len(lines) - 1) + lines[-1][4]
    return {"lines": lines, "w": math.ceil(max(l[2] - l[1] for l in lines)), "h": math.ceil(h), "pitch": pitch, "top": top, "px": px}


# ---------- checking what came in ----------
def clean(design):
    if not isinstance(design, dict):
        raise BadDesign("That design can't be read.")
    panels = design.get("panels")
    if not isinstance(panels, list) or not panels or len(panels) > 4:
        raise BadDesign("That design can't be read.")
    out = []
    for p in panels:
        items = []
        if not isinstance(p, dict) or not isinstance(p.get("items", []), list) or len(p.get("items", [])) > 12:
            raise BadDesign("That design can't be read.")
        for it in p.get("items", []):
            if not isinstance(it, dict):
                raise BadDesign("That design can't be read.")
            c = {"dx": num(it.get("dx", 0), -1000, 1000, "Position"), "dy": num(it.get("dy", 0), -1000, 1000, "Position")}
            if it.get("type") == "code":
                kind = it.get("kind", "qr")
                if kind not in codes.KINDS:
                    raise BadDesign("That kind of code isn't known.")
                pos = it.get("pos", "left")
                c.update(type="code", kind=kind, data=str(it.get("data", ""))[:3000], pos=pos if pos in ("left", "right", "top", "bottom") else "left",
                         size=num(it.get("size", 100), 20, 100, "Code size"), show=bool(it.get("show", True)))
            else:
                size = it.get("size", "fit")
                align = it.get("align", "center")
                c.update(type="text", text=str(it.get("text", ""))[:4000].replace("\r", "").replace("\t", "  "),
                         font=it.get("font") if it.get("font") in fonts.FAMILIES else "Sans",
                         bold=bool(it.get("bold")), italic=bool(it.get("italic")), wrap=bool(it.get("wrap")),
                         align=align if align in ("left", "center", "right") else "center",
                         size="fit" if size == "fit" else num(size, 3, 600, "Text size"),
                         rel=num(it.get("rel", 1), .3, 3, "Text size"), spacing=num(it.get("spacing", 1), .7, 2.5, "Line spacing"))
            items.append(c)
        v = p.get("valign", "middle")
        out.append({"items": items, "valign": v if v in ("top", "middle", "bottom") else "middle"})
    return out


# ---------- arranging one zone ----------
def _make_code(it, aw, ah, dpi, alone, side):
    """Size a code for the space on offer. aw or ah may be None (as long as needed)."""
    share = 1 if alone else .5
    pct = it["size"] / 100
    if it["kind"] == "qr":
        m = codes.qr(it["data"]); n = len(m)
        room = [v for v in ((aw * (share if side else 1)) if aw else None, (ah * (1 if side else .62 if not alone else 1)) if ah else None) if v]
        mod = max(1, int(min(room) * pct // n))
        return {"m": m, "mod": mod, "w": n * mod, "h": n * mod, "gap": 4 * mod, "txt": None}
    row, shown = codes.bars(it["kind"], it["data"])
    n = len(row)
    fine = 2 if dpi == 180 else 3
    if aw: mod = max(1, int(aw * (share if side else 1) * pct // n))
    else: mod = max(1, round(fine * pct))
    w = n * mod
    if ah: h = int(ah * (1 if side or alone else .5) * pct)
    else: h = int(w * .4)
    if aw and ah: h = min(h, max(int(w * .6), 1))
    txt = None
    if it["show"]:
        px = max(int(MIN_PT * dpi / 72), min(int(h * .24), int(12 * dpi / 72)))
        t = {"text": shown, "font": "Sans", "bold": False, "italic": False, "wrap": False, "spacing": 1}
        while px > 6 and measure(t, px, None)["w"] > w: px -= 1
        txt = measure(t, px, None)
    return {"row": row, "mod": mod, "w": w, "h": max(h, 8), "gap": 10 * mod if side else max(4, 3 * mod), "txt": txt}


def arrange(panel, box, dpi, circle=None):
    """Place a panel's items in box (x, y, w, h); w or h may be None.

    Returns (placed items, needed w, needed h, problems).
    """
    x, y, W, H = box
    problems, placed = [], []
    texts = [(i, it) for i, it in enumerate(panel["items"]) if it["type"] == "text" and it["text"].strip()]
    codes_ = [(i, it) for i, it in enumerate(panel["items"]) if it["type"] == "code"]
    if circle and codes_:                      # a square-cornered layout needs the square inside the circle
        cx, cy, r = circle; s = r * .7071
        x, y, W, H, circle = max(x, cx - s), max(y, cy - s), min(W, 2 * s), min(H, 2 * s), None
    made = []
    rw, rh = W, H
    for n, (i, it) in enumerate(codes_):
        side = it["pos"] in ("left", "right")
        try:
            c = _make_code(it, rw, rh, dpi, not texts and len(codes_) == 1, side)
        except codes.BadCode as e:
            problems.append({"item": i, "kind": "data", "stop": True, "text": str(e)}); continue
        if c["mod"] * 25.4 / dpi < (.24 if "m" in c else .16):
            problems.append({"item": i, "kind": "thin", "stop": False,
                             "text": ("This QR code prints very fine, so phones may not read it. " if "m" in c else "These bars print very thin, so scanners may not read them. ")
                                     + "Make it bigger, or put less in it."})
        made.append((i, it, c, side))
        last = not texts and n == len(codes_) - 1
        gap = 0 if last else c["gap"]
        if side and rw is not None: rw = max(1, rw - c["w"] - gap)
        if not side and rh is not None: rh = max(1, rh - c["h"] - gap)

    # Pick the biggest size at which every "fit" text fits; fixed sizes stay as they are.
    lo = max(6, int(MIN_PT * dpi / 72))
    def build(s):
        ms = []
        for i, it in texts:
            px = max(lo, int(s * it["rel"])) if it["size"] == "fit" else max(4, round(it["size"] * dpi / 72))
            ms.append(measure(it, px, (rw * (.82 if circle else 1)) if rw else None))
        gaps = [max(2, round(.42 * min(a["px"], b["px"]))) for a, b in zip(ms, ms[1:])]
        return ms, gaps, max([m["w"] for m in ms], default=0), sum(m["h"] for m in ms) + sum(gaps)
    def ok(s):
        ms, gaps, w, h = build(s)
        if rw is not None and w > rw or rh is not None and h > rh: return False
        if circle:
            cx, cy, r = circle
            for (i, it), m, by in zip(texts, ms, _stack(ms, gaps, y, rh, h, panel["valign"])):
                for lx0, ly0, lx1, ly1 in _line_boxes(it, m, x, rw, by):
                    if any((px - cx) ** 2 + (py - cy) ** 2 > r * r for px in (lx0, lx1) for py in (ly0, ly1)): return False
        return True
    s = lo
    if any(it["size"] == "fit" for _, it in texts):
        hi = int(max(8, 2.2 * min(v for v in (rw, rh) if v is not None) / min(it["rel"] for _, it in texts)))
        hi = min(hi, int(500 * dpi / 72))
        a, b = 1, hi + 1                       # a fits (or is the smallest there is), b doesn't
        while b - a > 1:
            mid = (a + b) // 2
            if ok(mid): a = mid
            else: b = mid
        s = a
    ms, gaps, tw, th = build(s)

    side_w = sum(c["w"] + c["gap"] for _, _, c, sd in made if sd)
    side_h = max([c["h"] for _, _, c, sd in made if sd], default=0)
    row_w = max([c["w"] for _, _, c, sd in made if not sd], default=0)
    row_h = sum(c["h"] + c["gap"] for _, _, c, sd in made if not sd)
    if not texts and made:                     # no text after the last code, so no gap after it
        if made[-1][3]: side_w -= made[-1][2]["gap"]
        else: row_h -= made[-1][2]["gap"]
    need_w, need_h = side_w + max(tw, row_w), row_h + max(th, side_h)
    fw, fh = W if W is not None else need_w, H if H is not None else need_h
    rx, ry, rw2, rh2 = x, y, fw, fh
    for n, (i, it, c, side) in enumerate(made):
        last = not texts and n == len(made) - 1
        cw, ch, g = c["w"], c["h"], c["gap"]
        if last: px, py = rx + (rw2 - cw) / 2, ry + (rh2 - ch) / 2
        elif it["pos"] == "left": px, py = rx, ry + (rh2 - ch) / 2; rx += cw + g; rw2 -= cw + g
        elif it["pos"] == "right": px, py = rx + rw2 - cw, ry + (rh2 - ch) / 2; rw2 -= cw + g
        elif it["pos"] == "top": px, py = rx + (rw2 - cw) / 2, ry; ry += ch + g; rh2 -= ch + g
        else: px, py = rx + (rw2 - cw) / 2, ry + rh2 - ch; rh2 -= ch + g
        ox, oy = it["dx"] / MM * dpi, it["dy"] / MM * dpi
        px, py = round(px + ox), round(py + oy)
        placed.append({"item": i, "code": c, "box": (px, py, cw, ch), "pt": None})
    for (i, it), m, by in zip(texts, ms, _stack(ms, gaps, ry, rh2, th, panel["valign"])):
        ox, oy = it["dx"] / MM * dpi, it["dy"] / MM * dpi
        lb = _line_boxes(it, m, rx + ox, rw2, by + oy)
        inked = [b for b in lb if b[2] > b[0]] or lb
        x0, y0 = min(b[0] for b in inked), min(b[1] for b in inked)
        x1, y1 = max(b[2] for b in inked), max(b[3] for b in inked)
        placed.append({"item": i, "text": m, "lines": lb, "box": (x0, y0, x1 - x0, y1 - y0), "pt": round(m["px"] * 72 / dpi, 1)})
        if m["px"] * 72 / dpi < 5.5 and not any(p["kind"] == "small" for p in problems):
            problems.append({"item": i, "kind": "small", "stop": False, "text": "This text prints very small and may be hard to read."})
        miss = sorted({ch for l in m["lines"] for ch in l[5]})
        if miss:
            problems.append({"item": i, "kind": "missing", "stop": False, "text": "These characters can't be printed: " + " ".join(miss[:8])})
    return placed, need_w, need_h, problems


def _stack(ms, gaps, y, H, total, valign):
    top = y if H is None or valign == "top" else y + H - total if valign == "bottom" else y + (H - total) / 2
    out = []
    for m, g in zip(ms, gaps + [0]):
        out.append(round(top)); top += m["h"] + g
    return out

def _line_boxes(it, m, x, W, by):
    """Ink box of every line, as x0, y0, x1, y1."""
    W = m["w"] if W is None else W
    out = []
    for n, l in enumerate(m["lines"]):
        w = l[2] - l[1]
        lx = x if it["align"] == "left" else x + W - w if it["align"] == "right" else x + (W - w) / 2
        base = by + m["top"] + n * m["pitch"]
        out.append((round(lx), base - l[3], round(lx) + w, base + l[4]))
    return out


# ---------- drawing ----------
def _draw(img, placed, pad):
    d = ImageDraw.Draw(img)
    for p in placed:
        if "code" in p:
            c, (x, y, w, h), mod = p["code"], p["box"], p["code"]["mod"]
            x += pad; y += pad
            if "m" in c:
                for r, row in enumerate(c["m"]):
                    for k, on in enumerate(row):
                        if on: d.rectangle((x + k*mod, y + r*mod, x + k*mod + mod - 1, y + r*mod + mod - 1), fill=255)
            else:
                th = c["txt"]["h"] + max(2, mod) if c["txt"] else 0
                for k, on in enumerate(c["row"]):
                    if on: d.rectangle((x + k*mod, y, x + k*mod + mod - 1, y + h - th - 1), fill=255)
                if c["txt"]:
                    m = c["txt"]; l = m["lines"][0]
                    _text_line(d, l, m["px"], x + (w - (l[2] - l[1])) / 2, y + h - m["h"] + m["top"])
        else:
            m = p["text"]
            for l, b in zip(m["lines"], p["lines"]):
                _text_line(d, l, m["px"], b[0] + pad, b[1] + l[3] + pad)

def _text_line(d, l, px, x, base):
    for file, ox, s in l[0]:
        f, at = fonts.load(file, px), round(x - l[1] + ox)
        if len(s) * px * px < 30_000_000:
            d.text((at, base), s, font=f, fill=255, anchor="ls")
            continue
        for ch in s:                               # enormous text: draw only the letters that show
            w = f.getlength(ch)
            if at + w > -px and at < d.im.size[0] + px: d.text((round(at), base), ch, font=f, fill=255, anchor="ls")
            at += w

def _poly_mask(size, poly, pad):
    img = Image.new("L", size, 0)
    ImageDraw.Draw(img).polygon([(x + pad, y + pad) for x, y in poly], fill=255)
    return img


class Result:
    pass


def render(design):
    """Lay out and draw a design. Raises BadDesign if it makes no sense."""
    panels = clean(design)
    md = media.resolve(design.get("media") or {})
    rot = design.get("rot")
    if rot not in (0, 90, 180, 270):
        rot = 90 if md.kind == "tape" or md.auto or (md.h > md.w) else 0
    dpi = md.dpi
    along_x = rot % 180 == 90                  # does the roll run left to right as you read it?
    same = design.get("same", True) is not False
    pick = lambda n: panels[0] if same or not n else (panels[n] if n < len(panels) else {"items": [], "valign": "middle"})

    if md.auto:                                # find out how long the piece has to be
        _, nw, nh, _ = arrange(panels[0], (0, 0, None, md.aw) if along_x else (0, 0, md.aw, None), dpi)
        md.set_length(min(max(md.min_len, int((nw if along_x else nh) * (1 if md.kind == 'tape' else 1.09)) + 4), int(1000 / MM * dpi)))

    RW, RH = turned_size(md.w, md.h, rot)
    area = box_to_reading(md.area, md.w, md.h, rot)
    problems, info, layouts = [], [], []
    for n, z in enumerate(md.zones):
        circle, edge = None, (3 * md.k if len(md.zones) > 1 or md.entry.get("outline") else 0)
        if "round" in z:
            cx, cy, r = z["round"]
            cx, cy = to_reading(cx, cy, md.w, md.h, rot)
            circle = (cx, cy, r - 1.5 / MM * dpi)
            b = (cx - circle[2], cy - circle[2], 2 * circle[2], 2 * circle[2])
        else:
            b = box_to_reading(z["box"], md.w, md.h, rot)
            b = (b[0] + edge, b[1] + edge, b[2] - 2 * edge, b[3] - 2 * edge)
        x0, y0 = max(b[0], area[0]), max(b[1], area[1])
        x1, y1 = min(b[0] + b[2], area[0] + area[2]), min(b[1] + b[3], area[1] + area[3])
        box = (x0, y0, max(1, x1 - x0), max(1, y1 - y0))
        if md.kind == "label" and not circle:      # a little air, so nothing sits right on the edge
            air = min(1 / MM * dpi, box[2] * .04, box[3] * .04)
            box = (box[0] + air, box[1] + air, box[2] - 2 * air, box[3] - 2 * air)
        placed, _, _, probs = arrange(pick(n), box, dpi, circle)
        layouts.append((placed, [to_reading(x, y, md.w, md.h, rot) for x, y in z["poly"]]))
        for p in probs:
            q = dict(p, panel=0 if same else n)
            if q not in problems: problems.append(q)
        for p in placed:
            info.append({"panel": 0 if same else n, "zone": n, "item": p["item"], "box": [round(v, 1) for v in p["box"]], "pt": p["pt"]})

    # Draw with room around the label, so anything that spills over can be shown in red.
    pad = 0
    for i in info:
        x, y, w, h = i["box"]
        pad = max(pad, -x, -y, x + w - RW, y + h - RH)
    pad = int(min(pad + 2, max(RW, RH) * .15, 500)) if pad > 0 else 0
    size = (RW + 2 * pad, RH + 2 * pad)
    amask = Image.new("L", size, 0)
    ImageDraw.Draw(amask).rectangle((area[0] + pad, area[1] + pad, area[0] + area[2] + pad - 1, area[1] + area[3] + pad - 1), fill=255)
    good, lost = Image.new("L", size, 0), Image.new("L", size, 0)
    lost_items = False
    for n, (placed, poly) in enumerate(layouts):
        if not placed: continue
        img = Image.new("L", size, 0)
        _draw(img, placed, pad)
        img = img.point(lambda v: 255 if v >= 128 else 0)
        mask = ImageChops.multiply(amask, _poly_mask(size, poly, pad))
        inside = ImageChops.multiply(img, mask)
        good = ImageChops.lighter(good, inside)
        spill = ImageChops.subtract(img, inside)
        lost = ImageChops.lighter(lost, spill)
        off = any(p["box"][0] < -pad or p["box"][1] < -pad or p["box"][0] + p["box"][2] > RW + pad or p["box"][1] + p["box"][3] > RH + pad for p in placed)
        if spill.getbbox() or off:
            lost_items = True
        boxes = [p["box"] for p in placed]
        if any(a[0] < b[0]+b[2] and b[0] < a[0]+a[2] and a[1] < b[1]+b[3] and b[1] < a[1]+a[3] for i, a in enumerate(boxes) for b in boxes[i+1:]):
            q = {"item": None, "kind": "overlap", "stop": False, "panel": 0 if same else n, "text": "Two things on this label overlap."}
            if q not in problems: problems.append(q)
    if lost_items:
        problems.insert(0, {"item": None, "kind": "fit", "stop": False, "panel": 0,
                            "text": "This doesn't fit. The red part won't print."})
    e = md.entry
    if e["ink"] == "white" and any(it["type"] == "code" for p in panels for it in p["items"]):
        problems.append({"item": None, "kind": "inverted", "stop": False, "panel": 0, "text": "Codes in white ink look inside out to many scanners. Dark ink on light tape is safer."})

    r = Result()
    r.media, r.rot, r.problems, r.items, r.pad, r.size = md, rot, problems, info, pad, (RW, RH)
    r.good, r.lost, r.area, r.empty = good, lost, area, not good.getbbox()
    r.fits = not lost_items
    r.outlines = [[to_reading(x, y, md.w, md.h, rot) for x, y in poly] for poly in md.outlines]
    r.zone_polys = [poly for _, poly in layouts]
    return r


def bitmap(r, nudge=(0, 0)):
    """The dots to send, as a 1-bit image in device coordinates covering only the print area."""
    RW, RH = r.size
    img = r.good.crop((r.pad, r.pad, r.pad + RW, r.pad + RH))
    turn = {0: None, 90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}[r.rot]
    if turn is not None: img = img.transpose(turn)
    x, y, w, h = r.media.area
    nx, ny = (int(round(v / MM * r.media.dpi)) for v in nudge)
    return img.crop((x - nx, y - ny, x - nx + w, y - ny + h)).point(lambda v: 255 if v else 0, "1")


def preview_png(r):
    im = Image.new("P", r.good.size, 0)
    im.putpalette([0, 0, 0, *INKS[r.media.entry["ink"]], *LOST])
    im.paste(1, mask=r.good); im.paste(2, mask=r.lost)
    buf = io.BytesIO()
    im.save(buf, "PNG", transparency=0, compress_level=3)
    return buf.getvalue()


def _path(poly):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in poly) + "Z"

def describe(r):
    """Everything the page needs to show the preview."""
    md, e = r.media, r.media.entry
    mm = lambda dots: round(dots / md.dpi * MM, 1)
    return {"png": "data:image/png;base64," + base64.b64encode(preview_png(r)).decode(),
            "w": r.size[0], "h": r.size[1], "pad": r.pad, "dpi": md.dpi, "rot": r.rot,
            "mm": [mm(r.size[0]), mm(r.size[1])], "outlines": [_path(p) for p in r.outlines],
            "zones": [{"path": _path(p), "name": z["name"]} for p, z in zip(r.zone_polys, md.zones)],
            "area": [round(v, 1) for v in r.area], "items": r.items, "problems": r.problems, "fits": r.fits, "empty": r.empty,
            "auto": md.auto, "colour": e["colour"], "ink": e["ink"], "kind": md.kind, "continuous": bool(e.get("continuous"))}
