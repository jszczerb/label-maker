"""Hand-kept part of the catalog: names, part numbers, shapes and notes.

Sizes and print areas are NOT typed here. tools/build_catalog.py reads them from
Dymo's own driver (the PPD files in Ubuntu's printer-driver-dymo package) and
writes catalog.json, which is what the app loads.

LABELS rows: id, name, group, driver media name, size in inches, colour,
labels per roll, where the entry comes from, note, other part numbers.
Source: D = Dymo's driver and Dymo's label list; L = Dymo's label lists only
(the driver has the same size under another number); O = seller listings only.
"""

LABELS = [
 # Address
 ("30252", "Address", "Address", "w79h252", "1-1/8 x 3-1/2", "white", 350, "D", "", "30251 2050768 2050766 1983173"),
 ("30320", "Address", "Address", "w79h252.1", "1-1/8 x 3-1/2", "white", 260, "D", "", ""),
 ("30253", "Address, two across", "Address", "w167h252", "1-1/8 x 3-1/2, 2-up", "white", 700, "D", "", ""),
 ("30254", "Address, clear", "Address", "w79h252", "1-1/8 x 3-1/2", "clear", 130, "L", "", ""),
 ("30255", "Address, yellow", "Address", "w79h252", "1-1/8 x 3-1/2", "yellow", 130, "L", "", ""),
 ("30341", "Address, blue", "Address", "w79h252", "1-1/8 x 3-1/2", "blue", 130, "L", "", ""),
 ("30342", "Address, peach", "Address", "w79h252", "1-1/8 x 3-1/2", "peach", 130, "L", "", ""),
 ("30343", "Address, lavender", "Address", "w79h252", "1-1/8 x 3-1/2", "lavender", 130, "L", "", ""),
 ("30321", "Large address", "Address", "w102h252", "1-4/10 x 3-1/2", "white", 260, "D", "", "1983172"),
 ("30330", "Return address", "Address", "w54h144.1", "3/4 x 2", "white", None, "D", "", ""),
 ("99010", "Standard address (Europe)", "Address", "w79h252.2", "28 x 89 mm", "white", None, "D", "", "S0722370 S0722360 2093091"),
 ("S0722380", "Address, assorted colors (Europe)", "Address", "w79h252.2", "28 x 89 mm", "white", None, "L", "Sold in mixed colors.", "99011"),
 ("99012", "Large address (Europe)", "Address", "w102h252.1", "36 x 89 mm", "white", None, "D", "", "S0722400 S0722390 2093093"),
 ("99013", "Large address, clear (Europe)", "Address", "w102h252.1", "36 x 89 mm", "clear", None, "L", "", "S0722410"),
 ("11352", "Return address (Europe)", "Address", "w72h154", "25 x 54 mm", "white", None, "D", "", "S0722520 2177563 2177564"),
 # Shipping
 ("30256", "Large shipping", "Shipping", "w167h288", "2-5/16 x 4", "white", 300, "D", "", "1763982 2050765"),
 ("30323", "Shipping", "Shipping", "w154h286", "2-1/8 x 4", "white", 220, "D", "", ""),
 ("30269", "Large shipping, clear", "Shipping", "w167h288", "2-5/16 x 4", "clear", 300, "L", "", ""),
 ("30344", "Large shipping, red border", "Shipping", "w167h288", "2-5/16 x 4", "white", 300, "L", "Has a red border printed on it already.", ""),
 ("99014", "Shipping / name badge (Europe)", "Shipping", "w154h286.2", "54 x 101 mm", "white", None, "D", "", "S0722430 S0722420 2093092 2133399 2133400"),
 # Multi-purpose
 ("30332", "Square, 1 inch", "Multi-purpose", "w72h72.1", "1 x 1", "white", 750, "D", "", "S0929120"),
 ("30333", "Small, two across", "Multi-purpose", "w72h72.2", "1/2 x 1, 2-up", "white", 1000, "D", "", ""),
 ("30334", "Medium", "Multi-purpose", "w162h90.1", "2-1/4 x 1-1/4", "white", 1000, "D", "", ""),
 ("30335", "Tiny squares, four up", "Multi-purpose", "w73h86", "1/2 x 1/2, 4-up", "white", 3000, "D", "", ""),
 ("30336", "Small", "Multi-purpose", "w72h154.1", "1 x 2-1/8", "white", 500, "D", "", ""),
 ("30345", "Multi-purpose", "Multi-purpose", "w54h180", "3/4 x 2-1/2", "white", None, "D", "", ""),
 ("30348", "Multi-purpose", "Multi-purpose", "w65h90", "9/10 x 1-1/4", "white", None, "D", "", ""),
 ("30324", "Diskette / large multi-purpose", "Multi-purpose", "w154h198.1", "2-1/8 x 2-3/4", "white", 320, "D", "", ""),
 ("30258", "Diskette / large multi-purpose", "Multi-purpose", "w154h198", "2-1/8 x 2-3/4", "white", 400, "D", "", "30331"),
 ("30370", "Zip disk / multi-purpose", "Multi-purpose", "w144h169", "2 x 2-5/16", "white", 250, "D", "Removable adhesive.", ""),
 ("11353", "Small, two across (Europe)", "Multi-purpose", "w72h72", "13 x 25 mm, 2-up", "white", None, "D", "", "S0722530"),
 ("11354", "Medium (Europe)", "Multi-purpose", "w162h90", "57 x 32 mm", "white", None, "D", "", "S0722540 2093094 2093095"),
 ("11355", "Multi-purpose (Europe)", "Multi-purpose", "w54h144", "19 x 51 mm", "white", None, "D", "", "S0722550"),
 ("99015", "Large multi-purpose (Europe)", "Multi-purpose", "w154h198.2", "54 x 70 mm", "white", None, "D", "", "S0722440"),
 # Barcode and library
 ("1738595", "Barcode / file", "Barcode and library", "w54h180", "3/4 x 2-1/2", "white", None, "L", "", ""),
 ("30346", "Library barcode", "Barcode and library", "w36h136", "1/2 x 1-7/8", "white", None, "D", "", ""),
 ("30347", "Book spine", "Barcode and library", "w72h108", "1 x 1-1/2", "white", 750, "D", "", ""),
 # Files
 ("30327", "File folder", "File folders", "w57h248", "9/16 x 3-7/16", "white", 130, "D", "", "2050812"),
 ("30277", "File folder, two across", "File folders", "w82h248", "9/16 x 3-7/16, 2-up", "white", 260, "D", "", ""),
 ("30275", "File folder, blue stripe, two across", "File folders", "w82h248", "9/16 x 3-7/16, 2-up", "white", 260, "L", "Has a blue stripe printed on it already.", ""),
 ("30276", "File folder, red stripe, two across", "File folders", "w82h248", "9/16 x 3-7/16, 2-up", "white", 260, "L", "Has a red stripe printed on it already.", ""),
 ("30376", "Hanging file insert", "File folders", "w80h144", "9/16 x 2", "white", 260, "D", "Card stock, no adhesive. The driver treats it as 1.1 in wide, so check a first print.", ""),
 ("99017", "Suspension file (Europe)", "File folders", "w36h144", "12 x 50 mm", "white", None, "D", "", "S0722460"),
 ("99018", "Lever arch, small (Europe)", "File folders", "w108h539", "38 x 190 mm", "white", None, "D", "", "S0722470"),
 ("99019", "Lever arch, large (Europe)", "File folders", "w167h539", "59 x 190 mm", "white", None, "D", "", "S0722480"),
 # Badges
 ("30857", "Name badge", "Badges and cards", "w167h288.2", "2-1/4 x 4", "white", 250, "D", "", "1760756"),
 ("30364", "Visitor badge", "Badges and cards", "w167h288.1", "2-5/16 x 4", "white", 300, "D", "Has VISITOR printed on it already.", ""),
 ("30365", "Name badge card", "Badges and cards", "w168h252", "2-1/4 x 3-1/2", "white", 300, "D", "Card stock, no adhesive.", "30360"),
 ("30856", "Large badge card, clip hole", "Badges and cards", "w176h292", "2-7/16 x 4-3/16", "white", 250, "D", "Card stock with a slot for a clip. Dymo doesn't publish where the slot is.", ""),
 ("30374", "Appointment / business card", "Badges and cards", "w144h252", "2 x 3-1/2", "white", 300, "D", "Card stock, no adhesive.", "S0929100"),
 ("11356", "Small name badge (Europe)", "Badges and cards", "w118h252", "41 x 89 mm", "white", None, "D", "", "S0722560"),
 # Price tags
 ("30299", "Jewelry tag, barbell", "Price tags", "w154h64.1", "3/8 x 3/4 ends, 2-up", "white", 1500, "D", "Each tag folds around and shows two printed ends.", ""),
 ("30373", "Price tag, rat tail", "Price tags", "w71h144", "15/16 x 7/8 plus tail", "white", 400, "D", "Only the wide end prints. The tail wraps around.", ""),
 ("11351", "Jewelry tag, barbell (Europe)", "Price tags", "w154h64", "barbell, 2-up", "white", None, "D", "Each tag folds around and shows two printed ends.", ""),
 # Round, media
 ("30854", "Round CD / DVD", "Round and media", "w167h188.1", "2-1/4 round", "white", 170, "D", "The middle may have a hole. Dymo doesn't publish its size, so look at the label first.", ""),
 ("30886", "Round CD / DVD core", "Round and media", "w112h126", "1-1/4 round", "white", None, "D", "The middle may have a hole. Dymo doesn't publish its size, so look at the label first.", ""),
 ("14681", "Round CD / DVD (Europe)", "Round and media", "w167h188", "57 mm round", "white", None, "D", "The middle may have a hole. Dymo doesn't publish its size, so look at the label first.", ""),
 ("30326", "Video, top", "Round and media", "w131h221", "1-4/5 x 3-1/10", "white", 150, "D", "", ""),
 ("30325", "Video, spine", "Round and media", "w54h424", "3/4 x 5-7/8", "white", 75, "D", "", ""),
 ("30337", "Audio cassette", "Round and media", "w118h252.1", "1-5/8 x 3-1/2", "white", 350, "D", "", ""),
 ("30339", "8 mm video, two across", "Round and media", "w54h203", "3/8 x 2-13/16, 2-up", "white", 700, "D", "", ""),
 ("99016T", "Video, top (Europe)", "Round and media", "w139h221", "49 x 78 mm", "white", None, "D", "", "99016"),
 ("99016S", "Video, spine (Europe)", "Round and media", "w63h419", "22 x 148 mm", "white", None, "D", "", "99016"),
 # Postage
 ("30383", "Postage, three part", "Postage", "w162h504", "2-1/4 x 7", "white", None, "D", "Dymo doesn't publish where the parts divide, so check a first print.", ""),
 ("30384", "Postage, two part", "Postage", "w167h540", "2-5/16 x 7-1/2", "white", 150, "D", "Dymo doesn't publish where the parts divide, so check a first print.", ""),
 ("30387", "Postage, confirmation", "Postage", "w167h756", "2-5/16 x 10-1/2", "white", 100, "D", "Dymo doesn't publish where the parts divide, so check a first print.", ""),
 ("30915", "Postage stamp", "Postage", None, "1-5/8 x 1-1/4", "white", None, "O", "Not in Dymo's driver. The size is from sellers' listings, so check a first print.", ""),
 # Continuous
 ("30270", "Continuous roll", "Continuous", "w154h792", "2-1/4 x any length", "white", 1, "D", "One long roll with no gaps. You choose the length and tear it off.", ""),
 # Durable
 ("1933081", "Durable", "Durable", None, "1 x 3-1/2", "white", 350, "L", "DUR", "2112285"),
 ("2112286", "Durable, square", "Durable", "w72h72.1", "25 x 25 mm", "white", None, "L", "DUR", ""),
 ("2112283", "Durable", "Durable", "w72h154.1", "25 x 54 mm", "white", None, "L", "DUR", ""),
 ("2112284", "Durable", "Durable", "w54h180", "19 x 64 mm", "white", None, "L", "DUR", ""),
 ("2112289", "Durable", "Durable", "w162h90.1", "57 x 32 mm", "white", None, "L", "DUR", ""),
 ("1933088", "Durable, large shipping", "Durable", "w167h288", "2-5/16 x 4", "white", 300, "L", "DUR", "2112290"),
 ("2112288", "Durable, lever arch", "Durable", "w167h539", "59 x 190 mm", "white", None, "L", "DUR", ""),
]
DUR = "Plastic label. Dymo says its Durable labels are not recommended for the 450 Duo."

