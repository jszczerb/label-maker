"""The bundled typefaces, with a wider one to fall back on for unusual characters."""
import functools, os, struct
from PIL import ImageFont

DIR = os.path.join(os.path.dirname(__file__), "fonts")
# name: (regular, bold, italic, bold italic); None means that style isn't available
FAMILIES = {
 "Sans": ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationSans-Italic.ttf", "LiberationSans-BoldItalic.ttf"),
 "Narrow": ("RobotoCondensed-Regular.ttf", "RobotoCondensed-Bold.ttf", "RobotoCondensed-Italic.ttf", "RobotoCondensed-BoldItalic.ttf"),
 "Modern": ("Montserrat-Medium.ttf", "Montserrat-ExtraBold.ttf", "Montserrat-MediumItalic.ttf", "Montserrat-ExtraBoldItalic.ttf"),
 "Tall": ("BebasNeue-Bold.otf", None, None, None),
 "Rounded": ("Comfortaa-Regular.ttf", "Comfortaa-Bold.ttf", None, None),
 "Slab": ("RobotoSlab-Regular.otf", "RobotoSlab-Bold.otf", None, None),
 "Serif": ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf", "LiberationSerif-Italic.ttf", "LiberationSerif-BoldItalic.ttf"),
 "Typewriter": ("LiberationMono-Regular.ttf", "LiberationMono-Bold.ttf", "LiberationMono-Italic.ttf", "LiberationMono-BoldItalic.ttf"),
 "Script": ("DancingScript-Regular.otf", "DancingScript-Bold.otf", None, None),
}
FALLBACK = ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf")


def pick(family, bold, italic):
    files = FAMILIES.get(family) or FAMILIES["Sans"]
    want = (2 if italic else 0) + (1 if bold else 0)
    for i in (want, want & 1, want & 2, 0):
        if files[i]:
            return files[i], FALLBACK[want]
    return files[0], FALLBACK[want]


@functools.lru_cache(maxsize=600)
def load(file, px):
    return ImageFont.truetype(os.path.join(DIR, file), px, layout_engine=ImageFont.Layout.BASIC)


@functools.lru_cache(maxsize=None)
def covered(file):
    """Every character a font file can draw, read from its own character map."""
    with open(os.path.join(DIR, file), "rb") as f:
        d = f.read()
    n = struct.unpack(">H", d[4:6])[0]
    tables = {d[12+16*i:16+16*i]: struct.unpack(">I", d[20+16*i:24+16*i])[0] for i in range(n)}
    base = tables[b"cmap"]
    chars = set()
    for i in range(struct.unpack(">H", d[base+2:base+4])[0]):
        o = base + struct.unpack(">I", d[base+8+8*i:base+12+8*i])[0]
        fmt = struct.unpack(">H", d[o:o+2])[0]
        if fmt == 12:
            for g in range(struct.unpack(">I", d[o+12:o+16])[0]):
                a, b, _ = struct.unpack(">III", d[o+16+12*g:o+28+12*g])
                chars.update(range(a, b + 1))
        elif fmt == 4:
            seg = struct.unpack(">H", d[o+6:o+8])[0] // 2
            ends = struct.unpack(f">{seg}H", d[o+14:o+14+2*seg])
            s0 = o + 16 + 2*seg
            starts = struct.unpack(f">{seg}H", d[s0:s0+2*seg])
            deltas = struct.unpack(f">{seg}H", d[s0+2*seg:s0+4*seg])
            r0 = s0 + 4*seg
            offs = struct.unpack(f">{seg}H", d[r0:r0+2*seg])
            for j in range(seg):
                for c in range(starts[j], min(ends[j], 0xFFFE) + 1):
                    if offs[j]:
                        p = r0 + 2*j + offs[j] + 2*(c - starts[j])
                        gid = struct.unpack(">H", d[p:p+2])[0] if p + 2 <= len(d) else 0
                    else:
                        gid = (c + deltas[j]) & 0xFFFF
                    if gid: chars.add(c)
    return frozenset(chars)


def runs(text, main, fallback):
    """Split text into (font file, text) pieces. Returns the pieces and the characters nothing can draw."""
    a, b = covered(main), covered(fallback)
    out, missing = [], []
    for ch in text:
        o = ord(ch)
        if o in (0xFE0F, 0x200D, 0x200B):         # invisible joiners
            continue
        if o in a or ch in " \u00a0": f = main
        elif o in b: f = fallback
        else:
            missing.append(ch); f, ch = fallback, "\u25a1"
        if out and out[-1][0] == f: out[-1][1] += ch
        else: out.append([f, ch])
    return out, missing
