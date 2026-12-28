#!/usr/bin/env python3
"""Writes docs/LABELS.md from the catalog."""
import json, os
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
c = json.load(open(os.path.join(root, "labelprinter", "catalog.json"), encoding="utf-8"))
SRC = {"D": "Driver", "L": "Dymo list", "O": "Sellers"}
mm = lambda pt: f"{pt / 72 * 25.4:.1f}"
out = ["""# Every label and tape in the app

All of these fit a Dymo LabelWriter 450 Duo by width. Names and notes are this project's own wording. Sizes are facts taken from the sources below.

**Where each size comes from**

- **Driver:** Dymo's own Linux driver, version 1.4.0, in Ubuntu's `printer-driver-dymo` package. The app uses its exact page size and print area.
- **Dymo list:** the part number comes from a Dymo label list or a seller's listing of Dymo part numbers. The driver has the same size under another number, or it's marked in the notes.
- **Sellers:** only seen in sellers' listings.

"Prints" is the area the print head can reach, across the roll by along it.

## Labels
"""]
group = None
for e in c["labels"]:
    if e["group"] != group:
        group = e["group"]
        out.append(f"\n### {group}\n\n| Part | Name | Size (in, or mm where shown) | Label, mm | Prints, mm | Per roll | Driver's name | Source | Notes |\n|---|---|---|---|---|---|---|---|---|")
    a, p = e["area"], e["page"]; long = e.get("continuous")
    note = " ".join(x for x in [e["note"], "Spacing between parts is estimated." if e.get("estimated") else "", ("Also sold as " + ", ".join(e["alt"]) + ".") if e["alt"] else ""] if x)
    count = {1: "1 long roll"}.get(e.get("count"), e.get("count") or "")
    out.append(f"| {e['id']} | {e['name']} | {e['size'].replace(' x ', ' × ')} | {mm(p[0])} × {'any' if long else mm(p[1])} | {mm(a[2])} × {'any' if long else mm(a[3])} | {count} | {e['media'] or 'custom size'} | {SRC[e['source']]} | {note} |")
out.append("""
The app also takes any custom rectangle, circle or long roll up to 62 mm (2-7/16 inches) wide. For those it uses the margins the driver leaves on most labels.

**Left out:** 1744907 and other 4-inch labels, which are too wide for this printer; badge holders and clips, which don't go through it; and Dymo's newer cryogenic labels, whose size I couldn't confirm.

## D1 tapes

Tape sizes and print areas come from the driver. Colors and part numbers come from Dymo's D1 tables and sellers' listings of Dymo part numbers. "Heat" is the driver's cassette-color setting, which the app picks for you.
""")
group = None
for e in c["tapes"]:
    if e["group"] != group:
        group = e["group"]
        out.append(f"\n### {group} (prints {mm(e['area'][2])} mm of it)\n\n| Part | Color | Type | Heat | Notes |\n|---|---|---|---|---|")
    note = " ".join(x for x in [e["note"], ("Also sold as " + ", ".join(e["alt"]) + ".") if e["alt"] else ""] if x)
    out.append(f"| {e['id']} | {e['name']} | {e['type']} | {e['heat']} | {note} |")
out.append("""
Some colors have been discontinued but may still turn up. The nylon and polyester tapes are D1 cassettes, but the Dymo pages I found don't name the 450 Duo for them.

## Sources

From Dymo:

- `printer-driver-dymo` 1.4.0 (Dymo's CUPS driver): label sizes, print areas, tape widths, blank ends, resolution
- [LabelWriter label list](https://download.dymo.com/UserManuals/labelwriter%20user%20guides/LWSE450_Tech_Ref/Content/AppendixE.htm): part numbers, sizes, labels per roll
- [LabelWriter labels on dymo.com](https://www.dymo.com/labels-tapes/labelwriter-labels/)
- Dymo guides hosted by distributors: [European label codes](https://www.farnell.com/datasheets/3749804.pdf), [office guide with the 450 Duo's compatibility notes](https://uk.rs-online.com/euro/img/global/brand/dymo/dymo_office__guide.pdf), [D1 table](https://docs.rs-online.com/7c21/0900766b813a15d0.pdf)
- The printer's manual, hosted elsewhere: [450 Duo specifications](https://www.manualsdir.com/manuals/75752/dymo-450-duo.html?page=25), [technical reference](https://www.manualowl.com/m/Dymo/LabelWriter-450-Duo-Label-Printer/Manual/324913), [D1 colors](https://www.manualslib.com/manual/41274/Dymo-400.html?page=13)

From others:

- Tape colors and part numbers: [Dymo Express](https://www.dymo-express.co.uk/dymo-d1.html), [PtouchDirect](https://www.ptouchdirect.com/dymo/dymo-d1-tape-guide.html)
- Shapes, roll counts and extra part numbers: [LabelValue](https://www.labelvalue.com/dymo-label-sizes), [Betckey](https://betckey.com/collections/dymo-labelwriter-450-labels), [Touch Window](https://www.touchwindow.com/c/DymoConsumables.html), [B&H](https://www.bhphotovideo.com/c/product/841924-REG/Dymo_30384_Internet_Postage_2_Part_Labels.html), [Staples](https://www.staples.com/dymo-labelwriter-1933081-durable-industrial-labels-3-1-2-x-1-black-on-white-350-labels-roll-2-rolls-box-1933081/product_24403839)

**Durable labels and tape:** Dymo's office guide says the 450 Duo is not compatible with D1 Durable tape or LW Durable labels, and another page calls the labels "not recommended". At least one seller lists them as compatible. The app shows them with a warning.
""")
open(os.path.join(root, "docs", "LABELS.md"), "w", encoding="utf-8").write("\n".join(out))
