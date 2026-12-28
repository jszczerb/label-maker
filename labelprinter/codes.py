"""QR codes and barcodes as rows of black and white modules."""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "vendor"))
import segno

KINDS = {"qr": "QR code", "code128": "Code 128", "code39": "Code 39", "ean13": "EAN-13", "upca": "UPC-A"}


class BadCode(ValueError):
    pass


def qr(data):
    if not data:
        raise BadCode("Type what the QR code should hold.")
    try:
        return [list(map(bool, row)) for row in segno.make(data, micro=False, error="m", boost_error=True).matrix]
    except segno.DataOverflowError:
        raise BadCode("That's too much text for one QR code.")


_C128 = ("212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 "
 "123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 232121 "
 "111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 313121 211331 "
 "231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 111422 121124 121421 "
 "141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 111242 121142 121241 114212 "
 "124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 "
 "311141 411131 211412 211214 211232 2331112").split()


def _widths(pattern):
    out, on = [], True
    for w in pattern:
        out += [on] * int(w)
        on = not on
    return out


def code128(s):
    if not s:
        raise BadCode("Type what the barcode should hold.")
    if any(not 32 <= ord(c) <= 126 for c in s):
        raise BadCode("Code 128 takes plain letters, numbers and symbols, with no accents.")
    if len(s) > 60:
        raise BadCode("That's too long for a barcode. A QR code holds more.")
    vals, i, mode = [], 0, None
    while i < len(s):
        run = len(re.match(r"[0-9]*", s[i:])[0])
        at_edge = i == 0 or i + run == len(s)
        want_c = run >= (4 if at_edge else 6) or (mode == "C" and run >= 2) or (i == 0 and run == len(s) == 2)
        if want_c and mode != "C" and run % 2 and mode is not None:      # odd run: one digit stays in set B
            vals.append(ord(s[i]) - 32); i += 1; run -= 1
        if want_c:
            if mode != "C":
                vals.append(105 if mode is None else 99); mode = "C"
            while run >= 2:
                vals.append(int(s[i:i+2])); i += 2; run -= 2
            continue
        if mode != "B":
            vals.append(104 if mode is None else 100); mode = "B"
        vals.append(ord(s[i]) - 32); i += 1
    check = (vals[0] + sum(n * v for n, v in enumerate(vals[1:], 1))) % 103
    return sum((_widths(_C128[v]) for v in vals + [check, 106]), []), s


_C39 = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. *$/+%", (
 "nnnwwnwnn wnnwnnnnw nnwwnnnnw wnwwnnnnn nnnwwnnnw wnnwwnnnn nnwwwnnnn nnnwnnwnw wnnwnnwnn nnwwnnwnn wnnnnwnnw nnwnnwnnw "
 "wnwnnwnnn nnnnwwnnw wnnnwwnnn nnwnwwnnn nnnnnwwnw wnnnnwwnn nnwnnwwnn nnnnwwwnn wnnnnnnww nnwnnnnww wnwnnnnwn nnnnwnnww "
 "wnnnwnnwn nnwnwnnwn nnnnnnwww wnnnnnwwn nnwnnnwwn nnnnwnwwn wwnnnnnnw nwwnnnnnw wwwnnnnnn nwnnwnnnw wwnnwnnnn nwwnwnnnn "
 "nwnnnnwnw wwnnnnwnn nwwnnnwnn nwnnwnwnn nwnwnwnnn nwnwnnnwn nwnnnwnwn nnnwnwnwn").split()))


def code39(s):
    s = s.upper()
    if not s:
        raise BadCode("Type what the barcode should hold.")
    bad = sorted({c for c in s if c not in _C39 or c == "*"})
    if bad:
        raise BadCode("Code 39 takes only letters, numbers, space and - . $ / + %")
    if len(s) > 40:
        raise BadCode("That's too long for a barcode. A QR code holds more.")
    out = []
    for c in "*" + s + "*":
        out += _widths(["1" if w == "n" else "3" for w in _C39[c]]) + [False]
    return out[:-1], s


_L = "0001101 0011001 0010011 0111101 0100011 0110001 0101111 0111011 0110111 0001011".split()
_PAR = "LLLLLL LLGLGG LLGGLG LLGGGL LGLLGG LGGLLG LGGGLL LGLGLG LGLGGL LGGLGL".split()


def ean13(s, name="EAN-13", want=13):
    s = re.sub(r"[\s-]", "", s)
    if not re.fullmatch(r"[0-9]{%d,%d}" % (want - 1, want), s):
        raise BadCode(f"{name} takes {want - 1} or {want} digits.")
    digits = [int(c) for c in s[:want - 1]]
    check = -sum(d * (3 if (len(digits) - i) % 2 else 1) for i, d in enumerate(digits)) % 10
    if len(s) == want and int(s[-1]) != check:
        raise BadCode(f"The last digit doesn't check out. It should be {check}.")
    shown = s[:want - 1] + str(check)
    full = shown.zfill(13)
    bits = "101"
    for c, p in zip(full[1:7], _PAR[int(full[0])]):
        L = _L[int(c)]
        bits += L if p == "L" else "".join("10"[int(b)] for b in L)[::-1]
    bits += "01010" + "".join("".join("10"[int(b)] for b in _L[int(c)]) for c in full[7:]) + "101"
    return [b == "1" for b in bits], shown


def bars(kind, data):
    """Returns (list of modules left to right, the text to print underneath)."""
    if kind == "code128": return code128(data)
    if kind == "code39": return code39(data)
    if kind == "ean13": return ean13(data)
    if kind == "upca": return ean13(data, "UPC-A", 12)
    raise BadCode("That kind of code isn't known.")