# Sizes for the entries the driver doesn't have, in inches.
OWN_SIZES = {"30915": (1.625, 1.25), "1933081": (1.0, 3.5)}

# Part of the paper that is label, in points from the leading left corner:
# outlines = what the label looks like; zones = the parts you can design.
# These come from the published label sizes laid out on the driver's page. The
# exact gaps aren't published, so they are marked as estimates in the app.
def _two(w, h, lw):
    return [[0, 0, lw, h], [round(w - lw, 2), 0, lw, h]]
def _barbell():
    out, zones = [], []
    for cy in (15.8, 47.3):
        out.append({"t": "poly", "p": [[0, cy-13.5], [54, cy-13.5], [54, cy-4.5], [99.6, cy-4.5], [99.6, cy-13.5],
                                       [153.6, cy-13.5], [153.6, cy+13.5], [99.6, cy+13.5], [99.6, cy+4.5], [54, cy+4.5], [54, cy+13.5], [0, cy+13.5]]})
        zones += [[0, cy-13.5, 54, 27], [99.6, cy-13.5, 54, 27]]
    return out, zones, ["Tag 1, end A", "Tag 1, end B", "Tag 2, end A", "Tag 2, end B"]
def shapes(id):
    if id == "30253": return None, _two(166.32, 252, 80), ["Label 1", "Label 2"]
    if id in ("30277", "30275", "30276"): return None, _two(81.12, 247.44, 40.2), ["Label 1", "Label 2"]
    if id in ("30333", "11353"): return None, _two(72, 72, 35.7), ["Label 1", "Label 2"]
    if id == "30339": return None, _two(54, 202.56, 26.7), ["Label 1", "Label 2"]
    if id == "30335": return None, [[0, 3.4, 36, 36], [36.96, 3.4, 36, 36], [0, 46.1, 36, 36], [36.96, 46.1, 36, 36]], ["Label 1", "Label 2", "Label 3", "Label 4"]
    if id in ("30299", "11351"): return _barbell()
    if id == "30373":
        return [{"t": "poly", "p": [[0, 0], [70.3, 0], [70.3, 63], [44, 63], [44, 144], [26.3, 144], [26.3, 63], [0, 63]]}], [[0, 0, 70.3, 63]], ["Tag"]
    if id in ("30854", "14681"): return [{"t": "circle", "c": [82.7, 93.5], "r": 81}], [{"c": [82.7, 93.5], "r": 81}], ["Label"]
    if id == "30886": return [{"t": "circle", "c": [53.3, 61.9], "r": 45}], [{"c": [53.3, 61.9], "r": 45}], ["Label"]
    return None
