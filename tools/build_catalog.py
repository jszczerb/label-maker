#!/usr/bin/env python3
"""Build labelprinter/catalog.json from Dymo's driver plus catalog_source.py.

Needs Ubuntu's printer-driver-dymo package. Run it only when the catalog changes;
the finished catalog.json is part of the app.
"""
import json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import catalog_source as src

def ppd(name):
    out = subprocess.run(["/usr/lib/cups/driver/dymo", "cat", "dymo:0/cups/model/" + name],
                         capture_output=True, check=True).stdout.decode("latin-1").replace("\r", "")
    area = {m[1]: [float(x) for x in m[2].split()] for m in re.finditer(r'^\*ImageableArea ([^/]+)/[^:]*: "([^"]+)"', out, re.M)}
    size = {m[1]: [float(x) for x in m[2].split()] for m in re.finditer(r'^\*PaperDimension ([^/]+)/[^:]*: "([^"]+)"', out, re.M)}
    names = {m[1]: m[2] for m in re.finditer(r'^\*PageSize ([^/]+)/(.*?): "', out, re.M)}
    # area is left, bottom, right, top measured from the bottom; turn it into left, top, width, height from the top
    return {k: {"page": size[k], "area": [round(area[k][0], 2), round(size[k][1] - area[k][3], 2),
                round(area[k][2] - area[k][0], 2), round(area[k][3] - area[k][1], 2)], "name": names[k]} for k in names}

def own_area(w, h):
    """Print area for a size the driver doesn't list: the driver's usual margins, and never wider than the print head."""
    return [4.2, 16.6, round(min(161.28, w - 4.2 - 2.9), 2), round(h - 16.6 - 4.32, 2)]

def main():
    lab, tape = ppd("lw450dl.ppd"), ppd("lw450dt.ppd")
    used, labels = set(), []
    for id, name, group, media, size, colour, count, source, note, alt in src.LABELS:
        if media:
            used.add(media); page, area = lab[media]["page"], lab[media]["area"]
        else:
            page = [round(x * 72, 2) for x in src.OWN_SIZES[id]]; area = own_area(*page)
        e = {"id": id, "kind": "label", "name": name, "group": group, "size": size, "media": media, "page": page, "area": area,
             "colour": colour, "ink": "black", "source": source, "note": src.DUR if note == "DUR" else note, "alt": alt.split()}
        if count: e["count"] = count
        if note == "DUR": e["caution"] = True
        if group == "Continuous": e["continuous"] = True; e["page"] = [162.0, 792.0]
        sh = src.shapes(id)
        if sh:
            out, zones, names = sh
            zones = [{"r": z} if isinstance(z, list) else z for z in zones]
            for z, n in zip(zones, names): z["name"] = n
            e["zones"] = zones
            if out: e["outline"] = out
            if id in src.ESTIMATED: e["estimated"] = True
        labels.append(e)
    missing = set(lab) - used - {"w154h7680"} - {k for k in lab if k[0].isdigit()}
    if missing: print("Driver sizes with no catalog entry:", {k: lab[k]["name"] for k in missing})
    tapes = []
    for id, mm, colours, typ, alt in src.TAPES:
        ink, back = colours.split(" on ")
        e = {"id": id, "kind": "tape", "name": f"{colours.capitalize()}", "group": f"{mm} mm", "mm": mm, "media": src.TAPE_MEDIA[mm],
             "page": [tape[src.TAPE_MEDIA[mm]]["page"][0], None], "area": tape[src.TAPE_MEDIA[mm]]["area"][:3],
             "colour": back, "ink": ink, "type": typ, "heat": src.INK[colours], "source": "L", "note": "", "alt": alt.split()}
        if typ == "Durable": e["note"] = src.TAPE_DUR; e["caution"] = True
        elif typ != src.S: e["note"] = src.TAPE_SPECIAL
        tapes.append(e)
    ids = [e["id"] for e in labels + tapes]; assert len(ids) == len(set(ids))
    out = os.path.join(here, "..", "labelprinter", "catalog.json")
    json.dump({"labels": labels, "tapes": tapes}, open(out, "w"), indent=0, ensure_ascii=False)
    print(len(labels), "labels,", len(tapes), "tapes")
main()
