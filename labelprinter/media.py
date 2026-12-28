"""Turns a design's choice of label or tape into exact geometry, in printer dots.

"Device" coordinates are how the printer sees the label: x runs across the print
head, y runs along the roll, and y = 0 comes out of the printer first.
"""
import json, math, os

LABEL_DPI, TAPE_DPI = 300, 180
HEAD_DOTS = 672                # label print head: 56.9 mm at 300 dpi
TAPE_HEAD = 128                # tape print head
TAPE_LEAD = 75                 # blank dots the tape side always feeds at each end
TAPE_MIN = 133                 # shortest printed stretch the tape side makes
MAX_LABEL_MM, MAX_ROLL_MM = 900, 62
MM = 25.4

with open(os.path.join(os.path.dirname(__file__), "catalog.json"), encoding="utf-8") as f:
    CATALOG = json.load(f)
BY_ID = {e["id"]: e for e in CATALOG["labels"] + CATALOG["tapes"]}
TAPE_WIDTHS = {t["mm"]: t for t in reversed(CATALOG["tapes"])}


class BadDesign(ValueError):
    """The request can't be understood. The message is shown to the person."""


def num(v, lo, hi, what):
    try:
        v = float(v)
    except (TypeError, ValueError):
        raise BadDesign(f"{what} has to be a number.")
    if not (lo <= v <= hi):                      # also catches NaN
        raise BadDesign(f"{what} has to be between {lo:g} and {hi:g}.")
    return v


def _rrect(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cy, a0 in ((x+w-r, y+r, -90), (x+w-r, y+h-r, 0), (x+r, y+h-r, 90), (x+r, y+r, 180)):
        for i in range(7):
            a = math.radians(a0 + i * 15)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _circle(cx, cy, r):
    return [(cx + r * math.cos(i * math.pi / 60), cy + r * math.sin(i * math.pi / 60)) for i in range(120)]


class Media:
    """kind, dpi, page (w, h), area (x, y, w, h), outlines [polygon], zones [{poly, box, name, round}]"""


def resolve(m):
    if not isinstance(m, dict):
        raise BadDesign("Choose a label or tape first.")
    out = Media()
    c = m.get("custom")
    entry = None
    if c:
        entry = _custom(c)
    else:
        entry = BY_ID.get(str(m.get("id", "")))
        if not entry:
            raise BadDesign("That label or tape isn't in the list.")
    out.entry, out.kind = entry, entry["kind"]
    out.dpi = LABEL_DPI if out.kind == "label" else TAPE_DPI
    k = out.dpi / 72
    d = lambda v: int(round(v * k))
    out.auto = False
    length = m.get("length_mm")                # tape and continuous rolls only
    page, area = entry["page"], entry["area"]
    if out.kind == "tape":
        out.lead = TAPE_LEAD
        w, aw = d(page[0]), d(area[2])
        ax = (w - aw) // 2
        if length in (None, "", "auto"):
            out.auto, ah = True, None
        else:
            total = num(length, 40, 1000, "Tape length (mm)")
            ah = max(TAPE_MIN, int(round(total / MM * out.dpi)) - 2 * TAPE_LEAD)
        out.head, out.tail = TAPE_LEAD, TAPE_LEAD
        out.min_len = TAPE_MIN
        radius = 0
    elif entry.get("continuous"):
        w, ax, aw = d(page[0]), d(area[0]), d(area[2])
        out.head, out.tail = d(area[1]), d(4.32)
        out.min_len = LABEL_DPI
        if length in (None, "", "auto"):
            out.auto, ah = True, None
        else:
            ah = int(round(num(length, 35, MAX_LABEL_MM, "Label length (mm)") / MM * out.dpi)) - out.head - out.tail
        radius = 0
    else:
        w, ax, aw = d(page[0]), d(area[0]), d(area[2])
        out.head, ah = d(area[1]), d(area[3])
        out.tail = d(page[1]) - out.head - ah
        radius = 6 * k
    aw = min(aw, HEAD_DOTS if out.kind == "label" else TAPE_HEAD)
    out.w, out.ax, out.aw, out.radius, out.k = w, ax, aw, radius, k
    out.set_length = lambda n: _finish(out, n)
    if ah is not None:
        _finish(out, ah)
    return out


def _finish(out, ah):
    """Fix the length along the roll, then work out outlines and design zones."""
    out.ah = ah
    out.h = out.head + ah + out.tail
    out.area = (out.ax, out.head, out.aw, ah)
    e, k = out.entry, out.k
    P = lambda pts: [(x * k, y * k) for x, y in pts]
    zones, outlines = [], []
    for z in e.get("zones") or []:
        if "c" in z:
            c, r = z["c"], z["r"]
            zones.append({"poly": _circle(c[0]*k, c[1]*k, r*k), "round": (c[0]*k, c[1]*k, r*k), "name": z["name"]})
        else:
            x, y, w, h = (v * k for v in z["r"])
            zones.append({"poly": _rrect(x, y, w, h, 3*k), "box": (x, y, w, h), "name": z["name"]})
    for o in e.get("outline") or []:
        if o["t"] == "poly": outlines.append(P(o["p"]))
        else: outlines.append(_circle(o["c"][0]*k, o["c"][1]*k, o["r"]*k))
    if not zones:
        zones = [{"poly": _rrect(0, 0, out.w, out.h, out.radius), "box": (0, 0, out.w, out.h), "name": "Label"}]
    out.zones = zones
    out.outlines = outlines or [z["poly"] for z in zones]
    return out


def _custom(c):
    if not isinstance(c, dict):
        raise BadDesign("Type the size of the custom label.")
    shape = c.get("shape", "rect")
    if shape not in ("rect", "round", "continuous"):
        raise BadDesign("Pick a shape for the custom label.")
    w = num(c.get("w_mm"), 10, MAX_ROLL_MM, "Width across the roll (mm)")
    h = w if shape == "round" else (100 if shape == "continuous" else num(c.get("h_mm"), 10, MAX_LABEL_MM, "Length along the roll (mm)"))
    pw, ph = w / MM * 72, h / MM * 72
    e = {"id": "custom", "kind": "label", "name": "Custom size", "group": "Custom", "media": None, "page": [pw, ph],
         "size": f"{w:g} x {h:g} mm" if shape == "rect" else (f"{w:g} mm round" if shape == "round" else f"{w:g} mm wide roll"),
         "area": [4.2, 16.6, min(161.28, pw - 7.1), ph - 20.92], "colour": "white", "ink": "black", "source": "you",
         "note": "", "alt": []}
    if e["area"][3] < 12:                       # very short labels: use what the driver leaves on its shortest ones
        e["area"][1], e["area"][3] = 4.32, ph - 8.64
    if shape == "round":
        e["zones"] = [{"c": [pw/2, ph/2], "r": pw/2, "name": "Label"}]
        e["area"] = [4.2, 6.0, min(161.28, pw - 7.1), ph - 10.3]
    if shape == "continuous":
        e["continuous"] = True
    return e