ESTIMATED = {"30253","30277","30275","30276","30333","11353","30339","30335","30299","11351","30373","30886"}

# Tapes: driver page name, tape width mm, colours by part number.
# The last value on each row is the driver's "cassette colour" setting, which sets print heat.
INK = {"black on white": 0, "black on clear": 0, "black on blue": 1, "black on red": 2, "black on silver": 3,
       "black on yellow": 4, "black on gold": 5, "black on green": 6, "black on fluorescent green": 7,
       "black on fluorescent red": 8, "white on clear": 9, "white on black": 10, "blue on white": 11,
       "blue on clear": 11, "red on white": 12, "red on clear": 12, "white on red": 10, "black on orange": 2}
TAPE_MEDIA = {6: "w18h252", 9: "w26h252", 12: "w35h252.1", 19: "w55h252", 24: "w68h252"}
S = "Standard"
TAPES = [
 ("43613",6,"black on white",S,"S0720780"),("43610",6,"black on clear",S,"S0720770"),("43618",6,"black on yellow",S,"S0720790"),
 ("40913",9,"black on white",S,"S0720680 41913"),("40910",9,"black on clear",S,"S0720670"),("40914",9,"blue on white",S,"S0720690"),
 ("40915",9,"red on white",S,"S0720700"),("40916",9,"black on blue",S,"S0720710"),("40917",9,"black on red",S,"S0720720"),
 ("40918",9,"black on yellow",S,"S0720730"),("40919",9,"black on green",S,"S0720740"),
 ("45013",12,"black on white",S,"S0720530 2150472 2231632"),("45010",12,"black on clear",S,"S0720500"),("45011",12,"blue on clear",S,"S0720510"),
 ("45012",12,"red on clear",S,"S0720520"),("45014",12,"blue on white",S,"S0720540"),("45015",12,"red on white",S,"S0720550"),
 ("45016",12,"black on blue",S,"S0720560"),("45017",12,"black on red",S,"S0720570"),("45018",12,"black on yellow",S,"S0720580"),
 ("45019",12,"black on green",S,"S0720590"),("45020",12,"white on clear",S,"S0720600"),("45021",12,"white on black",S,"S0720610"),
 ("45022",12,"black on silver",S,""),("45023",12,"black on gold",S,""),("45024",12,"black on fluorescent green",S,""),("45025",12,"black on fluorescent red",S,""),
 ("45803",19,"black on white",S,"S0720830"),("45800",19,"black on clear",S,"S0720820"),("45804",19,"blue on white",S,"S0720840"),
 ("45805",19,"red on white",S,"S0720850"),("45806",19,"black on blue",S,"S0720860"),("45807",19,"black on red",S,"S0720870"),
 ("45808",19,"black on yellow",S,"S0720880"),("45809",19,"black on green",S,"S0720890"),("45810",19,"white on clear",S,""),
 ("45811",19,"white on black",S,"S0720910"),("45812",19,"black on silver",S,""),("45813",19,"black on gold",S,""),
 ("53713",24,"black on white",S,"S0720930"),("53710",24,"black on clear",S,"S0720920"),("53715",24,"red on white",S,"S0720950"),
 ("53716",24,"black on blue",S,"S0720960"),("53717",24,"black on red",S,"S0720970"),("53718",24,"black on yellow",S,"S0720980"),
 ("53719",24,"black on green",S,"S0720990"),("53720",24,"white on clear",S,"S0721000"),("53721",24,"white on black",S,"S0721010"),
 ("16957",12,"black on white","Flexible nylon","S0718040"),("16958",19,"black on white","Flexible nylon",""),
 ("16959",12,"black on white","Permanent polyester","S0718060"),("16960",19,"black on white","Permanent polyester",""),
 ("1978364",12,"black on white","Durable",""),("1978365",12,"white on black","Durable",""),
 ("1978366",12,"white on red","Durable",""),("1978367",12,"black on orange","Durable",""),
]
TAPE_DUR = "Dymo's guide says the 450 Duo is not compatible with D1 Durable tape."
TAPE_SPECIAL = "A D1 cassette, but Dymo doesn't name the 450 Duo for it. Try a short label first."
