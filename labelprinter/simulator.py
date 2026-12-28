"""A pretend printer. It reads the exact bytes Dymo's driver would send down the
USB cable and works out what the print head would have burned."""
import os, subprocess, tempfile
from PIL import Image

FILTERS = "/usr/lib/cups/filter"
PPDS = {"label": ("lw450dl.ppd", "raster2dymolw"), "tape": ("lw450dt.ppd", "raster2dymolm")}


def driver_installed():
    return os.path.exists(f"{FILTERS}/raster2dymolw") and os.path.exists("/usr/lib/cups/driver/dymo")


def run_driver(raster, kind, options=""):
    """Put raster through Dymo's real filter and return the printer commands."""
    ppd, filt = PPDS[kind]
    with tempfile.TemporaryDirectory() as t:
        with open(f"{t}/p.ppd", "wb") as f:
            f.write(subprocess.run(["/usr/lib/cups/driver/dymo", "cat", "dymo:0/cups/model/" + ppd], capture_output=True, check=True, timeout=20).stdout)
        with open(f"{t}/in.ras", "wb") as f:
            f.write(raster)
        p = subprocess.run([f"{FILTERS}/{filt}", "1", "sim", "label", "1", options, f"{t}/in.ras"], capture_output=True, timeout=60,
                           env={"PPD": f"{t}/p.ppd", "DEVICE_URI": "file:/dev/null", "PATH": "/usr/bin:/bin"})
    if p.returncode or not p.stdout:
        raise RuntimeError("Dymo's driver didn't accept the label: " + p.stderr.decode(errors="replace")[-300:])
    return p.stdout


def _rows_to_image(rows, width):
    if not rows: return Image.new("1", (width, 1), 0)
    return Image.frombytes("1", (width, len(rows)), b"".join(rows))


def _unpack_rle(data, i, nbytes):
    bits, need = [], nbytes * 8
    while len(bits) < need:
        b = data[i]; i += 1
        bits += [b >> 7] * ((b & 0x7F) + 1)
    out = bytearray()
    for k in range(0, need, 8):
        out.append(int("".join(map(str, bits[k:k+8])), 2))
    return bytes(out), i


def read_label_side(data):
    """LabelWriter commands to a list of {image, length, density}."""
    pages, rows, tab, bpl, length, dens = [], [], 0, 84, 0, "e"
    i, n = 0, len(data)
    line = lambda b: (b"\0" * tab + b)[:84].ljust(84, b"\0")
    while i < n:
        c = data[i]
        if c == 0x1B:
            if i + 1 >= n: break
            k = data[i+1]
            if k == 0x1B: i += 1; continue
            k = chr(k); i += 2
            if k == "B": tab = data[i]; i += 1
            elif k == "D": bpl = data[i]; i += 1
            elif k == "L": length = data[i] << 8 | data[i+1]; i += 2
            elif k == "Q": i += 2
            elif k == "f": rows += [bytes(84)] * data[i+1]; i += 2
            elif k in "cdeg": dens = k
            elif k in "hiyz@A": pass
            elif k in "GE":
                if rows or k == "G": pages.append({"image": _rows_to_image(rows, 672), "length": length, "density": dens})
                rows = []
            else: raise ValueError(f"Unknown label command ESC {k!r} at {i}")
        elif c == 0x16:
            rows.append(line(data[i+1:i+1+bpl])); i += 1 + bpl
        elif c == 0x17:
            b, i = _unpack_rle(data, i + 1, bpl); rows.append(line(b))
        elif c == 0: i += 1
        else: raise ValueError(f"Unexpected byte {c:#x} at {i}")
    return pages


def read_tape_side(data):
    """D1 tape commands to a list of {image, heat}. Each image is one cut piece, blank ends included."""
    CUTTER = 61                                        # the cutter sits this many dots past the print head
    pieces, tab, bpl, heat, rows, cuts = [], 0, 16, 0, [], []
    i, n = 0, len(data)
    while i < n:
        c = data[i]
        if c == 0x1B:
            k = chr(data[i+1]); i += 2
            if k == "B": tab = data[i]; i += 1
            elif k == "D": bpl = data[i]; i += 1
            elif k == "C": heat = data[i]; i += 1
            elif k == "E": cuts.append(len(rows))
            elif k == "A": pass
            else: raise ValueError(f"Unknown tape command ESC {k!r} at {i}")
        elif c == 0x16:
            rows.append((b"\0" * tab + data[i+1:i+1+bpl])[:16].ljust(16, b"\0") if bpl else bytes(16)); i += 1 + bpl
        elif c == 0: i += 1
        else: raise ValueError(f"Unexpected byte {c:#x} at {i}")
    start = -CUTTER                                    # tape already past the head when the job starts
    for cut in cuts:
        end = cut - CUTTER
        piece = [bytes(16)] * max(0, -start) + rows[max(0, start):end]
        pieces.append({"image": _rows_to_image(piece, 128), "heat": heat}); start = end
    return pieces


def read(kind, data):
    return read_label_side(data) if kind == "label" else read_tape_side(data)
