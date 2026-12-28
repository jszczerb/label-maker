"""Writes CUPS raster, the format Dymo's own driver takes in.

Sending raster rather than a PDF or picture means nothing on the way rescales the
label: each dot in the preview is one dot on the print head.
"""
import struct
from PIL import Image


def page(img, md):
    """One label: 1-bit image of the print area (white = print) in device coordinates."""
    if md.kind == "tape":                          # fill the whole 128-dot head so the tape side stays centred
        full = Image.new("1", (128, img.height), 0)
        full.paste(img, ((128 - img.width) // 2, 0))
        img = full
        media_type = {6: 0, 9: 1, 12: 2, 19: 3, 24: 4}[md.entry["mm"]]
    else:
        media_type = 1 if md.entry.get("continuous") else 0
    w, h, dpi = img.width, img.height, md.dpi
    bpl = (w + 7) // 8
    pw, ph = md.w / dpi * 72, md.h / dpi * 72
    ints = dict.fromkeys(range(41), 0)
    ints.update({5: dpi, 6: dpi, 7: 0, 8: 0, 9: round(pw), 10: round(ph), 21: 1, 24: round(pw), 25: round(ph),
                 29: w, 30: h, 31: media_type, 32: 1, 33: 1, 34: bpl, 35: 0, 36: 3})
    head = b"\0" * 256 + struct.pack("<41I", *ints.values()) + struct.pack("<I7f", 1, 1.0, pw, ph, 0, 0, pw, ph)
    head += b"\0" * (1796 - len(head))
    return head + img.tobytes()


def document(img, md, copies):
    return b"3SaR" + page(img, md) * copies
